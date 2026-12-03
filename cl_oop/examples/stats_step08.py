# -*- coding: utf-8 -*-
"""
Step 8 的真实数据统计：一、二、三类买卖点（和盘整背驰点）在多只股票、多个周期上的表现。

    python examples/stats_step08.py                                    # cl_testdata 里全部股票，1 / 5 / 30 分钟
    python examples/stats_step08.py --codes 300418.SZ --freqs 5min
    python examples/stats_step08.py --out docs/data/step08_stats.csv --points docs/data/step08_points.csv

每只股票每个周期一行（--out），每个成立过的点一行（--points），打印各周期的合计与比例。统计的内容：
    · 规模：每类出现了多少、成立过多少、失效（按原因）、撤销多少；
    · 结局：第一类、盘整背驰点用 Step 7 的结局（回到中枢 L24 第13段 / 扩张 L29 第5段 / 延伸 L43 第6段 / 反向）；
      第二类按 L86 第21段（下一段次级别越不越过 H1）；第三类按 L21 第4段（其后的中枢新生还是扩张）；
    · 第二类的依据（一买 'b1' / 小转大 'small'，L53 第7段）与位置（L21 第6–7段、L101 第8、10段）；
    · 第三类：第一个中枢与之后的（L79 第14段）、回试在 GG 之外与进了震荡区间（L30 答疑7）各自的结局；L79 第12段的 follow；
    · 确认时刻：点位到成立隔了多少根K线（lag），成立时的收盘价比点位差了多少（cost，按买卖方向，正 = 更差）；
    · 成立之后 H 根K线的涨跌（按买卖方向，正 = 对了；只是参考，不是回测：没有成本、没有出场规则），与同一张图上
      随便哪根K线买（卖）的基准比较；
    · 与专题 1（topics/two_pivot_trend.py）对照：第三类买卖点应当一致（都是 Step 5 的 ThirdPoint）；一买一卖、二买二卖的口径不同。
"""
import argparse
import os
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop import ChanAnalyzer  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler  # noqa: E402

KINDS = ('B1', 'S1', 'B2', 'S2', 'B3', 'S3', 'PB', 'PS')
REASONS = ('denied', 'broken', 'returned', 'basis', 'revised')
OC1 = ('returned', 'expanded_gg', 'expanded_zone', 'expanded_through', 'extended', 'reversed')
H = 240                                                    # 成立之后看多少根K线


def run(df, freq, with_topic=False):
    an = ChanAnalyzer(freq=freq)
    tr = None
    if with_topic:
        from chanlun_oop.topics.two_pivot_trend import TrendTracker
        tr = TrendTracker(an)
    t0 = time.time()
    an.feed_dataframe(df)
    return an, tr, time.time() - t0


def point_rows(an, code, freq):
    """每个成立过的点：时刻、成本、成立之后 H 根K线的涨跌（按买卖方向），以及同一张图上的基准（随便哪根K线同方向进场）。"""
    close = [b.close for b in an.raw_bars]
    n = len(close)
    bn, bup, bsum = base_rates(an)
    up, mean = (bup / bn, bsum / bn) if bn else (0.5, 0.0)
    out = []
    for p in an.bsps:
        if not p.was_ended:
            continue
        e = p.ended_at
        cost = p.side * (close[e] - p.price) / p.price if p.price else 0.0
        fwd = p.side * (close[e + H] - close[e]) / close[e] if e + H < n and close[e] else None
        info = p.info
        out.append({
            'code': code, 'freq': freq, 'index': p.index, 'kind': p.kind.value, 'cls': p.kind.cls, 'side': p.side,
            'price': p.price, 'time': str(p.time), 'point_at': p.point_at, 'first_at': p.first_at, 'ended_at': e,
            'confirmed_at': p.confirmed_at, 'closed_at': p.closed_at, 'status': p.status.value, 'reason': p.reason,
            'outcome': p.outcome, 'final': p.final, 'moved': p.moved, 'lag': p.lag, 'cost': cost, 'fwd': fwd,
            'pivot': p.pivot.index, 'basis': info.get('basis'), 'position': info.get('position'),
            'order': info.get('order'), 'beyond': info.get('beyond'), 'follow': info.get('follow'),
            'grade': info.get('grade'), 'layers': ','.join(str(x) for x in info.get('layers', [])) or None,
            'base_hit': up if p.side > 0 else 1.0 - up, 'base_ret': p.side * mean,
        })
    return out


