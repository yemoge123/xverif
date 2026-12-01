# AMS Modeling Lab 工程续接

从仓库根目录开始。先读根目录 `AGENTS.md` 和 [CURRENT_WORK_STATE.md](CURRENT_WORK_STATE.md)。每个 AI 使用独立分支和独立 checkout 或 worktree。Codex 桌面端可用原生 Local ↔ Worktree Handoff。Antigravity、OpenCode 先显式读取这两个文件。

## 环境与测试

- Linux x86_64，CPython 3.11，ngspice 命令。设置 `AMS_RUNTIME` 到本任务专用目录，然后运行 `bash engineering/ams-lab/bootstrap.sh install`。已有 wheelhouse 时设置 `AMS_WHEELHOUSE`。相同配置复用隔离 venv。
- Windows amd64，运行 `pwsh -File engineering/ams-lab/bootstrap.ps1 -Runtime <task-runtime> -Python <python311.exe> -Wheelhouse <wheelhouse>`。该入口验证 Python 科学栈。完整 SPICE Smoke 用 Linux 入口。
- 修改后运行同一入口的 `smoke` 模式。测试仅消费本目录的合成信号。已有项目门禁继续按仓库规则运行。

## 保存与恢复

1. 用小提交保存明确列出的本次文件。用 `python engineering/ams-lab/checkpoint.py scan-staged` 在提交前检查暂存区，审查 `git status`、`git diff --cached`，写本 checkpoint 的唯一下一步，并保存实际测试 stdout 和退出码。大型证据放获准的 Drive 位置并保留 SHA256。
2. 在干净的分支上运行 `python engineering/ams-lab/checkpoint.py save <receipt.json> <test.log> --task <task-id> --environment <profile-and-versions>`。回执放工作树外，可独立分发。收据把真实 HEAD、状态文件、锁和日志绑定在一起。源码 HEAD 不写入它自身。
3. 在目标 checkout 执行 `python engineering/ams-lab/checkpoint.py verify <receipt.json> <test.log>`。只读恢复副本可以显式加 `--allow-detached`。接着跑目标环境 Smoke，并从 checkpoint 的唯一下一步继续。任何 SHA、分支、证据或环境差异先处理再继续。

## Local 到 Cloud

1. 保存 checkpoint，确认代码与任何 prompt 均为公开、合成或明确获准。执行 `python engineering/ams-lab/checkpoint.py scan <approved-base-sha>`，再人工审查提交范围和差异。
2. 有授权时向获准 GitHub 仓库推送独立试点分支。验证 `git ls-remote origin refs/heads/<branch>` 等于本地 HEAD。已有同名远端分支时先检查其归属和是否可 fast-forward。
3. 桌面端使用 Work in → Cloud，选择已发布的 AMS Modeling Lab 环境，提供仓库、分支、期望 SHA、任务 ID、唯一下一步。CLI 环境实际可列出时，可用 `codex cloud exec --env <actual-env-id> --branch <branch> <prompt>`。云端先记录 `git rev-parse HEAD`，不一致即停止，成功后报告源码差异及测试退出码。
4. 试点第一轮只给合成 RC 模型增加 dB 转换函数和覆盖单位增益、半幅及非法输入的测试。可用 `python -m pytest -c engineering/ams-lab/pytest.ini engineering/ams-lab/tests` 配合已准备的环境。回执记录任务 ID/URL、基线 SHA、测试命令、退出码、环境和改动。
5. 第二轮交接从已验证的本地接受提交运行。新增一个独立合成用例并更新唯一下一步。第二个真实 Cloud 任务须同时证明第一轮回收改动和本地新增用例可见，继续做一个独立的小改动并回报证据。

## Cloud 到 Local

1. 获取真实 Task ID 与基线证据。在 CLI 确能访问该任务时用 `codex cloud status <id>` 和 `codex cloud diff <id>`。桌面端查看 Changes，保存本次审核过的差异为 UTF-8，或用仅含该任务的 Git 分支。
2. 在干净、与原基线一致的专用 worktree 核对回执和变更路径。优先使用客户端已证实可用的原生核对与差异应用。若采用保存的 diff，执行 `python engineering/ams-lab/checkpoint.py apply <receipt.json> <test.log> <reviewed.patch>`，原始基线、测试证据和补丁范围均须匹配。原生 Apply 同样必须先 verify 并审查。基线不一致时从原提交建新 worktree；需要集成差异时在另一 worktree 显式处理冲突。
3. 独立运行目标环境 Smoke，提交已验收的差异，更新 checkpoint 并保存新回执。保留原始提交和原补丁。回滚优先重建原 SHA 的只读 checkout，已经共享的分支用经过审查的 revert commit。

## 内网候选交付

使用 Linux 锁和已验证 manylinux2014 x86_64 wheelhouse。对精确的源码版本制作 Git bundle 或归档，附 SHA256、网络隔离安装和测试证据、环境指纹及回滚 SHA。预验证机上运行 `unshare -n` 后执行 bootstrap 安装，`AMS_PROFILE=python` 对应 Python ABI 范围。真实内网目标的 glibc、Python、Graphviz、tcsh、公司网关与软件清单须在授权后现场核验。
