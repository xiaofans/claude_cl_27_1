# -*- coding: utf-8 -*-
"""
日线三买 + 次级别一买：缠论引擎封装，以及每个判断时点的“当下”特征。

级别（和 YQQJT2026_8.analysis_zss 一致，全部从 1 分钟线递归）：
    L0 = 1 分钟线段   L1 = 5 分钟级别   L2 = 30 分钟级别（次级别）   L3 = 日线级别

在时点 T 判断时，只用 T 及以前最新的 WINDOW 根 1 分钟线（和 page=36 的 28.8 万根一样），没有任何未来数据：
    evaluate(stock, end) 里 end 是“第一根还看不到的 K 线”的下标，窗口是 [end - WINDOW, end)。

引擎用的是 ts_hx_finder_c1_cdb2_fast（与原版逐位一致），回测时：
    - create_day_record 换成空函数，绝不写数据库；
    - 引擎里的 print 静音（原版每次都打印整张 28.8 万行的表）。

“日线三买 + 次级别二中枢上涨”照搬 analysis_zss + analysis_pre_zss_V5：
    L3 最后一个非线段类信号是 buy3 → 从 L3 倒数第二段（离开段）的起点开始，把之后的 L2 线段重新划中枢，
    恰好 2 个且依次抬高（zg、zd 都不低于前一个）。
    S  = 原筛选（另要求 L3 至少 2 个中枢）；S1 = 不要求 L3 至少 2 个中枢（28.8 万根里 L3 多数只有 1 个中枢）；
    S2 = 次级别至少 2 个依次抬高的中枢。
"""
import ast
import datetime
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import ts_hx_finder_c1_cdb2 as O          # noqa: E402
import ts_hx_finder_c1_cdb2_fast as F     # noqa: E402


def _noop(*a, **k):
    return None


O.create_day_record = _noop     # 回测时绝不写库（加速版也是通过原模块的这个函数写库）
O.print = _noop                 # 引擎内部的 print 全部静音（模块全局名优先于内置 print）
F.print = _noop

WINDOW = 288000                 # 每次判断往前看的 1 分钟 K 线根数（YQQJT2026_8 用 page=36 = 28.8 万根）
SCREEN_EXACT = True             # 次级别中枢“恰好 2 个”（同 analysis_zss）；False 只用于离线自测（≥2 个）
SEG_TYPES = ('seg_buy', 'seg_sell')


# ---------------------------------------------------------------- 时间
def t2s(t):
    """202301031030 -> '2023-01-03 10:30:00'"""
    s = '%012d' % t
    return '%s-%s-%s %s:%s:00' % (s[0:4], s[4:6], s[6:8], s[8:10], s[10:12])


def s2t(s):
    """'2023-01-03 10:30:00' -> 202301031030"""
    return int(s[0:4] + s[5:7] + s[8:10] + s[11:13] + s[14:16])


def str_to_date(date_str):        # 与 YQQJT2026_8.str_to_date 相同
    return time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").timetuple())


def cal_growed_lines_V2(l1_line_start_datets, lines_l2):   # 与 YQQJT2026_8 相同
    growed_lines = []
    index = -1
    start_line_index = -1
    while True:
        if abs(index - 1) > len(lines_l2):
            break
        line = lines_l2[index]
        if str_to_date(line['start_time']) == l1_line_start_datets:
            start_line_index = index
            break
        index = index - 1
    index = -1
    while True:
        if index < start_line_index:
            break
        growed_lines.append(lines_l2[index])
        index = index - 1
    return growed_lines, start_line_index


def is_growed_zs_up_trend(pro_a_l2):                      # 与 YQQJT2026_8 相同
    index = -1
    while True:
        if abs(index - 1) > len(pro_a_l2):
            break
        last_zs = ast.literal_eval(pro_a_l2[index])
        pre_last_zs = ast.literal_eval(pro_a_l2[index - 1])
        if float(last_zs['zg']) < float(pre_last_zs['zg']) or float(last_zs['zd']) < float(pre_last_zs['zd']):
            return False
        index = index - 1
    return True


# ---------------------------------------------------------------- 数据
class Stock:
    """一只股票的全部 1 分钟线（前复权），按时间正序。"""

    def __init__(self, code, path):
        a = np.load(path)
        self.code = code
        self.t = a['t'].astype(np.int64)
        self.o, self.h, self.l, self.c = a['o'], a['h'], a['l'], a['c']
        self.day = self.t // 10000
        self.tt = np.array([t2s(x) for x in self.t.tolist()], dtype=object)

    def frame(self, end):
        s = max(0, end - WINDOW)
        n = end - s
        return pd.DataFrame({'ts_code': self.code, 'trade_time': self.tt[s:end], 'close': self.c[s:end],
                             'open': self.o[s:end], 'high': self.h[s:end], 'low': self.l[s:end],
                             'datetime': np.arange(n, dtype=np.int64)})


# ---------------------------------------------------------------- 引擎
def _num(x):
    return float(x)


def _pivot(p):
    d = ast.literal_eval(p) if isinstance(p, str) else p
    return {'zg': _num(d['zg']), 'zd': _num(d['zd']), 'gg': _num(d['gg']), 'dd': _num(d['dd']),
            'st': s2t(d['start_time']), 'et': s2t(d['end_time']),
            'lst': s2t(d['leave_start_time']), 'let': s2t(d['leave_end_time']),
            'lsp': _num(d['leave_start_price']), 'lep': _num(d['leave_end_price']),
            'tr': int(float(d['trend'])), 'fin': float(d['finished']), 'size': int(float(d['size'])),
            'aft': _num(d['aft_l_price']), 'ef': _num(d['enter_force']), 'lf': _num(d['leave_force']),
            'pf': _num(d['prev2_leave_force']), 'pep': _num(d['prev2_end_price'])}


