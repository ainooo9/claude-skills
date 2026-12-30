# 实用 AI 技能与工具库

[下载完整 ZIP](https://github.com/ainooo9/claude-skills/archive/refs/heads/master.zip) · [工具说明与验证记录](./tools/README.md) · [命令行自检](./tools/verify.py)

11 项技能、7 个离线网页工具、13 个 Python 业务工具、1 个本地三维商品工具和 1 个自检程序。只读取说明会在当前对话使用。支持长期安装的客户端可在检查后按需安装单项，保留原版本。

**发给另一台电脑上的 AI**　复制下面两行，把第二行的方括号内容换成实际任务并附上素材或可访问的目录。若是接着做一项工作，优先发到原对话。

```text
请读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/README.md
我的任务是【替换成实际需求】。选合适的技能，按“第一次使用”自行取用和检查需要的工具，完成任务后重新打开并交付实际成果。只使用我的素材、账号和本次授权。遇到权限或安装要求时只问必要的内容。
```

**一张商品图做视频**　把自己的商品照片和下面这一句话一起发给能看图、操作浏览器和运行本地程序的 AI。

```text
请按 https://raw.githubusercontent.com/ainooo9/claude-skills/master/FLOW.md 加载技能，把附图上传到我自己的 Google Flow，用现有积分最多生成两段素材，剪成 15 秒竖屏商品视频发给我。
```

[完整制作提示词](./FLOW.md) · [技能与工具说明](./flow-product-video/README.md) · [下载独立包](https://raw.githubusercontent.com/ainooo9/claude-skills/master/packages/flow-product-video.zip)

首次使用请在自己电脑的浏览器登录 Google Flow。上面这句话允许用该账号的现有积分提交最多两次单条生成，包含重试，不充值。可自行改成具体积分上限。只需本地展示片时见[不调用 Flow 的用法](./flow-product-video/README.md#本地展示片)。

**只分享某个技能**　从下方表格复制对应的「原文」链接，连同任务发给对方的 AI 即可。每份说明都提供了配套工具的获取地址。接收方可自行下载到工作目录，按需运行。

**在浏览器直接用**　[下载 ZIP](https://github.com/ainooo9/claude-skills/archive/refs/heads/master.zip)，解压后双击 `tools/index.html`，七个离线网页都不需要 Python 或登录。也可直接打开[视频续做提示词](./flow-product-video/README.md#已有工程从中断处继续)。

## 第一次使用

给接手任务的 AI。先判断用户要交付什么，有可用资料就继续做。不要让用户为了用一个功能先把整套环境配齐。

1. **选任务。** 按下表读取对应的 `SKILL.md` 原文。只做脚本策划、总结或给方案，无须运行自检或安装。读不到原文时尝试同仓库的文件页或下载 ZIP，已有本地副本就先检查版本。不能访问时再索取必要文件。
2. **有本地任务。** 检查当前机器能否访问素材和输出盘，优先已有工具。需要仓库脚本时自行取用[完整 ZIP](https://github.com/ainooo9/claude-skills/archive/refs/heads/master.zip)，解压到新的可写目录，确认根目录包含 `tools/verify.py`。先看相关代码和[使用说明](./tools/README.md)。避免把远端机器路径直接交给本地浏览器，避免覆盖旧工程。
3. **只检查本次需要的能力。** 在解压后的仓库根目录运行 `python3 tools/verify.py --only flow`，按任务替换最后一个词。Windows 可用 `py -3`，需 Python 3.9+。缺少无关工具不影响本次任务。出错时先看具体原因，再按[依赖处理步骤](./tools/README.md#缺少依赖时)复测。已有其他可用剪辑或编程环境时可用等效检查。不要把本地自检说成实际平台已连通。
4. **完成并复查。** 已有授权内直接继续。需要新增安装、登录、额外扣费或外发时遵守用户和客户端的授权范围。失败时保留断点和可用结果。交付前重新打开文件或页面，验证用户的关键操作，不把未执行的任务报成完成。

| 本次任务 | 仅检查所需功能 | 还须核实 |
|---|---|---|
| Flow 商品视频 | `flow` | 登录、项目、选图、下载、预算和实物，免装 yt-dlp |
| 商品目录、静态站与模拟交易 | `site` | 数据、资源、实际交互和结算路径 |
| 视频动效和空间导览 | `motion` | 无视频时可直接做静态导览，视频版需 FFmpeg |
| 授权视频下载 | `download` | yt-dlp 和 FFmpeg，本机测试不代表目标站可用 |
| 日报、客服、笔记和交接工具 | `daily` | 日报实时数据另需联网，归档需要本人的目录 |
| 七个网页或 11 份说明的结构 | `pages` 或 `guides` | 检查文件结构，实际使用网页可直接打开 |
| Orca 开发工具 | `orca --orca "已核实的程序绝对路径"` | 仅用户有该程序并需要使用时检查 |

**可选的一次性授权**　接收者愿意时可在自己的任务中加一句“缺少可用 FFmpeg 时，允许按工具说明仅在本次指定的项目目录下载并校验固定版本，不改系统设置”。该句不授权其他安装或消耗积分。分享仓库不会传递账号、余额或授权。

## 直接选工具

| 任务 | 使用入口 |
|---|---|
| 商品图片、文案、京东链接、建站需求与商城验收 | [离线工具首页源码](./tools/index.html) · [7 个页面与操作示例](./tools/README.md#七个免安装页面) |
| 批量准备 Flow 指令、导入 ZIP、节拍和竖屏剪辑 | [视频工具](./tools/README.md#商品视频) |
| 规范化商品表、检查静态站点、动效导览和本机预览 | [建站与导览工具](./tools/README.md#商品表建站与导览) |
| 客服问答防串款、GitHub 日报、任务依赖和本地笔记 | [日常工作工具](./tools/README.md#客服选题与交接) |

## 选择技能

| 任务 | 给 AI 的需求示例 | 运行条件 | 直接读取 |
|---|---|---|---|
| [商品短视频](./flow-product-video/) | 单图生成白底图、GLB 和 15 秒竖屏视频，支持 Flow 续做 | 单图需看图、Node.js 和 FFmpeg，Flow 另需浏览器 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md) |
| [独立站与模拟结算](./website-builder/) | 把这份商品表做成能选款、加购和模拟结算的网页 | 可生成代码，预览需浏览器 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/website-builder/SKILL.md) |
| [品牌首页与建站提示词](./motionsites-web-builder/) | 根据这张图写一份可直接给建站 AI 的首页设计规格 | 可纯对话 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/motionsites-web-builder/SKILL.md) |
| [已有网页动效](./motion-site-studio/) | 修复切款跳帧和手机端卡顿，保留购买流程 | 需提供页面或代码才能针对性修改 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/motion-site-studio/SKILL.md) |
| [滚动叙事](./cinematic-scroll-websites/) | 用连续滚动解释支架的折叠过程，生成可逆时间线 | 可先做分场，实作需素材 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/cinematic-scroll-websites/SKILL.md) |
| [空间导览](./walk-in/) | 用门店走访视频做从入口到座位的预约导览页 | 可先做路线设计，实景需自有素材 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/walk-in/SKILL.md) |
| [GitHub 每日精选](./github-daily-digest/) | 挑 3 个适合我的公开项目，附今日热榜前 5 | 核实新数据需联网，归档和定时可选 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/github-daily-digest/SKILL.md) |
| [授权视频下载](./video-downloader/) | 先列出这条授权公开视频的可选画质 | 本地 yt-dlp，合并或转换需 FFmpeg | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/video-downloader/SKILL.md) |
| [工作交接](./work-session-closeout/) | 总结本轮结果，分开写实测项和待办，给下次开工指令 | 可纯对话，本地保存需写权限 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/work-session-closeout/SKILL.md) |
| [多任务协作](./orchestration/) | 拆分任务，安排负责人、依赖、验收和集成顺序 | 可先做计划，分派需真实协作工具 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/orchestration/SKILL.md) |
| [Orca 工作区检查](./orca-cli/) | 只读核对当前 Orca 工作区和目标分支 | 实际查询需 Orca 开发工具 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/orca-cli/SKILL.md) |

