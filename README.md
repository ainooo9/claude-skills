# 实用 AI 技能与工具库

[下载完整 ZIP](https://github.com/ainooo9/claude-skills/archive/refs/heads/master.zip) · [工具说明与验证记录](./tools/README.md) · [命令行自检](./tools/verify.py)

**11 项技能、7 个离线网页工具、13 个 Python 业务工具，另含 1 个自检程序。** 下载 ZIP 解压后双击 `tools/index.html` 即可使用网页。Python 用户在仓库根目录运行 `python3 tools/verify.py`，Windows 可用 `py -3 tools/verify.py`。建议用全新工作目录，个人输入和输出存放在仓库外。

从一张商品图开始做短视频，搭建可交互的商品页，或者把本次工作整理给下一位 AI。每项都有可独立读取的 `SKILL.md`，可先在当前对话试用。实际出片、联网检索和本地操作取决于接收方的工具与权限。

## 复制这段给 AI

```text
请先完整读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/README.md
我的任务是【把这里替换成你的需求】。按需求选择技能或工具。读相应的 SKILL.md，涉及执行或文件处理时再读
https://raw.githubusercontent.com/ainooo9/claude-skills/master/tools/README.md
核对对应源代码与运行环境，用我的资料和账号执行并检查实际产物。读不到链接时请明确告诉我需要哪份文件。未经我授权不要安装软件、消耗付费额度或对外发布。
```

知道用哪项时，直接复制表格中的「原文」链接和对应需求给 AI，省去选取步骤。不能联网时打开原文，保存后作为附件发送。读一份说明只对当前对话生效。若客户端支持永久安装，先检查文件内容，再按该客户端的要求安装所选目录，避免覆盖同名版本。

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
| [商品短视频](./flow-product-video/) | 用商品图做 15 秒英文带货视频，完成后发回 MP4 | 需网页操作、读写文件和剪辑能力，见下文 | [原文](https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md) |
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

```text
请重新读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md
按“执行版 v2”直接制作并在本对话交付一条 15 秒、9:16 的英文 TikTok 商品视频。使用我提供的同款商品素材和我自己的 Google Flow，沿用本次已授权的现有积分预算，预算不明确时一次问清。请你完成分镜、准备首尾帧、实际上传和生成、下载原片、筛选、配乐卡点、剪辑及复查。按第 4.2 节先实测一张图和槽位预览，成功就继续。检查实物外观、手部动作和跨镜连续性。重开验证后把可播放的 MP4 发在这里。不要充值、发布、换账号或重复提交。若确实受阻，指出实际报错和最小必要操作。
```

已停在“上传媒体”或已有项目时，使用[续做提示词](./flow-product-video/README.md#已有工程从中断处继续)。能否自动选图取决于执行端提供的文件选择器、素材可见性和授权。

## 谁提供账号和额度

- 阅读、下载本仓库的 Markdown 或运行其中的本地剪辑程序不会提交 Google Flow 任务。对话本身由接收方选择的 AI 服务和账号提供。
- 生成视频时，使用实际提交任务的 Google 账号及其可用额度。共用登录或共享的家庭 AI 积分可能涉及同一份余额。使用自己的登录，提交前查看当前模型费用和剩余积分。参考 [Flow 积分说明](https://support.google.com/flow/answer/16526234?hl=zh-Hans) 和 [Google One 共享规则](https://support.google.com/googleone/answer/16287445?hl=zh-Hans)。
- 不要分享浏览器会话、密码和密钥。只发送自己有权使用的素材。调用其他 API 时核对实际使用的凭证和计费项目。本库不提供代付服务。
- 本地视频剪辑可使用 Python 3.9+ 和带 libass、libx264、AAC 的 FFmpeg。下载技能可直接使用原文中的命令，需要辅助脚本时再取其 [Python 文件](./video-downloader/scripts/download_video.py)。不要直接执行未经检查的网络脚本。

## 版本与边界

这里的建站、网页动效、会话交接和协作流程采用单文件便携版。没有打包私人配置、店铺后台、第三方付费素材或特定电脑的知识库。空间导览和建站示例需要使用者提供可用的图片、视频或模型。Orca 相关步骤以接收方设备上的实际版本为准。

分享给团队时可使用上面的最新链接。若要求每次读取相同版本，将原文链接里的 `master` 换成已核对的完整提交哈希。
