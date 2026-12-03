# -*- coding: utf-8 -*-
"""
chan_v3 全样本验证：各级别的定义检查（含原文自查新增的几项）、级别粗细、与“线段的线段”的对照、耗时。

    python cl_verify/cl_validate_v3.py --data cl_testdata --out cl_validate_v3_out --workers 2
    python cl_verify/cl_validate_v3.py --report --out cl_validate_v3_out [--csv per_stock_v3.csv]

每只股票写一个 JSON（已存在则跳过，可断点续跑）；--report 汇总。
"""
import argparse
import glob
import json
import os
import sys
import time
import traceback
import warnings
from collections import Counter

warnings.filterwarnings('ignore')
import numpy as np        # noqa: E402
import pandas as pd       # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import chan_v3 as cv      # noqa: E402

NAMES = ['1min', '5min', '30min', 'D']


# ----------------------------------------------------------------------------- 定义检查
def check_level(lv, pts):
    """lv：一个级别；pts：它的转折点（= 次级别走势类型的端点）。返回违例计数。"""
    bad = Counter()
    P = [p.price for p in pts]
    idx = {id(p): k for k, p in enumerate(pts)}
    if [m.start for m in lv.moves] + [lv.moves[-1].end] != pts:
        bad['recursion'] += 1                                      # 组成段 ≠ 次级别走势类型
    prev = None
    for t in lv.trends:
        s, e = idx.get(id(t.move.start)), idx.get(id(t.move.end))
        if s is None or e is None:
            bad['endpoint_not_sub_point'] += 1
            continue
        seg = P[s:e + 1]
        up = P[e] > P[s]
        done = t.state != 'open'
        if t.grouped:                                              # ② 分组的段：三段或五段，终点不必是极值
            if len(t.parts) not in (3, 5):
                bad['group_size'] += 1
        elif (max(seg) if up else min(seg)) != P[e]:
            bad['end_not_extreme'] += 1                            # 一般的段终点是段内极值
        elif (min(seg) if up else max(seg)) != P[s] and not t.anchored:
            bad['start_not_extreme'] += 1                          # 起点也是，只有从定下来的背驰点出发的段例外
        if prev is not None and prev[1] != s:
            bad['not_contiguous'] += 1
        prev = (s, e, up, t.kind)
        if done and len(t.parts) < 3:
            bad['too_few_parts'] += 1                              # 分解定理二：至少三段次级别走势
        if done and not t.pivots:
            bad['completed_without_pivot'] += 1
        if any(p.upgraded for p in t.pivots) or any(cv.overlap(a, b) for a, b in zip(t.pivots, t.pivots[1:])):
            bad['upper_pivot_inside'] += 1                         # 43 课：走势类型（含进行中的）里不能有更高级别的中枢
        cs = t.centers
        if any(cv.overlap(a, b) for a, b in zip(cs, cs[1:])):
            bad['centers_overlap'] += 1                            # 合并后的中枢组之间不应再重叠
        if t.kind.endswith('趋势') and not all(cv.beyond(b, a, t.move.dir) for a, b in zip(cs, cs[1:])):
            bad['trend_centers_not_beyond'] += 1
        stop = len(lv.moves) if t.state == 'open' else e
        standard = cv.find_pivots(lv.moves, s, stop, t.move.dir)
        for p in t.pivots:
            if not t.grouped and p.parts[0].dir != -t.move.dir and not (p.first == s and not standard):
                bad['pivot_not_standard'] += 1                     # 标准分解；找不到标准中枢时才允许从第一段开始
            a, b, c = p.parts[:3]
            if not (p.zg == min(a.high, b.high, c.high) and p.zd == max(a.low, b.low, c.low) and p.zd <= p.zg):
                bad['pivot_zgzd'] += 1
            if not all(m.low <= p.zg and m.high >= p.zd for m in p.parts):
                bad['pivot_part_not_touching'] += 1
            if not (p.dd <= p.zd <= p.zg <= p.gg):
                bad['pivot_order'] += 1
            last_inside = p.zd <= p.parts[-1].end.price <= p.zg
            if p.left == last_inside:
                bad['pivot_leave'] += 1
            if not (s <= p.first and p.first + len(p.parts) <= (len(lv.moves) if t.state == 'open' else e)):
                bad['pivot_outside_trend'] += 1
    return bad


