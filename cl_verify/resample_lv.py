# -*- coding: utf-8 -*-
"""把 1 分钟K线合成 5 分钟 / 30 分钟 / 日线（A 股交易时段），供“各周期K线图上直接画笔、线段”的对照用。"""
import pandas as pd


def resample(bars, rule):
    b = bars.copy()
    t = pd.to_datetime(b['trade_time'])
    if rule == 'D':
        key = t.dt.normalize() + pd.Timedelta(hours=15)
    else:
        key = t.dt.ceil(rule).copy()
        first = (t.dt.hour == 9) & (t.dt.minute == 30)        # 09:30 集合竞价那根并入第一根
        key.loc[first] = t[first] + pd.Timedelta(rule)
        noon = (t.dt.hour == 13) & (t.dt.minute == 0)          # 13:00 那根（若有）并入 13:xx 第一根
        key.loc[noon] = t[noon] + pd.Timedelta(rule)
    b['k'] = key
    g = b.groupby('k', sort=True)
    out = pd.DataFrame({'open': g['open'].first(), 'high': g['high'].max(), 'low': g['low'].min(),
                        'close': g['close'].last()}).reset_index()
    out['trade_time'] = out['k'].dt.strftime('%Y-%m-%d %H:%M:%S')
    cols = ['trade_time', 'open', 'close', 'low', 'high']
    if 'vol' in b:                                             # 有成交量就一起合成
        out['vol'] = g['vol'].sum().values
        cols.append('vol')
    return out[cols]
