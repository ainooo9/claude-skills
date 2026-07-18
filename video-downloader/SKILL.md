---
name: video-downloader
description: Download videos from YouTube, Douyin, and other platforms at highest available quality. Use when the user asks to download, save, or grab videos. Supports YouTube (up to 4K), Douyin/TikTok (up to 1080p), and other platforms.
---

# Video Downloader (YouTube + Douyin/TikTok + more)

Download videos from YouTube, Douyin, and other platforms at the **highest available quality**. Three methods below — pick based on platform.

**For YouTube:** Default to Method 2 (CDP cookies + yt-dlp → 4K). Only fall back to Method 1 (y2down.cc) if CDP/cookies are unavailable.

**For Douyin/TikTok:** Use Method 3 (Page API → 1080p).

## Method 1: y2down.cc (YouTube Fallback — No Cookies Required, Max 1080p)

This method uses y2down.cc through Playwright browser automation. No authentication needed.

### Step 0: Determine the highest available quality

Before opening a browser, probe the API top-down: 4K → 1440p → 1080p → 720p. **Stop at the first successful response.**

```
Qualities to try (in order): 4k, 1440, 1080, 720
```

For each quality `Q`:
```bash
curl -s --connect-timeout 5 "https://p.savenow.to/api/v2/download?format=Q&url=<ENCODED_URL>&apikey=dfcb6d76f2f6a9894gjkege8a4ab232222"
```

**Judge the response:**
- `{"success":true,...}` → use this quality, **stop probing**
- `{"message":"Unknown format."}` → this quality doesn't exist for this video, **try next lower**
- `error code: 502` or empty → API probe failed for this quality, **try next lower**
- After 3 consecutive failures (502/empty), **abandon probing — skip to Playwright**

**If all API probes fail → open Playwright, select the highest quality the combobox offers, try it. If "Failed to fetch" pops up (click "OK"), drop down one quality and retry. Max 3 retries, then use the one that works.**

### Step 1: Open y2down.cc on the appropriate page

- If highest available is 4K → navigate to `https://y2down.cc/enwe/youtube-video-download-4k`
- If highest available is 1440p or 1080p → navigate to `https://y2down.cc/enZv/`

### Step 2: Paste URL and choose the highest available format

1. Find the textbox "Paste Your URL..." and fill it with the YouTube URL
2. Select the highest available quality from the combobox (4K > 1440p > 1080p > 720p)
3. Click "Download" button

### Step 3: Close popup

If a notification dialog appears ("Get download alerts"), click "Not now".

### Step 4: Wait for processing

After a few seconds the site starts polling the download progress. Wait for the download URL to appear in network requests.

### Step 5: Get download URL from network requests

Call `browser_network_requests` and filter for `savenow.to/api/v2/download/` to find the direct download URL (a HEAD request with 200 status).

### Step 6: Download the file

Use curl with the direct download URL:

```bash
curl -L -o "F:/Claude_Base/video-downloads/<VIDEO_TITLE>.mp4" "<DIRECT_DOWNLOAD_URL>"
```

### Step 7: Close browser

Close the Playwright browser tab when done.

## Method 2: yt-dlp + CDP Cookies (YouTube Primary — Up to 4K)

Use this method when the user wants the highest possible quality (1440p, 4K) or when Method 1 fails. Requires Playwright browser to be open on youtube.com.

### Step 1: Extract cookies via CDP

In Playwright, navigate to youtube.com, then use CDP to read ALL cookies (including HttpOnly):

```js
await page.goto('https://www.youtube.com');
const client = await page.context().newCDPSession(page);
const cookies = await client.send('Network.getAllCookies');
const ytCookies = cookies.cookies.filter(c =>
  c.domain.includes('youtube.com') || c.domain.includes('google.com')
);
```

### Step 2: Save cookies to Netscape format file

