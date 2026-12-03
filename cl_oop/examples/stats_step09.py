# -*- coding: utf-8 -*-
"""
Step 9 的真实数据统计：从 1 分钟线段递归出各级别（26 只股票，同一份 1 分钟数据，RecursiveAnalyzer，4 级）。

    python examples/stats_step09.py                                    # cl_testdata 里全部股票
    python examples/stats_step09.py --codes 300308.SZ
    python examples/stats_step09.py --out docs/data/step09_stats.csv --chains docs/data/step09_chains.csv

每只股票一行（--out），每个第 2 级以上成立过的背驰点一行（--chains），打印合计与比例。统计的内容：
    · 每一级：次级别走势（其中含 3+3+3 分组的）、中枢（已确认、9 段的）、走势类型（上涨、下跌、盘整、中枢组）、
      背驰记录、成立过的各类买卖点；递归到了哪一级；
    · L33 第2段：上一级的中枢里，前三段全是同一个 9 段中枢 3+3+3 拆出来的有多少（"九段升级"），其余是三个下一级走势类型的重叠；
    · 对照：同一份数据合成 5 分钟、30 分钟K线，各自画线段得到的中枢（多周期联立，旧 Step 9）有多少；
    · L35 第13段（买卖点级别定理："大级别的买卖点必然是次级别以下某一级别的买卖点"）与 L27 第5段（区间套）：
      第 2 级以上成立过的背驰点（第一类、盘整背驰点），往下逐级同一个极值上有没有背驰点，各级成立的时刻；
    · 当下性：次级别走势从结束到确认、中枢从出现到确认，各用多少根 1 分钟K线；背驰点的结局（回到中枢的比例）。
"""
import argparse
import os
import sys
import time
from collections import Counter
from statistics import mean, median

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop import ChanAnalyzer  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler  # noqa: E402
from chanlun_oop.recursive import RecursiveAnalyzer  # noqa: E402

DEPTH = 4
KINDS = ('B1', 'S1', 'B2', 'S2', 'B3', 'S3', 'PB', 'PS')


def from_split(lv, p) -> bool:
    """这个中枢的前三段都是同一个下一级 9 段中枢按 3+3+3 拆出来的（L33 第2段的"九段升级"）。"""
    ms = lv.segments[p.first:p.first + 3]
    if len(ms) < 3 or not all(m.split for m in ms):
        return False
    us = [m.units for m in ms]
    return all(len(u) == 1 for u in us) and us[0][0] is us[1][0] is us[2][0]


def level_row(row, ra, name):
    lv = ra[name]
    tag = {'1分钟': 'L1', '5分钟': 'L2', '30分钟': 'L3', '日线': 'L4'}[name]
    M, P, T = lv.segments, lv.pivots, lv.trend_types
    row[tag + '_moves'] = len(M)
    row[tag + '_split'] = sum(1 for m in M if getattr(m, 'split', False))
    row[tag + '_pivots'] = len(P)
    row[tag + '_pconf'] = sum(1 for p in P if p.is_confirmed)
    row[tag + '_upgraded'] = sum(1 for p in P if p.upgraded)
    row[tag + '_third'] = sum(1 for p in P if p.third is not None and not p.third.is_candidate)
    row[tag + '_tt'] = len(T)
    row[tag + '_up'] = sum(1 for t in T if t.kind.value == 'up')
    row[tag + '_down'] = sum(1 for t in T if t.kind.value == 'down')
    row[tag + '_groups'] = len(lv.pivot_groups)
    row[tag + '_leaves'] = len(lv.divergences)
    row[tag + '_returned'] = sum(1 for r in lv.divergences if r.outcome is not None and r.outcome.value == 'returned')
    row[tag + '_settled'] = sum(1 for r in lv.divergences if r.outcome is not None)
    c = Counter(p.kind.value for p in lv.bsps if p.was_ended)
    for k in KINDS:
        row['%s_%s' % (tag, k)] = c.get(k, 0)
    if name != ra.base:
        row[tag + '_from_split'] = sum(1 for p in P if from_split(lv, p))
        lag = [m.confirmed_at - m.end.raw_index for m in M if m.confirmed_at is not None]
        row[tag + '_move_lag'] = median(lag) if lag else None
        plag = [p.confirmed_at - p.created_at for p in P if p.confirmed_at is not None]
        row[tag + '_pivot_lag'] = median(plag) if plag else None
        span = [M[p.first + 2].end.raw_index - M[p.first].start.raw_index for p in P if p.first + 2 < len(M)]
        row[tag + '_pivot_bars'] = median(span) if span else None


def chains_of(ra, code, out):
    for name in ra.freqs[1:]:
        for p in ra[name].bsps:
            if p.kind.cls not in (0, 1) or not p.was_ended:
                continue
            ch = ra.chain(name, p)
            r = {'code': code, 'level': name, 'index': p.index, 'kind': p.kind.value, 'cls': p.kind.cls,
                 'side': p.side, 'price': p.price, 'time': str(p.time), 'status': p.status.value, 'reason': p.reason,
                 'outcome': p.outcome, 'final': p.final, 'depth': len(ch), 'extreme': ch[0].extreme,
                 'bottom': ch[-1].level}
            for n in ch:
                r['lag_%s' % n.level] = n.lag
                r['kind_%s' % n.level] = n.point.kind.value
            out.append(r)


