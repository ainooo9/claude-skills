#!/usr/bin/env python3
"""Build a self-contained, four-stop scrolling story or tour (Python 3.9+).

python3 motion_tools.py doctor
python3 motion_tools.py build demo --mode tour
python3 motion_tools.py build tour --video visit.mp4 --title '一段走访' --labels 入口 大厅 窗台 展区
python3 motion_tools.py optimize visit.mp4 short.mp4
python3 motion_tools.py selftest

Video input is optional. Provide local footage you have permission to use.
MP4 exports are silent and optimized for seeking. Existing outputs are refused.
"""
import argparse
import os
from html import escape
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from string import Template


PAGE = Template("""<!doctype html>
<html lang="zh-Hans">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>$title</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f6f4ec;color:#173432;font:16px/1.55 system-ui,sans-serif}
a{color:inherit;text-underline-offset:5px}
a:focus-visible{outline:3px solid #bd561e;outline-offset:4px}
header,footer,nav{display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap}
header,footer{padding:1.4rem 5vw}
header b,small,nav{font-size:.82rem;letter-spacing:.12em}
main{display:grid;grid-template-columns:56% 44%;align-items:start}
figure{margin:0;display:grid;background:#133a38;color:#e0ffcd;overflow:hidden;position:relative}
svg,video{display:block;width:100%;height:100%;object-fit:contain;max-height:100vh}
figcaption{position:absolute;top:1rem;left:1rem;background:#133a38ea;padding:.35rem .7rem;border-radius:5px;font-size:.85rem}
article{padding:6vw 5vw;overflow-wrap:anywhere}
section{padding:2rem 0;border-top:1px solid #9eaca0}
h1,h2{line-height:1.16;margin:.6em 0;letter-spacing:-.045em}
h1{font-size:clamp(2rem,4.4vw,5.4rem);margin-top:0}
h2{font-size:clamp(1.55rem,3vw,3.25rem)}
i{height:2px;display:block;background:#aa6438;width:25%}
nav a{padding:10px 6px;text-decoration:none;border-bottom:3px solid transparent}
nav a[aria-current]{border-color:#aa6438}
footer{border-top:1px solid #9eaca0}
.scrub figure{position:sticky;top:0;height:100vh;height:100svh}
.scrub section{min-height:74vh;display:flex;align-items:flex-start;flex-direction:column;justify-content:center}
.scrub section:last-child{min-height:90vh}
.scrub figcaption{pointer-events:none}
@media(max-width:760px){
main{display:block}
header,footer{gap:.5rem}
.scrub figure{height:45vh;height:45svh;z-index:1}
.scrub section{min-height:60vh;scroll-margin-top:46vh}
article{padding:2rem 6vw}
figcaption{top:.5rem;left:.5rem;font-size:.72rem}
}
</style>
<header id="top"><b>$kind &nbsp; / &nbsp; 04</b><nav aria-label="段落">$nav</nav>
<a href="#end">跳至末尾 ↓</a></header>
<main>
<figure>$media<figcaption id="label">$notice</figcaption></figure>
<article><h1>$title</h1>$sections</article>
</main>
<footer id="end"><strong>$end</strong><a href="#top">回到开头 ↑</a></footer>
<script>
const root = document.documentElement;
const links = [...document.querySelectorAll('nav a')];
const parts = [...document.querySelectorAll('section')];
const view = document.querySelector('figure');
const film = document.querySelector('video');
const demo = document.querySelector('#planes');
const note = document.querySelector('#label');
const original = note.textContent;
const small = matchMedia('(max-width:760px)');
const calm = matchMedia('(prefers-reduced-motion:reduce), (max-height:480px)');
let queued = false, target = 0, broken = false;
function seek(){
  if (film && !film.seeking && !film.error && root.classList.contains('scrub')
      && Number.isFinite(film.duration) && Math.abs(film.currentTime-target) > .016)
    film.currentTime = target;
}
function render(){
  queued = false;
  const active = !broken && !calm.matches;
  root.classList.toggle('scrub',active);
  if(film) film.controls = !active;
  const top = small.matches && active ? view.clientHeight : 0;
  const mid = (innerHeight + top)/2;
  const stops = parts.map(el => {
    const box = el.getBoundingClientRect();
    return box.top + Math.min(box.height/2,(innerHeight-top)*.46);
  });
  const clamp = x => Math.max(0,Math.min(1,x));
  let pos = 0;
  for(let n=1;n<stops.length;n++) pos += clamp((mid-stops[n-1])/(stops[n]-stops[n-1]));
  if(scrollY+innerHeight>=document.documentElement.scrollHeight-1) pos=3;
  const k = Math.round(pos);
  links.forEach((a,j) => j===k ? a.setAttribute('aria-current','step') : a.removeAttribute('aria-current'));
  if(!active){note.textContent=broken?'视频不可用，可继续阅读':original;return}
  note.textContent = original+'   /   0'+(k+1);
  if(demo){
    const t = pos/3;
    [...demo.children].forEach((piece,n) => {
      const s = $transform;
      piece.setAttribute('transform',s);
    });
  }
  if(film && Number.isFinite(film.duration)){
    target = Math.max(0,film.duration-.04)*pos/3;
    seek();
  }
}
function refresh(){ if(!queued){queued=true;requestAnimationFrame(render)} }
if(film){
  function fallback(){broken=true;refresh()}
  film.addEventListener('loadedmetadata',refresh);
  film.addEventListener('seeked',seek);
  film.addEventListener('error',fallback);
  if(film.error) fallback();
  calm.addEventListener('change',()=>{film.pause();refresh()});
}
calm.addEventListener('change',refresh);
['scroll','resize','pageshow','load'].forEach(event=>addEventListener(event,refresh,{passive:true}));
render();
</script>
</html>
""")

