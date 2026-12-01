"""Fail if the active interpreter's locked distributions have drifted."""
import importlib.metadata as metadata
import sys
from pathlib import Path

assert sys.version_info[:2] == (3, 11), sys.version
for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    if not line or line.startswith("#"):
        continue
    name, expected = line.split(maxsplit=1)[0].split("==")
    actual = metadata.version(name)
    if actual != expected:
        raise SystemExit(f"{name}: expected {expected}, installed {actual}")
print(sys.version.split()[0], "and locked dependencies verified")
