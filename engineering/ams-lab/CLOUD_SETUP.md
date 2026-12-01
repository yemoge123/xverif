# Codex Cloud 环境发布配置

- 环境名 AMS Modeling Lab，私有，仅绑定用户获准的公开 GitHub 试点仓库。
- Install script 从试点分支的仓库根目录运行 `bash engineering/ams-lab/cloud-setup.sh install`。
- 运行镜像需 Linux x86_64、CPython 3.11 和 venv、Git、Bash、ngspice。请在环境准备阶段检查 `python3.11 -VV`、镜像版本和系统工具。ngspice 若不存在，在云端环境镜像内安装该镜像仓库的精确版本并记录 `dpkg-query -W ngspice`。Ubuntu 22.04 本地对应 `36+ds-1ubuntu0.1`。其他镜像的包名和版本须在该实例查询。脚本会在缺失时明确失败。
- 公网限 setup 需要的域或仓库获取渠道。使用已审批的 GitHub 连接和 `pypi.org`、`files.pythonhosted.org`。系统包按实际镜像补相应镜像域名。无需 VPN 或 Secret。
- setup 结束检查完整 AMS 三条 Smoke。Start skill 只需 `bash engineering/ams-lab/cloud-setup.sh smoke`，它使用相同运行目录并重新核对锁。
- publish 后开新任务，用目标分支和 SHA 跑一次，再执行正式试点任务。锁升级时切换新的 `AMS_RUNTIME` 并重新发布。任务输出按仓库提交或获准的证据位置持久化。
- 其他项目可以引用同一份 Python 基础配置，根据本项目域增加锁和测试入口。基础开发包、数字仿真或 Graphviz 在各自镜像按需求安装，不随试点强制下发。
- 参考 [Codex Cloud](https://learn.chatgpt.com/docs/environments/cloud-environments) 和 [开发命令](https://learn.chatgpt.com/docs/developer-commands?surface=cli)。
