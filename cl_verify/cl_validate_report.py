# -*- coding: utf-8 -*-
"""
汇总 cl_validate.py / cl_repaint.py 的结果。

    python cl_verify/cl_validate_report.py --val cl_verify/cl_validate_out --repaint cl_verify/cl_repaint_out --csv cl_verify/per_stock.csv
"""
import argparse
import glob
import json
import os

import numpy as np
import pandas as pd


def load_dir(d):
    rows = {}
    for f in glob.glob(os.path.join(d, '*.json')):
        r = json.load(open(f, encoding='utf-8'))
        if r.get('ok'):
            rows[r['code']] = r
    return rows


def rate(a, b):
    return f'{a}/{b} = {100.0 * a / b:.2f}%' if b else f'{a}/0'


def definition_table(rows, eng, codes):
    S = lambda k: int(sum(rows[c][eng].get(k) or 0 for c in codes))
    out = []
    out.append(('笔 数量', S('bi_n')))
    out.append(('笔 非交替', S('bi_not_alternating')))
    out.append(('笔 间隔<4', S('bi_gap_lt4')))
    out.append(('笔 终点不是极值', rate(S('bi_end_not_extreme'), S('bi_n'))))
    out.append(('笔 起点不是极值', rate(S('bi_start_not_extreme'), S('bi_n'))))
    for lv, nm in ((0, '线段'), (1, '线段的线段'), (2, '第三层')):
        p = f'L{lv}_'
        n = S(p + 'n')
        out.append((f'{nm} 数量（已完成）', n))
        out.append((f'{nm} 端点不是段内极值', rate(S(p + 'endpoint_not_extreme_vs_sub'), n)))
        out.append((f'{nm} 提前结束', rate(S(p + 'premature_end'), S(p + 'premature_n'))))
        out.append((f'{nm} 少于3笔/段', S(p + 'lt3_sub')))
        out.append((f'{nm} 首尾不相接', S(p + 'discontinuity')))
        out.append((f'{nm}中枢 数量', S(p + 'pivots')))
        out.append((f'{nm}中枢 把离开段算进组成段', S(p + 'pivot_core_uses_leave')))
        out.append((f'{nm}中枢 DD/GG 与组成段不符', S(p + 'pivot_ddgg_mismatch')))
    return out


def level_table(rows, codes, eng):
    """各级别（按名称）每只股票的段数/中枢数中位数"""
    res = {}
    for c in codes:
        m = rows[c][eng]
        if eng == 'new':      # LEVEL_BASE='bi'：1min=笔，5min=线段(L0)，30min=L1，D=L2
            segs = [m['bi_n'], m.get('L0_n', 0), m.get('L1_n', 0), m.get('L2_n', 0)]
            pivs = [m.get('bi_pivots') or 0, m.get('L0_pivots', 0), m.get('L1_pivots', 0), m.get('L2_pivots', 0)]
        else:
            segs = [m.get('L0_n', 0), m.get('L1_n', 0), m.get('L2_n', 0), m.get('L3_n', 0)]
            pivs = [m.get('L0_pivots', 0), m.get('L1_pivots', 0), m.get('L2_pivots', 0), np.nan]
        res[c] = segs + pivs
    df = pd.DataFrame(res, index=['seg_1min', 'seg_5min', 'seg_30min', 'seg_D',
                                  'piv_1min', 'piv_5min', 'piv_30min', 'piv_D']).T
    return df


