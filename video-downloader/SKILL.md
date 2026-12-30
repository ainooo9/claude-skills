---
name: video-downloader
description: "下载用户有权保存的单条公开视频，列出可用清晰度、选择格式或提取授权音频。用于用户要求保存 YouTube、B 站、抖音、TikTok 等平台视频或公开直链时。能否下载取决于当前站点、链接和本机工具。"
---

# 保存单条公开视频

先确认用户提供的是有权保存的公开视频链接。优先使用平台提供的下载功能。缺少链接就请用户发单条视频地址。只做分析或查清晰度时不要下载。遇到登录、验证、访问限制或受保护内容就停止，请用户通过官方功能取得文件。不导出登录信息，不向第三方解析站转交链接。

## 直接执行

在使用者自己的机器检查 `yt-dlp --version` 和 `ffmpeg -version`。缺依赖时说明缺少哪一项，经用户允许再按 [yt-dlp 安装说明](https://github.com/yt-dlp/yt-dlp#installation) 或 [FFmpeg 下载页](https://ffmpeg.org/download.html) 配置。无需登录分享者的账号，也不用 Flow 积分。

单独取得本文件就能使用以下命令。示例用于 Bash、zsh 或 PowerShell。将示例网址替换为实际链接，保留引号。AI 应将链接作为独立参数传入，不能直接拼进可执行的命令字符串。拒绝含账号密码的链接、内网地址、频道和播放列表。

```bash
yt-dlp --ignore-config --no-plugin-dirs --no-playlist -I 1 -F -- 'https://example.org/video.mp4'
```

选择可用格式，检查目标盘空间。下例把最高可用画质保存至当前目录下的 `downloads`，尝试封装为 MP4，输出实际路径。指定目录时换掉 `downloads`。遇到同名文件先检查已有文件或使用新目录。

```bash
yt-dlp --ignore-config --no-plugin-dirs --no-playlist -I 1 --no-overwrites --print after_move:filepath -f 'bv*+ba/b/bv' --merge-output-format mp4 --remux-video mp4 -P downloads -- 'https://example.org/video.mp4'
```

## 可选的 Python 脚本

有本地执行能力时，可在本技能目录使用 [scripts/download_video.py](https://raw.githubusercontent.com/ainooo9/claude-skills/master/video-downloader/scripts/download_video.py)。只读到本文时可按需另存脚本，检查后运行。脚本依赖 Python 3.9+、近期 yt-dlp 和 FFmpeg。Windows 可用 `py -3` 代替 `python3`。

```bash
python3 scripts/download_video.py --list-formats 'https://example.org/video.mp4'
python3 scripts/download_video.py -o downloads -q 720p -f mp4 'https://example.org/video.mp4'
```

- `-q` 默认 best，也可选 worst 或 360p、480p、720p、1080p、1440p、2160p。数字限制源视频的像素高度，不会把低清片放大。无法验证高度时指定上限会失败，先列格式再决定。
- `-f` 选择 mp4、webm 或 mkv。若编码与封装不兼容，可经用户同意换成 mkv。仅需获授权的音频时用 `-a` 输出 MP3，此时忽略视频画质和容器。
- 每次下载在目标目录下新建独立子目录。检查退出状态、实际路径和文件大小，再播放或解码检查画面及声音。交付文件位置、已验证的规格和限制。只列出格式、生成命令或产生临时文件时不得报告已下载。

没有执行工具时交付替换好链接的命令。站点支持状况可参考 [yt-dlp 站点列表](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)。无需承诺特定平台、清晰度或所有链接都可用。