# Schematic placeholders drawn directly in SVG. No external fonts, assets or requests.
FRAME = """<svg viewBox="0 0 600 610" role="img" aria-label="概念示意">
<circle cx="300" cy="305" r="247" fill="none" stroke="#47746e" stroke-dasharray="2 8"/>
<g id="planes">{}</g></svg>"""
COLORS = ("#577e79", "#8abcd0", "#eb9d6c", "#d7f6b6")


def drawing(tour):
    if tour:
        shapes = [f'<rect x="{65+i*55}" y="{60+i*53}" width="{470-i*110}" '
                  f'height="{490-i*106}" stroke="{c}" stroke-width="9" rx="8" fill="none"/>'
                  for i, c in enumerate(COLORS)]
    else:
        shapes = [f'<path d="M100 {y}l200 -90 200 90 -200 90Z" fill="{COLORS[i]}" '
                  'stroke="#133a38" stroke-width="4"/>'
                  for i, y in enumerate((395, 335, 275, 215))]
    return FRAME.format("".join(shapes))


def media_tool():
    return shutil.which(os.environ.get('FFMPEG') or 'ffmpeg')


def encoder():
    tool = media_tool()
    if not tool:
        return False
    result = subprocess.run([tool, '-hide_banner', '-encoders'], capture_output=True, timeout=10)
    return result.returncode == 0 and b'libx264' in result.stdout.split()


def ffmpeg(*args):
    tool = media_tool()
    if not tool:
        raise ValueError('FFmpeg is required for video processing')
    subprocess.run([tool, '-hide_banner', '-v', 'error', '-xerror', '-nostdin', '-n',
                    *map(str, args)], check=True, timeout=600)


def optimize(src, dest):
    if not src.is_file() or src.suffix.lower() not in ('.mov', '.mp4', '.webm', '.mkv', '.m4v'):
        raise ValueError('Expected a local MOV, MP4, M4V, WebM or MKV video')
    if dest.suffix.lower() != '.mp4':
        raise ValueError('Output must end in .mp4')
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    if not encoder():
        raise ValueError('Install FFmpeg with libx264 for video export')
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        temp = Path(folder) / 'output.mp4'
        ffmpeg('-protocol_whitelist', 'file', '-format_whitelist',
               'mov,mp4,m4a,3gp,3g2,mj2,matroska,webm', '-i', src.resolve(),
               '-map', '0:v:0', '-an', '-map_metadata', '-1', '-map_chapters', '-1',
               '-vf', "scale='min(1440,iw)':'min(1080,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
               '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-g', '10',
               '-threads', '2', '-movflags', '+faststart', temp.resolve())
        ffmpeg('-i', temp.resolve(), '-map', '0:v:0', '-abort_on', 'empty_output', '-f', 'null', '-')
        with dest.open('xb') as out, temp.open('rb') as data:
            shutil.copyfileobj(data, out)


