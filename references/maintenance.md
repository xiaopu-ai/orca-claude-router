# 检查、备份和恢复

## 自动接入的记录

`scripts/setup.py --apply` 把每轮记录保存在 `~/Library/Application Support/orca-claude-router/runs/<run>/`。通过同一轮的 `--run` 续办时，脚本会核对原有菜单条目、标签和其他启动参数的摘要。若误删了旧选项，先在本机找回原始设置。摘要不能还原私人标签。尚未选择服务商时的快照在 `host/before`，选定服务商后的 `before` 和 `after` 可按下文复查。单独运行手动步骤时继续使用以下位置即可。

## 先备份

操作代理在 Skill 根目录设置本轮参数。备份放在工作区与仓库之外，每轮用新的私有目录。每个目录只允许创建一次 before 和 after。

```bash
WORKSPACE="$HOME/Documents/Orca-Kimi"
BACKUPS="$HOME/Documents/Orca-Backups/$(date +%Y%m%d-%H%M%S)"
PROVIDER=kimi-code-plan-cn
PORT=18080
python3 -I -B scripts/router.py backup --workspace "$WORKSPACE" --provider "$PROVIDER" \
  --port "$PORT" --backup-root "$BACKUPS" --name before
```

改动完成后用相同目录、相同参数，将 `before` 替换为 `after` 再运行。读取 `summary.json` 中的 `routerReadable`、`registered`、`menuParsed`。首次安装前这些值可能为空或假。备份只记录版本、相关开关、目标提供商和模型 ID，并按白名单生成恢复模板。空白工作区没有对应模板。快照不含原始启动参数、用户自定义标签、密钥、聊天和任意环境变量。模型 ID 仍可能敏感，快照只保存在本机。

已有自定义设置时，模板不能替代原文件。需要精确回滚的非标准字段应由用户保存在其认可的私有备份中。不要外发原始设置或插件存储。

## 更新管理

如用户已选择保守的更新策略，先说明这两个选项影响整类智能体或插件。Orca 主程序沿用用户偏好。

- **设置 → 智能体 → 智能体 CLI 更新 → 更新提醒**，保留更新检查。
- **插件 → 插件设置 → 自动更新插件**，关闭自动安装。定期检查并及时处理安全更新。若原本有团队策略，尊重组织设定。
- 更新后在新对话复查模型菜单和目标。如插件有回归，可在已安装插件的更多菜单查看有无历史版可回滚。

参考 [Orca 设置](https://orca.dev/docs/settings#agents) 和 [插件升级与回滚](https://orca.dev/docs/plugins/overview)。

## 只读复查

```bash
python3 -I -B scripts/router.py check --workspace "$WORKSPACE" --provider "$PROVIDER" \
  --port "$PORT" --backup-root "$BACKUPS" --json
```

没有快照时去掉 `--backup-root`。带 `--offline` 会跳过网关。检查不发模型请求。退出码 0 仍可能包含提醒或跳过项，1 表示有异常，2 表示参数或检查执行失败。读取报告中的各条状态。不能根据退出码推断密钥有效、额度充足或账号安全。

该脚本仅以只读模式读取当前 macOS 用户下的 Orca 活跃配置、插件路由选项、项目登记、Claude 用户设置与项目设置。不读取钥匙串或对话表。若版本变更导致格式无法识别，采用界面核对，禁止猜测字段并写库。

## 可选的双击应用

需要 macOS、Python 3.9+、Swift 与 Xcode 命令行工具。路径使用绝对路径。应用不会覆盖已有目标，构建新版本请另取文件名。

```bash
/bin/bash macos/build.sh --workspace "$WORKSPACE" --provider "$PROVIDER" --port "$PORT" \
  --backup-root "$BACKUPS" --output "$BACKUPS/Orca 环境检查.app"
```

构建前应已生成备份目录。启动后检查报告并试用“重新检测”。用户只需在 Finder 双击。应用会记录项目、备份、Python 的本机路径，打包当时的检查脚本，并在本机签名。不要把成品公开。换电脑、迁移目录、升级 Python 或更新检查脚本后应重新构建。

## 恢复次序

1. 先保留当前状态。文件夹未登记时，从侧栏重新添加已有专用文件夹。
2. 比较最近可用快照的 `workspace.template.json` 与项目 `.claude/settings.local.json`。仅恢复需要的键，不要写入 `~/.claude/settings.json`。如果是全新恢复，先验证模板中端口与模型仍可用。
3. 参照 `menu.template.json` 合并回 Claude 参数中的 `modelPicker.options`。文件型启动参数需人工处理。按清单复核更新策略、插件启用、提供商和两个 Claude 开关。缺失的供应商密钥只能重新在插件内绑定。
4. 撤回新建的配置时，只移除本轮新增的模型项、项目环境字段和单独开关。不要删整个用户目录或退出账号。新开空白聊天验证两边菜单，再运行检查。