def multi_counts(row, df, code):
    """对照：合成 5 分钟、30 分钟K线，各自画线段（多周期联立），线段构成的中枢数。"""
    for f, tag in (('5min', 'M5'), ('30min', 'M30')):
        d = Resampler.resample(df, f)
        an = ChanAnalyzer.from_dataframe(d, symbol=code, freq=f)
        row[tag + '_segments'] = len(an.segments)
        row[tag + '_pivots'] = len(an.pivots)
        row[tag + '_tt'] = len(an.trend_types)


def one(code, chains):
    t0 = time.time()
    df = LocalCsvSource().get_bars(code, '1min')
    ra = RecursiveAnalyzer.from_dataframe(df, depth=DEPTH, symbol=code)
    row = {'code': code, 'bars': len(df), 'days': df['time'].dt.date.nunique(), 'reached': len(ra.reached())}
    row['top'] = ra.top()
    for name in ra.freqs:
        level_row(row, ra, name)
    row['L1_segments'] = len(ra.analyzer.segments)
    row['violations'] = sum(lv.move_builder.counts['violations'] + lv.trend_builder.counts['violations']
                            for lv in ra.upper)
    multi_counts(row, df, code)
    chains_of(ra, code, chains)
    row['seconds'] = round(time.time() - t0, 1)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--out', default='')
    ap.add_argument('--chains', default='')
    a = ap.parse_args()
    src = LocalCsvSource()
    codes = [c for c in a.codes.split(',') if c] or src.available_codes()
    rows, chains = [], []
    for i, code in enumerate(codes, 1):
        row = one(code, chains)
        rows.append(row)
        print('[%d/%d] %s %.1fs 到 %s' % (i, len(codes), code, row['seconds'], row['top']), flush=True)
    out = pd.DataFrame(rows)
    ch = pd.DataFrame(chains)
    for path, frame in ((a.out, out), (a.chains, ch)):
        if path:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            frame.to_csv(path, index=False, float_format='%.6g')
    num = out.drop(columns=['code', 'top']).fillna(0)
    s = num.sum()
    pd.set_option('display.width', 200)
    print('\n合计（%d 只股票，%d 根 1 分钟K线）：' % (len(out), s['bars']))
    print('递归到的级别：%s' % dict(Counter(out['top'])))
    for tag, nm in (('L1', '1分钟'), ('L2', '5分钟'), ('L3', '30分钟'), ('L4', '日线')):
        print('== %s：次级别走势 %d（含 3+3+3 分组 %d），中枢 %d（已确认 %d、9 段 %d、前三段都来自一个 9 段中枢 %d），'
              '走势类型 %d（上涨 %d、下跌 %d），中枢组 %d' % (
                  nm, s[tag + '_moves'], s[tag + '_split'], s[tag + '_pivots'], s[tag + '_pconf'], s[tag + '_upgraded'],
                  s.get(tag + '_from_split', 0), s[tag + '_tt'], s[tag + '_up'], s[tag + '_down'], s[tag + '_groups']))
        print('   成立过的买卖点：%s；离开 %d 次，有结局的 %d 次里回到中枢 %.3f' % (
            ' '.join('%s %d' % (k, s['%s_%s' % (tag, k)]) for k in KINDS), s[tag + '_leaves'], s[tag + '_settled'],
            s[tag + '_returned'] / max(1, s[tag + '_settled'])))
        if tag != 'L1':
            print('   中位数：前三段跨 %.0f 根 1 分钟K线；次级别走势结束到确认 %.0f 根；中枢出现到确认 %.0f 根' % (
                out[tag + '_pivot_bars'].median(), out[tag + '_move_lag'].median(), out[tag + '_pivot_lag'].median()))
    print('对照（各自画线段的多周期联立）：5 分钟K线的线段中枢 %d、30 分钟K线 %d；递归的 5 分钟级别 %d、30 分钟级别 %d' % (
        s['M5_pivots'], s['M30_pivots'], s['L2_pivots'], s['L3_pivots']))
    if len(ch):
        print('\n背驰点往下（L35 第13段、L27 第5段）：')
        for lv in ch['level'].unique():
            g = ch[ch['level'] == lv]
            dep = Counter(g['depth'])
            print('  %s：%d 个成立过的背驰点；往下同一个极值上的背驰点：%s；最下面到 %s' % (
                lv, len(g), '、'.join('%d 级 %d' % kv for kv in sorted(dep.items())), dict(Counter(g['bottom']))))
            for low in ('1分钟', '5分钟'):
                col = 'lag_%s' % low
                if col in g and low != lv and g[col].notna().any():
                    print('    %s 成立比极值晚（1 分钟K线根数）：中位数 %.0f；%s 本级成立晚 %.0f' % (
                        low, g[col].median(), lv, g['lag_%s' % lv].median()))
    print('违规：%d' % s['violations'])


if __name__ == '__main__':
    main()
