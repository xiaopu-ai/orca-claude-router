# 配置 LLM Router for Orca

按 Orca 1.4.327 和插件 1.4.3 的[面板源码](https://github.com/addisflava/orca-llm-router/blob/f505c06/src/panel.tsx)核对。目标是让本地网关列出指定模型，并确认一次请求确实到达所选服务商。已安装时直接检查运行状态和已有服务商。

## 安装并检查网关

1. 安装前先读下一条的权限提示。打开 [Orca 插件目录中的 LLM Router for Orca](https://orca.dev/plugins/addisflava/orca-llm-router)，核对发布者 `addisflava`、插件 ID `addisflava.llm-router`，点 **Open in Orca → Install**。手动安装可在 **Settings → Plugins → Add marketplace** 添加 `https://github.com/stablyai/orca-community-plugins.git`，Ref 填 `main`，再搜索完整名称。已有社区目录就跳过添加。
2. 这是社区插件，Orca 标为未经人工审核、拥有完整权限，可读写文件、联网和运行程序。安装前说明权限及请求会发往所选上游。让用户在本机的 **API key** 栏输入密钥。不要在聊天、命令参数、截图或诊断输出中收集密钥。
3. 打开侧栏 **Orca LLM Router → Agents**。本流程保持 **Claude** 行的 **Write global config** 和路由主开关都关闭。若都开着，先关 **Write global config**，再关主开关。保留网关本身运行，勿改动其他智能体。参见[两个开关的作用](https://github.com/addisflava/orca-llm-router/blob/f505c06/docs/panel.md#L5-L7)。
4. 查看面板顶部的 **Running** 和实际地址。若显示 **Stopped**，点播放图标 **Start gateway**。默认监听 `127.0.0.1:18080`，端口以面板为准。仅使用本机回环地址。

## 选择服务商和凭据

在 **Providers** 先查同一服务商和套餐是否已存在。已有条目直接按下节补模型。新增时点 **Add provider**，按下表选择。

| 入口 | 操作 |
|---|---|
| **From preset** | 搜索服务商名或预设 ID，核对地区、套餐和地址。选中后填写 **API key**，点右上 **Add**。预设来自 models.dev，建议列表不代表当前账号有权调用。标记为 `added` 的预设不能重复添加。 |
| **Custom provider** | **Template** 选 **Blank**。填写唯一的 **Provider name**，开启 **Enabled**。在 **Endpoint** 填服务商的 **Base URL**，只勾选它支持的协议。填 **Keys** 和 **Models** 后点右上 **Add**。其他模板可能指向第三方中转。 |
| **Web chat** | 使用网页会话凭据。本流程使用官方 API，跳过此项，不导入 Cookie 或登录会话。 |

自定义服务商的 **Protocol** 由上游接口决定。**Anthropic** 对应 Messages，**OpenAI** 对应 Chat Completions，**Responses** 对应 OpenAI Responses，**Gemini** 对应 Google 的 generateContent。插件会拼接请求路径，Base URL 不填完整的 `/messages` 或 `/chat/completions`。**Usage source** 只用于查询额度，可留空。单个密钥保留默认优先级和权重。

| 账号 | 预设或自定义配置 |
|---|---|
| [Kimi Code 国内会员](https://www.kimi.com/code/docs/third-party-tools/claude-code.html) | 从 [Kimi Code 控制台](https://www.kimi.com/code/console)创建会员密钥。可搜索 `kimi-code-plan-cn`，或选 **Anthropic** 和 `https://api.kimi.com/coding/`。按会员档位选择模型，消耗会员额度。 |
| [Kimi 国内开放平台](https://platform.kimi.com/docs/get-api-key) | 使用开放平台单独创建的按量计费密钥。可搜索 `moonshotai-cn`，或选 **OpenAI** 和 `https://api.moonshot.cn/v1`。两类密钥与地址不能混用，详见 [Kimi 官方对照表](https://www.kimi.com/code/docs/kimi-code/faq.html)。 |
| [DeepSeek](https://api-docs.deepseek.com/zh-cn/guides/anthropic_api/) | 搜索 DeepSeek 预设，或用其官方 API 密钥，选 **Anthropic** 和 `https://api.deepseek.com/anthropic`。 |
| [小米 MiMo](https://mimo.mi.com/docs/integration/claudecode) | 搜索 MiMo，核对按量计费或 Token Plan。预设不匹配时选 **Custom provider**，按该套餐的 Claude Code 接入页填写成套的 Anthropic 地址和密钥。 |

确认供应商允许当前客户端和使用方式。若服务商拒绝网关请求，保留真实客户端身份，按[官方接入说明](https://www.kimi.com/code/docs/)排查。不要伪造客户端标识或擅自换到按量付费的接口。

## 给已有服务商加模型

- **预设**　点服务商卡片上的 **N models** 或 **no models**，按名称或 ID 搜索，保留原有勾选，勾选新模型并点 **Apply**，此入口直接保存。
- **自定义或预设**　点卡片右上铅笔 **Edit provider → Models → Fetch models**，从已保存的端点读取列表。预设还可选 **Browse catalog** 查询公共目录。勾选后点 **Apply**，回到编辑页再点 **Save**。若接口不支持列模型，可在 **Models** 文本框另起一行填该服务商实际接受的模型 ID，保留已有行。新增服务商时最后点 **Add**。
- 看到 **will be removed** 表示将删除已存模型，先恢复误取消的勾选。若需要独立别名，在 **Routing → New route → Model alias** 填唯一名称，点 **Choose targets**，只选一个目标，再点 **Done → Add**。同名可能覆盖旧路由，多目标可能自动换模型。

## 验证与排错

1. 在 Skill 根目录运行 `python3 scripts/router.py catalog --port 18080`，把端口换成面板实际值。确认目标出现，后续使用本机返回的完整模型 ID。服务商的原始 ID、网关的 `provider/model`、Claude 发现接口返回的 ID 和显示名称可能不同，勿凭名称拼接。参见[网关目录实现](https://github.com/addisflava/orca-llm-router/blob/f505c06/worker/agent-catalog.mjs)。
2. 仅在用户授权访问上游时，点该服务商卡片的波形图标 **Test provider**。显示 **reachable** 只能证明地址可达，[收到 401 或 403 也可能通过](https://github.com/addisflava/orca-llm-router/blob/f505c06/worker/sidecar.mjs#L6264-L6267)。
3. 只有明确获准进行真实推理时，才在配置完成后的空白测试会话选中目标，发送一次“只回复 OK”。这会使用服务额度。在 **Logs** 核对相应请求的实际服务商、模型、成功状态及是否发生回退。只记录验证结论。若未发出真实请求，仅报告“目录已确认，调用未验证”。

| 现象 | 先检查 |
|---|---|
| 连接被拒绝、目录为空 | 核对 **Running**、端口、服务商 **Enabled** 和模型列表是否保存。端口冲突时不要终止未知进程。 |
| 401 或 403 | 根据 **Logs** 区分本地网关认证和上游拒绝。核对套餐、地区、密钥是否启用及客户端权限。不要互换本地客户端密钥和厂商密钥。 |
| 404 或模型不存在 | 核对协议、地址尾部是否重复拼接请求路径、上游模型 ID 及本机目录。仅 **Fetch models** 失败时可手填官方 ID 再测。 |
| 429 或实际服务商不符 | 查看配额、限流窗口和路由目标。暂停连续重试，避免自动回退消耗另一份额度。 |
