"""Local Git guard and transport-independent checkpoint receipts."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

PREFIX = "engineering/ams-lab/"
STATE = PREFIX + "CURRENT_WORK_STATE.md"
MAX_BYTES = 256 * 1024
SECRET = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}"
    rb"|github_pat_[A-Za-z0-9_]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{24,}"
    rb"|AKIA[A-Z0-9]{16}|(?i:\b(?:password|secret|token|api_key)\s*[:=]\s*['\"][^\r\n'\"]{8,})"
)
SAFE_SUFFIXES = {".py", ".md", ".sh", ".ini", ".lock", ".cir", ".ps1"}


def git(*argv, data=None):
    out = subprocess.run(["git", *argv], input=data, capture_output=True)
    if out.returncode:
        raise ValueError(out.stderr.decode("utf-8", "replace").strip() or "Git command failed")
    return out.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git_text(*argv):
    return git(*argv).decode("utf-8").strip()


def require_ready_repository():
    if Path.cwd().resolve() != Path(git_text("rev-parse", "--show-toplevel")).resolve():
        raise ValueError("run from the repository root")
    for ref in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        if Path(git_text("rev-parse", "--git-path", ref)).exists():
            raise ValueError(f"Git operation in progress: {ref}")


def require_clean():
    if git("status", "--porcelain=v1", "-z", "--untracked-files=all"):
        raise ValueError("dirty worktree or index; preserve and review changes first")


def check_path(path):
    relative = PurePosixPath(path)
    hidden = any(part.startswith(".") for part in relative.parts)
    if path in (PREFIX + ".gitattributes", PREFIX + ".gitignore"):
        return
    if (
        not path.startswith(PREFIX) or hidden or "\\" in path
        or relative.suffix not in SAFE_SUFFIXES
        or any(word in relative.name.lower() for word in ("credential", "secret", "private_key"))
    ):
        raise ValueError(f"path outside approved synthetic text scope: {path}")


def check_text(data):
    if len(data) > MAX_BYTES or b"\0" in data:
        raise ValueError("binary or oversized payload")
    data.decode("utf-8")
    if SECRET.search(data):
        raise ValueError("credential-like content detected; value withheld")


def scan_changes(changes):
    fields = changes.rstrip(b"\0").split(b"\0") if changes else []
    for meta, raw_path in zip(fields[::2], fields[1::2], strict=True):
        path = raw_path.decode("utf-8")
        check_path(path)
        _, mode, _, blob, status = meta.split()
        if status == b"D":
            continue
        if mode not in (b"100644", b"100755"):
            raise ValueError("only regular files are allowed")
        object_id = blob.decode("ascii")
        if int(git_text("cat-file", "-s", object_id)) > MAX_BYTES:
            raise ValueError("oversized Git blob")
        check_text(git("cat-file", "blob", object_id))


def scan(base):
    base = git_text("rev-parse", "--verify", base + "^{commit}")
    git("merge-base", "--is-ancestor", base, "HEAD")
    revisions = git_text("rev-list", "--max-count=26", f"{base}..HEAD").splitlines()
    if not revisions or len(revisions) > 25:
        raise ValueError("expected 1–25 local commits over the approved baseline")
    for rev in revisions:
        parent = git_text("rev-list", "--parents", "-n", "1", rev).split()
        if len(parent) != 2:
            raise ValueError("handoff range must be linear")
        changes = git("diff-tree", "--no-commit-id", "-r", "--raw", "--no-renames", "-z", rev)
        scan_changes(changes)
    print(f"Scanned {len(revisions)} commits. Review full diff and classification before push.")


def snapshot():
    return {
        "head": git_text("rev-parse", "HEAD"),
        "branch": git_text("branch", "--show-current"),
        "state_sha256": sha(git("show", "HEAD:" + STATE)),
        "locks": {
            path: sha(git("show", "HEAD:" + path))
            for path in git_text("ls-tree", "-r", "--name-only", "HEAD", PREFIX).splitlines()
            if path.endswith(".lock")
        },
    }


def verify(receipt, evidence, allow_detached=False):
    record = json.loads(receipt.read_bytes())
    if git_text("rev-parse", "HEAD") != record["head"]:
        raise ValueError("checkpoint mismatch: head; restore in a new worktree")
    actual = snapshot()
    keys = ["head", "state_sha256", "locks"]
    if not allow_detached or actual["branch"]:
        keys.append("branch")
    for key in keys:
        if actual[key] != record[key]:
            raise ValueError(f"checkpoint mismatch: {key}; restore in a new worktree")
    if sha(evidence.read_bytes()) != record["test_evidence_sha256"]:
        raise ValueError("test evidence missing or mismatched")
    print(f"Verified {actual['head']}; run the required environment/test entry before continuing.")


def apply_patch(path):
    with path.open("rb") as handle:
        patch = handle.read(MAX_BYTES + 1)
    check_text(patch)
    if re.search(rb"(?m)^(?:GIT binary patch|rename |copy |new file mode (?!100(?:644|755)$)|(?:old|new) mode )", patch):
        raise ValueError("patch contains binary data, rename, copy or unsupported modes")
    entries = git("apply", "--numstat", "-z", "-", data=patch).split(b"\0")[:-1]
    if not entries:
        raise ValueError("empty patch")
    for entry in entries:
        added, removed, path_bytes = entry.split(b"\t", maxsplit=2)
        if not added.isdigit() or not removed.isdigit():
            raise ValueError("patch contains binary data")
        check_path(path_bytes.decode("utf-8"))
    git("apply", "--check", "--index", "-", data=patch)
    git("apply", "--index", "-", data=patch)
    print("Applied the reviewed patch to the index and worktree. Run tests before committing.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    save = sub.add_parser("save")
    restore = sub.add_parser("verify")
    for command in (save, restore):
        command.add_argument("receipt", type=Path)
        command.add_argument("evidence", type=Path)
    save.add_argument("--task", required=True)
    save.add_argument("--environment", required=True)
    restore.add_argument("--allow-detached", action="store_true")
    sub.add_parser("scan").add_argument("base")
    sub.add_parser("scan-staged")
    apply = sub.add_parser("apply")
    apply.add_argument("receipt", type=Path)
    apply.add_argument("evidence", type=Path)
    apply.add_argument("patch", type=Path)
    apply.add_argument("--allow-detached", action="store_true")
    args = parser.parse_args()
    try:
        require_ready_repository()
        if args.operation == "scan-staged":
            changes = git("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "-z")
            if not changes:
                raise ValueError("nothing staged")
            scan_changes(changes)
            print("Staged scope and credential check passed. Review the diff before committing.")
            return 0
        require_clean()
        if args.operation == "scan":
            scan(args.base)
        elif args.operation == "save":
            record = snapshot()
            if not record["branch"]:
                raise ValueError("save on a named branch")
            record.update(
                task_id=args.task,
                environment=args.environment,
                test_evidence_sha256=sha(args.evidence.read_bytes()),
                saved_at=datetime.now(timezone.utc).isoformat(),
            )
            with args.receipt.open("x", encoding="utf-8") as handle:
                json.dump(record, handle, indent=2)
                handle.write("\n")
            print(record["head"])
        else:
            verify(args.receipt, args.evidence, getattr(args, "allow_detached", False))
            if args.operation == "apply":
                apply_patch(args.patch)
    except (ValueError, KeyError, OSError) as error:
        print(f"BLOCKED: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
