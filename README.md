# Orca Claude Router

在 Mac 的 **Orca 原生 Claude 聊天**里切换不同厂商的模型，原项目继续用 Opus 或 Sonnet。支持提供正式密钥的编程订阅、按量 API 和自定义兼容接口。

## 直接发给 Codex 或 Claude Code

复制下面这一行，发给本机的 Codex 或 Claude Code。已有 Orca 和可用的 Claude 聊天即可开始，无需自己敲命令。

```text
https://github.com/xiaopu-ai/orca-claude-router 帮我安装并接入，保留官方 Claude。
```

**知道套餐就顺手写在消息里。** 只发链接时，客户端可能先问你是否要安装。套餐或地区不明确时，助手会先核对，避免用错计费方式。

| 你手上有 | 在消息后面加一句 |
| --- | --- |
| 编程订阅 | 「我用小米 MiMo 的 Token Plan」或「我用国内 Kimi Code 会员」 |
| 按量 API | 「我用 DeepSeek 开放平台的 API Key」 |
| 其他兼容服务 | 「我用某某平台，按它的官方接入文档配置」 |
| 插件里已经配置的服务商 | 「复用我在插件里保存的那个套餐」 |

1. **助手准备环境。** 安装 Skill，检查和备份设置，安装或复用 LLM Router。首次安装社区插件时，核对发布者和完整访问权限，确认信任后再批准。
2. **你填密钥。** 助手在插件里选好对应服务商。你只在 Orca 的 **API key** 栏粘贴密钥，点 **Add** 或 **Save**。如果对话暂停，回一句「已填好」。已有匹配的密钥条目时可跳过。
3. **助手继续接入。** 读取已选模型，创建并登记独立工作区，把模型加入聊天菜单，检查官方选项与新配置。日常只需先选工作区、再选模型。

自动操作需要本机文件权限、Python 3.9+、可用的 Orca 和电脑控制能力。没有界面操作能力时，助手会给出剩余点击位置或需粘贴的菜单参数。订阅必须允许外部客户端使用，不能直接拿网页登录或普通会员身份替代 API Key。

**给安装助手**　用户要求接入时，读取 [安装入口](INSTALL.md) 和 [SKILL.md](SKILL.md)，在当前会话继续完成配置。遇到密钥输入或权限审批时交给用户处理。