Write all cookies to a temp file `/tmp/yt_cookies.txt` in Netscape format:
```
.domain.com	TRUE	/	TRUE	EXPIRY	NAME	VALUE
```
Include ALL of: LOGIN_INFO, HSID, SSID, SID, SAPISID, APISID, __Secure-1PSID, __Secure-3PSID, SIDCC, __Secure-1PSIDCC, etc.

### Step 3: List available formats

```bash
yt-dlp -F --cookies /tmp/yt_cookies.txt --user-agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" "<URL>" | tail -10
```

### Step 4: Download best quality

```bash
yt-dlp --cookies /tmp/yt_cookies.txt --user-agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" -f "bestvideo+bestaudio/best" --merge-output-format mp4 -o "F:/Claude_Base/video-downloads/%(title)s_BEST.%(ext)s" "<URL>"
```

YouTube formats above 1080p use DASH (separate video + audio), so FFmpeg is required for merging.

---

## Method 3: Page API Extraction (Douyin / TikTok / Domestic Platforms)

For platforms where yt-dlp extractors are incomplete. **Key insight: yt-dlp often misses the highest quality** because they're nested in `bit_rate` arrays inside API responses, not in top-level `play_addr`.

### Step 1: Open video page in Playwright

Navigate to video page. Browser automatically carries session cookies.

### Step 2: Call the detail API from page context

For Douyin:
```js
const resp = await fetch(
  'https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id=<VIDEO_ID>&aid=6383'
);
const json = await resp.json();
const bitmap = json.aweme_detail.video.bit_rate;
```

### Step 3: Find highest quality

Iterate `bit_rate` array, find entries where `gear_name` matches target quality (e.g. `1080`). Get URL from `bit_rate[x].play_addr.url_list[0]` — NOT from `video.play_addr.url_list`.

### Step 4: Download from CDN

```bash
curl -L -o "F:/Claude_Base/video-downloads/<title>.mp4" "<CDN_URL>"
```

### Test case: Douyin 1080p

- yt-dlp listed max 720p
- Page API had 1080p (1080×1440, 722MB) in `bit_rate[0]`
- This pattern applies to any platform with nested quality tiers in API

## Output Location

All downloads go to: `F:\\Claude_Base\\video-downloads\\`

## Current Downloads

| 文件 | 大小 | 来源 | 画质 |
|------|------|------|------|
| The Most Hands-Off 192K Business 1080p to 4K.mp4 | 1.1GB | YouTube | 4K |
| 回春丹_1080p.mp4 | 722MB | 抖音 | 1080p |
| 寻找卢本伟.mp4 | 166MB | B站 | 1080p |

## Quality Reference (from highest to lowest)

| Quality | Format | When to use |
|---------|--------|-------------|
| WEBM (4K) | webm | 2160p Ultra HD — only if source has it |
| MP4 (1440p) | mp4 | 2K — highest for most modern uploads |
| MP4 (1080p) | mp4 | Full HD |
| MP4 (720p) | mp4 | HD |
| MP3 | mp3 | Audio only |

**Always use the highest quality available for each video.** For YouTube use Method 2 (CDP cookies + yt-dlp), for Douyin/TikTok use Method 3 (Page API). No need to ask the user — just get the best available.

## How the User Triggers This Skill

The user just needs to send a video link. No special command needed. Examples:

- "下载 https://youtube.com/watch?v=xxx"
- "https://v.douyin.com/xxx 下这个"
- "/video-downloader https://bilibili.com/video/xxx"

Or they can paste a link and say "下载". The skill detects video URLs and picks the right method automatically.

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| yt-dlp: "Sign in to confirm you're not a bot" | No cookies / Chrome encryption too new | Use Method 1 (Playwright + y2down.cc) |
| yt-dlp: "Failed to decrypt with DPAPI" | Chrome encryption incompatible | Use Method 1 |
| Douyin: yt-dlp shows low max quality | Extractor misses bit_rate array | Use Method 3 (Page API) |
| y2down.cc: ads popup | Normal | Close the popup tab, click "Not now" on notification |
| y2down.cc: "Download in progress" stuck | Server side slow | Wait up to 30s, then check network requests for direct URL |
