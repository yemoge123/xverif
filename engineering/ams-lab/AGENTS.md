# AMS Modeling Lab 工作规则

先读仓库根 AGENTS.md，再读 [当前 Checkpoint](CURRENT_WORK_STATE.md) 和 [续接说明](HANDOFF.md)。试点使用单独分支和 checkout。共享基础环境的变更与产品代码保持独立提交。每次进入新的 checkout，核对 Git HEAD、回执和锁，再运行目标环境的 Smoke Test。

按本目录的测试入口验证合成 AMS 工作包。涉及现有 xverif 产品代码时，另按根 AGENTS.md 执行原有测试。获得明确授权后才能进行远端写入或扩展访问。本目录只接收已审查的公开或合成源码、配置和测试。保留实际测试命令、结果、环境和唯一下一步。大型产物按获准的交付流程另行保存。
