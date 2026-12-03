# -*- coding: utf-8 -*-
"""
在 walk/ 的逐日结果上做"今天买"与交易模拟（与 YQTrader2 的规则对齐，每只股票一个账户、一次一笔、满仓）。

今天买：当天股票池里有 lastZS，且 is_stock_up_zg_and_huichou_bupo(当天) 为真、(前一交易日) 为假
        （filter_up_zs_zg_and_huichou_bupo_stocks_by_date3，isReal=False；两次都只用当天之前的数据）。
        原函数还要求 isEnterZSLineGG == '1'/'2'/'3'，2026_8 版从不给它赋值（永远是空串），照原样就一只也选不出，
        这里不加这一条。
买：当天开盘价 + 1 分钱（开盘一字涨停买不到）。
卖：止损——收盘价 < ZG×0.99，下一交易日开盘卖（YQTrader2："收盘价跌破zg 1个点 止损"）；
    新中枢——收盘后 30 分钟级别（lines_l2 的中枢）出现入场时没有的新中枢（NEW），或入场时已有的中枢向后延伸（EXT），
    下一交易日开盘卖（"收盘生成新中枢 1.中枢扩展 卖出 2.生成新中枢 卖出"）；--rule stop 时只用止损。
    开盘一字跌停卖不出就顺延；数据结束时按最后收盘价平仓。
费用：佣金万 2.5、过户费万 0.1、卖出印花税万 5；滑点 1 分钱。
随机基准：同一只股票、同样持有天数，400 个随机开盘入场的平均收益。

用法：python yq_bt_trade.py [--signals out/f1_signals.csv] [--rule both|stop] [--tag yq]
"""
import argparse
import ast
import os
import random
import zlib

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), 'cl_testdata_long')
WALK = os.path.join(HERE, 'walk')
OUT = os.path.join(HERE, 'out')
BUY_COST = 0.00025 + 0.00001
SELL_COST = 0.00025 + 0.00001 + 0.0005
TICK = 0.01
START = '20200701'


def limit_pct(code):
    c = code.split('.')[0]
    return 0.20 if c.startswith(('300', '301', '688', '689')) else 0.10


def round_price(x):
    return float(np.floor(x / TICK + 0.5 + 1e-9) * TICK)


def daily(code):
    """1 分钟K线（tushare 官方前复权：价格 × 当日因子 / 最后一个因子，保留两位）合成日线，另记开盘那一分钟的高低。"""
    df = pd.read_csv(os.path.join(DATA, code + '.csv.gz'))
    df = df.drop_duplicates('trade_time').sort_values('trade_time').reset_index(drop=True)
    f = pd.to_numeric(df['adj_factor'], errors='coerce').ffill().bfill()
    k = (f / float(f.iloc[-1])).to_numpy()
    for c in ('open', 'close', 'high', 'low'):
        df[c] = np.round(pd.to_numeric(df[c], errors='coerce').to_numpy(dtype=np.float64) * k, 2)
    df['day'] = df['trade_time'].astype(str).str.slice(0, 10).str.replace('-', '', regex=False)
    g = df.groupby('day', sort=True)
    return pd.DataFrame({'open': g['open'].first(), 'close': g['close'].last(), 'high': g['high'].max(),
                         'low': g['low'].min(), 'o_hi': g['high'].first(), 'o_lo': g['low'].first()})


def signals_from_walk():
    rows = []
    for n in sorted(os.listdir(WALK)):
        if not n.endswith('.csv'):
            continue
        w = pd.read_csv(os.path.join(WALK, n), dtype=str)
        u = w[w['zg'].notna()].copy()
        u['code'] = n[:-4]
        u['buy'] = (u['up_today'] == 'True') & (u['up_prev'] == 'False')
        rows.append(u)
    s = pd.concat(rows) if rows else pd.DataFrame()
    return s.rename(columns={'signal': 'signal_l2'})


def pivots_of(text):
    try:
        return {p[0]: p[1] for p in ast.literal_eval(text)}
    except Exception:
        return {}


