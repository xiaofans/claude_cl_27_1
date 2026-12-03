# -*- coding: utf-8 -*-
"""
专题 2 的真实数据统计：L25 第7段在 30 分钟级别上的策略（chanlun_oop/backtest/l25.py）。

    python examples/stats_topic02.py                                   # cl_testdata_long 里全部股票（2019 年至今）
    python examples/stats_topic02.py --codes 000012.SZ --jobs 1
    python examples/stats_topic02.py --out docs/data/topic02_stats.csv --trades docs/data/topic02_trades.csv \
           --summary docs/data/topic02_summary.csv --structure docs/data/topic02_structure.csv

数据：cl_fetch_longdata.py 下载的 1 分钟K线（2019-01-02 至 2026-10-30，tushare 官方算法前复权）。每只股票跑一遍
Backtester（递归路线：只在 1 分钟上画线段，往上递归到日线级别），策略是 l25_strategies()：完整的 L25 程式、各项对照、
Step 10 的 B3 / B3+x（30 分钟级别）与买入持有。前 120 个交易日（且不早于 2019-07-01）只预热。
每笔交易另配随机基准（同 stats_step10.py）：同一只股票、同样持有根数、400 个随机入场时刻。

--figure PATH：只画统计图（读 --out、--trades、--structure 三个 CSV），如 docs/img/topic02_stats.png。

--cache DIR：每只股票的结果另存 DIR/<代码>.pkl，再跑时直接读（数据边下边算时用）。

--structure：每只股票 30 分钟级别的结构——中枢、上涨 / 下跌趋势（两个以上中枢）、成立过的二买（依据一买）和第一个中枢的
三买；每年的买入持有收益。
"""
import argparse
import os
import pickle
import random
import sys
import time
import zlib
from collections import Counter
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop.backtest import Backtester, l25_strategies  # noqa: E402
from chanlun_oop.backtest.report import trade_rows  # noqa: E402
from chanlun_oop.data import LocalCsvSource  # noqa: E402

LEVEL = '30分钟'
WARMUP_DAYS = 120
EARLIEST = '2019-07-01'
DRAWS = 400


def warmup_start(df, days: int = WARMUP_DAYS, earliest: str = EARLIEST) -> int:
    d = df['time'].dt.date
    first = d.drop_duplicates().tolist()
    if len(first) <= days:
        return len(df)
    k = int((d >= first[days]).values.argmax())
    e = int((df['time'] >= pd.Timestamp(earliest)).values.argmax())
    return max(k, e)


def random_baseline(run, bars: int, ret: float, rng: random.Random, draws: int = DRAWS):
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


