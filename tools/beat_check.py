#!/usr/bin/env python3
"""Suggest nearby audio transients for video cuts. Python 3.9+ and local FFmpeg.

python3 beat_check.py audio.wav --fps 30 --cuts 1.5 3.5 5 7.5 --out beats.json
python3 beat_check.py clip.mp4 --fps 30000/1001 --window-ms 150
python3 beat_check.py selftest

Only inspect local audio you may use. Times are seconds from the start of
the first decoded audio track. No audio leaves the process or is saved.
Speech, clicks and noise can trigger peaks. Verify recommendations by ear.
"""
import argparse
from array import array
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys
import tempfile
import wave

RATE = 12000
HOP = 60  # 5 ms
LIMIT = 600
FORMATS = {'mp4':'mov', 'mov':'mov', 'm4v':'mov', 'm4a':'mov', 'wav':'wav',
           'mp3':'mp3', 'aac':'aac', 'ogg':'ogg', 'opus':'ogg', 'flac':'flac',
           'webm':'matroska', 'mkv':'matroska', 'aiff':'aiff', 'aif':'aiff'}


def decode(path):
    fmt = FORMATS.get(path.suffix[1:].lower())
    if not fmt or not path.is_file():
        raise ValueError('Use a supported local audio/video file')
    ff = os.environ.get('FFMPEG') or shutil.which('ffmpeg')
    if not ff:
        raise ValueError('FFmpeg required via PATH or FFMPEG')
    cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-xerror',
           '-protocol_whitelist', 'file', '-f', fmt, '-i', str(path.resolve()),
           '-map', '0:a:0', '-vn', '-t', str(LIMIT+1), '-ac', '1', '-ar', str(RATE),
           '-c:a', 'pcm_s16le', '-f', 's16le', 'pipe:1']
    data = subprocess.run(cmd, capture_output=True, timeout=180)
    if data.returncode or not data.stdout:
        raise ValueError('Missing audio track, unsupported codec or unreadable input')
    if len(data.stdout) > 2*RATE*LIMIT:
        raise ValueError('Select a clip of at most 600 seconds')
    pcm = array('h', data.stdout)
    if sys.byteorder == 'big':
        pcm.byteswap()
    return pcm


def candidates(pcm):
    # Track positive log-energy changes in three broad frequency bands.
    # Normalize with the recent noise floor to avoid counting sustained sound.
    low = broad = 0.0
    previous = [0.0]*3
    flux = []
    for index in range(0, len(pcm), HOP):
        bass = mid = high = 0.0
        block = pcm[index:index+HOP]
        for sample in block:
            low += .09*(sample-low)
            broad += .62*(sample-broad)
            bass += low*low
            mid += (broad-low)**2
            high += (sample-broad)**2
        levels = [math.log1p(power/(len(block)*625)) for power in (bass,mid,high)]
        flux.append(sum(max(a-b, 0) for a,b in zip(levels,previous)))
        previous = levels
    # Compare each smoothed peak to a local median and estimate the attack
    # from the strongest raw change directly beside the peak.
    smooth = [v + .5*(flux[i-1] if i else 0) + .5*(flux[i+1] if i+1<len(flux) else 0)
              for i,v in enumerate(flux)]
    floor = max(1.5, .09*max(smooth, default=0))
    peaks = []
    for i, score in enumerate(smooth):
        if score < floor or score < max(smooth[max(0,i-14):i+15]):
            continue
        baseline = median(smooth[max(0,i-20):i+21])
        if score < floor + 2*baseline:
            continue
        hit = max(range(max(0,i-1), min(len(flux),i+2)), key=flux.__getitem__)
        if not peaks or hit-peaks[-1][0] >= 15:
            peaks.append((hit,score-baseline))
        elif score-baseline > peaks[-1][1]:
            peaks[-1] = (hit,score-baseline)
    return [(index*HOP, weight) for index,weight in peaks]


