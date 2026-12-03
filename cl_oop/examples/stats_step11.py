# -*- coding: utf-8 -*-
"""
Step 11 的真实数据统计：同级别分解（26 只股票，1 分钟数据，1 / 5 / 30 分钟联立）。

    python examples/stats_step11.py                                   # cl_testdata 里全部股票
    python examples/stats_step11.py --codes 300308.SZ --jobs 1
    python examples/stats_step11.py --units docs/data/step11_units.csv --out docs/data/step11_stats.csv \\
        --trades docs/data/step11_trades.csv --summary docs/data/step11_summary.csv

每只股票跑一遍 Backtester（同 Step 10：前 20 个交易日只预热），策略是每个级别的
    · SL   L38 第8段的程式，单位是操作级别图上的线段（Step 10 的近似）；
    · L38  同一个程式，单位是同级别分解出的走势类型（Step 11）；
    · L39s / L39  L39 第5段的程式（Ai+2 对 Ai），单位分别是线段、同级别分解的走势类型；
    · BH   买入持有。
每笔交易另算随机基准（同 Step 10：同样持有根数、400 个随机入场时刻）。
分解本身的统计取自同一次回测里各级的 SameLevelTracker：段数、每段几段线段、盘整 / 趋势、结束的原因、
当下的结束后来被推翻的比例、每段持续几个交易日。

--units：每只股票 × 每个级别一行；--out：每只股票 × 每个策略一行；--trades：每笔交易一行；--summary：按策略汇总。
"""
import argparse
import os
import random
import sys
import time
import zlib
from collections import Counter
from statistics import mean, median

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import pandas as pd  # noqa: E402

from chanlun_oop.backtest import Backtester, same_level_strategies  # noqa: E402
from chanlun_oop.backtest.report import trade_rows  # noqa: E402
from chanlun_oop.data import LocalCsvSource  # noqa: E402
from stats_step10 import DRAWS, random_baseline, warmup_start  # noqa: E402

FREQS = ('1min', '5min', '30min')
LEVELS = {'recursive': ('1分钟', '5分钟', '30分钟'), 'multi': FREQS}
ROUTE = os.environ.get('CL_ROUTE', 'recursive')   # recursive：递归出的级别（默认，Step 9）；multi：多周期联立（对照）
REASONS = ('min_watch', 'min_div', 'watch', 'div', 'return', 'touch', 'expand')


def unit_rows(code: str, run) -> list:
    """每个级别一行：同级别分解的规模、结束原因、推翻比例。"""
    rows = []
    days = run.times
    for lv in LEVELS[ROUTE]:
        an = run.ml[lv]
        tr = an.same_level_tracker
        if tr is None:
            continue
        U = tr.units
        done = [u for u in U if u.spec.end is not None]
        segs = an.segments
        row = {'code': code, 'level': lv, 'segments': len(segs), 'units': len(done), 'prefix': tr.prefix,
               'trends': sum(1 for u in done if u.is_trend), 'confirmed': sum(1 for u in done if u.is_confirmed),
               'violations': tr.counts.get('violations', 0)}
        lens = [u.segment_count for u in done]
        row['segs_mean'] = mean(lens) if lens else None
        row['segs_median'] = median(lens) if lens else None
        row['segs_3'] = sum(1 for x in lens if x == 3)
        dur = []
        for u in done:
            t0, t1 = an.raw_bars[u.start.raw_index].time, an.raw_bars[u.end.raw_index].time
            dur.append((t1 - t0).total_seconds() / 86400.0)
        row['days_mean'] = mean(dur) if dur else None
        rc = Counter(u.reason.value for u in done)
        for r in REASONS:
            row['r_' + r] = rc.get(r, 0)
        ends, revised = Counter(), Counter()                 # 当下出现过的每一次结束，后来有没有被推翻
        for u in U:
            for i, (at, e, r) in enumerate(u.history):
                ends[r] += 1
                if i < len(u.history) - 1 or u.spec.end is None:
                    revised[r] += 1
        for r in REASONS:
            row['n_' + r] = ends.get(r, 0)
            row['v_' + r] = revised.get(r, 0)
        row['ends'] = sum(ends.values())
        row['revised'] = sum(revised.values())
        row['removed'] = sum(1 for x in tr.log if x[2] == 'removed')
        rows.append(row)
    return rows


def one(code: str):
    t0 = time.time()
    df = LocalCsvSource().get_bars(code, '1min')
    tf = warmup_start(df)
    run = Backtester(df, same_level_strategies(LEVELS[ROUTE]), FREQS, symbol=code, trade_from=tf, route=ROUTE).run()
    rows, trades = [], []
    for res in run:
        rng = random.Random(zlib.crc32(('%s|%s' % (code, res.name)).encode('utf-8')))
        m = res.metrics(run)
        row = {'code': code, 'strategy': res.name}
        for k in ('total', 'ann', 'mdd', 'sharpe', 'days', 'trades', 'win', 'avg', 'median', 'pf', 'avg_bars',
                  'avg_days', 'exposure', 'fees', 'mae', 'mfe', 'bench'):
            row[k] = m[k]
        for k in ('IN', 'U1', 'D2', 'UP', 'D1', 'U2', 'DN', 'OUT', 'P1', 'P2', 'RV', 'END'):
            row['x_' + k] = m['exits'].get(k, 0)
        rows.append(row)
        for tr in trade_rows(res, run):
            tr['code'] = code
            r_mean, r_rank = random_baseline(run, tr['bars'] or 0, tr['ret'], rng)
            tr['rand'] = r_mean
            tr['rank'] = r_rank
            tr['entry_time'] = str(tr['entry_time'])[:16]
            tr['exit_time'] = str(tr['exit_time'])[:16]
            trades.append(tr)
    return code, rows, trades, unit_rows(code, run), round(time.time() - t0, 1)