def base_rates(an):
    """基准：随便哪根K线买入，H 根K线之后涨的比例与平均涨幅。"""
    close = [b.close for b in an.raw_bars]
    r = [(close[i + H] - close[i]) / close[i] for i in range(len(close) - H) if close[i]]
    if not r:
        return 0, 0, 0.0
    return len(r), sum(1 for x in r if x > 0), sum(r)


def metrics(an, rows, tr=None):
    P = an.bsps
    row = {'segments': len(an.segments), 'pivots': len(an.pivots), 'leaves': len(an.divergences), 'points': len(P)}
    for k in KINDS:
        ps = [p for p in P if p.kind.value == k]
        row[k + '_n'] = len(ps)
        row[k + '_ended'] = sum(1 for p in ps if p.was_ended)
        row[k + '_live'] = sum(1 for p in ps if p.is_live)
        for rs in REASONS:
            row['%s_%s' % (k, rs)] = sum(1 for p in ps if p.reason == rs)
    E = [p for p in P if p.was_ended]
    for c, keys in ((1, OC1), (0, OC1), (2, ('beyond', 'within')), (3, ('new', 'expand', 'reverse'))):
        oc = Counter(p.outcome for p in E if p.kind.cls == c)
        for k in keys:
            row['c%d_%s' % (c, k)] = oc.get(k, 0)
        row['c%d_pending' % c] = oc.get(None, 0)
    # 第一类：结局里回到中枢 / 回到区间 / 穿过 算"回拉进 B"（L24 第13段）
    b2 = [p for p in E if p.kind.cls == 2]
    for basis in ('b1', 'small'):
        row['c2_%s' % basis] = sum(1 for p in b2 if p.info.get('basis') == basis)
        for k in ('beyond', 'within'):
            row['c2_%s_%s' % (basis, k)] = sum(1 for p in b2 if p.info.get('basis') == basis and p.outcome == k)
    for pos in ('third', 'inside', 'outside', 'past'):
        row['c2_pos_%s' % pos] = sum(1 for p in b2 if p.info.get('position') == pos)
        row['c2_pos_%s_beyond' % pos] = sum(1 for p in b2 if p.info.get('position') == pos and p.outcome == 'beyond')
    b3 = [p for p in E if p.kind.cls == 3]
    for tag, sel in (('o1', lambda p: p.info.get('order') == 1), ('o2', lambda p: p.info.get('order', 1) >= 2),
                     ('gg', lambda p: p.info.get('beyond')), ('in', lambda p: not p.info.get('beyond'))):
        ps = [p for p in b3 if sel(p)]
        row['c3_%s' % tag] = len(ps)
        for k in ('new', 'expand', 'reverse'):
            row['c3_%s_%s' % (tag, k)] = sum(1 for p in ps if p.outcome == k)
    for k in ('beyond', 'within'):
        row['c3_follow_%s' % k] = sum(1 for p in b3 if p.info.get('follow') == k)
    # 成立之后 H 根K线（按买卖方向）
    for c in (0, 1, 2, 3):
        f = [r['fwd'] for r in rows if r['cls'] == c and r['fwd'] is not None]
        row['c%d_fwd_n' % c] = len(f)
        row['c%d_fwd_pos' % c] = sum(1 for x in f if x > 0)
        row['c%d_fwd_sum' % c] = sum(f)
    n, pos, s = base_rates(an)
    row['base_n'], row['base_up'], row['base_sum'] = n, pos, s
    # 专题 1
    if tr is not None:
        recs = list(tr.records.values())
        mine = {(p.kind.value, p.point_at) for p in P if p.was_ended}
        allp = {(p.kind.value, p.point_at) for p in P}
        for k in ('B1', 'S1', 'B2', 'S2', 'B3', 'S3'):
            ts = [r for r in recs if r.kind == k and ('ended' in r.status_at or 'confirmed' in r.status_at)]
            row['topic_%s' % k] = len(ts)
            row['topic_%s_same' % k] = sum(1 for r in ts if (k, r.last.at) in mine)
            if k in ('B1', 'S1'):                       # 专题 1 的 c 只是离开段那一段：Step 8 里是盘整背驰点
                row['topic_%s_as_p' % k] = sum(1 for r in ts if ('PB' if k == 'B1' else 'PS', r.last.at) in allp)
    return row


