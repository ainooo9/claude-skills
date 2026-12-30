---
name: flow-product-video
description: "为实物商品制作或修改 Google Flow、Veo 和 TikTok 竖屏带货短片。根据商品图、型号或现有视频编写脚本、首尾帧和英文镜头提示词，检查真人操作与商品一致性，修复穿模、卡点剪辑并验收成片。适合要求用 Flow 出片、重做局部镜头或批量制作不同场景时使用。"
---

# 商品短视频制作

按用户请求交付分镜、可提交的提示词、局部修订或真实视频文件。可从现有工作继续。本文可以单独作为当前对话的工作说明，普通附件不会自行安装、获取账号或运行。示例均为可替换内容。

## 收到任务先做什么

- **只有这份文件，尚无任务或材料**　用一句话索取最少信息。可直接说“发一张清晰商品图或现有视频，再告诉我最想展示哪个功能。默认做一条 15 秒竖屏样片。”如用户仅要求安装、评估或测试，按相应范围操作，别开始生成。
- **要做新片**　先查看用户指定的图片、说明书、实拍、模型和授权云盘目录，记录能证实的外观、使用方向、动作、限制及卖点。已有信息不要重复问。只追问影响真实用途、画面或授权的缺口。没有指定时做一条 9:16、15 秒、30 fps 的样片，受众语言沿用需求，交付说明用用户的语言。
- **要修片**　优先读原视频和反馈截图，给出问题时间段与修法。冻结合格镜头、音轨和总时长，局部重做，再复查前后两个剪点。只有截图时仍可给重拍方案和提示词，缺原片就说明无法验证整段动作。
- **要批量**　先试最难的动作，再完成第一条。将同一产品的固定特征与不同场景分开，按已授权数量扩展。为每条分开记录镜头、版本、实际消耗和通过状态。不要把仅换字幕的副本当成不同场景。
- **执行能力**　有文字能力就能交付脚本及提示词。有图片工具时制作匹配的首尾参考图。有已授权的 Flow 网页控制能力才提交生成。有可用视频、文件工具和渲染能力时完成剪辑。缺哪项就继续完成其余可行部分，写明实际完成到哪一步。用户只要策划时不提交生成。

## 1　锁定商品和卖点

先写一句能核实的购买理由，“在〔使用场景〕，〔目标人群〕遇到〔具体阻碍〕，通过〔可见动作〕得到〔可见结果〕”。删掉未经证实的兼容性、性能、价格、认证和功效。不能由外壳推断型号。来源有冲突时并列差异，先做不依赖争议参数的部分。

给每条片建立一张连续性记录。固定主体轮廓、表面材质、颜色、刻字方向、零件数量、接口顺序、比例、左右手、演员衣着、桌面和光向。为每个镜头记录开始状态、唯一动作、结束状态、后续必须保留的变化。优先使用同款实拍或角度匹配的真实模型。推测重建的模型只作视觉参考。

## 2　把购买理由变成能拍的动作

以下为可改的默认时间表。镜头数量随商品调整。把首尾构图写成可直接制作的画面说明，同一场景的下一镜从上一镜结束状态继续。已经有用户指定脚本、音乐或时长时以其为准。

| 秒 | 帧数 | 画面要回答的问题 | 画面动作 |
|---|---:|---|---|
| 0–1.5 | 45 | 谁遇到了什么麻烦 | 真人和商品一起出现，将具体阻碍拍清楚 |
| 1.5–3.5 | 60 | 商品怎样介入 | 把关键部件对准正确位置 |
| 3.5–5 | 45 | 最重要的操作怎样完成 | 展示手部接触、沿正确方向推进、停住 |
| 5–5.5 | 15 | 是否到位 | 手移开，已完成的状态保持不变 |
| 5.5–7.5 | 60 | 功能如何生效 | 做下一步真实必要动作，没有第二步就演示细节 |
| 7.5–8.5 | 30 | 用什么作为对照 | 展示同一对象或基准画面 |
| 8.5–10.5 | 60 | 人如何实际使用 | 接回开头人物的一次连续动作 |
| 10.5–13.5 | 90 | 结果有什么用 | 给足时间看结果，模拟效果要标明 |
| 13.5–15 | 45 | 应该买什么 | 清楚展示商品名、区别型号的特征和一条购买引导 |