def simulate(code, sig, walk, rule):
    D = daily(code)
    days = list(D.index)
    pos = {d: i for i, d in enumerate(days)}
    wk = walk.set_index('date')
    pct = limit_pct(code)
    buys = {r['date']: r for _, r in sig.iterrows() if r['buy']}
    trades, hold, pending = [], None, None
    for i, d in enumerate(days):
        bar = D.iloc[i]
        pc = D['close'].iloc[i - 1] if i > 0 else None
        up = round_price(pc * (1 + pct)) if pc else None
        dn = round_price(pc * (1 - pct)) if pc else None
        locked_dn = dn is not None and bar.o_hi == bar.o_lo and bar.open <= dn + 0.005
        locked_up = up is not None and bar.o_hi == bar.o_lo and bar.open >= up - 0.005
        if pending and hold and not locked_dn:
            px = max(bar.open - TICK, TICK)
            hold.update(exit_day=d, exit_px=px, exit_why=pending, days=i - pos[hold['entry_day']])
            hold['ret'] = px * (1 - SELL_COST) / (hold['entry_px'] * (1 + BUY_COST)) - 1
            trades.append(hold)
            hold, pending = None, None
        if hold is None and d in buys and not locked_up:
            s = buys[d]
            w0 = wk.loc[d] if d in wk.index else None
            hold = {'code': code, 'entry_day': d, 'entry_px': bar.open + TICK, 'zg': float(s['zg']), 'zd': float(s['zd']),
                    'zs_start': s['zs_start'], 'zs_end': s['zs_end'],
                    'piv0': pivots_of(w0['l2_pivots']) if w0 is not None else {}, 'mfe': 0.0, 'mae': 0.0}
        if hold is None:
            continue
        hold['mfe'] = max(hold['mfe'], bar.high / hold['entry_px'] - 1)
        hold['mae'] = min(hold['mae'], bar.low / hold['entry_px'] - 1)
        if pending:
            continue
        if bar.close < hold['zg'] * 0.99:
            pending = 'STOP'
            continue
        if rule != 'stop' and i + 1 < len(days) and days[i + 1] in wk.index:
            now = pivots_of(wk.loc[days[i + 1]]['l2_pivots'])     # 下一交易日的重放只用到今天收盘
            p0 = hold['piv0']
            last0 = max(p0) if p0 else ''
            if [s for s in now if s not in p0 and s > last0]:
                pending = 'NEW'
            elif [s for s in now if s in p0 and now[s] > p0[s]]:
                pending = 'EXT'
    if hold is not None:
        last = D.iloc[-1]
        hold.update(exit_day=days[-1], exit_px=last.close, exit_why='END', days=len(days) - 1 - pos[hold['entry_day']])
        hold['ret'] = last.close * (1 - SELL_COST) / (hold['entry_px'] * (1 + BUY_COST)) - 1
        trades.append(hold)
    rng = random.Random(zlib.crc32(code.encode()))
    O = D['open'].to_numpy()
    lo = next((i for i, d in enumerate(days) if d >= START), 0)
    for t in trades:
        t.pop('piv0', None)
        n = max(t['days'], 1)
        hi = len(O) - 1 - n
        if hi <= lo:
            t['rand'] = t['beat'] = np.nan
            continue
        xs = []
        for _ in range(400):
            e = rng.randint(lo, hi)
            xs.append((O[e + n] - TICK) * (1 - SELL_COST) / ((O[e] + TICK) * (1 + BUY_COST)) - 1)
        t['rand'] = float(np.mean(xs))
        t['beat'] = float(np.mean([x < t['ret'] for x in xs]))
    return trades


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--signals', default='')
    ap.add_argument('--rule', default='both', choices=['both', 'stop'])
    ap.add_argument('--tag', default='')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.signals:
        sig = pd.read_csv(a.signals, dtype=str)
        sig['buy'] = sig['buy'] == 'True'
        tag = a.tag or os.path.basename(a.signals).split('_')[0]
    else:
        sig = signals_from_walk()
        tag = a.tag or 'yq'
        sig[['code', 'date', 'zg', 'zd', 'gg', 'dd', 'zs_start', 'zs_end', 'zs_size', 'signal_l2', 'lastZSSize', 'up_today',
             'up_prev', 'buy']].to_csv(os.path.join(OUT, tag + '_signals.csv'), index=False)
    print('股票池 %d 个交易日（%d 只），今天买 %d 次' % (len(sig), sig['code'].nunique(), int(sig['buy'].sum())))
    allt = []
    for code, g in sig[sig['buy']].groupby('code'):
        walk = pd.read_csv(os.path.join(WALK, code + '.csv'), dtype=str)
        allt += simulate(code, g, walk, a.rule)
    T = pd.DataFrame(allt)
    T.to_csv(os.path.join(OUT, '%s_trades_%s.csv' % (tag, a.rule)), index=False, float_format='%.6f')
    if len(T):
        pd.set_option('display.width', 200)
        print(T[['code', 'entry_day', 'entry_px', 'zg', 'exit_day', 'exit_px', 'exit_why', 'days', 'ret', 'rand', 'beat',
                 'mfe', 'mae']].to_string(float_format=lambda x: '%.4f' % x))
        print('笔数 %d 胜率 %.2f 平均 %.4f 中位 %.4f 随机 %.4f 跑赢随机比例 %.2f 平均持有 %.1f 天' % (
            len(T), (T.ret > 0).mean(), T.ret.mean(), T.ret.median(), T.rand.mean(), T.beat.mean(), T.days.mean()))


if __name__ == '__main__':
    main()
