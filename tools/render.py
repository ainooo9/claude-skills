"""Offline 9:16 editor. Python 3.9+, FFmpeg with libass, libx264 and AAC."""
import argparse, datetime, hashlib, json, math, os, re, shutil, subprocess, sys, unicodedata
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
    if opt.expect_frames is not None:
        require(opt.expect_frames > 0, '--expect-frames must be a positive integer')
        require(all(isinstance(s,dict) and type(s.get('frames')) is int and s['frames'] > 0
                    for s in shots), 'Every shot needs a positive integer frame count')
        planned = sum(s['frames'] for s in shots)
        require(planned == opt.expect_frames,
                f'Expected {opt.expect_frames} frames at 30 fps, plan.json specifies {planned}')
    if opt.require_audio:
        require(job.get('audio'), '--require-audio needs a non-silent mix file in plan.json (audio)')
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
    actual = count(data)
    require(actual==total, f'Output frame count mismatch: expected {total}, decoded {actual}')
    audio_status = 'missing'
    if job.get('audio') is not None:
        # Verify the actual encoded track. A signal check cannot rate volume or musical timing.
        pcm,_ = run(['-i','review.mp4','-map','0:a:0','-ar','48000','-ac','2',
                     '-af',f'atrim=end_sample={total*1600}','-f','s16le','pipe:1'])
        require(len(pcm)==total*6400, 'Decoded audio does not cover the full timeline')
        audio_status = 'silent' if pcm.count(b'\0') == len(pcm) else 'non_silent'
    step = max(1,math.ceil(total/30))
    cols = min(6,math.ceil(total/step))
    run(['-i','review.mp4','-vf',f"select='not(mod(n,{step}))',scale=180:320,tile={cols}x{math.ceil(total/step/cols)}:padding=2",'-frames:v','1','-q:v','2','overview.jpg'])
    alerts = [line for line in log.splitlines() if 'black_start:' in line or 'freeze_start:' in line]
    digest = hashlib.sha256()
    with (out/'review.mp4').open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):
            digest.update(chunk)
    report = dict(frames=actual,seconds=actual/30,sha256=digest.hexdigest(),alerts=alerts,
                  audio_status=audio_status,visual_review='required')
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(out, total, 'frames. Visual review required.')
    require(not opt.require_audio or audio_status == 'non_silent',
            f'--require-audio failed: decoded audio is {audio_status}. Check the mix in plan.json.')
    require(not alerts,'Black/freeze alerts in report.json. Inspect before delivery.')

if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('project',type=Path)
    cli.add_argument('--ffmpeg',default=os.environ.get('FFMPEG') or 'ffmpeg',
                     help='FFmpeg executable (default: FFMPEG environment variable, then PATH)')
    cli.add_argument('--expect-frames',type=int,help='Require this exact frame count (450 for 15 s)')
    cli.add_argument('--require-audio',action='store_true',help='Reject missing or silent output audio')
    opt = cli.parse_args()
    try:
        root = opt.project.resolve()
        require(root in (root/'plan.json').resolve().parents and (root/'plan.json').is_file(), 'Missing or invalid plan.json')
        out = root/datetime.datetime.now().strftime('render-%Y%m%d-%H%M%S-%f')
        require(shutil.which(opt.ffmpeg),'FFmpeg not found. Set --ffmpeg or FFMPEG to its executable.')
        ff = str(Path(shutil.which(opt.ffmpeg)).resolve())
        out.mkdir()
        main()
    except (ValueError,TypeError,KeyError,IndexError,OSError,OverflowError) as exc:
        sys.exit('Stopped: '+str(exc))