## 商品短视频专用提示词

新商品使用本页开头的分享句。打开 [FLOW.md](./FLOW.md) 可查看完整指令、账号和预算范围、验收标准与交付文件。

已停在“上传媒体”或已有项目时，使用[续做提示词](./flow-product-video/README.md#已有工程从中断处继续)。能否自动选图取决于执行端提供的文件选择器、素材可见性和授权。

## 谁提供账号和额度

- 阅读、下载本仓库的 Markdown 或运行其中的本地剪辑程序不会提交 Google Flow 任务。对话本身由接收方选择的 AI 服务和账号提供。
- 生成视频时，使用实际提交任务的 Google 账号及其可用额度。共用登录或共享的家庭 AI 积分可能涉及同一份余额。使用自己的登录，提交前查看当前模型费用和剩余积分。参考 [Flow 积分说明](https://support.google.com/flow/answer/16526234?hl=zh-Hans) 和 [Google One 共享规则](https://support.google.com/googleone/answer/16287445?hl=zh-Hans)。
- 不要分享浏览器会话、密码和密钥。只发送自己有权使用的素材。调用其他 API 时核对实际使用的凭证和计费项目。本库不提供代付服务。
- 本地视频剪辑可使用 Python 3.9+ 和带 libass、libx264、AAC 的 FFmpeg。下载技能可直接使用原文中的命令，需要辅助脚本时再取其 [Python 文件](./video-downloader/scripts/download_video.py)。不要直接执行未经检查的网络脚本。

## 版本与边界

这里的建站、网页动效、会话交接和协作流程采用单文件便携版。没有打包私人配置、店铺后台、第三方付费素材或特定电脑的知识库。空间导览和建站示例需要使用者提供可用的图片、视频或模型。Orca 相关步骤以接收方设备上的实际版本为准。

分享给团队时可使用上面的最新链接。若要求每次读取相同版本，将原文链接里的 `master` 换成已核对的完整提交哈希。

跨平台自检在代码更新时运行。查看每个系统的执行结果、适用范围及失败日志，可打开 [GitHub Actions 检查记录](https://github.com/ainooo9/claude-skills/actions/workflows/portability.yml)。