def check_segments(strokes, segments):
    """线段的基本性质（77、78 课）：首尾相接、方向交替、每段笔数为奇数且至少三笔、两端是段内极值（标准化后）。
    最后一段还在走，不检查笔数。"""
    bad = Counter()
    idx = {(p.i, p.top): k for k, p in enumerate(strokes)}
    pos = [idx.get((p.i, p.top)) for p in segments]
    if None in pos:
        bad['seg_endpoint_not_stroke'] += 1
        return bad
    P = [p.price for p in strokes]
    for n, (a, b) in enumerate(zip(pos, pos[1:])):
        up = P[b] > P[a]
        if n and up == (P[pos[n]] > P[pos[n - 1]]):
            bad['seg_not_alternating'] += 1
        if (b - a) % 2 == 0 or (b - a < 3 and n < len(pos) - 2):
            bad['seg_strokes'] += 1
        seg = P[a:b + 1]
        if (max(seg), min(seg)) != ((P[b], P[a]) if up else (P[a], P[b])):
            bad['seg_endpoint_not_extreme'] += 1
    return bad


def endpoint_keys(points_list):
    return set((p.i, p.top) for p in points_list[1:-1])          # 去掉首尾（首点是起算点，尾点未确认）


def overlap(a, b):
    A, B = endpoint_keys(a), endpoint_keys(b)
    return {'a': len(A), 'b': len(B), 'common': len(A & B)}


# ----------------------------------------------------------------------------- 单只股票
def kline_ladder(df):
    sys.path.insert(0, HERE)
    from resample_lv import resample
    out = {}
    for rule in ('5min', '30min', 'D'):
        b = resample(df, rule)
        mb = cv.merge_bars(b['high'].tolist(), b['low'].tolist())
        st = cv.build_strokes(mb, b['trade_time'].astype(str).tolist())
        sg = cv.upper_points(st, cv.segment_can_end, cv.segment_ends)
        out[rule] = [len(b), max(len(st) - 1, 0), max(len(sg) - 1, 0)]
    return out


def one(args):
    path, out_dir, with_kline = args
    code = os.path.basename(path).split('.csv')[0]
    dst = os.path.join(out_dir, code + '.json')
    if os.path.exists(dst):
        return code, 'skip'
    r = {'code': code}
    try:
        df = pd.read_csv(path)
        df = df[['trade_time', 'open', 'close', 'low', 'high']].dropna()
        df = df.drop_duplicates('trade_time').sort_values('trade_time').reset_index(drop=True)
        r['bars'] = len(df)
        t0 = time.time()
        res = cv.analyze(df)
        r['t_analyze'] = round(time.time() - t0, 3)
        # 旧阶梯：线段规则反复套用（线段 → 线段的线段 → 第三层）
        seg2 = cv.upper_points(res.segments, cv.segment_can_end, cv.segment_ends)
        seg3 = cv.upper_points(seg2, cv.segment_can_end, cv.segment_ends)
        r['strokes'], r['segments'] = len(res.strokes) - 1, len(res.segments) - 1
        r['seg_bad'] = dict(check_segments(res.strokes, res.segments))
        r['segseg'], r['segseg2'] = len(seg2) - 1, len(seg3) - 1
        r['levels'] = {}
        pts = res.segments                                         # 最低级别由线段构成
        lv_points = {}
        for lv in res.levels:
            st = Counter(t.state for t in lv.trends)
            done = [t for t in lv.trends if t.state != 'open']
            kinds = Counter(t.kind for t in done)
            thirds = [cv.third_point(p, lv.moves) for p in lv.pivots]
            finals = [cv.third_point(p, lv.moves, final=True) for p in lv.pivots]
            r['levels'][lv.name] = {
                'moves': len(lv.moves), 'trends': len(lv.trends), 'completed': st['confirmed'] + st['ended'],
                'open': st['open'], 'pivots': len(lv.pivots), 'kinds': dict(kinds),
                'parts_median': float(np.median([len(t.parts) for t in lv.trends])),
                'pivots_per_trend': dict(Counter(len(t.pivots) for t in done)),
                'centers_per_trend': dict(Counter(len(t.centers) for t in done)),
                'upgraded': sum(p.upgraded for p in lv.pivots),
                'tail': int(lv.tail is not None),
                'grouped': dict(Counter(len(t.parts) for t in done if t.grouped)),
                'anchored': sum(1 for t in done if t.anchored),
                'not_extreme': sum(1 for t in done if t.move.low < min(t.move.start.price, t.move.end.price)
                                   or t.move.high > max(t.move.start.price, t.move.end.price)),
                'same_dir': sum(1 for a, b in zip(lv.trends, lv.trends[1:]) if a.move.dir == b.move.dir),
                'same_trend': sum(1 for a, b in zip(lv.trends, lv.trends[1:]) if a.kind.endswith('趋势') and a.kind == b.kind),
                'third': sum(x is not None for x in thirds), 'third_final': sum(x is not None for x in finals),
                'bad': dict(check_level(lv, pts)),
            }
            pts = [lv.trends[0].move.start] + [t.move.end for t in lv.trends]
            lv_points[lv.name] = pts
            pts = pts + ([lv.tail] if lv.tail is not None else [])   # 进行中那段之后越过起点的价格，上一级别也要看到
        r['vs'] = {}
        for name, ref in (('1min', seg2), ('5min', seg3)):
            if name in lv_points:
                r['vs'][name] = overlap(lv_points[name], ref)
        if with_kline:
            r['kline'] = kline_ladder(df)
        r['ok'] = True
    except Exception:
        r['ok'] = False
        r['error'] = traceback.format_exc()[-2000:]
    with open(dst + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False)
    os.replace(dst + '.tmp', dst)
    return code, 'ok' if r['ok'] else 'error'


