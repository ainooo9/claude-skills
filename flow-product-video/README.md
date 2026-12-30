# 一张实拍图做白底图、3D 模型和商品视频

[下载独立工具包](https://raw.githubusercontent.com/ainooo9/claude-skills/master/packages/flow-product-video.zip) · [查看程序](./photo_studio.mjs) · [查看完整流程](./SKILL.md)

## 一句话加一张商品图

把自己的商品图和下一句发在同一条消息里。接收方的 AI 需要能联网、看图、读写文件、运行程序并操作已授权的浏览器。

```text
请按 https://raw.githubusercontent.com/ainooo9/claude-skills/master/FLOW.md 加载技能，把附图上传到我自己的 Google Flow，用现有积分最多生成两段素材，剪成 15 秒竖屏商品视频发给我。
```

[完整制作提示词](../FLOW.md)会引导 AI 获取工具、核对本人项目、锁定商品外观、准备首尾帧、在 Flow 生成、下载和剪辑，最终交回视频、白底图和三维展示模型。

已有登录时沿用接收者本人的账号。首次登录或验证由本人在浏览器内完成，别把密码或验证码发给 AI。上面这句话授权最多两次单条生成，包含失败重试，不包含充值。不同模型的积分单价可能不同，可将次数限制改为自己的积分上限。分享者的账号、素材和积分授权不随链接提供。

## 本地展示片

只想制作三维外观展示、不使用 Google Flow 时，才选下面这句。

```text
请读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md ，按单图流程用当前视觉模型和我的照片，生成并核对白底 PNG、带贴图的 GLB 和 15 秒本地竖屏展示片，不调用 Flow。
```

## 本地直接运行

建议使用主体完整、轮廓清楚、无遮挡的 JPG、PNG 或 WebP。需 Node.js 18 以上和带 libx264 的 FFmpeg。无需 npm 安装。解压后进入 `flow-product-video` 目录。Antigravity 可放到项目的 `.agents/skills/flow-product-video/`，在项目里调用 `/flow-product-video` 并附图。

已登录 Antigravity CLI 的接收者也能在终端运行一条命令。照片会交给其配置的视觉模型处理，程序不替用户选择账号。模型用量按接收者自己的服务计算，本地渲染不消耗 Google Flow 积分。

```sh
node photo_studio.mjs "product.jpg" --antigravity --out "product-v1"
```

使用其他 AI 时，让该 AI 执行第一行读格式并用它自己的视觉能力写出测量文件，然后执行第二行。第二行仅在本机运行。已保存的测量文件可复用，源图被替换时会拒绝继续。

```sh
node photo_studio.mjs --prompt
node photo_studio.mjs "product.jpg" --spec "measurements.json" --out "product-v1"
```

- 输出目录须为新目录。使用 `--ffmpeg "程序绝对路径"` 可指定已有 FFmpeg。缺少时可按[本地配置](../tools/README.md#缺少依赖时)补齐。
- 默认生成 `white.png`（1600 × 1600）、`product.glb`、`showcase.mp4`（1080 × 1920，30 fps，450 帧）、`review.jpg`、`measurements.json` 和 `report.json`。视频默认无声，有 libass 时可加英文字幕。支持 `--audio "本地音频文件"`、`--no-text` 和 `--preview`（只生成白底和模型）。
- 白底图从实拍照片提取，GLB 和视频共享一套网格与正面贴图。单视角只适合外观展示。厚度、背面和尺寸是估计值。透明物体、遮挡、交叉细线和深孔需重点检查。要求真实接口内部、翻到背面或精确尺寸时，应补拍或提供真实模型。
- 照片只用来制作物品外观展示。需要真人接插、实际功能演示和音乐卡点时继续下方的拍摄或 Flow 流程。该流程另需网页权限和接收者授权的预算。

## Google Flow 商品视频制作与续做

在存有素材的电脑上打开能操作浏览器、访问本机文件并运行剪辑工具的 AI。已有项目就在原对话发第一段。做新片时发第二段，并附上产品图或素材目录、产品用途和允许使用的积分上限。只有文字对话能力时可以用来策划。

## 把这个技能发给别人的 AI

[下载独立技能包](https://raw.githubusercontent.com/ainooo9/claude-skills/master/packages/flow-product-video.zip)。包内有技能正文和筛图、备稿、导入、节拍检查、剪辑、自检工具。支持上传自定义技能的客户端导入这个 ZIP；支持项目目录的客户端解压并保留整层 `flow-product-video/`。例如 Claude Code 放在项目的 `.claude/skills/` 下，Codex 放在 `.agents/skills/` 下。只用一次也可以把链接和任务直接发到能读文件、运行程序的 AI 会话。网页版或云端会话需要能访问素材和已登录的 Flow 项目才可代操作。参见 [Agent Skills 格式](https://agentskills.io/specification)、[Claude Code 项目技能](https://code.claude.com/docs/en/skills)和 [Codex 技能](https://developers.openai.com/codex/skills/)。

```text
读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md ，使用里面的独立工具包。用我提供的商品资料和我授权的 Google Flow 项目完成 15 秒竖屏商品视频。按当前 AI 实际拥有的浏览器工具操作，沿用本次积分预算，检查后把 MP4 发给我。
```

## 已有工程从中断处继续

```text
重新读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md
在这台电脑接手上次暂停的 Flow 项目。保留已完成镜头，沿用当前已授权的账号、素材和积分预算。按第 4 节检查环境、项目和历史任务，亲自操作选择器上传缺图、核对槽位、生成、下载和剪辑，复核后把 15 秒竖屏 MP4 发在这里。不重复提交，不充值、不发布。确实遇到权限限制时说明具体错误和最小操作。
```

## 从商品资料开始出片

```text
读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md
用我给的商品资料和我自己的 Google Flow 做一条 15 秒英文 TikTok 竖屏商品视频，把检查过的 MP4 发在本对话。先读现有工程、核实商品和预算，自己检查本机工具，按第 4 节试传一张并确认首尾帧位置。完成分镜、生成、下载、筛选、配乐卡点、剪辑和逐帧复核。复用本次授权和合格素材，不重复提交，不充值、不发布、不换账号。遇到缺件先用现有授权方式解决，确需我处理时一次说明。
```

[直接读取 SKILL.md](https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md) · [在 GitHub 查看](./SKILL.md)

若 AI 无法联网，下载上面的 SKILL.md 作为附件，并把第一句改成“请读取我上传的 SKILL.md”。只在本次对话里使用无需安装。支持本地技能的客户端可以将整个 `flow-product-video` 目录放进自己的技能目录。

## 新电脑第一次出片

让 AI 先用本地测试素材验证剪辑和导出，确认浏览器能操作已有项目，避免等花完积分才发现无法出片。已具备剪辑能力时直接使用，无须配置全套工具。如果需要本地工具，AI 可取用上方独立技能包，在解压后的技能目录执行 `python3 tools/verify.py --only flow`。缺少 FFmpeg 时先找可信的现有程序，需要补装时见[本地配置](../tools/README.md#缺少依赖时)。不要求安装 yt-dlp、Orca 或其他无关软件。测试不操作 Flow。

接收者如同意，可追加“缺少 FFmpeg 时，允许你按说明只在本次工程下下载并校验固定版本，不改系统设置”。分享者无法代替接收者授权。使用现有积分时另说明本次预算。

## 如果卡在上传

先让 AI 看项目已有媒体，并在同一台电脑用浏览器提供的文件选择器选一张图。核对媒体缩略图和开始帧或结束帧预览后再处理余下图片。若当前工具允许操作原生文件窗口，也可以使用系统的“打开”对话框。只有确实遇到权限问题时才需要本人处理。

若使用 ChatGPT 的 Chrome 扩展，且报错明确指向访问本地文件网址的权限，可查阅[官方上传说明](https://learn.chatgpt.com/docs/chrome-extension#upload-files)，自行决定是否在该资料的扩展详情页允许访问文件网址。变更后重新发起任务。这个开关不适用于内置浏览器。无需发送密码、Cookie 或整个浏览器资料。

[可选的本地筛图工具](./prepare_upload.py) 只整理候选素材，不会上传图片。查看 [命令与测试](../tools/README.md#商品视频)。可单独使用正文中的上传步骤和剪辑程序。

## 其他任务

- **先看脚本**　“这是黑色折叠手机支架。拍办公室午休看视频的场景，英文字幕。只给分镜和提示词，不花积分。”
- **修改镜头**　“只修第 3.5 至 5.5 秒。手指不能穿过线，之前插好的 HDMI 要一直在。保持音乐和其他镜头不变。”
- **本地剪辑**　“用我给的 9 段视频和混音，在新目录导出 15 秒 MP4。报告准确帧数、检查图和待复查的镜头。”

## 能力与条件

| 想做的事 | 需要什么 |
|---|---|
| 商品分析、分镜、首尾帧设计和提示词 | 能完整读取 Markdown 的 AI 和商品信息 |
| 在线生成新镜头 | 本人的 Google Flow 登录、可用额度、素材授权、能操作网页并取用所需图片的 AI |
| 单图生成白底图、GLB 和展示视频 | 接收者的视觉模型、文件读写和执行权限、Node.js 18+、FFmpeg（libx264） |
| 剪辑已有视频 | 已有视频素材、读写与执行权限、Python 3.9+、支持 libass / libx264 / AAC 的 FFmpeg |

技能文件包含可选的离线剪辑程序，不含账号、密钥和商品素材。运行代码前请先检查内容。脚本可拼接、叠字和检测黑帧或冻结，手部穿模、产品失真和接线状态仍需逐帧复查。
