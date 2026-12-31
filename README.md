# Orca Claude Router

在 **Orca 原生 Claude Code 聊天**中保留官方 Claude，再用独立工作区切换 Kimi、DeepSeek、MiMo 等模型。日常使用只需打开工作区、点聊天框下方的模型名。

这是一个中文 Agent Skill，附带本地配置助手、离线测试和可选的 macOS 双击检查工具源码。适合希望保留 Claude Code 的工具调用、文件操作和工作流，同时按项目选择模型服务商的用户。

```mermaid
flowchart LR
  A["Orca · Claude Code Chat"] --> B["原有工作区"]
  A --> C["第三方专用工作区"]
  B --> D["原有 Claude 认证方式"]
  C --> E["本机 LLM Router"]
  E --> F["所选服务商的独立 API Key"]
  F --> G["模型 A / 模型 B / 模型 C"]
```

**先了解边界。** 模型菜单按主机共享。切换菜单项不会自动切换订阅账号，也不会清除对话历史。请为每个提供商另开工作区和新对话。项目级配置能分开请求，仍可能共享 Mac 登录存储、其他工具权限和历史。Anthropic [不支持通过网关将 Claude Code 路由至非 Claude 模型](https://code.claude.com/docs/en/gateways)。本项目无法保证兼容性、账号安全或费用上限。

## 安装 Skill

把下面这段发给支持本地 Skill 的智能体，或审阅仓库后按下方命令安装。

> 从 https://github.com/xiaopu-ai/orca-claude-router 安装这个 Skill，先只读检查我的 Orca。保留官方 Claude，用独立工作区接入 Kimi Code 国内会员，在聊天界面切换模型。先向我说明插件权限和需要变更的设置。不要在对话里索取密钥。

手动安装到 Codex 时，在终端执行一次以下命令。已有同名目录时先检查版本，避免覆盖。

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/xiaopu-ai/orca-claude-router.git "$HOME/.agents/skills/orca-claude-router"
```

安装目录参见 [Codex Skills](https://developers.openai.com/codex/skills/)。已由客户端安装在 `~/.codex/skills` 的同名 Skill 无需重复安装。如使用 [Claude Code 个人 Skills](https://code.claude.com/docs/en/skills)，可将安装目录换成 `~/.claude/skills/orca-claude-router`。重新打开客户端或新建会话使 Skill 生效。使用 Codex 时可直接输入 `$orca-claude-router`，使用 Claude Code 时可输入 `/orca-claude-router`。安装 Skill 本身不会安装插件或改动账号设置。

## 直接这样用

| 场景 | 可以对智能体说 |
|---|---|
| 首次接入 | 帮我装 LLM Router，从本机清单选择会员模型，在专用工作区里接入。已有 Claude 参数都要保留。 |
| 看不到模型 | 检查网关、模型编号和 Orca 模型菜单。只读排查，别发测试消息。 |
| 加一个服务商 | 给另一个服务商单独建工作区，把新模型合并进现有菜单，保留原来的标签。 |
| 更新前后 | 做脱敏备份，检查官方工作区有没有被接管，构建 Mac 双击检查工具。 |
| 版本回归 | 对比更新前后的模板和路由设置。先解释差异，不覆盖我后续新增的配置。 |

[Skill 入口](SKILL.md) · [安装插件和选择套餐](references/plugin.md) · [工作区与原生菜单](references/native-chat.md) · [备份、检查和恢复](references/maintenance.md)

## 做了什么

| 组件 | 实际行为 |
|---|---|
| `catalog` | 只向 `127.0.0.1` 查询模型清单。默认端口 18080，支持指定端口。 |
| `prepare` | 默认预览，显式传入 `--apply` 才为专用工作区创建文件。已有不同配置时拒绝覆盖。 |
| `backup` | 在仓库外保存筛选过的设置清单和可重建模板，省略真实密钥与私有标签。请另外保管原有自定义配置。 |
| `check` | 只读检查安装版本、工作区、路由、菜单、更新偏好以及可选备份。`--offline` 跳过本机网关请求。 |
| `macos/build.sh` | 使用系统 Swift 工具链构建本机专用的中文检查应用，双击查看报告，支持重新检测和打开备份。 |

## 兼容性和权限

- 验证环境为 macOS、Orca 1.4.327、LLM Router 1.4.3、Claude Code 2.1.358。Kimi Code 国内预设已用于核对模型清单和原生菜单。其余供应商是配置指引，未逐一实测真实调用。
- 助手脚本依赖 Python 3.9+ 标准库。构建检查应用另需 macOS 12+、Swift 和 Xcode 命令行工具。版本变化时可能需要更新设置读取方式。
- 图形化操作由具备电脑控制能力的智能体或使用者完成。脚本不直接写 Orca 数据库或全局 Claude 配置，不自动登录、不代购、不发付费推理。
- [LLM Router for Orca](https://orca.dev/plugins/addisflava/orca-llm-router) 是独立维护的第三方插件。安装前核对权限，确认可以把相关代码和上下文交给上游。密钥只填入本机插件。不要向 Issue、仓库或公开日志上传配置原件、应用成品与本机备份。
- 看到模型名称、插件显示连通或检查通过，都不能证明密钥有效。真实调用需经授权，并核实插件日志中的服务商与回退目标。

## 开发验证

在仓库根目录运行以下命令。测试使用临时文件和模拟网关，不需要账号。

```bash
python3 -I -B -m unittest discover -s tests
python3 -I -B scripts/router.py --help
```

[MIT 许可](LICENSE) 适用于本仓库的原创代码与说明。Orca、Claude Code、第三方插件和模型服务各自遵循其许可及使用条款。本项目为独立社区作品。