def _tail(t):
    return {'st': s2t(t['start_time']), 'sp': float(t['start_price']), 'et': s2t(t['end_time']),
            'ep': float(t['end_price']), 'd': int(t['state'])}


def _line(l):
    return [s2t(l['start_time']), float(l['start_price']), s2t(l['end_time']), float(l['end_price'])]


def run_engine(stock, end):
    """在 [end-WINDOW, end) 上跑一遍四个级别。返回 (fx, levels)，levels[i] = (lines, pro_a, tails, buy_list)。"""
    code = stock.code
    date = str(stock.day[end - 1])
    d = stock.frame(end)
    fx = F.make_fenxing(code=code, date=date, dft=d, freq='1min')
    levels = []
    lines = []
    for lv in range(4):
        r = F.buy_sell(code=code, date=date, dft=fx.copy(), freq='1min', level=lv, lines=lines)
        if r is None:
            break
        _, lines, pro_a, tails, bl = r
        levels.append((lines, pro_a, tails, bl))
    return fx, levels


def screen(fx, levels):
    """analysis_pre_zss_V5 + analysis_zss 的选股条件。返回 (S, info)。"""
    if len(levels) < 4:
        return False, {}
    lines_l2 = levels[2][0]
    lines_l3, pro_a_l3, _, bl3 = levels[3]
    buy_type = ''
    for b in bl3:
        if b['subType'] in SEG_TYPES:
            continue
        buy_type = b['subType']
    # 原筛选要求 L3 至少 2 个中枢；28.8 万根 1 分钟线里 L3 多数只有 0~1 个中枢，所以这里 1 个以上就算出来，
    # 是否满足“至少 2 个”另记在 np3 里，回测时分别统计
    if not (len(pro_a_l3) >= 1 and buy_type == 'buy3'):
        return False, {}
    start = lines_l3[-2]['start_time']
    growed, _ = cal_growed_lines_V2(str_to_date(start), lines_l2)
    new_lines = O.restore_lines(growed[::-1])
    zs, _ = O.get_pivot(new_lines)
    pro = O.process_pivot(zs)
    arr = O.zs_arr_str(pro, fx)
    up = is_growed_zs_up_trend(arr)
    info = {'lst': s2t(start), 'g2': [_pivot(p) for p in arr], 'up': bool(up), 'np3': len(pro_a_l3)}
    ok_n = len(arr) == 2 if SCREEN_EXACT else len(arr) >= 2
    return ok_n and up and len(pro_a_l3) >= 2, info


def evaluate(stock, end):
    """时点 = 第 end-1 根 K 线收盘。返回这一时点的特征（全部是当下可知的）。"""
    rec = {'T': int(stock.t[end - 1]), 'px': float(stock.c[end - 1])}
    try:
        fx, levels = run_engine(stock, end)
    except Exception as e:                      # 窗口太短等：记下来，当作没有信号
        rec['err'] = '%s: %s' % (type(e).__name__, e)
        return rec
    keep_piv = {0: 0, 1: 2, 2: 4, 3: 3}          # 记录体积：L0 只要信号和当前段，L1~L3 带最近的线段和中枢
    keep_lines = {0: 0, 1: 8, 2: 12, 3: 6}
    for lv, (lines, pro_a, tails, bl) in enumerate(levels):
        d = {'buy': [b['subType'] for b in bl], 'tail': _tail(tails), 'np': len(pro_a)}
        if keep_piv[lv]:
            d['piv'] = [_pivot(p) for p in pro_a[-keep_piv[lv]:]]
        if keep_lines[lv]:
            d['lines'] = [_line(l) for l in lines[-keep_lines[lv]:]]
        rec['l%d' % lv] = d
    try:
        S, info = screen(fx, levels)
    except Exception as e:
        S, info = False, {'err': '%s: %s' % (type(e).__name__, e)}
    rec['S'] = bool(S)                                   # 原筛选：L3 ≥2 个中枢、次级别恰好 2 个抬高的中枢
    n2 = len(info.get('g2', []))
    rec['S1'] = bool(info.get('up')) and n2 == 2           # 日线三买（L3 ≥1 个中枢）+ 次级别恰好 2 个抬高的中枢
    rec['S2'] = bool(info.get('up')) and n2 >= 2           # 日线三买 + 次级别至少 2 个抬高的中枢（决定是否加盘中时点）
    if info:
        rec['scr'] = info
    return rec


def snapshot(stock, end, t_from):
    """画图用：时点 end 的 L1~L3 线段与中枢（t_from 以后的部分）。"""
    fx, levels = run_engine(stock, end)
    out = {'T': int(stock.t[end - 1])}
    for lv in (1, 2, 3):
        if lv >= len(levels):
            continue
        lines, pro_a, tails, bl = levels[lv]
        out['l%d' % lv] = {
            'lines': [_line(l) for l in lines if s2t(l['end_time']) >= t_from],
            'piv': [_pivot(p) for p in pro_a if s2t(ast.literal_eval(p)['end_time']) >= t_from],
            'buy': [b['subType'] for b in bl]}
    return out