def median(v):
    v = sorted(x for x in v if x is not None and x == x)
    if not v:
        return float('nan')
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--freqs', default='1min,5min,30min')
    ap.add_argument('--out', default='')
    ap.add_argument('--points', default='')
    a = ap.parse_args()
    src = LocalCsvSource()
    codes = [c for c in a.codes.split(',') if c] or src.available_codes()
    freqs = a.freqs.split(',')
    rows, pts = [], []
    for i, code in enumerate(codes, 1):
        df1 = src.get_bars(code, '1min')
        for freq in freqs:
            df = df1 if freq == '1min' else Resampler.resample(df1, freq)
            an, tr, secs = run(df, freq, with_topic=(freq == '5min'))
            pr = point_rows(an, code, freq)
            row = {'code': code, 'freq': freq, 'seconds': round(secs, 3)}
            row.update(metrics(an, pr, tr))
            rows.append(row)
            pts.extend(pr)
        print('[%d/%d] %s' % (i, len(codes), code), flush=True)
    out = pd.DataFrame(rows)
    pdf = pd.DataFrame(pts)
    for path, frame in ((a.out, out), (a.points, pdf)):
        if path:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            frame.to_csv(path, index=False, float_format='%.6g')
    pd.set_option('display.width', 220)
    pd.set_option('display.max_rows', 400)
    num = [c for c in out.columns if c not in ('code', 'freq')]
    sums = out.groupby('freq', sort=False)[num].sum()
    print('\n各周期合计（%d 只股票）：' % len(codes))
    print(sums.T.to_string())
    print('\n比例与中位数（H = %d 根K线）：' % H)
    for f, s in sums.iterrows():
        sub = pdf[pdf.freq == f] if len(pdf) else pdf
        print('==', f)
        for c, name in ((1, '第一类'), (2, '第二类'), (3, '第三类'), (0, '盘整背驰点')):
            q = sub[sub.cls == c] if len(sub) else sub
            if not len(q):
                continue
            n = s['c%d_fwd_n' % c]
            hit = s['c%d_fwd_pos' % c] / n if n else float('nan')
            avg = s['c%d_fwd_sum' % c] / n if n else float('nan')
            qf = q[q.fwd.notna()]
            bh = qf.base_hit.mean() if len(qf) else float('nan')
            br = qf.base_ret.mean() if len(qf) else float('nan')
            print('  %s：成立 %d，lag 中位数 %g 根，cost 中位数 %.4f；成立后 %d 根：对的比例 %.3f（基准 %.3f）、'
                  '平均 %.4f（基准 %.4f）（%d 个）' % (name, len(q), median(q.lag.tolist()), median(q.cost.tolist()), H,
                                                 hit, bh, avg, br, n))
        bn = s['base_n']
        print('  基准（随便哪根K线买入）：涨的比例 %.3f、平均 %.4f' % (s['base_up'] / bn if bn else float('nan'),
                                                          s['base_sum'] / bn if bn else float('nan')))
        n1 = sum(s['c1_%s' % k] for k in OC1)
        if n1:
            back = s['c1_returned'] + s['c1_expanded_zone'] + s['c1_expanded_through']
            print('  第一类结局：回拉进中枢区间 %.3f、只碰到震荡区间 %.3f、延伸 %.3f（%d 个）' % (
                back / n1, s['c1_expanded_gg'] / n1, s['c1_extended'] / n1, n1))
        n3 = s['c3_new'] + s['c3_expand'] + s['c3_reverse']
        if n3:
            def r(tag):
                m = s['c3_%s_new' % tag] + s['c3_%s_expand' % tag] + s['c3_%s_reverse' % tag]
                return (s['c3_%s_new' % tag] / m if m else float('nan')), m
            print('  第三类新生比例：全部 %.3f（%d）；第一个中枢 %.3f（%d）、之后的 %.3f（%d）；回试在 GG 之外 %.3f（%d）、'
                  '进了震荡区间 %.3f（%d）' % ((s['c3_new'] / n3, n3) + r('o1') + r('o2') + r('gg') + r('in')))
        n2 = s['c2_beyond'] + s['c2_within']
        if n2:
            print('  第二类越过 H1 的比例 %.3f（%d）；依据 一买 %d、小转大 %d' % (s['c2_beyond'] / n2, n2, s['c2_b1'],
                                                                 s['c2_small']))
        if s.get('topic_B3', 0) + s.get('topic_S3', 0) > 0:
            print('  专题 1 对照：三买 %d/%d、三卖 %d/%d 相同；一买一卖 %d（Step 8 同点的第一类 %d、盘整背驰点 %d）；'
                  '二买二卖 %d（同点 %d）' % (
                      s['topic_B3_same'], s['topic_B3'], s['topic_S3_same'], s['topic_S3'], s['topic_B1'] + s['topic_S1'],
                      s['topic_B1_same'] + s['topic_S1_same'], s['topic_B1_as_p'] + s['topic_S1_as_p'],
                      s['topic_B2'] + s['topic_S2'], s['topic_B2_same'] + s['topic_S2_same']))


if __name__ == '__main__':
    main()
