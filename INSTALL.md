# 把这个链接交给本机的 Codex 或 Claude Code

在对话里说「请安装并配置这个 Skill」，附上仓库链接。如果知道套餐，也可以说「我用的是某家的编程订阅」或「我用的是某家的按量 API」。**密钥只填在 Orca 插件里。**

## 给执行安装的助手

1. 先核对用户请求。仅有链接而意图不明确时，问一句「要我在这台 Mac 上安装并配置吗？你用哪家的编程订阅或开放平台 API？」不要索取密钥。用户已经说明的选择不要再问。
2. 获取 [xiaopu-ai/orca-claude-router](https://github.com/xiaopu-ai/orca-claude-router) 的本机临时副本，核对来源并阅读 [SKILL.md](SKILL.md) 和[自动接入流程](references/automatic.md)。脚本需要 Python 3.9+。无需用户复制命令。
3. 在仓库根目录按实际客户端执行 `python3 -I -B scripts/install.py codex` 或 `python3 -I -B scripts/install.py claude`。只装当前客户端，保留已有目录。即使客户端尚未发现新 Skill，本轮也可直接从已核对的仓库副本继续。
4. 使用 `python3 -I -B scripts/setup.py --list` 和只读预览核对现状。按用户明确选择的服务商、套餐和地区推进 `--apply`，记录 `run`。通过 Orca 的本机 CLI 和获准的界面操作完成插件、专用工作区与原生菜单。按[各状态的处理方法](references/automatic.md)继续，不能把退出码 0 当作全部完成。
5. 首次插件审批要说明完整权限并等待同意。用户自己在插件中输入和保存密钥，期间停止界面观察。用 `--wait` 检查已保存的密钥条目或在用户确认后续办。未获授权不发测试消息。
6. 说明完成的工作、专用工作区、如何切换、备份位置以及仍需操作的部分。分开报告静态配置、界面和真实调用。按工作区分开请求，无法保证系统账号和凭据完全隔离。

[返回图文教程](README.md)
