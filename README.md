# Orca Claude Router

在 **Orca 的 Claude Code 聊天框**里点选 Kimi，在原来的项目里继续用 Opus 或 Sonnet。这份中文 Skill 能帮你把两边分开配置。教程以 Mac 和国内 Kimi Code 会员为例，无需自己敲命令。

[第一次安装](#安装-skill) · [填了 Key 却找不到 Kimi](#让模型出现在聊天菜单) · [日常切换](#日常切换) · [添加更多模型](#添加更多模型) · [常见问题](#常见问题)

![在 Orca 左边选 Kimi-Claude-Code 工作区，点输入框下方的模型名，搜索 Kimi 并点选模型](docs/images/switch-model.png)

*六张图都是操作示意图。模型名、数量和「Kimi 专区」标签仅作示例，以你的插件和套餐为准。*

**先选工作区，再选模型。** 工作区就是从 Orca 左侧打开的项目文件夹。同一台 Mac 上，不同项目可能显示同一份模型菜单。点模型名不会帮你换账号。

> [!IMPORTANT]
> 本方案按项目分开请求，Mac 上的登录信息、工具权限和历史仍可能共享。Anthropic [不支持通过网关把 Claude Code 请求转给非 Claude 模型](https://code.claude.com/docs/en/gateways)，无法保证兼容性或账号安全。请只使用获授权且符合服务条款的密钥，并确认项目内容可以交给所选服务商。

## 安装 Skill

**第一步，在 Codex 里安装 Skill。** 先确认 Mac 上的 [Orca](https://orca.dev/) 能新建 Claude 聊天。然后打开本机的 [Codex](https://openai.com/codex/)，点下方文字框右上角的复制按钮，把整段发给它。后面的文字框也用同样的方法。只有 Claude Code 的读者可以展开本节末尾的安装说明。

![从 GitHub 复制完整安装指令，粘贴到 Codex 聊天框发送，安装后在新对话中调用 Skill](docs/images/install-skill.png)

```text
请用 $skill-installer 安装这个 GitHub 仓库根目录的 Skill。
https://github.com/xiaopu-ai/orca-claude-router
安装参数用
--repo xiaopu-ai/orca-claude-router --path . --name orca-claude-router
如果已经装过，请保留原件。确认能读到 SKILL.md，并检查 Python 3.9 或更高版本。
这一步先不要修改 Orca。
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

新开对话输入 `/skills` 检查，找不到时试试 `/reload-skills`。后面的指令在 Claude Code 中用 `/orca-claude-router` 开头，接上具体要求。

**手动下载**也可以。在本页上方点绿色 **Code → Download ZIP**，解压后把含有 `SKILL.md` 的整层文件夹改名为 `orca-claude-router`。在访达按 ⇧⌘G 前往下列目录之一，把文件夹放进去。缺少目录时先在上一级新建。

- [Codex 手动安装](https://developers.openai.com/codex/skills/)用 `~/.agents/skills/`。如果已经装在 `~/.codex/skills/`，无需再复制。
- Claude Code 个人安装用 `~/.claude/skills/`。

只选一种安装方式。重新打开客户端后，回到第一步做环境检查。

</details>

## 安装 Orca 插件

**第二步，回到 Orca。** Skill 负责指导配置，**LLM Router** 插件负责把消息送到所选的模型服务商。已经装过插件就从第 2 项开始。

1. 打开 [LLM Router for Orca 插件页](https://orca.dev/plugins/addisflava/orca-llm-router)，核对作者 **addisflava**。这是未经人工审核、拥有完整权限的社区插件，可以读写文件、联网和运行程序。确认信任后，点 **Open in Orca → Install**。
2. 在 Orca 右侧栏点闪电图标 **Orca LLM Router**。顶部应显示绿色 **Running**（运行中）。若显示 **Stopped**，点播放按钮 **Start gateway**。
3. 打开 **Agents**（智能体），找到 **Claude**。如果你之前有意让插件管理所有项目，先让助手说明关闭的影响。首次配置时，先确认下方的 **Write global config**（写入全局配置）已关，再关上方 **Claude** 开关。已经关闭的开关不用动。

![左图为打开插件的入口。右图为正确状态，顶部 Running，Claude 这一行的两个开关均关闭](docs/images/plugin-switches.png)

**对照右图检查**，顶部保持绿色，Claude 旁的两个开关保持灰色。如果发现其他智能体也被接管，先核对原有设置。

## 添加 Kimi

**第三步，在插件里填密钥。** API Key 是允许软件使用你账号额度的一串密钥。先看它是从哪里申请的，选对套餐再填。

| 你准备使用的额度 | 去哪里拿密钥 | 在插件里搜什么 |
| --- | --- | --- |
| 会员包含的 Kimi Code 额度 | [Kimi Code 控制台](https://www.kimi.com/code/console) → 创建 API Key | `kimi-code-plan-cn` |
| 国内开放平台单独付费的额度 | [Kimi 开放平台](https://platform.kimi.com/docs/get-api-key) → 创建密钥 | `moonshotai-cn` |

有 Kimi 会员时，先到控制台确认套餐包含 Kimi Code 额度。两种密钥和计费方式分开，详见 [Kimi 官方说明](https://www.kimi.com/code/docs/kimi-code/faq.html)。图中用的是第一行。使用第二行时，请把指令里的「国内 Kimi Code 会员」换成「国内 Kimi 开放平台按量付费」。

![添加服务商时，选 From preset，搜索 kimi-code-plan-cn，自己填写 API key，点击右上角 Add](docs/images/add-provider.png)

1. 在插件点 **Providers**（服务商）。如果已经有同一套餐的 Kimi 卡片，跳到第 3 项。
2. 点 **Add provider**（添加服务商）→ **From preset**（从预设选择），搜索上表中对应的名字（会员选 `kimi-code-plan-cn`）。选中预设后，把密钥只粘贴到插件的 **API key** 栏，点右上角 **Add**（添加）。不要把密钥发给助手或贴到 GitHub。
3. 回到 **Providers**，点 Kimi 卡片上的模型数量，确认想用的模型已勾选。没有改动时点 **Back**（返回）。显示 **no models** 或缺少目标时，[按这张图补选](#添加更多模型)，再继续第四步。

<details>
<summary>添加页这三个英文选项有什么区别？</summary>

| 选项 | 什么时候用 |
| --- | --- |
| **From preset** | 有现成配置时用。新手先选这个，核对地区和套餐。 |
| **Custom provider** | 找不到匹配的预设时用。按服务商文档填写接口地址、协议和模型编号，详见[手动配置表](references/plugin.md)。 |
| **Web chat** | 使用网页登录会话。本教程用 API Key，跳过这项，不需要提供 Cookie。 |

</details>

## 让模型出现在聊天菜单

**第四步，回到 Codex。** 插件不会自动把模型加进 Orca 的聊天菜单。确认[已安装 Skill](#安装-skill)、插件显示 **Running**、Kimi 卡片有模型，再发送下面这段。已有专用工作区的用户，直接用[补充模型的指令](#添加更多模型)。

```text
请用 $orca-claude-router 把国内 Kimi Code 会员接入 Orca 的 Claude 聊天。
先备份当前配置，读取插件里已选的 Kimi 模型，预览改动。
在“文稿”下创建 Kimi-Claude-Code 专用工作区，并在 Orca 里添加这个项目。
只在这个工作区配置 Kimi，把模型加入 Claude 菜单，标上“Kimi 专区”。
保留官方选项、原有参数和其他项目。遇到同名项目或配置冲突先停下说明。
如果不能操作界面，请给我完整的粘贴内容和点击位置。
配置后保存脱敏快照，检查两边菜单。不要索取密钥或代发测试消息。
```

**怎么检查？** 在 Orca 左侧点 `Kimi-Claude-Code`，新建 **Claude 聊天**。点输入框下方的模型名，搜索 `Kimi`。如果菜单左边有一列智能体图标，先点 Claude。回到原项目新建聊天，应该仍能选 Opus 或 Sonnet。

<details>
<summary>助手说需要我自己填「参数」或添加项目，点哪里？</summary>

![进入 Orca 设置，选择智能体、Claude、参数。只粘贴助手生成的完整参数，不要填密钥](docs/images/menu-settings.png)

1. 打开 **Orca → 设置 → 智能体 → Claude → 参数（Arguments）**。如果原来为空，粘贴助手给你的完整 `--settings` 参数。图中文字只是位置提示。
2. 已有内容时先保留原文，让助手在本机合并并核对后再填。不要叠加两份 `--settings`，也不要在这里填密钥。
3. 关闭设置，点左侧 **添加项目**，选助手刚建好的 `文稿/Kimi-Claude-Code` 文件夹。打开新 Claude 聊天，再检查模型菜单。

</details>

## 日常切换

配置好以后直接在 Orca 操作，**不用每次打开 Codex**。[回到顶部看选模型的图](#orca-claude-router)

| 我想用 | 先点左侧工作区 | 再点 Claude 聊天框下方的模型名 |
| --- | --- | --- |
| Kimi | `Kimi-Claude-Code` | 搜索 `Kimi`，点目标模型，确认按钮文字变了 |
| 同一套餐里的另一个 Kimi 模型 | 留在 `Kimi-Claude-Code` | 再点一次模型名，选另一个已添加的模型 |
| 官方 Claude | 回原来的项目，开新聊天 | 选 Opus 或 Sonnet |

**换服务商时请开新聊天**，避免把旧对话交给另一家。即使 Kimi 项目默认显示 Opus，也要手动选中 Kimi 再发送。

**怎么知道消息真的发给了 Kimi？** 菜单打勾只表示已选中。以下测试会消耗额度，可以跳过。

1. 在刚配置的 `Kimi-Claude-Code` 工作区里新开空白聊天，确认项目没有私密内容，选中 Kimi 并发送「只回复 OK」。
2. 打开插件的 **Logs**（日志），按时间找到这条请求。核对服务商、模型和成功状态，确认没有自动换到其他模型。

## 添加更多模型

### 已经有 Kimi，想再加一个型号

![点 Kimi 卡片上的模型数量，保留旧勾选，再勾选新模型，点击右上角 Apply](docs/images/more-models.png)

1. 在插件的 **Providers** 里点原来 Kimi 卡片上的 模型数量，如 **1 model** 或 **3 models**。还没有模型就点 **no models**。不用重新填密钥。
2. 搜索并勾选新模型，保留原有勾选，点 **Apply**（应用）。看到 **will be removed** 时，先检查有没有误取消旧模型。
3. **第一次接入**就回到[第四步](#让模型出现在聊天菜单)。如果工作区已经建好，把下面这段发给 Codex，然后在 Orca 新开聊天检查菜单。

```text
请用 $orca-claude-router 读取 Kimi 更新后的模型清单。
先备份，再把新增型号补进 Kimi-Claude-Code 的可用模型和 Orca 的 Claude 菜单。
保留原有模型、标签、参数和默认选择。只检查菜单，不发测试消息。
```

### 想第一次接入 DeepSeek 或小米 MiMo

先到 [DeepSeek](https://api-docs.deepseek.com/zh-cn/) 或 [小米 MiMo](https://mimo.mi.com/docs/integration/claudecode) 申请自己的密钥，核对套餐和计费。回到 **Providers → Add provider → From preset**，搜索服务商，按[第三步](#添加-kimi)添加并选好模型。找不到对应套餐就查看[各家配置表](references/plugin.md)。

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

脚本依赖 Python 3.9+ 标准库。构建双击检查工具另需 macOS 12+、Swift 和 Xcode 命令行工具。图形界面由具备电脑控制能力的助手或用户操作。脚本不直接写 Orca 数据库或全局 Claude 配置，不自动登录或发起付费推理。

| 组件 | 用途 |
| --- | --- |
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

本项目为独立社区作品。MIT 许可适用于本仓库原创代码与说明。Orca、Claude Code、插件及各模型服务遵循各自的许可和使用条款。
