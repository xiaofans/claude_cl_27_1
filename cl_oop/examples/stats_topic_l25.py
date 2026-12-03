# -*- coding: utf-8 -*-
"""
专题 L25 的真实数据统计：两个中枢的趋势、入场点、背驰，在多只股票、多个周期上各出现多少、结局如何。

    python examples/stats_topic_l25.py                                  # cl_testdata 里全部股票，5 分钟、1 分钟
    python examples/stats_topic_l25.py --codes 300418.SZ --freqs 5min
    python examples/stats_topic_l25.py --out docs/data/topic_l25_stats.csv

每只股票每个周期一行（CSV），打印各周期的合计。统计的内容（都按 TrendTracker 逐根K线的记录，没有未来函数）：
    · 趋势：两个中枢的上涨 / 下跌，三个及以上的；
    · 二买（二卖）：MACD 形态标准的比例（L25 第7段：上穿0轴、停在0轴上方）、与三买重合的（L21 第7段）、
      当下就能认出的（起点处之前已有一买）、事后才能指认的；
    · 三买：第一个中枢的 / 第二个及以后的；后来被撤销的（回试又碰到中枢）；成立之后下一个中枢的关系——
      上涨（趋势延续）还是扩张（L79 第14段："第二个中枢以后，形成大级别中枢的概率将急促加大"）；
    · 一卖（一买）：弱于 b 的项数；结局——回到 B（趋势背驰成立）、构成 B 的三类买卖点（盘整背驰）、力度超过 b 被否定；
      弱的项数与结局的关系（L27 第3段："只要其中一个符合就可以是一个背弛的信号，两个都满足就更标准了"）；
    · 当下性：从点位到第一次认出、到成立各隔了多少根K线，认出时的收盘价离点位差多少（等结构确认要付的代价）。
"""
import argparse
import csv
import os
import statistics
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from chanlun_oop.core.pivot import PivotRelation  # noqa: E402
from chanlun_oop.data import LocalCsvSource  # noqa: E402
from chanlun_oop.topics import analyze  # noqa: E402


def run(code, freq, src):
    an, tr = analyze(src.get_bars(code, freq), code, freq)
    P, raws = an.pivots, an.raw_bars
    c = Counter()
    lag = {k: [] for k in ('B2', 'B3', 'S1', 'B1')}
    cost = {k: [] for k in ('B2', 'B3')}
    for run_ in tr.snapshot.runs:
        c['run_%s%d' % ('up' if run_.direction > 0 else 'dn', min(run_.size, 3))] += 1
    for r in tr.signals():
        s = r.last
        k = s.kind
        c[k] += 1
        est = r.established_at
        if k in ('B2', 'S2'):
            c[k + '_std'] += s.ok
            c[k + '_coincide'] += bool(s.info['coincide'])
            c[k + '_realtime'] += bool(r.realtime)
            c[k + '_dissolved'] += r.outcome == 'dissolved'
        if k in ('B3', 'S3'):
            o = 'o1' if s.order == 1 else 'o2'
            c['%s_%s' % (k, o)] += 1
            if r.outcome in ('reopened', 'revised'):
                c['%s_%s_withdrawn' % (k, o)] += 1
            elif est is not None and s.pivot + 1 < len(P):
                rel = P[s.pivot + 1].relation
                want = PivotRelation.UP if k == 'B3' else PivotRelation.DOWN
                c['%s_%s_next_%s' % (k, o, 'trend' if rel is want else 'expand' if rel is PivotRelation.EXPAND
                                     else 'reverse')] += 1
        if k in ('S1', 'B1'):
            c['%s_g%d' % (k, s.grade)] += 1
            c['%s_%s' % (k, r.outcome or 'open')] += 1
            c['%s_g%d_%s' % (k, s.grade, r.outcome or 'open')] += 1     # 弱的项数与结局（L27 第3段："两个都满足就更标准了"）
            c['%s_zero_%s' % (k, 'ok' if s.ok else 'no')] += 1           # B 把黄白线拉回 0 轴附近（L24 第6段）
        if k in lag and (k not in ('B3',) or est is not None) and r.outcome not in ('reopened', 'revised'):
            when = r.known if k in ('S1', 'B1') else (est if est is not None else r.known)
            lag[k].append(when - s.at)
            if k in cost and when < len(raws):
                cost[k].append((raws[when].close - s.price) / s.price * 100)
    return c, lag, cost