def analyze(path, cuts=(), fps=Fraction(30), window_ms=300):
    if not 1 <= fps <= 240 or not 0 <= window_ms <= 5000:
        raise ValueError('FPS must be 1..240 and window 0..5000 ms')
    if any(not math.isfinite(x) or x<0 for x in cuts):
        raise ValueError('Cuts must be finite nonnegative seconds')
    pcm = decode(path)
    duration = len(pcm)/RATE
    if any(x>duration for x in cuts):
        raise ValueError('Cut exceeds the decoded audio duration')
    peaks = candidates(pcm)
    best = max((weight for _,weight in peaks), default=1.0)
    last_frame = max(0, math.ceil(len(pcm)*fps/RATE)-1)
    hits, checks = [], []
    for sample, weight in peaks:
        frame = min(last_frame, int(sample*fps/RATE + Fraction(1,2)))
        hits.append({'seconds':sample/RATE, 'strength':round(weight/best, 4),
                     'frame':frame, 'frame_seconds':round(float(frame/fps), 6)})
    for cut in cuts:
        closest = min(hits, key=lambda p: (abs(p['seconds']-cut), -p['strength']), default=None)
        delta = (closest['seconds']-cut)*1000 if closest else None
        match = closest is not None and abs(delta) <= window_ms + 1e-8
        checks.append({'cut_seconds':cut, 'candidate_seconds':closest['seconds'] if match else None,
                       'delta_ms':round(delta, 3) if match else None,
                       'recommended_frame':closest['frame'] if match else None,
                       'recommended_seconds':closest['frame_seconds'] if match else None})
    return {'duration_seconds':round(duration, 6), 'fps':str(fps), 'window_ms':window_ms,
            'notice':'瞬态候选仅供试听。帧号从 0 开始。偏差为候选时间减剪点时间，正值表示后移。空值表示窗口内无匹配。',
            'candidates':hits, 'cuts':checks}


def selftest():
    def check(ok):
        if not ok:
            raise ValueError('Transient selftest failed')

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'pulse.wav'
        for tests in ([], [0.2, 0.83, 1.42]):
            samples = array('h',[0]) * (2*RATE)
            for t in tests:
                samples[round(t*RATE)] = 22000  # isolated one-sample test impulse
            if sys.byteorder == 'big':
                samples.byteswap()
            with wave.open(str(path), 'wb') as wav:
                wav.setparams((1,2,RATE,0,'NONE','not compressed'))
                wav.writeframes(samples.tobytes())
            report = analyze(path, [.24, .8, 1.43, 1.9], window_ms=50)
            check(len(report['candidates'])==len(tests))
            if tests:
                check([r['recommended_frame'] for r in report['cuts']] == [6,25,43,None])
                check([r['delta_ms'] for r in report['cuts']] == [-40.,30.,-10.,None])
            else:
                check(all(r['recommended_frame'] is None for r in report['cuts']))
        for cut in [-1., 2.1, float('nan')]:
            try:
                analyze(path, [cut])
            except ValueError:
                continue
            check(False)
    print('PASS non-musical impulses, silence, frame rounding, signed offsets, missing matches and invalid cuts')


def main():
    if sys.argv[1:] in (['selftest'], ['--selftest']):
        selftest()
        return
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('media', type=Path)
    cli.add_argument('--cuts', type=float, nargs='+', default=[], help='cut positions in seconds')
    cli.add_argument('--fps', type=Fraction, default=Fraction(30), help='frame rate, e.g. 30 or 30000/1001')
    cli.add_argument('--window-ms', type=int, default=300)
    cli.add_argument('--out', type=Path, help='new JSON file, defaults to stdout')
    args = cli.parse_args()
    report = analyze(args.media.expanduser(), args.cuts, args.fps, args.window_ms)
    result = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.out is None:
        print(result, end='')
    else:
        dest = args.out.expanduser()
        if dest.suffix.lower() != '.json':
            raise ValueError('Output file must end in .json')
        with dest.open('x', encoding='utf-8') as out:
            out.write(result)
        print(dest)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, OverflowError, ZeroDivisionError, subprocess.SubprocessError) as err:
        sys.exit(f'未完成 {err}')