def build(out, mode='story', title=None, labels=None, video=None):
    tour = mode == 'tour'
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    title = title or ('空间导览' if tour else '滚动故事')
    labels = labels or (['第一站', '第二站', '第三站', '第四站'] if video
                        else ['出发', '靠近', '穿过', '抵达'] if tour
                        else ['观察轮廓', '展开层次', '查看细节', '复原结构'])
    if len(labels) != 4 or any(not x.strip() for x in [title, *labels]):
        raise ValueError('Provide a title and four nonempty labels')
    nav, sections = '', ''
    for i, caption in enumerate(labels, 1):
        nav += f'<a href="#s{i}">0{i}</a>'
        href = f'#s{i+1}' if i < 4 else '#top'
        action = '下一段 ↓' if i < 4 else '回到开头 ↑'
        sections += (f'<section id="s{i}"><small>0{i} / 04</small><h2>{escape(caption)}</h2>'
                     f'<a href="{href}">{action}</a></section>')
    media = ('<video preload="metadata" muted playsinline controls src="clip.mp4" '
             'poster="poster.jpg">请在支持 MP4 的浏览器中播放</video>' if video else drawing(tour))
    timeline = ('"translate(300 305) scale("+(1+t*1.6)+") translate(-300 -305)"' if tour
                else '"translate(0 "+((1.5-n)*59*Math.sin(t*Math.PI))+")"')
    html = PAGE.substitute(title=escape(title), kind='TOUR' if tour else 'STORY', nav=nav, media=media,
                           sections=sections, transform=timeline, notice='视频导览' if video else '交互示意',
                           end='已到末段' if video else '概念样机 · 待替换实景素材')
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        stage = Path(folder)
        if video:
            optimize(video, stage/'clip.mp4')
            ffmpeg('-i', (stage/'clip.mp4').resolve(), '-frames:v', '1', '-q:v', '3',
                   '-update', '1', (stage/'poster.jpg').resolve())
            if not (stage/'poster.jpg').stat().st_size:
                raise ValueError('Missing video poster')
        (stage/'index.html').write_text(html, encoding='utf-8')
        out.mkdir()
        for item in stage.iterdir():
            item.rename(out / item.name)
    return out/'index.html'


def selftest():
    def verify(value, why):
        if not value:
            raise ValueError('selftest failed - '+why)

    def reject(action):
        try:
            action()
        except (ValueError, FileExistsError):
            return
        raise ValueError('Unexpected acceptance of invalid input')

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for mode in ('tour', 'story'):
            page = build(root / mode, mode, '<b>标题</b>', ['A&B', 'x', 'y', 'z'])
            markup = page.read_text(encoding='utf-8')
            verify('&lt;b&gt;标题&lt;/b&gt;' in markup and 'A&amp;B' in markup, 'escaping')
            verify(markup.count('<section ') == 4 and '<svg ' in markup, 'four stops')
            reject(lambda: build(root / mode))
            verify(page.read_text(encoding='utf-8') == markup, 'overwrite protection')
        reject(lambda: build(root/'bad', labels=['', 'x', 'y', 'z']))
        reject(lambda: build(root/'bad', video=root/'absent.mp4'))
        verify(not (root/'bad').exists(), 'failed builds')
        print('PASS story, tour, HTML escaping, invalid input, overwrite protection')
        if not encoder():
            print('SKIP video test (needs FFmpeg with libx264)')
            return
        source = root/'test.mp4'
        ffmpeg('-f', 'lavfi', '-i', 'testsrc2=size=320x180:rate=15:duration=1',
               '-c:v', 'libx264', source.resolve())
        reject(lambda: optimize(source, source))
        reject(lambda: optimize(source, root/'wrong.webm'))
        folder = root/'video test'
        page = build(folder, 'tour', video=source)
        verify('<video ' in page.read_text(encoding='utf-8'), 'video')
        verify((folder/'poster.jpg').read_bytes().startswith(b'\xff\xd8'), 'JPEG')
        print('PASS H.264 conversion, decoding, poster, video tour, invalid destination')


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = cli.add_subparsers(dest='command', required=True)
    commands.add_parser('doctor', help='show optional video support')
    commands.add_parser('selftest', help='test locally with temporary, synthetic inputs')
    site = commands.add_parser('build', help='create an offline site in a new directory')
    site.add_argument('out', type=Path, help='new directory under an existing parent')
    site.add_argument('--mode', choices=['story','tour'], default='story')
    site.add_argument('--title')
    site.add_argument('--labels', nargs=4, metavar='LABEL')
    site.add_argument('--video', type=Path, help='optional local clip, converted to silent MP4')
    video = commands.add_parser('optimize', help='write a new silent MP4 for scroll seeking')
    video.add_argument('src', type=Path)
    video.add_argument('dest', type=Path)
    args = cli.parse_args()
    try:
        if args.command == 'doctor':
            print('Python', sys.version.split()[0], '| FFmpeg', bool(media_tool()), '| libx264', encoder())
        elif args.command == 'selftest':
            selftest()
        elif args.command == 'optimize':
            optimize(args.src, args.dest)
            print(args.dest)
        else:
            print(build(args.out, args.mode, args.title, args.labels, args.video))
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        cli.error(str(err))


if __name__ == '__main__':
    main()
