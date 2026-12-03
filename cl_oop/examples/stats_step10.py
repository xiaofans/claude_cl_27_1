# -*- coding: utf-8 -*-
"""
Step 10 的真实数据统计：独立回测器 + 原文的操作程式（26 只股票，1 分钟数据，1 / 5 / 30 分钟联立）。

    python examples/stats_step10.py                                   # cl_testdata 里全部股票
    python examples/stats_step10.py --codes 300308.SZ --jobs 1
    python examples/stats_step10.py --out docs/data/step10_stats.csv --trades docs/data/step10_trades.csv

每只股票跑一遍 Backtester（一个 MultiLevelAnalyzer，所有策略各用自己的账户）：
    · 操作级别 1 / 5 / 30 分钟 × 入场 B1、B2、B3（第一个中枢）、B3A（任意中枢）、PB、NEST（区间套，最小周期没有），
      出场统一用 E1–E4（chanlun_oop/backtest/library.py）；
    · L38 第8段的同级别分解程式（SL）；买入持有（BH）做基准；
    · 前 20 个交易日只预热（各级结构成形），之后才下单。
每笔交易另算一个随机基准：同一只股票、同样的持有K线根数，随机选 400 个入场时刻（开盘价买、开盘价卖，扣同样的费用与滑点；
随机种子按股票与程式定，结果可以复现），
看这笔交易的收益排在随机结果的什么位置——入场时刻有没有用。

--out：每只股票 × 每个策略一行；--trades：每笔交易一行；--summary：按策略汇总；打印合计。
"""
import argparse
import os
import random
import sys
import time
import zlib
from collections import Counter, defaultdict
from statistics import mean, median

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop.backtest import Backtester, standard_strategies  # noqa: E402
from chanlun_oop.backtest.report import trade_rows  # noqa: E402
from chanlun_oop.data import LocalCsvSource  # noqa: E402

FREQS = ('1min', '5min', '30min')
LEVELS = {'recursive': ('1分钟', '5分钟', '30分钟'), 'multi': FREQS}
ROUTE = os.environ.get('CL_ROUTE', 'recursive')   # recursive：递归出的级别（默认，Step 9）；multi：多周期联立（对照）
WARMUP_DAYS = 20
DRAWS = 400


def warmup_start(df, days: int = WARMUP_DAYS) -> int:
    """第 days+1 个交易日的第一根K线的序号（之前是预热）。"""
    d = df['time'].dt.date
    first = d.drop_duplicates().tolist()
    if len(first) <= days:
        return len(df)
    return int((d >= first[days]).values.argmax())


def random_baseline(run, bars: int, ret: float, rng: random.Random, draws: int = DRAWS):
    """同样持有 bars 根基础K线、随机入场的收益（开盘价买卖，扣费用与一个最小价位的滑点）：(均值, 这笔交易高于随机结果的比例)。"""
    cfg = run.config
    O = run.opens
    lo, hi = run.trade_from + 1, run.n - 1 - bars
    if bars <= 0 or hi <= lo:
        return None, None
    slip = cfg.tick * cfg.slippage_ticks
    cb = cfg.commission + cfg.transfer_fee
    cs = cfg.commission + cfg.transfer_fee + cfg.stamp_duty
    out = []
    for _ in range(draws):
        e = rng.randint(lo, hi)
        p0, p1 = O[e] + slip, max(O[e + bars] - slip, cfg.tick)
        out.append(p1 * (1 - cs) / (p0 * (1 + cb)) - 1)
    return mean(out), sum(1 for x in out if x < ret) / len(out)