# ----------------------------------------------------------------------------- 汇总
def report(out_dir, csv=''):
    R = [json.load(open(f, encoding='utf-8')) for f in sorted(glob.glob(os.path.join(out_dir, '*.json')))]
    bad_runs = [r['code'] for r in R if not r.get('ok')]
    R = [r for r in R if r.get('ok')]
    print('# chan_v3 全样本验证')
    print(f'样本 {len(R)} 只（出错 {len(bad_runs)} 只{": " + ",".join(bad_runs) if bad_runs else ""}）；'
          f'每只 1 分钟K线中位数 {int(np.median([r["bars"] for r in R]))} 根，合计 {sum(r["bars"] for r in R):,} 根')
    t = [r['t_analyze'] for r in R]
    print(f'耗时（笔、线段 + 4 个级别）：中位 {np.median(t):.2f}s，P95 {np.percentile(t, 95):.2f}s，最大 {max(t):.2f}s')

    print('\n## 线段检查（违例数，全部样本合计）')
    sb = Counter()
    for r in R:
        sb.update(r.get('seg_bad', {}))
    for k in ('seg_endpoint_not_stroke', 'seg_not_alternating', 'seg_strokes', 'seg_endpoint_not_extreme'):
        print(f'- {k}: {sb[k]}')
    print(f'- 检查对象：线段 {sum(r["segments"] for r in R)} 段')

    print('\n## 定义检查（违例数，全部样本合计）')
    keys = sorted({k for r in R for lv in r['levels'].values() for k in lv['bad']} |
                  {'recursion', 'not_contiguous', 'completed_without_pivot',
                   'pivot_zgzd', 'pivot_part_not_touching', 'pivot_order', 'pivot_leave', 'pivot_outside_trend',
                   'pivot_not_standard', 'centers_overlap', 'trend_centers_not_beyond', 'upper_pivot_inside',
                   'too_few_parts', 'group_size', 'end_not_extreme', 'start_not_extreme'})
    print('| 检查 | ' + ' | '.join(NAMES) + ' |')
    print('|---|' + '---|' * len(NAMES))
    for k in keys:
        print(f'| {k} | ' + ' | '.join(str(sum(r['levels'].get(n, {}).get('bad', {}).get(k, 0) for r in R)) for n in NAMES) + ' |')
    tot = {n: (sum(r['levels'].get(n, {}).get('trends', 0) for r in R), sum(r['levels'].get(n, {}).get('pivots', 0) for r in R)) for n in NAMES}
    print('| 检查对象：走势类型 / 中枢 | ' + ' | '.join(f'{a} / {b}' for a, b in tot.values()) + ' |')

    print('\n## 级别粗细（每只股票中位数）')
    med = lambda f: float(np.median([f(r) for r in R]))
    print('| | 1min | 5min | 30min | D |')
    print('|---|---|---|---|---|')
    print('| v3 组成段（次级别走势） | ' + ' | '.join(f'{med(lambda r: r["levels"].get(n, {}).get("moves", 0)):.0f}' for n in NAMES) + ' |')
    print('| v3 走势类型 | ' + ' | '.join(f'{med(lambda r: r["levels"].get(n, {}).get("trends", 0)):.1f}' for n in NAMES) + ' |')
    print('| v3 中枢 | ' + ' | '.join(f'{med(lambda r: r["levels"].get(n, {}).get("pivots", 0)):.1f}' for n in NAMES) + ' |')
    print('| v3 走势类型含次级别走势（中位数） | ' + ' | '.join(
        f'{med(lambda r: r["levels"].get(n, {}).get("parts_median", 0)):.0f}' for n in NAMES) + ' |')
    print(f'| 对照：线段 / 线段的线段 / 第三层（1 分钟图，笔 {med(lambda r: r["strokes"]):.0f}） | {med(lambda r: r["segments"]):.0f} '
          f'| {med(lambda r: r["segseg"]):.0f} | {med(lambda r: r["segseg2"]):.0f} | — |')
    if all('kline' in r for r in R):
        print(f'| K线周期图 笔数（1分/5分/30分/日线图） | {med(lambda r: r["strokes"]):.0f} | {med(lambda r: r["kline"]["5min"][1]):.0f} '
              f'| {med(lambda r: r["kline"]["30min"][1]):.0f} | {med(lambda r: r["kline"]["D"][1]):.0f} |')
        print(f'| K线周期图 线段数（1分/5分/30分/日线图） | {med(lambda r: r["segments"]):.0f} | {med(lambda r: r["kline"]["5min"][2]):.0f} '
              f'| {med(lambda r: r["kline"]["30min"][2]):.0f} | {med(lambda r: r["kline"]["D"][2]):.0f} |')
    have = {n: sum(1 for r in R if n in r['levels']) for n in NAMES}
    print('有该级别的股票数：', have)
    print('进行中那段之后价格已越过它的起点（上一级别补上这个点）的股票数：',
          {n: sum(r['levels'].get(n, {}).get('tail', 0) for r in R) for n in NAMES})

    print('\n## 走势类型的分类（已完成的，全部样本）')
    for n in NAMES:
        k = Counter()
        for r in R:
            k.update(r['levels'].get(n, {}).get('kinds', {}))
        tot_n = sum(k.values())
        if tot_n:
            g = Counter()
            for r in R:
                g.update({int(a): b for a, b in r['levels'].get(n, {}).get('grouped', {}).items()})
            ne = sum(r['levels'].get(n, {}).get('not_extreme', 0) for r in R)
            sd = sum(r['levels'].get(n, {}).get('same_dir', 0) for r in R)
            an = sum(r['levels'].get(n, {}).get('anchored', 0) for r in R)
            st = sum(r['levels'].get(n, {}).get('same_trend', 0) for r in R)
            print(f'{n}: ' + '，'.join(f'{a} {b}（{100 * b / tot_n:.1f}%）' for a, b in k.most_common()))
            ng = sum(g.values())
            print(f'    从定下来的背驰点出发（anchored）的 {an} 段（{100 * an / tot_n:.1f}%）；'
                  f'极值前只有一段、按 f+g+h 分组（grouped）的 {ng} 段（{100 * ng / tot_n:.1f}%，'
                  + '，'.join(f'{a} 段次级别走势的 {g[a]}' for a in sorted(g)) + f'）；'
                  f'两端不全是段内极值的 {ne} 段（{100 * ne / tot_n:.1f}%）；'
                  f'与前一段价格同向的 {sd} 处，其中前后都是同向趋势的 {st} 处')
    for field, title in (('pivots_per_trend', '每个走势类型含几个中枢（已完成的）'),
                         ('centers_per_trend', '每个走势类型含几个中枢组（重叠的中枢并成一组，已完成的）')):
        print(f'\n## {title}')
        for n in NAMES:
            k = Counter()
            for r in R:
                k.update({int(a): b for a, b in r['levels'].get(n, {}).get(field, {}).items()})
            tot_n = sum(k.values())
            if tot_n:
                print(f'{n}: ' + '，'.join(f'{a}个 {100 * k[a] / tot_n:.1f}%' for a in sorted(k)[:6]) + (f'，更多 {100 * sum(k[a] for a in sorted(k)[6:]) / tot_n:.1f}%' if len(k) > 6 else ''))

    print('\n## 中枢延伸到 9 段以上（已构成高一级别中枢，33 课）、第三类买卖点')
    for n in NAMES:
        piv = sum(r['levels'].get(n, {}).get('pivots', 0) for r in R)
        if piv:
            up = sum(r['levels'].get(n, {}).get('upgraded', 0) for r in R)
            th = sum(r['levels'].get(n, {}).get('third', 0) for r in R)
            tf = sum(r['levels'].get(n, {}).get('third_final', 0) for r in R)
            print(f'{n}: 中枢 {piv}，9 段以上 {up}（{100 * up / piv:.1f}%）；第三类买卖点 {th}，其中回试段已走完的 {tf}')

    print('\n## 与旧阶梯的端点重合（不含首尾端点）')
    for n, nm in (('1min', '线段的线段'), ('5min', '第三层')):
        a = sum(r['vs'].get(n, {}).get('a', 0) for r in R)
        b = sum(r['vs'].get(n, {}).get('b', 0) for r in R)
        c = sum(r['vs'].get(n, {}).get('common', 0) for r in R)
        if a and b:
            print(f'{n} 走势类型端点 {a}，{nm}端点 {b}，重合 {c}：占走势类型端点 {100 * c / a:.1f}%，占{nm}端点 {100 * c / b:.1f}%')
    if csv:
        rows = []
        for r in R:
            row = {k: r[k] for k in ('code', 'bars', 't_analyze', 'strokes', 'segments', 'segseg', 'segseg2')}
            for n in NAMES:
                lv = r['levels'].get(n, {})
                row[f'{n}_trends'] = lv.get('trends', 0)
                row[f'{n}_pivots'] = lv.get('pivots', 0)
                row[f'{n}_violations'] = sum(lv.get('bad', {}).values()) if lv else 0
            for rule in ('5min', '30min', 'D'):
                if 'kline' in r:
                    row[f'kline_{rule}_strokes'], row[f'kline_{rule}_segments'] = r['kline'][rule][1:]
            rows.append(row)
        pd.DataFrame(rows).to_csv(csv, index=False, encoding='utf-8-sig')
        print('\n每只股票明细 ->', csv)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='cl_testdata')
    ap.add_argument('--out', default='cl_validate_v3_out')
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--no-kline', action='store_true', help='不算各周期K线图的笔/线段（省时间）')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--csv', default='')
    a = ap.parse_args()
    if a.report:
        report(a.out, a.csv)
        sys.exit(0)
    os.makedirs(a.out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.data, '*.csv.gz')) + glob.glob(os.path.join(a.data, '[0-9]*.csv')))
    if a.limit:
        files = files[:a.limit]
    jobs = [(f, a.out, not a.no_kline) for f in files]
    t0 = time.time()
    if a.workers > 1:
        from multiprocessing import Pool
        with Pool(a.workers) as pool:
            for k, (code, st) in enumerate(pool.imap_unordered(one, jobs), 1):
                print(f'[{k}/{len(jobs)}] {code} {st} {time.time() - t0:.0f}s', flush=True)
    else:
        for k, j in enumerate(jobs, 1):
            code, st = one(j)
            print(f'[{k}/{len(jobs)}] {code} {st} {time.time() - t0:.0f}s', flush=True)