def structure(ml, df, tf, code) -> dict:
    lv = ml[LEVEL]
    P = lv.pivots
    T = [t for t in lv.trend_types if getattr(t, 'pivots', None) is not None]
    up = sum(1 for t in T if len(t.pivots) >= 2 and t.kind.value == 'up')
    dn = sum(1 for t in T if len(t.pivots) >= 2 and t.kind.value == 'down')
    ended = [p for p in lv.bsps if p.ended_at is not None and p.status.value not in ('revoked',)]
    live = [p for p in ended if p.ended_at >= tf]          # 预热之后成立的

    def cnt(pts, kind, cond=lambda p: True):
        return sum(1 for p in pts if p.kind.value == kind and cond(p))

    b2 = lambda p: p.info.get('basis') == 'b1'
    b2ok = lambda p: p.info.get('basis') == 'b1' and p.info.get('position') != 'past'
    first = lambda p: p.info.get('order') == 1
    row = {'code': code, 'bars': len(df), 'from': str(df['time'].iloc[tf])[:10] if tf < len(df) else '',
           'moves': len(lv.segments), 'pivots': len(P), 'up_trends': up, 'down_trends': dn,
           'b1': cnt(ended, 'B1'), 'b2_b1': cnt(ended, 'B2', b2), 'b2_ok': cnt(ended, 'B2', b2ok),
           'b3_first': cnt(ended, 'B3', first), 'b3': cnt(ended, 'B3'), 's1': cnt(ended, 'S1'), 'ps': cnt(ended, 'PS'),
           'tw_b2_ok': cnt(live, 'B2', b2ok), 'tw_b3_first': cnt(live, 'B3', first)}
    segs = lv.segments
    days = [(df['time'].iloc[s.end.raw_index] - df['time'].iloc[s.start.raw_index]).days for s in segs if not s.is_open]
    row['move_days'] = sorted(days)[len(days) // 2] if days else None   # 30 分钟级别一段次级别走势的天数（中位数）
    for n in ml.freqs:
        row['pivots_' + n] = len(ml[n].pivots)
    y = df.assign(year=df['time'].dt.year).groupby('year')['close']
    for yr, g in y:
        row['bh_%d' % yr] = g.iloc[-1] / g.iloc[0] - 1
    return row


def one(code: str, cache: str = ''):
    if cache:
        path = os.path.join(cache, code + '.pkl')
        if os.path.exists(path):
            with open(path, 'rb') as f:
                return pickle.load(f)
        r = _one(code)
        with open(path + '.tmp', 'wb') as f:
            pickle.dump(r, f)
        os.replace(path + '.tmp', path)
        return r
    return _one(code)


def _one(code: str):
    t0 = time.time()
    df = LocalCsvSource.long().get_bars(code, '1min')
    tf = warmup_start(df)
    bt = Backtester(df, l25_strategies(LEVEL), ('1min',), symbol=code, trade_from=tf)
    run = bt.run()
    rows, trades = [], []
    for res in run:
        rng = random.Random(zlib.crc32(('%s|%s' % (code, res.name)).encode('utf-8')))
        m = res.metrics(run)
        row = {'code': code, 'strategy': res.name}
        for k in ('total', 'ann', 'mdd', 'sharpe', 'days', 'trades', 'win', 'avg', 'median', 'pf', 'avg_bars',
                  'avg_days', 'exposure', 'fees', 'mae', 'mfe', 'bench'):
            row[k] = m[k]
        for k, v in m['exits'].items():
            row['x_' + k] = v
        rows.append(row)
        for tr in trade_rows(res, run):
            tr['code'] = code
            r_mean, r_rank = random_baseline(run, tr['bars'] or 0, tr['ret'], rng)
            tr['rand'] = r_mean
            tr['rank'] = r_rank
            tr['entry_time'] = str(tr['entry_time'])[:16]
            tr['exit_time'] = str(tr['exit_time'])[:16]
            trades.append(tr)
    st = structure(bt.ml, df, tf, code)
    return code, rows, trades, st, round(time.time() - t0, 1)


def summarize(stats: pd.DataFrame, trades: pd.DataFrame) -> pd.DataFrame:
    out = []
    for name, g in stats.groupby('strategy', sort=False):
        t = trades[trades['strategy'] == name] if len(trades) else trades
        r = {'strategy': name, 'stocks': len(g), 'traded': int((g['trades'] > 0).sum()), 'trades': int(g['trades'].sum()),
             'total_mean': g['total'].mean(), 'total_median': g['total'].median(),
             'positive': int((g['total'] > 0).sum()), 'mdd_mean': g['mdd'].mean(), 'exposure': g['exposure'].mean(),
             'ann_mean': g['ann'].mean(), 'bench_mean': g['bench'].mean()}
        if len(t):
            r.update({'win': (t['ret'] > 0).mean(), 'avg': t['ret'].mean(), 'med': t['ret'].median(),
                      'rand': t['rand'].mean(), 'excess': (t['ret'] - t['rand']).mean(),
                      'beat': (t['rank'] > 0.5).mean(), 'days': t['days'].mean(),
                      'gap': t['entry_gap'].median(), 'mae': t['mae'].mean(), 'mfe': t['mfe'].mean()})
            r['exits'] = ' '.join('%s:%d' % kv for kv in sorted(Counter(t['exit_last']).items()))
        out.append(r)
    return pd.DataFrame(out)


# ============================================================================ 统计图
BOARDS = (('沪主板', lambda c: c.endswith('.SH') and not c.startswith('688')), ('深主板', lambda c: c[:2] == '00'),
          ('创业板', lambda c: c[:2] == '30'), ('科创板', lambda c: c.startswith('688')))


def board_of(code: str) -> str:
    for name, f in BOARDS:
        if f(code):
            return name
    return '其他'


def draw_figure(stats_csv, trades_csv, struct_csv, path, focus='L25@30分钟'):
    """docs/img/topic02_stats.png：①各程式每笔平均收益对随机入场 ②L25 的出场 ③按入场年份 ④30 分钟级别有多大。"""
    from chanlun_oop.viz.style import LIGHT as C, setup_matplotlib
    plt = setup_matplotlib()
    st = pd.read_csv(stats_csv)
    t = pd.read_csv(trades_csv)
    sc = pd.read_csv(struct_csv)
    t = t[t['strategy'] != 'BH']
    fig = plt.figure(figsize=(16, 11.4), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 2, hspace=0.34, wspace=0.3, left=0.1, right=0.97, top=0.9, bottom=0.07)

    def clean(ax, grid='x'):
        ax.set_facecolor(C['surface'])
        ax.grid(axis=grid, color=C['grid'], lw=0.8, zorder=0)
        ax.tick_params(labelsize=8.6, colors=C['ink2'])
        ax.tick_params(axis='y' if grid == 'x' else 'x', length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)

    # ---- ① 各程式
    ax = fig.add_subplot(gs[0, 0])
    names = [n for n in st['strategy'].drop_duplicates() if n != 'BH' and (t['strategy'] == n).sum() >= 10]
    rows = []
    for n in names:
        d = t[t['strategy'] == n]
        rows.append((n, len(d), d['ret'].mean() * 100, d['rand'].mean() * 100, (d['rank'] > 0.5).mean(), d['days'].mean()))
    ys = list(range(len(rows)))[::-1]
    lo = min(min(r[2], r[3]) for r in rows)
    hi = max(max(r[2], r[3]) for r in rows)
    span = (hi - lo) or 1.0
    for y, (n, k, mr, rr, beat, days) in zip(ys, rows):
        ax.plot([rr, mr], [y, y], color=C['axis'], lw=1.6, zorder=1)
        ax.plot([rr], [y], marker='o', markersize=8.5, markerfacecolor=C['surface'], markeredgecolor=C['muted'],
                markeredgewidth=1.6, zorder=3)
        ax.plot([mr], [y], marker='o', markersize=8.5, color=C['accent'] if n != focus else C['accent2'],
                markeredgecolor=C['surface'], markeredgewidth=1.2, zorder=4)
        ax.text(max(mr, rr) + span * 0.05, y, '%.1f%% · %d 笔 · %.0f 天 · 胜过随机 %.0f%%' % (mr, k, days, beat * 100),
                fontsize=8.4, color=C['ink2'], va='center')
    ax.set_xlim(min(lo, 0) - span * 0.08, hi + span * 1.1)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=9, color=C['ink'])
    ax.axvline(0, color=C['axis'], lw=1.0)
    clean(ax)
    ax.set_title('① 每笔平均收益（%，扣费用与滑点）：实心 = 程式，空心 = 随机入场；只列 10 笔以上的', loc='left', fontsize=10.2,
                 color=C['ink'], pad=6)
    # ---- ② 出场
    ax = fig.add_subplot(gs[0, 1])
    d = t[t['strategy'] == focus]
    order = ['X0', 'E1', 'E3', 'XN', 'XS', 'E4', 'END']
    word = {'X0': 'X0 依据破坏', 'E1': 'E1 第一段不创新高', 'E3': 'E3 二卖 / 三卖', 'XN': 'XN 区间套',
            'XS': 'XS 30 分钟一卖 / 盘卖', 'E4': 'E4 依据失效', 'END': '数据结束时仍持有'}
    g = [(c, d[d['exit_last'] == c]) for c in order if (d['exit_last'] == c).any()]
    ys = list(range(len(g)))[::-1]
    vals = [x['ret'].mean() * 100 for _, x in g]
    ax.barh(ys, vals, height=0.56, color=[C['up'] if v > 0 else C['down'] for v in vals], zorder=2)
    top = max([abs(v) for v in vals] + [1.0])
    for y, (c, x), v in zip(ys, g, vals):
        ax.text(max(v, 0) + top * 0.03, y, '%+.1f%% · %d 笔 · 胜率 %.0f%% · %.0f 天' % (
            v, len(x), (x['ret'] > 0).mean() * 100, x['days'].mean()), fontsize=8.4, color=C['ink2'], va='center',
                ha='left')
    ax.set_yticks(ys)
    ax.set_yticklabels([word[c] for c, _ in g], fontsize=9, color=C['ink'])
    v0, v1 = min(vals + [0.0]), max(vals + [0.0])
    sp2 = (v1 - v0) or 1.0
    ax.set_xlim(v0 - sp2 * 0.08, v1 + sp2 * 0.8)
    ax.axvline(0, color=C['axis'], lw=1.0)
    clean(ax)
    ax.set_title('② %s 按出场规则：每笔平均收益（%%）' % focus, loc='left', fontsize=10.2, color=C['ink'], pad=6)
    # ---- ③ 年份
    ax = fig.add_subplot(gs[1, 0])
    d = t[t['strategy'] == focus].copy()
    d['year'] = d['entry_time'].str[:4].astype(int)
    b3 = t[t['strategy'] == 'B3@30分钟'].copy()
    b3['year'] = b3['entry_time'].str[:4].astype(int)
    years = sorted(set(d['year']) | set(b3['year']))
    mk = [c for c in sc.columns if c.startswith('bh_')]
    market = {int(c[3:]): sc[c].mean() * 100 for c in mk}
    w = 0.36
    for k, (frame, col, lab) in enumerate(((d, C['accent2'], focus), (b3, C['accent'], 'B3@30分钟'))):
        g = frame.groupby('year')
        xs = [y + (k - 0.5) * w for y in years]
        vs = [g['ret'].mean().get(y, float('nan')) * 100 for y in years]
        ax.bar(xs, vs, width=w * 0.92, color=col, zorder=2, label=lab + '（每笔平均）')
    ax.plot(years, [market.get(y, float('nan')) for y in years], color=C['ink'], lw=1.4, marker='o', markersize=5,
            zorder=3, label='当年买入持有（%d 只平均）' % len(sc))
    ax.axhline(0, color=C['axis'], lw=1.0)
    ax.set_xticks(years)
    n1, n2 = d.groupby('year').size(), b3.groupby('year').size()
    ax.set_xticklabels(['%d\n%d / %d 笔' % (y, n1.get(y, 0), n2.get(y, 0)) for y in years], fontsize=8.4,
                       color=C['ink2'])
    ax.legend(loc='upper left', fontsize=8.4, frameon=False)
    clean(ax, 'y')
    ax.set_title('③ 按入场年份：每笔平均收益（%），年份下 = 两个程式的笔数；黑线 = 当年买入持有（%）', loc='left', fontsize=10.2,
                 color=C['ink'], pad=6)
    # ---- ④ 级别的尺度
    ax = fig.add_subplot(gs[1, 1])
    md = sc['move_days'].dropna()
    bins = [0, 15, 25, 35, 45, 60, 80, 100, 130, 200]
    cnt = pd.cut(md, bins).value_counts().sort_index()
    ax.bar(range(len(cnt)), cnt.values, width=0.7, color=C['violet'], zorder=2)
    ax.set_xticks(range(len(cnt)))
    ax.set_xticklabels(['%d–%d' % (b.left, b.right) for b in cnt.index], fontsize=8.4, color=C['ink2'])
    for x, v in enumerate(cnt.values):
        if v:
            ax.text(x, v + 0.3, str(v), fontsize=8.4, color=C['ink2'], ha='center', va='bottom')
    yrs = (pd.to_datetime('2026-10-30') - pd.to_datetime(sc['from'])).dt.days / 365.25
    per = (sc['pivots'] / yrs).median()
    p5 = (sc['pivots_5分钟'] / yrs).median()
    p1 = (sc['pivots_1分钟'] / yrs).median()
    ax.text(0.98, 0.96, '每只股票每年的中枢（中位数）：1 分钟级别 %.0f 个、5 分钟 %.1f 个、30 分钟 %.1f 个\n'
                        '30 分钟级别：上涨趋势（两个以上中枢）%d 段、下跌趋势 %d 段（%d 只合计）' % (
                            p1, p5, per, sc['up_trends'].sum(), sc['down_trends'].sum(), len(sc)),
            transform=ax.transAxes, fontsize=8.6, color=C['ink2'], ha='right', va='top', linespacing=1.6)
    ax.set_ylim(0, cnt.max() * 1.45)
    clean(ax, 'y')
    ax.set_xlabel('一段 30 分钟级别次级别走势（递归出的 5 分钟走势）的天数，每只股票取中位数', fontsize=8.8, color=C['ink2'])
    ax.set_title('④ 递归出的 30 分钟级别有多大：股票数', loc='left', fontsize=10.2, color=C['ink'], pad=6)
    n = st['code'].nunique()
    fig.suptitle('专题 2：%d 只股票、2019-07 至 2026-10，1 分钟数据逐根回测（前复权；级别由递归得到；第 k 根收盘下单、第 k+1 根开盘成交）'
                 % n, x=0.01, ha='left', fontsize=12.5, color=C['ink'], fontweight='bold')
    fig.savefig(path, dpi=150, facecolor=C['surface'])
    plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--jobs', type=int, default=2)
    ap.add_argument('--out', default='')
    ap.add_argument('--trades', default='')
    ap.add_argument('--summary', default='')
    ap.add_argument('--structure', default='')
    ap.add_argument('--cache', default='')
    ap.add_argument('--figure', default='', help='只画统计图：读 --out、--trades、--structure 三个 CSV，写到这里')
    a = ap.parse_args()
    if a.figure:
        print(draw_figure(a.out, a.trades, a.structure, a.figure))
        return
    if a.cache:
        os.makedirs(a.cache, exist_ok=True)
    from functools import partial
    work = partial(one, cache=a.cache)
    codes = [c for c in a.codes.split(',') if c] or LocalCsvSource.long().available_codes()
    t0 = time.time()
    res = []
    if a.jobs > 1:
        from multiprocessing import Pool
        with Pool(a.jobs, maxtasksperchild=4) as pool:
            for k, r in enumerate(pool.imap_unordered(work, codes), 1):
                print('[%d/%d] %s %.1fs' % (k, len(codes), r[0], r[4]), flush=True)
                res.append(r)
    else:
        for k, c in enumerate(codes, 1):
            r = work(c)
            print('[%d/%d] %s %.1fs' % (k, len(codes), r[0], r[4]), flush=True)
            res.append(r)
    res.sort(key=lambda r: codes.index(r[0]))
    stats = pd.DataFrame([row for r in res for row in r[1]])
    trades = pd.DataFrame([tr for r in res for tr in r[2]])
    struct = pd.DataFrame([r[3] for r in res])
    summ = summarize(stats, trades)
    for path, frame in ((a.out, stats), (a.trades, trades), (a.summary, summ), (a.structure, struct)):
        if path:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            frame.to_csv(path, index=False, float_format='%.6g')
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 40)
    cols = ['strategy', 'traded', 'trades', 'total_mean', 'total_median', 'positive', 'mdd_mean', 'exposure', 'win',
            'avg', 'med', 'rand', 'excess', 'beat', 'days', 'gap', 'exits']
    print(summ[[c for c in cols if c in summ.columns]].to_string(index=False, float_format=lambda x: '%.4f' % x))
    print('30 分钟级别：中枢 %d，上涨趋势 %d，下跌趋势 %d，二买（依据一买）%d，第一个中枢的三买 %d' % (
        struct['pivots'].sum(), struct['up_trends'].sum(), struct['down_trends'].sum(), struct['b2_b1'].sum(),
        struct['b3_first'].sum()))
    print('用时 %.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