def one(code: str):
    t0 = time.time()
    src = LocalCsvSource()
    df = src.get_bars(code, '1min')
    tf = warmup_start(df)
    run = Backtester(df, standard_strategies(LEVELS[ROUTE], base=LEVELS[ROUTE][0]), FREQS, symbol=code, trade_from=tf, route=ROUTE).run()
    rows, trades = [], []
    for res in run:
        rng = random.Random(zlib.crc32(('%s|%s' % (code, res.name)).encode('utf-8')))
        m = res.metrics(run)
        row = {'code': code, 'strategy': res.name}
        for k in ('total', 'ann', 'mdd', 'sharpe', 'days', 'trades', 'win', 'avg', 'median', 'pf', 'avg_bars',
                  'avg_days', 'exposure', 'fees', 'mae', 'mfe', 'bench'):
            row[k] = m[k]
        for k in ('E1', 'E2', 'E3', 'E4', 'END', 'U1', 'D2', 'UP', 'D1', 'U2', 'DN', 'OUT'):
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
    adj = ';'.join('%s %.4f' % (str(t)[:10], f) for _, t, f, _c in run.adjustments)
    return code, rows, trades, adj, round(time.time() - t0, 1)


def summarize(stats: pd.DataFrame, trades: pd.DataFrame) -> pd.DataFrame:
    out = []
    for name, g in stats.groupby('strategy', sort=False):
        t = trades[trades['strategy'] == name]
        r = {'strategy': name, 'stocks': len(g), 'traded': int((g['trades'] > 0).sum()), 'trades': int(g['trades'].sum()),
             'total_mean': g['total'].mean(), 'total_median': g['total'].median(),
             'positive': int((g['total'] > 0).sum()), 'mdd_mean': g['mdd'].mean(), 'exposure': g['exposure'].mean(),
             'bench_mean': g['bench'].mean()}
        if len(t):
            r.update({'win': (t['ret'] > 0).mean(), 'avg': t['ret'].mean(), 'med': t['ret'].median(),
                      'rand': t['rand'].mean(), 'excess': (t['ret'] - t['rand']).mean(),
                      'beat': (t['rank'] > 0.5).mean(), 'rank': t['rank'].mean(),
                      'days': t['days'].mean(), 'gap': t['entry_gap'].median() if 'entry_gap' in t else None,
                      'mae': t['mae'].mean(), 'mfe': t['mfe'].mean()})
            ex = Counter()
            for s in t['exit_last']:
                ex[s] += 1
            r['exits'] = ' '.join('%s:%d' % kv for kv in sorted(ex.items()))
        out.append(r)
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--route', default='', help='recursive（默认）或 multi')
    ap.add_argument('--jobs', type=int, default=2)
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
                print('[%d/%d] %s %.1fs %s' % (k, len(codes), r[0], r[4], r[3]), flush=True)
                res.append(r)
    else:
        for k, c in enumerate(codes, 1):
            r = one(c)
            print('[%d/%d] %s %.1fs %s' % (k, len(codes), r[0], r[4], r[3]), flush=True)
            res.append(r)
    res.sort(key=lambda r: codes.index(r[0]))
    stats = pd.DataFrame([row for r in res for row in r[1]])
    trades = pd.DataFrame([tr for r in res for tr in r[2]])
    summ = summarize(stats, trades)
    for path, frame in ((a.out, stats), (a.trades, trades), (a.summary, summ)):
        if path:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            frame.to_csv(path, index=False, float_format='%.6g')
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 40)
    cols = ['strategy', 'traded', 'trades', 'total_mean', 'total_median', 'positive', 'mdd_mean', 'exposure', 'win',
            'avg', 'med', 'rand', 'excess', 'beat', 'days', 'gap', 'exits']
    print(summ[[c for c in cols if c in summ.columns]].to_string(index=False, float_format=lambda x: '%.4f' % x))
    print('买入持有平均 %.1f%%（中位 %.1f%%）' % (stats[stats.strategy == 'BH']['total'].mean() * 100,
                                         stats[stats.strategy == 'BH']['total'].median() * 100))
    print('除权：' + '；'.join('%s %s' % (r[0], r[3]) for r in res if r[3]))
    print('用时 %.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
