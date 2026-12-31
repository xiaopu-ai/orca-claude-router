# 工作区与原生菜单

## 预览当前模型

本页命令由操作代理在 Skill 根目录执行。示例中的目录、端口和服务商要换成用户选择的实际值。建议选择全新空文件夹。不要在原项目根目录或主目录放转发配置。

```bash
WORKSPACE="$HOME/Documents/Orca-Kimi"
PROVIDER=kimi-code-plan-cn
PORT=18080
python3 -I -B scripts/router.py catalog --port "$PORT" --provider "$PROVIDER"
```

脚本只向固定回环地址的 `/v1/models` 发 GET，不跟随重定向，不发送凭据。只有模型清单会被输出，模型名也可能是私有数据，不要将原始结果传到外部。若插件要求自定义本机客户端认证，保留保护并按其说明人工配置。内置模版只支持默认的本机访问方式。

逐个选取清单中的完整 ID，第一项是项目默认模型。下面的名称为示例，没有列出的不要照填。

```bash
python3 -I -B scripts/router.py prepare --workspace "$WORKSPACE" --port "$PORT" \
  --provider "$PROVIDER" \
  --model kimi-code-plan-cn/k3.2-flash \
  --model kimi-code-plan-cn/k3.1-pro \
  --model kimi-code-plan-cn/k3.1-pro-highspeed
```

## 写入和合并

1. 预览会给出项目 JSON 和一行 `--settings` 参数。确认地址、提供商和模型编号，确认专用目录与备份已分开。获得授权后在同一命令末尾加 `--apply`。脚本只新建本地项目文件，完全相同的文件保持不变。禁止对已有不同配置强行覆盖。示例中的 `orca-router` 只是插件默认本地标记，不是服务商密钥。
2. 若专用工作区已有本地设置，先在本机私有位置留存改动前的版本。用结构化 JSON 增量更新 `.claude/settings.local.json`。仅合并预览中的 `env` 键、`availableModels` 和 `disableClaudeAiConnectors`。保留原有变量，合并 `NO_PROXY` 中的地址。若有自定义认证、共享项目策略或其他服务商路由冲突，停止写入并报告，不做全局替换。
3. Orca **设置 → 智能体 → Claude → 参数**。若参数为空，原样粘贴预览最后一整行。若已有其他参数但没有 `--settings`，在原参数末尾隔一个空格追加预览的整行。若已有内联设置，保留原值，只合并 JSON 的 `modelPicker.options`，按 `model` 去重。已有文件型 `--settings` 时，核实作用域与所有者后再编辑，不能叠加两个 `--settings`。保留官方内置选项。不要把本机网关地址、密钥、`availableModels` 或默认模型写进这组共享启动参数。
4. 新增加的菜单是主机级的，推荐标签标注专区。若项目菜单参数已有同一模型的自定义标签，沿用原标签。关闭设置，在左侧用“添加项目”打开刚才的已有文件夹。打开新 Claude **聊天**，刷新模型菜单，主动选择目标模型。Orca 目录探测的默认项有时仍是 Opus。
5. 更新同一服务商时，先在插件加模型，再用完整新旧 ID 重新预览。仅增加需要的入口。不同服务商各用一个专用工作区，在同一主机的菜单里保留所有分组。脚本仅处理含单个提供商前缀的工作区。

## 分层验证

| 检查 | 可以确认 | 仍需注意 |
|---|---|---|
| catalog | 本机网关公布了指定模型 | 上游可能拒绝密钥 |
| 模型名能切换 | Orca 展示且保存选择 | 同一个菜单也会出现在官方工作区 |
| 读取项目设置 | 新会话的项目配置预期使用回环地址 | 已运行会话可能保留旧参数 |
| 经过授权的最小测试和 Logs | 该次调用目标、是否回退及成功与否 | 单次生成无法证明所有后台请求或账号安全 |

用户禁止发送消息时仅看界面，不输入命令或进行上游测试。允许使用会话命令且客户端支持 `/status` 时核对基础地址及认证来源。第三方项目应显示本机网关与 `ANTHROPIC_AUTH_TOKEN`。若仍显示以 Claude 订阅认证，停止向该项目发送内容。不要对共享登录执行 `/logout`。原工作区新会话应保留原有官方入口。插件的启动接管面向新启动的智能体，不要因为原生 Chat 没显示某个模型就开启全局写入。

资料见 [Orca 智能体启动设置](https://orca.dev/docs/settings#agents)、[Claude Code 菜单](https://code.claude.com/docs/en/settings-reference#modelpicker)、[认证核对](https://code.claude.com/docs/en/llm-gateway-connect) 和 [云端连接器](https://code.claude.com/docs/en/mcp#disable-claudeai-connectors)。