def summarize(stats: pd.DataFrame, trades: pd.DataFrame) -> pd.DataFrame:
    out = []
    for name, g in stats.groupby('strategy', sort=False):
        t = trades[trades['strategy'] == name] if len(trades) else trades
        r = {'strategy': name, 'stocks': len(g), 'traded': int((g['trades'] > 0).sum()), 'trades': int(g['trades'].sum()),
             'total_mean': g['total'].mean(), 'total_median': g['total'].median(),
             'positive': int((g['total'] > 0).sum()), 'mdd_mean': g['mdd'].mean(), 'exposure': g['exposure'].mean(),
             'bench_mean': g['bench'].mean()}
        if len(t):
            r.update({'win': (t['ret'] > 0).mean(), 'avg': t['ret'].mean(), 'med': t['ret'].median(),
                      'rand': t['rand'].mean(), 'excess': (t['ret'] - t['rand']).mean(),
                      'beat': (t['rank'] > 0.5).mean(), 'rank': t['rank'].mean(), 'days': t['days'].mean(),
                      'mae': t['mae'].mean(), 'mfe': t['mfe'].mean()})
            ex = Counter(t['exit_last'])
            r['exits'] = ' '.join('%s:%d' % kv for kv in sorted(ex.items()))
        out.append(r)
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--route', default='', help='recursive（默认）或 multi')
    ap.add_argument('--jobs', type=int, default=2)
    ap.add_argument('--units', default='')
    ap.add_argument('--out', default='')
    ap.add_argument('--trades', default='')
    ap.add_argument('--summary', default='')
    a = ap.parse_args()
    if a.route:
        os.environ['CL_ROUTE'] = a.route
        global ROUTE
        ROUTE = a.route
    codes = [c for c in a.codes.split(',') if c] or LocalCsvSource().available_codes()
    t0 = time.time()
    res = []
    if a.jobs > 1:
        from multiprocessing import Pool
        with Pool(a.jobs) as pool:
            for k, r in enumerate(pool.imap_unordered(one, codes), 1):
                print('[%d/%d] %s %.1fs' % (k, len(codes), r[0], r[4]), flush=True)
                res.append(r)
    else:
        for k, c in enumerate(codes, 1):
            r = one(c)
            print('[%d/%d] %s %.1fs' % (k, len(codes), r[0], r[4]), flush=True)
            res.append(r)
    res.sort(key=lambda r: codes.index(r[0]))
    stats = pd.DataFrame([row for r in res for row in r[1]])
    trades = pd.DataFrame([tr for r in res for tr in r[2]])
    units = pd.DataFrame([row for r in res for row in r[3]])
    summ = summarize(stats, trades)
    for path, frame in ((a.units, units), (a.out, stats), (a.trades, trades), (a.summary, summ)):
        if path:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            frame.to_csv(path, index=False, float_format='%.6g')
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 40)
    print('\n同级别分解（每个级别合计）')
    agg = units.groupby('level', sort=False).sum(numeric_only=True)
    for lv, g in agg.iterrows():
        n = g['units']
        print('  %-5s 线段 %d → 走势类型 %d（趋势 %d），三段的 %d（%.0f%%），平均 %.1f 段线段；当下的结束 %d 次，后来被推翻 %d（%.0f%%）' % (
            lv, g['segments'], n, g['trends'], g['segs_3'], 100 * g['segs_3'] / max(1, n),
            units[units.level == lv]['segs_mean'].mean(), g['ends'], g['revised'], 100 * g['revised'] / max(1, g['ends'])))
        print('        结束原因 ' + '  '.join('%s %d（推翻 %.0f%%）' % (r, g['r_' + r], 100 * g['v_' + r] / max(1, g['n_' + r]))
                                       for r in REASONS))
        print('        平均每段 %.1f 天；确认后又变 %d 次' % (units[units.level == lv]['days_mean'].mean(), g['violations']))
    cols = ['strategy', 'traded', 'trades', 'total_mean', 'total_median', 'positive', 'mdd_mean', 'exposure', 'win',
            'avg', 'med', 'rand', 'excess', 'beat', 'days', 'exits']
    print()
    print(summ[[c for c in cols if c in summ.columns]].to_string(index=False, float_format=lambda x: '%.4f' % x))
    print('买入持有平均 %.1f%%（中位 %.1f%%）' % (stats[stats.strategy == 'BH']['total'].mean() * 100,
                                         stats[stats.strategy == 'BH']['total'].median() * 100))
    print('用时 %.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