[手动图解](#安装-skill) · [填了 Key 却找不到 Kimi](#让模型出现在聊天菜单) · [日常切换](#日常切换) · [添加更多模型](#添加更多模型) · [常见问题](#常见问题)

![左图点聊天框下方的模型名并搜索，右图在带 Claude 图标的三行中选择 Kimi](docs/images/switch-model.png)

**配置好以后这样切换**　以 Kimi 为例，进入对应工作区，① 点聊天框下方的模型名 → ② 搜索 `Kimi` → ③ 选带橙色 Claude 图标的模型。右图第一行的「Kimi · 需要安装」是独立智能体，接入 Claude 聊天时可以跳过。

*以下均为 Mac 上的 Orca 实机截图。红框标出操作位置，深色块遮住个人信息和配置。界面和可选模型会随版本、地区和套餐变化。*

**先选工作区，再选模型。** 工作区就是从 Orca 左侧打开的项目文件夹。同一台 Mac 上，不同项目可能显示同一份模型菜单。点模型名不会帮你换账号。

> [!IMPORTANT]
> 本方案按项目分开请求，Mac 上的登录信息、工具权限和历史仍可能共享。Anthropic [不支持通过网关把 Claude Code 请求转给非 Claude 模型](https://code.claude.com/docs/en/gateways)，无法保证兼容性或账号安全。请只使用获授权且符合服务条款的密钥，并确认项目内容可以交给所选服务商。

## 安装 Skill

**下面是分步图解。** 自动流程已经完成的部分无需重做。截图以国内 Kimi Code 会员为例，使用其他服务商时换成自己的套餐和工作区名称。

**第一步，把 Skill 装到本机的 Codex。** 先确认 [Orca](https://orca.dev/) 能打开 Claude 聊天。已经在用 [Codex](https://openai.com/codex/) 桌面应用的话，直接复制下面的指令发给它。只用 Claude Code 可以展开本节末尾的说明。

**想在 Orca 里完成安装？** 打开一个本机工作区，① 点标签页旁的 `+` → ② 点 **Codex** 行最右边的 `›` → ③ 粘贴下方整段文字 → ④ 点 **启动聊天**。已经打开 Codex 聊天的用户直接在输入框发送即可。

![Orca 新标签页菜单实拍，依次点加号、Codex 行右箭头，粘贴安装指令，再点启动聊天](docs/images/install-skill.png)

点文字框右上角的复制按钮，后面的指令也可以这样复制。

```text
请用 $skill-installer 安装这个 GitHub 仓库根目录的 Skill。
https://github.com/xiaopu-ai/orca-claude-router
参数用 --repo xiaopu-ai/orca-claude-router --path . --name orca-claude-router
已有同名 Skill 请保留。确认能读到 SKILL.md 并检查 Python 3.9+。先不要修改 Orca。
```

**怎么知道装好了？** 在 Codex 新开对话，直接发送下面这段。助手能找到 Skill 并报告检查结果就可以继续。没识别到时，退出并重新打开 Codex 再试。

```text
请用 $orca-claude-router 检查我的 Orca 和 Claude 聊天环境。
我准备在“文稿”下新建 Kimi-Claude-Code 工作区，接入国内 Kimi Code 会员。
请先在项目外保存一份脱敏的配置快照，告诉我保存位置。
先不要更改设置或发送测试消息。
```

<details>
<summary>只有 Claude Code，或者想手动下载安装？</summary>

如果已在用 [Claude Code](https://code.claude.com/docs/en/skills)，可以直接把下面这段发到它的本地对话里。

```text
请把 https://github.com/xiaopu-ai/orca-claude-router 的整个仓库
安装到 ~/.claude/skills/orca-claude-router/，保留所有子目录。
确认 SKILL.md 直接在这个文件夹里。已有同名目录就先保留，不要覆盖。
```

![Orca 的 Claude 聊天输入区实拍，红框内为 Claude Code 专用的安装要求和发送按钮](docs/images/claude-install.png)

新开对话输入 `/skills` 检查，找不到时试试 `/reload-skills`。后面的指令在 Claude Code 中用 `/orca-claude-router` 开头，接上具体要求。

**手动下载**也可以。在本页上方点绿色 **Code → Download ZIP**，解压后把含有 `SKILL.md` 的整层文件夹改名为 `orca-claude-router`。在访达按 ⇧⌘G 前往下列目录之一，把文件夹放进去。缺少目录时先在上一级新建。

- [Codex 手动安装](https://developers.openai.com/codex/skills/)用 `~/.agents/skills/`。如果已经装在 `~/.codex/skills/`，无需再复制。
- Claude Code 个人安装用 `~/.claude/skills/`。

只选一种安装方式。重新打开客户端后，回到第一步做环境检查。

</details>

## 安装 Orca 插件

**第二步，安装 LLM Router 并检查两个开关。** Skill 帮你配置 Orca，插件负责把消息发给你选的服务商。已安装的用户可以直接[检查开关](#检查开关)。

### 找到插件

① 点 Orca 最左侧的 **插件** 图标 → ② 搜索 `LLM Router for Orca` → ③ 点开作者为 **addisflava** 的结果。

<img src="docs/images/plugin-search.png" width="721" alt="Orca 插件目录实拍，左侧插件图标、搜索框和 LLM Router for Orca 搜索结果均有红框">

这是未经人工审核、拥有完整权限的社区插件，可以读写文件、联网和运行程序。确认信任后再点 **安装**。搜不到时可从 [Orca 插件页](https://orca.dev/plugins/addisflava/orca-llm-router) 点 **Open in Orca → Install**。

图中这台 Mac 已安装插件，所以显示的是开关。点开详情看到绿色 **运行中** 就可以继续。

![插件详情中核对 LLM Router for Orca 名称、作者和绿色运行中状态](docs/images/plugin-running.png)

### 检查开关

1. 回到 Orca 工作区，点窗口右上角的 **切换右侧边栏**。已经展开就跳过。
2. 点右栏顶部的 **闪电图标**，确认 **Running** 旁边是绿点。若显示 **Stopped**，点播放按钮 **Start gateway**。
3. 点 **Agents**（智能体）。
4. 没看到 Claude 时，展开 **Other Orca agents**。这台 Mac 的 Claude 就在这里。
5. 找到 **Claude** 这一行。先确认下面的 **Write global config**（写入全局配置）关闭，再关上面的 Claude 开关。两项都灰着就不用动。

<img src="docs/images/plugin-switches.png" width="600" alt="实拍右栏入口、闪电、Agents、Other Orca agents 和 Claude 行。网关仍在运行，两个 Claude 开关为关闭状态">

只检查 Claude 这一行。其他智能体的开关保持原样。若你之前有意让插件管理所有项目，先让助手说明关闭的影响。

## 添加 Kimi

**第三步，在插件里填密钥。** 如果你使用其他厂商，请看[接入其他订阅或 API](#想第一次接入-deepseek-或小米-mimo)。 API Key 是允许软件使用你账号额度的一串密钥。先看它是从哪里申请的，选对套餐再填。

| 你准备使用的额度 | 去哪里拿密钥 | 在插件里搜什么 |
| --- | --- | --- |
| 会员包含的 Kimi Code 额度 | [Kimi Code 控制台](https://www.kimi.com/code/console) → 创建 API Key | `kimi-code-plan-cn` |
| 国内开放平台单独付费的额度 | [Kimi 开放平台](https://platform.kimi.com/docs/get-api-key) → 创建密钥 | `moonshotai-cn` |

有 Kimi 会员时，先到控制台确认套餐包含 Kimi Code 额度。两种密钥和计费方式分开，详见 [Kimi 官方说明](https://www.kimi.com/code/docs/kimi-code/faq.html)。图中用的是第一行。使用第二行时，请把指令里的「国内 Kimi Code 会员」换成「国内 Kimi 开放平台按量付费」。

### 新增服务商

在插件里点 ① **Providers**（服务商）。如果已经有同一套餐的 Kimi 卡片，直接[检查已勾选的模型](#选择模型)。第一次添加才需要点 ② **Add provider**。

<img src="docs/images/add-provider.png" width="600" alt="LLM Router 实拍，先点 Providers 再点 Add provider">

1. 选 **From preset**（使用现成配置）。
2. 国内会员在搜索框输入 `kimi`。用国内开放平台的读者请改搜并选中 `moonshotai-cn`，跳到第 4 项。
3. 国内会员点 **Kimi For Coding (kimi.com)**，核对下方小字 `kimi-code-plan-cn`。图里这行已变灰并标有 **added**，表示已经添加过，点 **Back** 返回即可。
4. 第一次添加时，将自己的密钥只粘贴到 **API key** 栏。不要发给助手或贴到 GitHub。
5. 点右上角 **Add**（添加）。[另一个服务商的首次添加界面](#想第一次接入-deepseek-或小米-mimo)也可以对照着看。

<img src="docs/images/kimi-preset.png" width="600" alt="搜索 kimi 的实拍结果，国内会员选 kimi.com 这一行。已添加的套餐会有 added 标记，密钥框已遮挡">

<details>
<summary>添加页这三个英文选项有什么区别？</summary>

| 选项 | 什么时候用 |
| --- | --- |
| **From preset** | 有现成配置时用。新手先选这个，核对地区和套餐。 |
| **Custom provider** | 找不到匹配的预设时用。按服务商文档填写接口地址、协议和模型编号，详见[手动配置表](references/plugin.md)。 |
| **Web chat** | 使用网页登录会话。本教程用 API Key，跳过这项，不需要提供 Cookie。 |

如果选 **Custom provider**，先选 **Blank**，填服务商名称，在 **Endpoint** 填官方接口地址并选对协议，在 **Models** 填模型编号。图中浅灰色内容是输入提示，请按自己套餐的文档填写。继续向下滚动，在 **Keys** 里填写本套餐的密钥，最后点右上角 **Add**。

<img src="docs/images/custom.png" width="600" alt="自定义服务商实拍，标出 Blank 模板、接口地址、协议和模型列表">

</details>

### 选择模型

① 回到 **Providers** → ② 点 Kimi 卡片上的**模型数量**。这台 Mac 显示 `3 models`，也可能显示 `1 model` 或 `no models`。

<img src="docs/images/model-count.png" width="600" alt="已添加的 Kimi 卡片，点红框内的 3 models 查看勾选列表">

① 按名称搜索 → ② 勾选套餐支持的型号，保留已有勾选 → ③ 点 **Apply**（应用）。看到 **will be removed** 时先检查是否误取消了旧型号。

<img src="docs/images/more-models.png" width="600" alt="Kimi 模型清单实拍，五个候选模型中已有三个打勾。上方可搜索，右上角是 Apply">

图里已经选了三个型号，未做改动，所以 **Apply** 是灰色的。此时点左上角 **Back** 返回。能看到某个型号不代表套餐一定包含它。

第一次设置请继续第四步。已经有工作区，只是增加型号时，直接[把新模型同步到菜单](#添加更多模型)。

## 让模型出现在聊天菜单

**第四步，回到 Codex。** 采用这套独立工作区配置时，还需要把模型加进 Orca 的聊天菜单。确认[已安装 Skill](#安装-skill)、插件显示 **Running**、Kimi 卡片有模型，再发送下面这段。已有专用工作区的用户，直接用[补充模型的指令](#添加更多模型)。

```text
请用 $orca-claude-router 把国内 Kimi Code 会员接入 Orca 的 Claude 聊天。
先备份当前配置，读取插件里已选的 Kimi 模型，预览改动。
在“文稿”下创建 Kimi-Claude-Code 专用工作区，并在 Orca 里添加这个项目。
只在这个工作区配置 Kimi，把模型加入 Claude 菜单，标上“Kimi 专区”。
保留官方选项、原有参数和其他项目。遇到同名项目或配置冲突先停下说明。
如果不能操作界面，请给我完整的粘贴内容和点击位置。
配置后保存脱敏快照，检查两边菜单。不要索取密钥或代发测试消息。
```

### 把文件夹加入 Orca

如果助手已经添加了项目，直接检查右图。需要手动添加时，按下面的顺序操作。

1. 在左侧「工作区」标题右边，点**带加号的文件夹**（添加项目）。旁边还有一个单独的 `+`，注意看图标。
2. 点 **浏览文件夹…**，选助手刚建好的 `文稿/Kimi-Claude-Code`。
3. 在左侧点开 `Kimi-Claude-Code`。已经有这个项目就不用再添加。

<img src="docs/images/workspace.png" width="720" alt="左图在添加项目菜单选浏览文件夹，右图在左侧选已添加的 Kimi-Claude-Code 工作区">

<details>
<summary>助手让我自己填「参数」，或者专用项目里依然搜不到 Kimi</summary>

在 Orca 同时按下 `Command` 和英文逗号 `,` 打开设置。① 左侧选 **智能体** → ② 在「已安装」里展开 **Claude**，确认打开方式是「聊天」→ ③ 找到 **参数**。

![Orca 设置实拍，左图是智能体入口，右图是 Claude 的聊天模式和参数栏，原有参数已整栏遮住](docs/images/menu-settings.png)

- 参数为空时，粘贴助手给你的完整 `--settings` 参数。
- 已有内容时，先保留原文，让助手在本机合并再填。不要叠加两份 `--settings`，也不要在这里填密钥。
- 关闭设置并新建 Claude 聊天，再检查菜单。细节见[工作区与菜单](references/native-chat.md)。

</details>

## 日常切换

**以后直接在 Orca 操作，不用每次打开 Codex。** 在专用工作区里，① 点标签页旁的 `+` → ② 点 **Claude** 行最右侧的 `›` → ③ 点 **启动聊天**。如果已经打开了新的 Claude 聊天，可以直接选模型。

![新标签页中展开 Claude，点右下角的启动聊天，旁边还有终端选项](docs/images/start-chat.png)

发送前看两个位置。输入框左下方显示**当前项目**，右侧的按钮显示**当前模型**。点这个按钮，按[顶部两张实拍图](#orca-claude-router)搜索并选中目标。

![输入框左下方确认 Kimi-Claude-Code 工作区，右侧确认当前模型 Kimi K3.2 Flash](docs/images/model-button.png)

| 我想用 | 先点左侧工作区 | 再点 Claude 聊天框下方的模型名 |
| --- | --- | --- |
| Kimi | `Kimi-Claude-Code` | 搜索 `Kimi`，点目标模型，确认按钮文字变了 |
| 同一套餐里的另一个 Kimi 模型 | 留在 `Kimi-Claude-Code` | 再点一次模型名，选另一个已添加的模型 |
| 官方 Claude | 回原来的项目，开新聊天 | 选 Opus 或 Sonnet |

**换服务商时请开新聊天**，避免把旧对话交给另一家。即使 Kimi 项目默认显示 Opus，也要手动选中 Kimi 再发送。

<details>
<summary>怎么确认消息真的发给了 Kimi？</summary>

菜单打勾只表示已选中。以下测试会消耗额度，可以跳过。

1. 在刚配置的 `Kimi-Claude-Code` 工作区里新开空白聊天，确认项目没有私密内容，选中 Kimi 并发送「只回复 OK」。
2. 打开插件的 **Logs**（日志），按时间找到这条请求。核对服务商、模型和成功状态，确认没有自动换到其他模型。请勿公开日志详情。

<img src="docs/images/logs.png" width="600" alt="插件顶部导航里的 Logs 入口，截图未包含任何请求记录">

</details>

## 添加更多模型

### 已经有 Kimi，想再加一个型号

先按[选择模型的两张图](#选择模型)，在 **Providers → 模型数量** 里勾选新型号并点 **Apply**。这里不用重新填密钥。

再把下面这段发给 Codex，把新选择同步到聊天菜单。完成后在原来的 Kimi 工作区[新建 Claude 聊天](#日常切换)，点模型名确认新型号已经出现。

```text
请用 $orca-claude-router 读取 Kimi 更新后的模型清单。
先备份，再把新增型号补进 Kimi-Claude-Code 的可用模型和 Orca 的 Claude 菜单。
保留原有模型、标签、参数和默认选择。只检查菜单，不发测试消息。
```

### 想第一次接入 DeepSeek 或小米 MiMo

可以直接让助手「再接入一家，使用单独的工作区，保留原有模型」。手动添加时，先到 [DeepSeek](https://api-docs.deepseek.com/zh-cn/)、[小米 MiMo](https://mimo.mi.com/docs/integration/claudecode) 或你选择的服务商申请密钥，核对套餐、地区和计费。打开 **Providers → Add provider → From preset**。

下图用 DeepSeek 的空白表单演示。① 搜索并选中服务商 → ② 自己填写对应的 **API key** → ③ 点 **Add**。再按[选择模型](#选择模型)勾选新服务商的型号。找不到对应套餐时查看[各家配置表](references/plugin.md)。

<img src="docs/images/deepseek.png" width="600" alt="DeepSeek 新增页面实拍，标出服务商、已遮住的 API key 输入框和 Add 按钮">

接着把下段发给 Codex。用 MiMo 时，把其中的 `DeepSeek` 都换成 `MiMo`。

```text
请用 $orca-claude-router 接入我刚在插件中添加的 DeepSeek。
先备份，单独新建 DeepSeek-Claude-Code 工作区。
把这个服务商的已选模型合并进 Orca 的 Claude 菜单，标注对应工作区。
保留官方 Claude 和现有 Kimi 配置。检查菜单，不发测试消息。
```

以后先在左侧打开对应工作区，再按[日常切换](#日常切换)选择模型。

## 常见问题

| 遇到的情况 | 先做什么 |
| --- | --- |
| 搜 Kimi 只看到「需要安装」 | 先选菜单左侧橙色 Claude 图标，再找带「Kimi 专区」的模型。仍然没有就检查下一项。 |
| 插件里有模型，聊天里搜不到 | 确认已完成[第四步](#让模型出现在聊天菜单)，在专用项目**新建** Claude 聊天，刷新模型菜单。不要为此打开全局开关。 |
| 连不上，或者列表为空 | 看顶部是否为 **Running**，服务商是否 **Enabled**（已启用），有没有保存至少一个模型。 |
| 测试显示 reachable，发消息却报 401 或 403 | 这只表示地址可达。暂停重试，从 **Logs** 判断哪一端拒绝了请求，再核对密钥、地区、套餐和访问权限。 |
| 不想继续用第三方模型 | 回原项目新开聊天，选官方 Claude。需要撤回配置时按[恢复次序](references/maintenance.md#恢复次序)只撤销本次改动，无需退出账号。 |

**更新后突然不能用了？** 可以先把这段发给 Codex，保留现场。

```text
请用 $orca-claude-router 只读检查我的 Orca，对照最近的可用备份。
检查插件、工作区、Claude 菜单和更新前后的变化。
用中文告诉我哪里有问题、下一步点哪里。不要改设置或发送测试消息。
```

<details>
<summary>怎样备份、管理更新，或做一个双击就能用的检查工具？</summary>

把下面的要求发给 Codex。工具建好后，在访达里双击打开即可。检查结果无法证明密钥有效或账号安全。

```text
请用 $orca-claude-router 为 Kimi-Claude-Code 保存脱敏快照。
帮我在本机生成中文的“Orca 环境检查.app”，告诉我它和备份放在哪里。
检查更新偏好，说明哪些选项会影响其他项目，先不要更改更新策略。
```

快照保留设置摘要和重建模板，不包含密钥或完整自定义参数。重要的原始配置需要另行私下保存。请勿公开本机应用、备份和原始日志。详见[检查、备份和恢复](references/maintenance.md)。

</details>

<details>
<summary>兼容版本、脚本和开发验证</summary>

在 macOS、Orca 1.4.327、LLM Router 1.4.3、Claude Code 2.1.358 下核对过 Kimi Code 国内预设的清单和菜单。其余服务商未逐一实测真实调用。界面可能随版本变化。

自动流程已用模拟宿主覆盖首次审批、暂停续办、编程订阅、自定义 API 和重复执行。尚未在每家服务商或全新 Mac 上逐一验证，检查通过也不能证明密钥有额度。

脚本依赖 Python 3.9+ 标准库。构建双击检查工具另需 macOS 12+、Swift 和 Xcode 命令行工具。图形界面由具备电脑控制能力的助手或用户操作。脚本不直接写 Orca 数据库或全局 Claude 配置，不自动登录或发起付费推理。

| 组件 | 用途 |
| --- | --- |
| `scripts/install.py` | 只复制所需的 Skill 文件，保留同名旧目录。 |
| `scripts/setup.py` | 默认只读预览。授权后用 `--apply` 接续宿主、插件、专用项目、模型和菜单检查。 |
| `scripts/orca_host.py` | 使用 [Orca CLI](https://orca.dev/docs/cli/reference) 操作本机插件和登记普通文件夹。 |
| `catalog` | 在本机 `127.0.0.1` 查询模型清单，默认端口 18080。 |
| `prepare` | 默认预览，显式传入 `--apply` 才创建项目文件，拒绝覆盖不同的已有配置。 |
| `backup` | 在仓库外保存筛选过的配置和重建模板。 |
| `check` | 只读检查环境、菜单和更新偏好。`--offline` 跳过本机网关请求。 |
| `macos/build.sh` | 在本机构建中文检查应用。 |

在仓库根目录运行以下命令。测试使用临时文件和模拟网关，无需账号。

```bash
python3 -I -B -m unittest discover -s tests
python3 -I -B scripts/router.py --help
```

</details>

[Skill 入口](SKILL.md) · [插件与套餐](references/plugin.md) · [工作区与菜单](references/native-chat.md) · [备份与恢复](references/maintenance.md) · [MIT 许可](LICENSE)

本项目为独立社区作品。MIT 许可适用于本仓库原创代码与说明。截图中的第三方界面与标识归各自权利人所有。Orca、Claude Code、插件及各模型服务遵循各自的许可和使用条款。