def med(xs):
    return statistics.median(xs) if xs else float('nan')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default=None)
    ap.add_argument('--freqs', default='5min,1min')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    src = LocalCsvSource()
    codes = a.codes.split(',') if a.codes else src.available_codes()
    rows = []
    for freq in a.freqs.split(','):
        t0 = time.time()
        tot, lags, costs = Counter(), {}, {}
        for code in codes:
            c, lag, cost = run(code, freq, src)
            tot.update(c)
            for k, v in lag.items():
                lags.setdefault(k, []).extend(v)
            for k, v in cost.items():
                costs.setdefault(k, []).extend(v)
            row = dict(code=code, freq=freq)
            row.update(c)
            rows.append(row)
        print('\n== %s：%d 只股票，%.0f 秒' % (freq, len(codes), time.time() - t0))
        print('趋势：上涨 2 个中枢 %d、3 个以上 %d；下跌 2 个中枢 %d、3 个以上 %d' % (
            tot['run_up2'], tot['run_up3'], tot['run_dn2'], tot['run_dn3']))
        print('二买 %d：MACD 形态标准 %d，与三买重合 %d，当下可认出（紧跟一买）%d，后来不再是趋势 %d' % (
            tot['B2'], tot['B2_std'], tot['B2_coincide'], tot['B2_realtime'], tot['B2_dissolved']))
        for o, word in (('o1', '第一个中枢'), ('o2', '第二个及以后')):
            n = tot['B3_' + o]
            tr_, ex, rv = tot['B3_%s_next_trend' % o], tot['B3_%s_next_expand' % o], tot['B3_%s_next_reverse' % o]
            done = tr_ + ex + rv
            print('三买·%s %d：撤销 %d；成立后下一个中枢 上涨 %d、扩张 %d、下跌 %d（上涨占 %.0f%%）' % (
                word, n, tot['B3_%s_withdrawn' % o], tr_, ex, rv, 100.0 * tr_ / done if done else float('nan')))
        for k, word in (('S1', '一卖（上涨的 c 段背驰）'), ('B1', '一买（下跌的 c 段背驰）')):
            n = tot[k]
            print('%s %d：弱于 b 1/2/3 项 %d/%d/%d；回到 B %d，构成三类买卖点 %d，被否定 %d，撤销 %d，还在走 %d' % (
                word, n, tot[k + '_g1'], tot[k + '_g2'], tot[k + '_g3'], tot[k + '_returned'], tot[k + '_third'],
                tot[k + '_denied'], tot[k + '_revised'], tot[k + '_open']))
        for k, word in (('S1', '一卖'), ('B1', '一买')):
            parts = []
            for g in (1, 2, 3):
                n = tot['%s_g%d' % (k, g)]
                ret = tot['%s_g%d_returned' % (k, g)]
                parts.append('%d 项 %d/%d 回到 B（%s）' % (g, ret, n, ('%.0f%%' % (100.0 * ret / n)) if n else '—'))
            print('%s：弱于 b 的项数与结局——%s；B 把黄白线拉回 0 轴附近的 %d 个、没有的 %d 个' % (
                word, '，'.join(parts), tot[k + '_zero_ok'], tot[k + '_zero_no']))
        print('从点位到认出（成立）的K线根数中位数：二买 %.0f，三买 %.0f，一卖 %.0f，一买 %.0f' % tuple(
            med(lags[k]) for k in ('B2', 'B3', 'S1', 'B1')))
        print('认出（成立）时的收盘价比点位高多少（中位数）：二买 %.1f%%，三买 %.1f%%' % (med(costs['B2']), med(costs['B3'])))
    if a.out:
        keys = sorted({k for r in rows for k in r} - {'code', 'freq'})
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        with open(a.out, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, ['code', 'freq'] + keys)
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, 0) for k in ['code', 'freq'] + keys})
        print('\nCSV：', a.out)


if __name__ == '__main__':
    main()