def chanpy_table(rows, codes, engines):
    out = []
    for fxc in ('strict', 'loss'):
        key = 'chanpy_' + fxc
        cs = [c for c in codes if key in rows[c]]
        if not cs:
            continue
        for lvl, nm in (('bi', '笔'), ('seg', '线段'), ('segseg', '线段的线段')):
            ref = sum(rows[c][key][lvl + '_n'] for c in cs)
            for e in engines:
                if f'{e}_{lvl}_hit' not in rows[cs[0]][key]:
                    continue
                hit = sum(rows[c][key][f'{e}_{lvl}_hit'] for c in cs)
                mine = sum(rows[c][key][f'{e}_{lvl}_n'] for c in cs)
                out.append((fxc, nm, e, ref, mine, hit, hit / max(ref, 1), hit / max(mine, 1)))
        ne = sum(rows[c][key]['seg_nonextreme'] for c in cs); ck = sum(rows[c][key]['seg_checked'] for c in cs)
        ne2 = sum(rows[c][key]['segseg_nonextreme'] for c in cs); ck2 = sum(rows[c][key]['segseg_checked'] for c in cs)
        out.append((fxc, 'chan.py 自身线段端点不是极值', '', ck, '', ne, ne / max(ck, 1), None))
        out.append((fxc, 'chan.py 自身线段的线段端点不是极值', '', ck2, '', ne2, ne2 / max(ck2, 1), None))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--val', required=True)
    ap.add_argument('--val-old', default='')
    ap.add_argument('--repaint', default='')
    ap.add_argument('--csv', default='')
    a = ap.parse_args()
    new = load_dir(a.val)
    old = load_dir(a.val_old) if a.val_old else {}
    rows = {c: dict(new[c]) for c in new}
    for c, r in old.items():
        if c in rows and 'old' in r:
            rows[c]['old'] = r['old']
            for fxc in ('strict', 'loss'):          # 旧引擎那次运行里的 chan.py 对照结果
                k = 'chanpy_' + fxc
                if k in r and k in rows[c]:
                    rows[c][k].update({x: v for x, v in r[k].items() if x.startswith('old_')})
    all_codes = sorted(rows)
    both = sorted(c for c in rows if 'old' in rows[c] and 'new' in rows[c])
    print(f'# 样本：新引擎 {len(all_codes)} 只；新旧同时跑的 {len(both)} 只')
    bars = [rows[c]['bars'] for c in all_codes]
    print(f'每只 1 分钟K线 {int(np.median(bars))} 根（中位数），合计 {sum(bars):,} 根')

    print('\n## 定义检查（新旧同一批股票）')
    tn = definition_table(rows, 'new', both) if both else []
    to = definition_table(rows, 'old', both) if both else []
    for (k, v1), (_, v2) in zip(to, tn):
        print(f'| {k} | {v1} | {v2} |')
    print('\n## 定义检查（新引擎，全部样本）')
    for k, v in definition_table(rows, 'new', all_codes):
        print(f'| {k} | {v} |')

    print('\n## 各级别粗细（每只股票中位数）')
    ln = level_table(rows, all_codes, 'new')
    print('新引擎(全部):', ln.median().round(1).to_dict())
    if both:
        lo_ = level_table(rows, both, 'old'); ln2 = level_table(rows, both, 'new')
        print('旧引擎(同批):', lo_.median().round(1).to_dict())
        print('新引擎(同批):', ln2.median().round(1).to_dict())

    print('\n## 与 chan.py 对照（端点重合：召回=重合/chan.py端点，精度=重合/本引擎端点）')
    for r in chanpy_table(rows, all_codes, ['new']):
        print('全部 |', ' | '.join(f'{x:.1%}' if isinstance(x, float) else str(x) for x in r))
    if both:
        for r in chanpy_table(rows, both, ['new', 'old']):
            print('同批 |', ' | '.join(f'{x:.1%}' if isinstance(x, float) else str(x) for x in r))

    print('\n## 耗时（秒/只，96000 根）')
    tr = [rows[c]['new']['t_run4'] for c in all_codes]
    print(f'新引擎 make_fenxing+4级 buy_sell：中位 {np.median(tr):.2f}，P95 {np.percentile(tr, 95):.2f}，最大 {max(tr):.2f}')
    if both:
        to_ = [rows[c]['old']['t_audit'] for c in both]
        tn_ = [rows[c]['new']['t_audit'] for c in both]
        print(f'旧引擎 4级（已用快速分型）：中位 {np.median(to_):.1f}；新引擎同口径 {np.median(tn_):.2f}')

    if a.repaint:
        print('\n## 重绘测试')
        R = [json.load(open(f)) for f in glob.glob(os.path.join(a.repaint, '*.json'))]
        for e in ('old', 'new'):
            rr = [r for r in R if r['engine'] == e]
            if not rr:
                continue
            for n in ('1min', '5min', '30min'):
                tot = sum(r['stat'][n][0] for r in rr); kept = sum(r['stat'][n][1] for r in rr)
                lt = sum(r['last'][n][0] for r in rr); lk = sum(r['last'][n][1] for r in rr)
                print(f'{e} {n}: 近10日已完成端点保留 {rate(kept, tot)}；最新一个保留 {rate(lk, lt)}  ({len(rr)} 只)')

    if a.csv:
        recs = []
        for c in all_codes:
            r = {'code': c, 'bars': rows[c]['bars']}
            for e in ('new', 'old'):
                if e in rows[c]:
                    for k, v in rows[c][e].items():
                        r[f'{e}_{k}'] = v
            for fxc in ('strict', 'loss'):
                for k, v in rows[c].get('chanpy_' + fxc, {}).items():
                    r[f'chanpy_{fxc}_{k}'] = v
            recs.append(r)
        pd.DataFrame(recs).to_csv(a.csv, index=False, encoding='utf-8-sig')
        print('\n每只股票明细 ->', a.csv)
