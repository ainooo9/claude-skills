# 电商与 AI 工具箱

[下载完整 ZIP](https://github.com/ainooo9/claude-skills/archive/refs/heads/master.zip) · [技能目录](../README.md) · [自检程序](./verify.py)

**直接使用网页工具**　解压后双击 `tools/index.html`。七个页面都能独立打开，不需要服务端。GitHub 文件页显示源码，下载后再用浏览器打开。两款图片工具自带测试图，桌面浏览器即可试用。

**让 AI 执行任务**　先发下面这段话和实际任务。需要 Python 的工具应在用户授权的本地环境运行。仅有对话能力时，给出相应网页文件名或命令，并说明无法实际执行的步骤。

```text
读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/tools/README.md
我的需求是【例如，把商品表整理成能预览的目录，并检查缺价和库存】。
先选对应工具，检查输入、依赖和代码。可用时在新的工作目录执行并重新打开验证结果。
用我提供的资料和我自己的账号。不要安装软件、花费积分、公开发布或覆盖原件，除非我另行授权。说明实际输出和未验证项。
```

下表链接可读源码。需要单文件时，在本说明原文链接中把末尾的 `README.md` 换成相应文件名。若要运行完整自检，保留仓库目录结构。项目数据、额度表、原图和导出在仓库外保存。

## 七个免安装页面

| 文件 | 可以完成的操作 | 复查要点 |
|---|---|---|
| [photo_brief.html](./photo_brief.html) | 本地查看商品图，选场景、画幅、保留细节，编辑或导出提示词 | 试用示意图，勾选一项再换图，应回到 0/12。图片只作参考，页面不调用生图服务 |
| [contact_sheet.html](./contact_sheet.html) | 拼图、编号、按文件名排序、分页导出 PNG 或 JPEG | 点“试用两张示意图”，默认应显示 600 × 360。导出的是当前页 |
| [copy_check.html](./copy_check.html) | 对照 9 类词表，标注商品介绍和客服文案中的待核用词 | 示例应命中 3 类。词表不会自动更新，结果需结合上下文与当前平台规则复核 |
| [sku_batches.html](./sku_batches.html) | 将京东商品链接或每行一个 8 至 18 位商品编号去重、分批复制 | 批次进度仅在浏览器中标记。没有对接真实导入服务，勿输入订单号 |
| [site_brief.html](./site_brief.html) | 从商品、访客、目标动作和卖点生成建站需求 | 可更换示例，再把需求交给建站 AI |
| [web_check.html](./web_check.html) | 记录内部测试和电商上线验收情况，导出文本 | 42 项和 54 项清单共用部分进度，勾选代表使用者的判断 |
| [shop_check.html](./shop_check.html) | 记录 21 项商城模拟测试，筛选待修复项，可打印 | 刷新后重置。无订单、支付、客服或部署连接 |

## 命令行快速检查

先读对应脚本，再从解压后的仓库根目录运行。Python 3.9+，Windows 可将 `python3` 换成 `py -3`。只用网页时直接打开 HTML。只用一个功能时选对应的测试，不需要补齐其他依赖。

```bash
python3 tools/verify.py --only flow
```

将 `flow` 换成 `site`、`motion`、`download`、`daily`、`guides` 或 `pages` 可按需测试。用 `--only orca --orca "已核实的开发工具路径"` 才单独检查 Orca。省略 `--only` 运行全部常规测试，只有显式传入 `--orca` 才额外检查 Orca。可加 `--workdir "已存在的独立目录"` 验证写入，临时素材放到指定盘。自检完成后自动清理测试素材。

退出码 0 表示所选检查全部通过，1 表示失败，2 表示缺少依赖、部分跳过或参数有误。旧版 `--strict` 继续可用。出现 SKIP 或 PARTIAL 时只处理与需求有关的缺项。视频动效的静态页面不需要 FFmpeg。默认测试不安装软件，不连外网。下载和部分建站测试会临时使用本机回环地址。它们无法验证第三方平台登录、远端站点、真实商品或视觉效果。

## 缺少依赖时

1. 优先复用现有可信的 Python 3.9+、FFmpeg 和 yt-dlp。无需全局修改 PATH。自检可用 `--ffmpeg "可执行文件绝对路径"` 和 `--yt-dlp "可执行文件绝对路径"`。后续实际运行时，让 AI 将路径作为当前进程环境变量 `FFMPEG` 和 `YT_DLP` 传给脚本。剪辑另支持 `--ffmpeg`。不要把下载工具用于 Flow 项目。
2. 缺 FFmpeg 且本人已允许在项目内下载时，才运行下方可选命令。先确认目标盘已挂载、空间充足，使用已有可写目录。需 pip 和网络。工具从 PyPI 下载 [imageio-ffmpeg](https://pypi.org/project/imageio-ffmpeg/) 对应平台的预编译包，按内置 SHA-256 校验，不编译源码，不安装其他依赖，不更改系统配置。Python 3.9 使用 0.6.0，3.10 及以上使用 0.8.2。没有匹配平台或哈希校验失败时停止，改用可信的[现成 FFmpeg](https://ffmpeg.org/download.html)。
3. 工具会新建 `flow-ffmpeg-版本号`，打印 `FFMPEG=完整路径` 后继续测试。把等号后的完整路径作为一个参数传给之后的任务。再次使用时直接复用该路径，已有目录不会覆盖。缺 yt-dlp 且确实要下载授权公开视频时，参见[安装说明](https://github.com/yt-dlp/yt-dlp#installation)，按授权使用独立环境。

```bash
python3 tools/verify.py --only flow --setup-ffmpeg --workdir "已存在的工程目录"
```

## 商品视频

有目标项目时可把[续做提示词](../flow-product-video/README.md#已有工程从中断处继续)发给当前电脑上的 AI。浏览器上传和项目内操作由已获授权的 AI 执行，以下命令只在本地处理。

- [prepare_upload.py](../flow-product-video/prepare_upload.py) 用 FFmpeg 检查首尾帧文件能否解码。支持 `S01_start.png`、`S05_end.jpg` 等 PNG、JPG、JPEG、WebP，单文件最多 32 MiB。将候选图片复制到新目录的 `frames/`。重复槽位、链接、异款疑点、参考图、损坏或不符合命名规则的文件不自动纳入。私有的 `report.json` 记录本机绝对路径、候选、空槽和排除原因。型号仅按部分命名线索筛查，图中商品及上传范围仍需逐张确认。
- [flow_prepare.py](./flow_prepare.py) 根据分镜和明确给定的积分单价分组。同计划各批次镜头号连续，预算不足的组保留原编号。清单中 ready 和 draft_ready 只表示有草稿，submission_ready 始终为假。没有额度表时标记 unchecked。每行一个镜头，或用默认 products 模式每行一个商品。输出可审阅的文本、`tasks.csv`、`flow-plan.json`。可选额度文件每行填 `别名,可用整数积分`，无表头，每份额度填实际余额和授权剩余预算的较小值，仅填独立预算，不得重复计算共享额度。不要填密码或邮箱。预算不足的整组不生成指令文件。
- [flow_import.py](./flow_import.py) 从本地 ZIP 读取 MP4、按解码画面及标称帧率去重、静音，规格相符时拼接并核对帧顺序。规格不一致时只留单段。查看 `manifest.json` 核对顺序、重复及缺段。处理时保留原 ZIP。使用短片，单段最多 1 GiB，每批最多 1,000 项及 8 GiB 解压大小。
- [beat_check.py](./beat_check.py) 检测首条音轨的瞬态峰值，最多 600 秒。按秒填写待检查的剪点，推荐帧号从 0 开始，正偏差表示建议后移。语音和噪声也会产生峰值，需要试听。
- [render.py](./render.py) 按 [商品短片的剪辑格式](../flow-product-video/SKILL.md) 导出 1080×1920、30 fps 的复核版。该文件与技能中的 Python 程序一致。素材按竖屏居中裁切，需检查商品有无被裁掉。混音缺省时输出静音，源视频音轨不会被使用。
- [download_video.py](../video-downloader/scripts/download_video.py) 仍放在原目录。仅处理有权保存的公开内容。用 [下载说明](../video-downloader/SKILL.md) 中的查格式命令开始。

```bash
python3 flow-product-video/prepare_upload.py --self-test
python3 flow-product-video/prepare_upload.py --source upload_to_flow --sku DEMO --shots 9 --out review-01
python3 tools/flow_prepare.py shots.txt --mode shots --count 1 --model "Demo" --price 10 --accounts quotas.csv --out jobs
python3 tools/flow_import.py clips.zip --out clips
python3 tools/beat_check.py mix.wav --cuts 1.5 3.5 5 7.5 --fps 30 --out beats.json
python3 tools/render.py project
```

DEMO、9、Demo 和 10 仅作算例，运行前将模型、时长和每段价格换成实际页面所示值。整理指令后在使用者自己的 Flow 账号中复核并提交，脚本本身不登录、不上传、不代扣。导入、节拍、剪辑和视频优化需要可用的 FFmpeg。测试使用支持 libx264、libass、AAC、lavfi、framehash 的构建。下载另需 yt-dlp。

在 `project` 目录内放 `01.mp4`、`02.mp4` 和以下 `plan.json` 即可做两秒测试。切勿使用预算清单替代剪辑计划。做 15 秒视频时添加足够的素材，合计 450 帧。使用自行准备的授权混音文件时将 audio 设为同目录的文件名。

```json
{"audio":null,"shots":[{"file":"01.mp4","frames":30,"title":"Before"},{"file":"02.mp4","frames":30,"title":"After"}]}
```

制作 15 秒有声成片时改用 `python3 tools/render.py project --expect-frames 450 --require-audio`。帧数不符、未配置混音、全静音都会失败。报告的 non_silent 只证明检测到信号，还要试听。每次导出新目录，核对 `review.mp4`、`overview.jpg`、`report.json` 和 `verify.log`。需要逐帧检查握持动作、接线、变形和遮挡，黑帧或冻结报警需复查。自动检查通过不能证明画面符合实物。

## 商品表、建站与导览

| 脚本 | 示例命令 |
|---|---|
| [catalog_import.py](./catalog_import.py) | `python3 tools/catalog_import.py products.csv dist/catalog.json` |
| [site_tools.py](./site_tools.py) | `python3 tools/site_tools.py catalog dist/catalog.json` |
| [motion_tools.py](./motion_tools.py) | `python3 tools/motion_tools.py build tour --mode tour --video visit.mp4` |

商品表支持 UTF-8 CSV、TSV 和 JSON 数组，每个规格一行。先将授权图片放在目标目录的对应位置。缺价、缺库存或没有购买许可时只做展示。脚本拒绝未知栏目，仍须自己核对允许字段中的内容。导入产生数据文件，页面由建站 AI 或已有模板生成。

```csv
商品名,SKU,规格,币种,售价,库存,可购买,主图,替代文字
示例杯,C-1,白色,CNY,29.90,3,是,images/cup.png,白色杯子正面
```

不带视频即可生成四段式示意页。自带视频时先优化为静音 H.264 并生成海报。用下列命令在独立的新目录制作、检查、打包和本机预览。预览程序只读取启动时的快照，页面改动后需重启。按 Ctrl+C 停止。

```bash
python3 tools/motion_tools.py build story --mode story
python3 tools/site_tools.py check story
python3 tools/site_tools.py pack story story.zip
python3 tools/site_tools.py preview story --minutes 15
```

只处理独立、可信、内容允许公开的静态目录，大小上限为 128 MiB。打包前逐项查看文件列表，预览支持视频分段读取。工具不能判断动态加载和真实交易流程是否正确。

## 客服、选题与交接

| 文件 | 使用方法与边界 |
|---|---|
| [faq_tools.py](./faq_tools.py) | 生成虚构问答表，检查缺项、重复和冲突。只对同 SKU 精确问题给草稿，模糊匹配仅列候选行号。不会发送客服消息 |
| [digest.py](./digest.py) | 匿名向 GitHub 发送公开查询词，整理搜索首屏及日榜前五。可用 `--history today.md` 去重，另存新文件。结果为候选，仍需核对许可证正文、更新和费用 |
| [session_tools.py](./session_tools.py) | 检查任务依赖、冲突与证据字段，生成交接记录。只检查显式填写的记录，不派发任务、不读取私人对话 |
| [notes.py](./notes.py) | 初始化本地 Markdown 笔记库，按关键词或标签查找。必须指定仓库外的新目录，owner 仅防误用，不提供加密或身份验证 |

```bash
python3 tools/faq_tools.py template sample.csv
python3 tools/faq_tools.py check sample.csv
python3 tools/faq_tools.py ask sample.csv --sku DEMO-A --question "怎么清洁？"
python3 tools/digest.py -q "topic:automation language:Python" -n 3 -o today.md
python3 tools/session_tools.py init tasks.json
python3 tools/session_tools.py check tasks.json
python3 tools/session_tools.py render tasks.json -o handoffs
```

笔记示例中的 `VAULT_PATH` 须替换成工具包和 Git 目录以外的本地绝对路径，父目录须已存在。只记录可安全存放的内容，不要把口令或私人会话放入命令行。

```bash
python3 tools/notes.py init "VAULT_PATH" --owner demo
python3 tools/notes.py note "VAULT_PATH" --owner demo --title 选品 --tag sku --text 示例杯
python3 tools/notes.py search "VAULT_PATH" --owner demo 示例杯
```

## 本次验证记录

- 增补的上传准备测试覆盖命名冲突、文件格式、损坏和已有输出目录。另在 Mac 的内置浏览器用本地拼图页实测，文件选择器先选一张合成图，再追加两张，页面共识别三张。该项只验证本地浏览器选图，未测试其他电脑的权限、在线提交或扣分。
- macOS，Python 3.9.6、3.12.16、3.13.18，FFmpeg 9.0.1 和 yt-dlp 2026.12.12。三个版本的 12 组基础自检通过。3.9.6 加上本机 Orca 状态检查共 13 组通过。中文和空格路径下测试了 Python 3.9、3.12 项目内补齐 FFmpeg。未在 Windows 实机验证。
- 另外用合成画面和测试音轨导出并重新解码 15 秒、450 帧成片。用测试脉冲检查偏移，用三段短片检查重复导入。下载只验证本机提供的测试媒体。未进行付费生成或真实交易。
- Chrome 本机测试了七个页面的关键交互。验证两张示意图拼图、PNG 与 JPEG 导出和解码、切换示意图重置质检、提示词导出、链接去重、文案高亮、建站需求、两套验收清单。扩展未获本机文件选择权限，未实测系统文件选择窗口导入用户图片。
- 视频预览已加入单段 Range 请求支持。合成样片实测可往返定位。日报另做两轮匿名请求，使用历史去重。笔记库对硬链接、同步软件链接和特殊文件采用严格校验，如提示拒绝请选独立普通目录。
- 第三方程序、私有后台、授权素材、模型、凭据和业务数据均不随工具包分发。Orca、FFmpeg、yt-dlp 等外部软件由实际使用者按需提供。
