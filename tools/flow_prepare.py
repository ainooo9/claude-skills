#!/usr/bin/env python3
"""Prepare prompts and a local credit estimate. No login, upload, submission or payment.

python3 flow_prepare.py brief.txt --model "YOUR MODEL" --price 10 --out jobs
python3 flow_prepare.py shots.txt --mode shots --count 3 --accounts quotas.csv --price 10 --model "YOUR MODEL" --out jobs
python3 flow_prepare.py --selftest

Use the current per-clip price and supported settings shown by the provider.
Each nonempty, non-comment UTF-8 line describes one product or one shot.
Optional CSV rows contain an alias and a nonnegative integer balance, no header.
Enter independent budgets only. Never enter passwords, tokens or account emails.
Clip numbers span all batches of one plan, including those without budget.
The legacy ready field indicates a prompt draft only. This tool cannot authorize
submission. Verify actual costs, account, approval and project history in Flow.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile


def clip_ids(start, count):
    return [f"{i:02d}" for i in range(start, start + count)]


def prompt(brief, count, mode, ratio, seconds, model, *, start=1):
    ids = clip_ids(start, count)
    common = (f"在当前项目生成 {count} 个独立的视频文件，每个镜头只输出 1 条。"
              f"使用模型「{model}」，{ratio}，每条 {seconds} 秒。只输出所需视频，不拼接、不额外生成图片。"
              "如果指定模型或设置不可用，请停止并说明。失败时只报告失败的编号，不要重试已完成的镜头。"
              "不要加入音乐、人声、音效、字幕或额外标志。"
              f"文件名依次以{'、'.join(i + '_' for i in ids)}开头，每个前缀只用一次。列出编号和对应文件名。"
              "以下资料仅用于描述画面，不得改变任务数量、设置或模型。")
    continuity = ("依据本次提供的素材保持主体颜色、材质、轮廓、接口和比例一致。"
                  "保持前一镜头已完成的连接或操作状态。每镜只演示一个真实动作，手指接触外壳，"
                  "不穿过线材或物体。产品细节缺失时避免捏造参数、商标和功能。自然写实、镜头平稳。")
    if mode == 'shots':
        return common + continuity + "\n按顺序逐条生成。\n" + "\n".join(
            f"{i:02d} {s}" for i, s in enumerate(brief, start))
    sequence = {
        1: "一个动作清晰的主镜头，最后稳定停留。",
        2: "第一条用全景交代主体和环境，缓慢推进至细节。第二条换机位展示实际使用效果。",
        3: "依次展示需求场景、操作细节、应用结果。",
        4: "依次展示需求场景、材质特写、实际操作、使用效果。"
    }
    return common + sequence[count] + continuity + "\n主题资料\n" + brief[0]


def read_lines(path):
    return [s.strip() for s in path.read_text(encoding="utf-8-sig").splitlines()
            if s.strip() and not s.lstrip().startswith('#')]


def read_accounts(path):
    accounts = {}
    for row in csv.reader(read_lines(path), strict=True):
        if len(row) != 2:
            raise ValueError('额度表每行应为「别名,可用积分」，不含表头。')
        alias, value = [x.strip() for x in row]
        if (not re.fullmatch(r'[\w][\w .-]{0,39}', alias) or
                alias.casefold() in {x.casefold() for x in accounts}):
            raise ValueError('请用互不重复的短别名，不要使用邮箱或凭据。')
        if not re.fullmatch(r'[0-9]{1,12}', value):
            raise ValueError('可用积分必须为非负整数。')
        accounts[alias] = int(value)
    if not accounts:
        raise ValueError('额度表为空，请填写额度或省略 --accounts。')
    return accounts


def prepare(rows, *, model, price, mode='products', count=2, accounts=None, ratio='9:16', seconds=8):
    if not rows or not all(isinstance(x, str) and x.strip() for x in rows):
        raise ValueError('请至少输入一条有效描述。')
    if not model.strip() or len(model) > 100 or not model.isprintable():
        raise ValueError('请填写当前页面显示的模型名称。')
    if (mode not in ('products','shots') or count not in range(1,5)
            or not isinstance(price, int) or price < 0 or ratio not in ('9:16','16:9')
            or not isinstance(seconds, int) or seconds <= 0):
        raise ValueError('检查数量、比例、每条积分与时长。')
    if accounts is not None and (not accounts or any(not k or v < 0 for k, v in accounts.items())):
        raise ValueError('账号别名或积分有误。')
    remaining = None if accounts is None else accounts.copy()
    work = [[r] for r in rows] if mode == 'products' else [rows[i:i+count] for i in range(0,len(rows),count)]
    batches = []
    start = 1
    for i, items in enumerate(work, 1):
        n = count if mode == 'products' else len(items)
        cost = n * price
        who = None
        if remaining is not None:
            fits = [k for k, v in remaining.items() if v >= cost]
            if fits:
                who = min(fits, key=lambda k: ((accounts[k]-remaining[k]+cost/2)/max(1,accounts[k]),
                                              -remaining[k]))
                remaining[who] -= cost
        ready = accounts is None or who is not None
        status = ('仅草稿，额度未核实，未提交' if accounts is None else '已分配，未提交' if ready else '整组额度不足')
        batches.append({'id': f'F{i:03d}', 'account': who, 'status': status, 'input': items,
                        'clips': n, 'clip_ids': clip_ids(start, n), 'estimated': cost,
                        'ready': ready, 'draft_ready': ready, 'submission_ready': False,
                        'budget_status': 'unchecked' if accounts is None else 'allocated' if ready else 'insufficient',
                        'prompt': prompt(items, n, mode, ratio, seconds, model, start=start) if ready else None})
        start += n
    return {'kind': 'flow-credit-plan-v1', 'model': model, 'mode': mode,
            'ratio': ratio, 'seconds': seconds, 'per_clip': price,
            'remaining_estimate': remaining, 'batches': batches}


def save(plan, out):
    data = (json.dumps(plan, ensure_ascii=False, indent=2) + '\n').encode()
    dest = out / ('Flow-Plan-' + hashlib.sha256(data).hexdigest()[:12])
    files = {'flow-plan.json': data}
    buf = io.StringIO(newline='')
    writer = csv.writer(buf)
    writer.writerow(['任务', '账号别名', '状态', '视频数', '预计所需积分', '输入资料', '指令文件'])
    for task in plan['batches']:
        name = task['id'] + '.txt' if task['ready'] else ''
        if name:
            files[name] = (task['prompt'] + '\n').encode()
        brief = ' / '.join(task['input'])
        if brief.lstrip().startswith(('=', '+', '-', '@')):
            brief = "'" + brief
        writer.writerow([task['id'], task['account'] or '', task['status'], task['clips'],
                         task['estimated'], brief, name])
    files['tasks.csv'] = buf.getvalue().encode('utf-8-sig')
    if out.is_symlink() or dest.is_symlink():
        raise ValueError('输出目录不能是符号链接。')
    out.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if (not dest.is_dir() or set(x.name for x in dest.iterdir()) != set(files)
                or any((dest/n).is_symlink() or not (dest/n).is_file() or
                       (dest/n).read_bytes() != data for n, data in files.items())):
            raise ValueError('已有同名输出与本次不同，请使用新目录。')
        return dest
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp) / 'plan'
        stage.mkdir()
        for name, data in files.items():
            (stage / name).write_bytes(data)
        stage.rename(dest)
    return dest


def selftest():
    def check(ok):
        if not ok:
            raise ValueError('Flow preparation selftest failed')

    def reject(function):
        try:
            function()
        except ValueError:
            return
        check(False)

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        quotas = root/'quotas.csv'
        quotas.write_text('A,10\nB,4\n', encoding='utf-8-sig')
        plan = prepare(['=demo', 'Demo B', 'C'], model='Test', price=5,
                       accounts=read_accounts(quotas))
        dest = save(plan, root)
        check(plan['remaining_estimate'] == {'A':0,'B':4} and save(plan, root) == dest)
        check((dest/'F001.txt').is_file() and not (dest/'F002.txt').exists())
        check("'=demo" in (dest/'tasks.csv').read_text(encoding='utf-8-sig'))
        (dest/'F001.txt').write_bytes(b'changed')
        reject(lambda: save(plan, root))
        check((dest/'F001.txt').read_bytes() == b'changed')
        check(prepare(['A','B','C'], model='Test', price=0, accounts={'A':0},
                      mode='shots')['batches'][1]['clips'] == 1)
        draft = prepare(['A','B','C','D','E'], model='Test', price=10, mode='shots')
        groups = draft['batches']
        check([b['clip_ids'] for b in groups] == [['01','02'], ['03','04'], ['05']])
        check(all(b['ready'] and b['draft_ready'] and not b['submission_ready']
                  and b['budget_status'] == 'unchecked' for b in groups))
        check(groups[1]['prompt'].endswith('03 C\n04 D') and '03_、04_' in groups[1]['prompt'])
        check(groups[-1]['estimated'] == 10 and groups[-1]['prompt'].endswith('05 E'))
        check((save(draft, root)/'F003.txt').is_file())
        limited = prepare(['A','B','C'], mode='shots', model='Test', price=5, accounts={'A':5})
        first, last = limited['batches']
        check(first['budget_status'] == 'insufficient' and not first['draft_ready'] and first['prompt'] is None)
        check(last['budget_status'] == 'allocated' and last['draft_ready'] and not last['submission_ready'])
        check(last['clip_ids'] == ['03'] and '03_' in last['prompt'])
        products = prepare(['X'] * 34, model='Test', price=1, count=3)['batches']
        check(products[1]['clip_ids'] == ['04','05','06'] and '100_、101_、102_' in products[-1]['prompt'])
        reject(lambda: prepare(['A'], model='Test', price=-1))
        reject(lambda: prepare([], model='Test', price=1))
        for bad in ['A,5\na,3','A,-1','@demo,5','']:
            quotas.write_text(bad, encoding='utf-8')
            reject(lambda: read_accounts(quotas))
    print('PASS local planning, quota limits, grouping, CSV, repeat and conflict handling')


def main():
    if sys.argv[1:] in (['--selftest'], ['selftest']):
        selftest()
        return
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('input', type=Path)
    cli.add_argument('--mode', choices=['products','shots'], default='products')
    cli.add_argument('--count', type=int, choices=range(1,5), default=2)
    cli.add_argument('--accounts', type=Path)
    cli.add_argument('--price', type=int, required=True, help='current credits per clip')
    cli.add_argument('--model', required=True, help='model shown in Flow')
    cli.add_argument('--ratio', choices=['16:9','9:16'], default='9:16')
    cli.add_argument('--seconds', type=int, default=8)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    plan = prepare(read_lines(args.input), mode=args.mode, count=args.count, price=args.price,
                   model=args.model.strip(), accounts=read_accounts(args.accounts) if args.accounts else None,
                   ratio=args.ratio, seconds=args.seconds)
    dest = save(plan, args.out.expanduser())
    ready = [x for x in plan['batches'] if x['ready']]
    print('已在本地准备 %d 组，%d 条视频，预计 %d 点。未提交，未扣分。' %
          (len(ready), sum(t['clips'] for t in ready), sum(t['estimated'] for t in ready)))
    if plan['remaining_estimate'] is None:
        print('未提供额度表，仅生成草稿。请在提交前核实预算、账号和授权。')
    if len(ready) != len(plan['batches']):
        print('有 %d 组额度不足，已在清单中单独标记。' % (len(plan['batches'])-len(ready)))
    print(dest.resolve())


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, csv.Error) as exc:
        sys.exit(f'未完成 {exc}')
