# -*- coding: utf-8 -*-
"""
c 段区间套买点（30 分钟 -> 5 分钟 -> 1 分钟）

状态：
  S0       等待：A 之后还没有 5 分钟段越过 ZG，或回抽已进 ZG（按中枢震荡处理）
  S1       c1 进行中：5 分钟上涨段已越过 ZG，等回抽
  S2       回抽进行中：5 分钟回抽段低点仍在 ZG 之上，等 1 分钟拐点
  S3       触发：回抽段内 1 分钟底背驰（1min_bc）或 1 分钟二买（1min_2buy）
  INVALID  A 之后跌破 DD，中枢扩展或三卖，本轮作废

注意：
  1. dft 必须先经 prepare_1min 处理（去重、排序、datetime 按行号重编），
     否则拼接当日 K 线后 datetime 列重复，MACD 面积会映射到错误的 K 线。
  2. c1_buy_sell 每次调用都会往 dayrecord2 写信号，盘中高频调用前建议给它加开关。
  3. 只在合成数据上跑通过流程，阈值和结果需要用真实数据回测。
"""
import pandas as pd
from ts_hx_finder_c1_cdb2 import make_fenxing, buy_sell as c1_buy_sell

def prepare_1min(hist_df, today_df=None):
    """历史 1 分钟 + 当日 1 分钟 -> 去重、排序、重编 datetime"""
    df = hist_df if today_df is None or len(today_df) == 0 else pd.concat([hist_df, today_df], ignore_index=True)
    df = df.drop_duplicates('trade_time', keep='last').sort_values('trade_time').reset_index(drop=True)
    df['datetime'] = df.index
    return df


def _ts(s):
    return pd.Timestamp(str(s)).timestamp()

def _macd_hist(close):
    dif = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    return (dif - dif.ewm(span=9, adjust=False).mean()) * 2

def _down_area(line, fx, hist):
    # 线段 index 是去包含后的位置，经 datetime 列映射回原始 K 线
    s = int(fx['datetime'].iloc[line['start_index']])
    e = int(fx['datetime'].iloc[line['end_index']])
    h = hist.iloc[s:e + 1]
    return float(-h[h < 0].sum())

def _is_up(l):
    return l['end_price'] > l['start_price']

def c_entry_signal(code, date, A, a_rise, dft):
    """A: 日线第一个中枢 {'zg','gg','zd','dd','end_time'}；a_rise: a 段涨幅(upRise)
       dft: 1 分钟历史+当日，datetime 列已按行号重编"""
    zg, gg, dd = float(A['zg']), float(A['gg']), float(A['dd'])
    fx = make_fenxing(code, date, dft, '1min')
    _, L0, _, _, _ = c1_buy_sell(code, date, fx.copy(), '1min', 0, [])
    _, L1, _, _, _ = c1_buy_sell(code, date, fx.copy(), '1min', 1, L0)
    hist = _macd_hist(dft['close'].astype(float))

    # 第一层 30 分钟：A 之后的 5 分钟段，最低不破 DD
    after = [l for l in L1 if _ts(l['start_time']) >= _ts(A['end_time'])]
    if not after:
        return {'state': 'S0'}
    if min(min(l['start_price'], l['end_price']) for l in after) < dd:
        return {'state': 'INVALID', 'why': 'A 之后跌破 DD，中枢扩展或三卖'}
    # 第二层 5 分钟：c1 上穿 ZG，p 回抽不进 ZG
    if _is_up(after[-1]):
        st = 'S1' if after[-1]['end_price'] > zg else 'S0'
        return {'state': st}
    if len(after) < 2:
        return {'state': 'S0'}
    c1, p = after[-2], after[-1]
    if not (c1['start_price'] < zg < c1['end_price']):
        return {'state': 'S0'}
    if p['end_price'] <= zg:
        return {'state': 'S0', 'why': '回抽进 ZG，按中枢震荡处理'}
    grade = 'A' if c1['end_price'] > gg else 'B'
    # 第三层 1 分钟：p 内部找拐点
    inner = [l for l in L0 if _ts(l['start_time']) >= _ts(p['start_time'])]
    downs = [l for l in inner if not _is_up(l)]
    if not inner or not _is_up(inner[-1]):
        return {'state': 'S2', 'grade': grade}          # 回抽还在走
    low = min(l['end_price'] for l in downs) if downs else p['end_price']
    if len(downs) >= 2:
        d1, d2 = downs[-2], downs[-1]
        if not (d2['end_price'] < d1['end_price'] and _down_area(d2, fx, hist) < _down_area(d1, fx, hist)):
            return {'state': 'S2', 'grade': grade}
        kind = '1min_bc'
    else:
        # 只有一段下跌：要求拐头后已有一次回落且不破低点（1 分钟二买）
        if len(inner) < 3 or inner[-2]['end_price'] <= low:
            return {'state': 'S2', 'grade': grade}
        kind = '1min_2buy'
    entry = float(dft['close'].values[-2])               # 用已收盘的那根
    stop = float(low)
    target = float(after[0]['start_price']) * float(a_rise)   # c ≈ a 等幅，起点取 c 的起点
    rr = (target - entry) / max(entry - stop, 1e-6)
    return {'state': 'S3', 'kind': kind, 'grade': grade, 'entry': entry,
            'stop': stop, 'zg': zg, 'target': target, 'rr': round(float(rr), 2)}