每镜准备一行记录。包括编号、时间、画面动作、商品前后状态、首帧、尾帧、英文提示词、字幕、音效落点和淘汰条件。仅把与该镜头有关的内容送入生成器。先静音检查能否读懂痛点、商品、功能、收益和购买对象。字幕短，避免遮挡手和商品。

## 3　准备首尾帧与 Flow 提示词

首帧和尾帧用同一演员、物体、焦距、照明和尺度。首帧留出真实运动距离，尾帧能看见动作已经完成。对准轮廓后先验证手的握点、接触方向、开口宽度和遮挡。参考图有字幕时另找干净素材。首尾都正确仍须检查中间动作。

**每次用一个通用段加一个具体动作段。** 把方括号替换成已核实的可见特征。直接提供给用户可粘贴的完整英文文本。禁止把未替换的变量提交给平台。以下是一套可调整的构图模板。

```text
One continuous 9:16 live-action product demonstration. Match the provided [product reference] exactly in shape, finish, scale, markings and part count. Use [same actor, wardrobe, environment, light and camera angle]. Start with [visible initial state]. Keep [unchanging objects and earlier connections] fixed and visible. Perform only [one physically possible action, contact surface, travel direction and stop]. End with [visible final state and what stays attached]. Hold for half a second. Keep the camera steady during contact. Preserve natural occlusion, rigid geometry and consistent hand anatomy. No cuts, extra objects, invented logos, overlay text, speech or music.
```

**完整动作示例，仅适用于已核实的双线转换器。** 不把接口、演员或商品名称带到其他品类。该例演示真人握持的具体程度。

```text
One continuous vertical 9:16 macro shot of the same silver laptop edge. The silver HDMI plug stays fully seated and motionless in the foreground. The adjacent rectangular USB-A socket starts empty. A single thumb rests on top of the rigid USB-A housing, with the supporting fingertip and cable strain relief just outside the right edge. The plug is already aligned with the socket. Thumb and housing advance as one along the socket axis. The metal tip disappears progressively behind the front rim. Stop at the housing shoulder. The thumb lifts away while both plugs remain connected. Hold the final state for half a second. Keep cable routing, markings, lighting and port spacing unchanged. No side entry, disconnect, finger passing through cable, extra plugs, cuts, captions or music.
```

对不同商品，沿用“触点、方向、终点、保持状态”这四个约束。例如拍折叠支架时，手压底座，另一只手令撑臂绕真实铰轴旋转，底座不滑动，松手后支架稳定。避免把单张产品图反复推拉当成真人使用过程。

## 4　实际生成与续做

