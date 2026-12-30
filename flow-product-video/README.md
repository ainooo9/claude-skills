# 商品短视频制作 · Flow Product Video

上传一张商品图，或提供一条需要修订的视频，把下面这段话发给能打开网页的 AI。没有素材时，它会先问你要展示的商品和功能。

## 复制给 AI

```text
请读取 https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md ，按 flow-product-video 的流程帮我制作一条 15 秒竖屏商品视频。先根据我提供的商品资料写分镜和英文 Flow 提示词，缺资料就问我。确认我的授权和积分预算后再生成，能剪辑就完成剪辑和检查。如果链接打不开，请告诉我，不要假装已经读取。
```

[直接读取 SKILL.md](https://raw.githubusercontent.com/ainooo9/claude-skills/master/flow-product-video/SKILL.md) · [在 GitHub 查看](./SKILL.md)

若 AI 无法联网，下载上面的 SKILL.md 作为附件，并把第一句改成“请读取我上传的 SKILL.md”。只在本次对话里使用无需安装。支持本地技能的客户端可以将整个 `flow-product-video` 目录放进自己的技能目录。

## 接下来可以这样说

- **先看脚本**　“这是黑色折叠手机支架。拍办公室午休看视频的场景，英文字幕。只给分镜和提示词，不花积分。”
- **修改镜头**　“只修第 3.5 至 5.5 秒。手指不能穿过线，之前插好的 HDMI 要一直在。保持音乐和其他镜头不变。”
- **本地剪辑**　“用我给的 9 段视频和混音，在新目录导出 15 秒 MP4。报告准确帧数、检查图和待复查的镜头。”

## 能力与条件

| 想做的事 | 需要什么 |
|---|---|
| 商品分析、分镜、首尾帧设计和提示词 | 能完整读取 Markdown 的 AI 和商品信息 |
| 在线生成新镜头 | 你自己的 Google Flow 登录、可用额度、授权和能操作网页的 AI |
| 导出本地视频 | 已有视频素材、读写与执行权限、Python 3.9+、支持 libass / libx264 / AAC 的 FFmpeg |

技能文件包含可选的离线剪辑程序，不含账号、密钥和商品素材。运行代码前请先检查内容。脚本可拼接、叠字和检测黑帧或冻结，手部穿模、产品失真和接线状态仍需逐帧复查。