1. 先检查目标盘空间和可写性。若有用户指定的外置盘，优先把新工程、下载和输出放在那里。原始文件只读，各版本分开。只用用户同意交给服务的参考图。
2. 在 [Google Flow](https://flow.google.com/) 中核对登录账号、模型、可用帧控制、比例、输出数和预计积分。优先竖屏、一个动作一次输出一条，原片留前后余量。按实际界面选起止帧或素材参考，只有首帧可用就把终态写入提示词。用户指定的工具不能使用时如实报告，改变生成服务前先征得同意。
3. 用户本次授权范围内才提交。对方收到文件不代表获得分享者的账号、积分或付款授权。没有授权时交付可提交的分镜包。使用接收方自己的登录状态，验证码和必要确认由账号本人完成。不在工程或交付包保存密钥、Cookie、密码。未经要求不充值、不发布、不对外发送。
4. 每次提交登记 `项目 / 镜头 / 尝试号 / 参考图 / 模型 / 预计与实际积分 / 任务标识 / 状态 / 本地文件 / 失败原因`。进度依次为 `draft → submitted → generating → downloaded → accepted`。状态不明标 `unknown`，先查作品区，避免重复扣分。失败标 `rejected`，只改失败的约束。相同问题连续出现时优先换真实素材或分层合成，在预算耗尽前停止重试。
5. 首次先做最容易穿模或变形的动作。若必须接上一镜，先做上一镜的稳定终态。预览合格后下载原片，实际解码再记录成功。禁止把排队、已写提示词或下载缩略图报告成已生成视频。

## 5　逐帧修复与节奏

| 现象 | 可操作的修法 | 检查位置 |
|---|---|---|
| 手指贯穿零件或电线 | 找到真实握点，将指腹和硬壳绑定到同一运动轨迹。重建前后遮罩，需要时收紧取景让支撑指和线根出框，保留插入可见 | 接近、接触、运动中、到位、松手逐帧检查 |
| 物体从侧边穿入、外壳漂移 | 跟踪两固定点，沿孔轴作刚体运动。进入部分只在孔沿后方逐渐被遮住，到挡肩即停。公头与开孔留真实装配间隙 | 不能靠压扁整个物体或放大手掌制造贴合 |
| 上一镜连接消失 | 用上一镜无手且已到位的清晰帧作底板。保留固定物体前景遮挡，只替换运动区域 | 比较相邻两镜的首尾帧和全段线材走向 |
| 佩戴时线断开 | 把线头固定在同一侧真实连接点，线身受重力下垂，前后遮挡随手变换 | 从拿起到戴好都不能换边、断线或增加分支 |
| 两块屏幕内容不连贯 | 同一段授权视频做四角透视贴合，第二视角按真实经过时间继续播放，清除边缘漏色。视觉中心对齐，模拟视角标明 SIMULATED VIEW | 检查屏幕边角、内容时间和变焦，禁止暗示是实测规格 |

先按正常速度看清动作方向。演示安装时确认动作是装上，手松开时物体保持到位。若只有抽出素材，可对单个镜头预处理，例如用 `ffmpeg -n -i pull.mp4 -an -vf reverse -c:v libx264 -pix_fmt yuv420p push.mp4`。重看手势、重力、屏幕内容和线缆回弹，逆放失真就重选素材，不能整片倒放。

先分辨穿模来自原素材还是后期遮罩。前者补拍、重生成或另选素材，后者局部修复。判断不清或无法逐帧观察时明确标成待复查。

用有权使用的音轨标出强拍。把功能动作完成、效果揭示和结尾商品特写放在适合的拍点。音效延迟约为“接触帧号 ÷ 帧率 × 1000 − 音效主峰前余量毫秒”。没拔线就不要有拔线声。无授权音乐时可先交静音样片，注明状态。保留必要的 AI 演示和模拟效果提示。

## 6　从计划到可复查的成片

在用户授权的位置新建项目目录，保留原素材。需要本地剪辑时按下方的格式生成 `plan.json`。每条 `file` 都是相对于项目目录的真实视频路径，`start` 是起始秒，`frames` 是以 30 fps 截取的帧数。`title`、`sub` 和 `tag` 为后期叠字，`font` 用本机有对应语言字形的字体。`audio` 为预先卡点的完整混音文件，设为 `null` 即静音且不使用源片声音。下方只展示两段的格式。15 秒样片应填完所有镜头，合计 **450 帧**，没有素材先保留待生成清单。

```json
{
  "font": "Arial",
  "audio": null,
  "shots": [
    {"file":"01.mp4","start":0.5,"frames":45,"title":"No USB-C video","sub":"on your laptop?","tag":"AI DEMO"},
    {"file":"02.mp4","start":0,"frames":60,"title":"HDMI","sub":"Video from your PC","tag":"AI DEMO"}
  ]
}
```

**本地执行**　下方附录内含完整的离线剪辑程序，无需原工程。具备本地读写与执行权限且确实要出片时，先核对程序，再将唯一的 Python 代码块原样另存为新工程中的 `render.py`，与 `plan.json` 放在同一目录。不要覆盖同名工程。使用 Python 3.9+、带 libass、libx264、AAC 的近期 FFmpeg。在工程目录执行 `python3 render.py .`，Windows 可用 `py -3 render.py .`。找不到 FFmpeg 时追加 `--ffmpeg "可执行文件完整路径"`。脚本不访问 Flow 或网络。只把经过授权的本地素材交给它。

脚本先校验时长，再将各段转成 30 fps、中心裁切至 1080 × 1920，按顺序合并并烧录字幕。重要动作偏边时提前重新取景。音效、遮罩修补、变速和屏幕合成需在剪辑前完成。新建的 `render-时间戳/` 含 `review.mp4`、`captions.ass`、`overview.jpg`、`verify.log`、`report.json`。素材较短时选用足够长的另一条或调整剪点。黑帧或冻结告警会保留结果并停止，请复核后再决定能否使用。没有可执行环境时保留时间线和剪辑指令，按实际可用工具处理。

**验收后再交付。** 重新打开导出文件，核对帧数、尺寸、时长、字幕、音频和文件哈希。缩略图只用于全局回顾。另打开完整画面和关键动作逐帧检查。必要时用下例导出 3 倍慢放，把 105 和 165 替换成实际起始帧与末帧加一。输出到新文件，保留原片。

```bash
ffmpeg -n -i review.mp4 -an -vf "trim=start_frame=105:end_frame=165,setpts=3*(PTS-STARTPTS),fps=30" -c:v libx264 -pix_fmt yuv420p slow.mp4
```

**交付口径**　给出能打开的文件、已完成的镜头、仍有问题的帧、已知积分和未核实项。用户需要完整成片时，有权限且能继续就继续执行。若条件只允许策划，给可直接复制使用的分镜、每镜提示词、首尾帧说明、字幕和节拍表，说明距离出片还缺什么。

## 附录　离线剪辑程序

```python
"""Offline 9:16 editor. Python 3.9+, FFmpeg with libass, libx264 and AAC."""
import argparse, datetime, hashlib, json, math, re, shutil, subprocess, sys, unicodedata
from pathlib import Path

def require(ok, why):
    if not ok:
        raise ValueError(why)

def run(args):
    proc = subprocess.run([ff, '-hide_banner', '-nostdin', '-nostats', '-xerror', '-n'] + args,
                          cwd=out, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    log = proc.stderr.decode('utf8', 'replace')
    require(proc.returncode == 0, log[-1800:])
    return proc.stdout, log

def source(name):
    require(isinstance(name,str) and name and not Path(name).anchor and ':' not in name, 'Use relative file paths')
    p = (root / name).resolve()
    require(root in p.parents and p.is_file(), 'Missing or outside project: ' + name)
    formats = {'mp4':'mov','mov':'mov','m4v':'mov','m4a':'mov','webm':'matroska','mkv':'matroska',
               'wav':'wav','mp3':'mp3','aac':'aac','flac':'flac','ogg':'ogg','avi':'avi','aiff':'aiff'}
    demux = formats.get(p.suffix[1:].lower())
    require(demux, 'Unsupported media type: ' + name)
    return ['-protocol_whitelist','file','-f',demux,'-threads','2','-i',str(p)]

def clean(value):
    return ' '.join(str(value or '').split()).translate(str.maketrans('{}\\\0','()/ '))

def stamp(n):
    cs = n*100//30
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def count(progress):
    return int(re.findall(rb'(?m)^frame=\s*(\d+)', progress)[-1])

def main():
    job = json.loads(Path(root/'plan.json').resolve().read_text(encoding='utf-8-sig'))
    shots = job['shots']
    require(isinstance(shots,list) and shots, 'Empty shots')
    font = clean(job.get('font') or 'Arial').replace(',', ' ')
    ass = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1080', 'PlayResY: 1920', 'WrapStyle: 2',
           'ScaledBorderAndShadow: yes', '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
           f'Style: Base,{font},75,&H00FFFFFF,&H00FFFFFF,&H55090808,&H88000000,-1,0,0,0,100,100,0,0,1,3,2,5,10,10,10,1',
           '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    args, graph, total = [], [], 0
    progress = ['-progress','pipe:1','-f','null','-']
    for i,s in enumerate(shots):
        start,n = s.get('start',0),s['frames']
        require(type(n) is int and n>0 and type(start) in (float,int) and math.isfinite(start) and start>=0, f'Bad timing in shot {i+1}')
        clip = source(s['file'])
        a = math.floor(start*30+.5)
        cut = f'setpts=PTS-STARTPTS,fps=30,trim=start_frame={a}:end_frame={a+n},setpts=PTS-STARTPTS'
        data,_ = run(clip + ['-map','0:v:0','-an','-vf',cut,'-fps_mode','passthrough'] + progress)
        require(count(data)==n, f'Shot {i+1} too short: {s["file"]} needs {n} frames at {start}s')
        args += clip
        graph.append(f'[{i}:v:0]{cut},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,format=yuv420p[v{i}]')
        for key,x,y,limit,color in [('title',510,1318,93,'DCF993'),('sub',510,1430,60,'FFFFFF'),('tag',78,160,32,'FFFFFF')]:
            t = clean(s.get(key,''))
            if not t:
                continue
            units = sum(1 if unicodedata.east_asian_width(c) in 'WF' else .58 for c in t)
            fs = min(limit,max(20,int(845/units)))
            align = 4 if key=='tag' else 5
            style = r'{\an%d\pos(%d,%d)\fs%d\1c&H%s&}' % (align,x,y,fs,color)
            ass.append(f'Dialogue: 0,{stamp(total)},{stamp(total+n)},Base,,0,0,0,,{style}{t}')
        total += n
    (out/'captions.ass').write_text('\n'.join(ass)+'\n',encoding='utf8')
    output = ['-map','[v]','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-threads','4','-r','30']
    if job.get('audio') is not None:
        sound = source(job['audio'])
        af = f'aresample=48000,atrim=end_sample={total*1600},asetpts=N/SR/TB'
        pcm,_ = run(sound+['-map','0:a:0','-af',af,'-ac','2','-f','s16le','pipe:1'])
        require(len(pcm)==total*6400, 'Audio too short for timeline')
        args += sound
        output += ['-map',f'{len(shots)}:a:0','-af',af,'-ac','2','-c:a','aac','-b:a','224k']
    labels = ''.join(f'[v{i}]' for i in range(len(shots)))
    graph.append(f'{labels}concat=n={len(shots)}:v=1:a=0,settb=1/30,setpts=N,ass=captions.ass[v]')
    run(args + ['-filter_complex_threads','3','-filter_complex',';'.join(graph)] + output + ['-movflags','+faststart','review.mp4'])
    check = ['-i','review.mp4','-vf','blackdetect=d=0.06:pix_th=0.07,freezedetect=n=-60dB:d=0.5']
    if job.get('audio') is not None:
        check += ['-af','ebur128=peak=true']
    data,log = run(check+['-fps_mode','passthrough']+progress)
    (out/'verify.log').write_text(log,encoding='utf8')
    require(count(data)==total, 'Output frame count mismatch')
    step = max(1,math.ceil(total/30))
    cols = min(6,math.ceil(total/step))
    run(['-i','review.mp4','-vf',f"select='not(mod(n,{step}))',scale=180:320,tile={cols}x{math.ceil(total/step/cols)}:padding=2",'-frames:v','1','-q:v','2','overview.jpg'])
    alerts = [line for line in log.splitlines() if 'black_start:' in line or 'freeze_start:' in line]
    digest = hashlib.sha256()
    with (out/'review.mp4').open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):
            digest.update(chunk)
    report = dict(frames=total,seconds=total/30,sha256=digest.hexdigest(),alerts=alerts,visual_review='required')
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(out, total, 'frames. Visual review required.')
    require(not alerts,'Black/freeze alerts in report.json. Inspect before delivery.')

if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('project',type=Path)
    cli.add_argument('--ffmpeg',default='ffmpeg')
    opt = cli.parse_args()
    try:
        root = opt.project.resolve()
        require(root in (root/'plan.json').resolve().parents and (root/'plan.json').is_file(), 'Missing or invalid plan.json')
        out = root/datetime.datetime.now().strftime('render-%Y%m%d-%H%M%S-%f')
        require(shutil.which(opt.ffmpeg),'FFmpeg not found. Set --ffmpeg.')
        ff = str(Path(shutil.which(opt.ffmpeg)).resolve())
        out.mkdir()
        main()
    except (ValueError,TypeError,KeyError,IndexError,OSError,OverflowError) as exc:
        sys.exit('Stopped: '+str(exc))
```
