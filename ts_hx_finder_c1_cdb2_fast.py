# -*- coding: utf-8 -*-
"""
ts_hx_finder_c1_cdb2 的加速版：make_fenxing / buy_sell 结果与原版逐位一致，只是快。

原版慢在两处：
  1. make_fenxing 去包含时每合并一根就 df.drop(inplace=True)，每次都要复制整张表，O(n^2)；
     9.6 万根 1 分钟 K 线要合并 4 万多次，这一步占了整个请求的八成以上时间。
  2. judge_iterative / Seg / check_init_seg 里逐个 df1.iloc[i, j] 取值，每次十几微秒，
     buy_sell 里的 np.where(np.array(od_list) == x) 每段都把 od_list 重新转一遍数组。

这里把同样的步骤搬到 Python 列表 / numpy 数组上逐条照抄（比较顺序、取等号、
max/min 的取值、遇到包含后原地重比、多轮扫描直到长度不变，全部不变），
其余函数（get_pivot、process_pivot、各个买卖点判断、zs_arr_str 等）直接沿用原模块。

原模块里那些函数靠模块全局变量 df1 / od_list 取数据，所以这里的 buy_sell 会在和
原版相同的时机把它们写回 ts_hx_finder_c1_cdb2 模块，之后再调原模块的函数结果不变。

输入不是常规情形（索引不是 0..n-1 的 RangeIndex、高低价不是 float64 等）时自动退回原版实现。
"""
import numpy as np
import pandas as pd

import ts_hx_finder_c1_cdb2 as _o
from ts_hx_finder_c1_cdb2 import *  # noqa: F401,F403  其余函数原样导出，便于 from ... import xxx


def _plain_range_index(idx):
    return isinstance(idx, pd.RangeIndex) and idx.start == 0 and idx.step == 1


# ----------------------------------------------------------------------------------------------
# make_fenxing
# ----------------------------------------------------------------------------------------------
def _remove_inclusion(L, H, S):
    """原版 REMOVE INCLUSION 两层 while 的逐条等价实现。

    原版：i 从 0 开始，看第 i+1、i+2 两根是否包含；包含则按第 i+1 根低点是否高于第 i 根低点
    定方向，把合并结果写到第 i+2 根（保留第 i+2 根的 open/close/时间），删掉第 i+1 根，
    i 不动再比；不包含 i+1。循环条件 i <= len(df) - 4，即最后一根永远不会作为第 i+2 根参与。
    一轮扫完长度有变化就从头再扫一轮。

    这里用"输出栈 + 依次读入"做同一件事：out[-2]、out[-1] 就是第 i、i+1 根，读入的是第 i+2 根，
    每轮 O(n)。S 记录每根合并后 K 线对应原表的行号（取 open/close/时间用）。
    """
    while True:
        m = len(L)
        if m < 4:                       # 原版内层 while 一次都不执行，长度不变，结束
            return L, H, S
        oL = [L[0], L[1]]
        oH = [H[0], H[1]]
        oS = [S[0], S[1]]
        for k in range(2, m - 1):       # 第 m-1 根（最后一根）不参与
            l2 = L[k]
            h2 = H[k]
            l1 = oL[-1]
            h1 = oH[-1]
            if (l2 >= l1 and h2 <= h1) or (l2 <= l1 and h2 >= h1):
                if l1 > oL[-2]:
                    oL[-1] = max(l1, l2)
                    oH[-1] = max(h1, h2)
                else:
                    oL[-1] = min(l1, l2)
                    oH[-1] = min(h1, h2)
                oS[-1] = S[k]
            else:
                oL.append(l2)
                oH.append(h2)
                oS.append(S[k])
        oL.append(L[m - 1])
        oH.append(H[m - 1])
        oS.append(S[m - 1])
        if len(oL) == m:                # 本轮没有任何合并
            return oL, oH, oS
        L, H, S = oL, oH, oS


def make_fenxing(code, date, dft, freq):
    df = dft[['low', 'high', 'open', 'close', 'trade_time', 'datetime']]
    if not (_plain_range_index(df.index)
            and df['low'].dtype == np.float64 and df['high'].dtype == np.float64
            and all(isinstance(df[c].dtype, np.dtype) for c in df.columns)):
        return _o.make_fenxing(code, date, dft, freq)

    low = df['low'].to_numpy()
    high = df['high'].to_numpy()
    n = len(df)

    # 原版：while (low[i] <= low[i+1]) or (high[i] <= high[i+1]): i += 1
    stop = ~((low[:-1] <= low[1:]) | (high[:-1] <= high[1:]))
    hit = np.flatnonzero(stop)
    if len(hit) == 0:                   # 原版会一路走到越界报错，交给原版处理
        return _o.make_fenxing(code, date, dft, freq)
    i0 = int(hit[0])

    # REMOVE INCLUSION
    L, H, S = _remove_inclusion(low[i0:].tolist(), high[i0:].tolist(), list(range(i0, n)))

    S = np.asarray(S, dtype=np.intp)
    df = pd.DataFrame({
        'low': np.asarray(L, dtype=np.float64),
        'high': np.asarray(H, dtype=np.float64),
        'open': df['open'].to_numpy()[S],
        'close': df['close'].to_numpy()[S],
        'trade_time': df['trade_time'].to_numpy()[S],
        'datetime': df['datetime'].to_numpy()[S],
    })

    # get difenxing and dingfenxing（原版只用低点比较）
    nn = len(L)
    if nn > 2:
        a = df['low'].to_numpy()
        b = a[1:-1]
        top = (a[2:] < b) & (a[:-2] < b)
        bot = (a[2:] > b) & (a[:-2] > b)
        ul = [0] + np.where(top, 1, np.where(bot, -1, 0)).tolist() + [0]
    else:
        ul = [0, 0]
    df1 = pd.concat((df[['low', 'high']], pd.DataFrame(ul), df['datetime'], df['trade_time'], df['open'], df['close']),
                    axis=1)

    i = 0
    while ul[i] == 0 and i < len(df1) - 2:
        i = i + 1
    df1 = df1[i:]
    od = ul[i:]

    i = 0
    while (sum(abs(x) for x in od[i + 1:i + 4]) > 0 or od[i] == 0) and i < len(df1) - 2:
        i = i + 1
    df1 = df1[i:]
    df1.rename(columns={0: 'od'}, inplace=True)
    return df1


# ----------------------------------------------------------------------------------------------
# buy_sell
# ----------------------------------------------------------------------------------------------
def _judge_iterative(L, H, OD, od_list, prev_i, cur_i, d):
    """原版 judge_iterative + exist_new_extreme + exist_opposite 的逐条等价实现（列表取值）。"""
    n = len(L)
    while True:
        if cur_i + 4 >= n - 1:
            break
        if (cur_i - prev_i < 4) or (OD[cur_i] != d):
            cur_i += 1
            continue

        # exist_new_extreme(cur_i, d, 2, 3)
        lc = L[cur_i]
        hc = H[cur_i]
        found = False
        for j in (2, 3):
            if (H[cur_i + j] >= hc) if d == 1 else (lc >= L[cur_i + j]):
                cur_i = cur_i + j
                found = True
                break
        if found:
            continue

        k = 4
        if cur_i + k + 1 >= n - 1:
            break

        updated = False
        while True:
            p = cur_i + k
            # exist_opposite(cur_i, d, k)
            if OD[p] == -d and ((lc > L[p] and hc > H[p]) if d == 1 else (lc < L[p] and hc < H[p])):
                break
            # exist_new_extreme(cur_i, d, k, k)
            if (H[p] >= hc) if d == 1 else (lc >= L[p]):
                cur_i = p
                updated = True
                break
            else:
                k += 1
                if cur_i + k >= n - 1:
                    break

        if cur_i + k >= n - 1:
            break
        if updated:
            continue

        prev_i = cur_i
        cur_i = cur_i + k
        od_list.append(prev_i)
        d = -d


class _Arr:
    """buy_sell 期间用到的列数组：L/H 为 numpy 数组（取出来的值和 df1.iloc 一样是 numpy 标量），
    Lf/Hf 为同样数据的 Python 列表（只用于比较，速度快）。"""
    __slots__ = ('L', 'H', 'C2', 'Lf', 'Hf')

    def __init__(self, df1):
        self.L = df1.iloc[:, 0].to_numpy()
        self.H = df1.iloc[:, 1].to_numpy()
        self.C2 = df1.iloc[:, 2].to_numpy()
        self.Lf = self.L.tolist()
        self.Hf = self.H.tolist()


def _check_init_seg(A, start_l):
    # 与原版 check_init_seg 相同（包括打印）
    d = -A.C2[start_l[0]]
    if not ((d == 1 or d == -1) and (len(start_l) == 4)):
        print('initializing seg failed in  check_init_seg!')
    L, H = A.Lf, A.Hf
    if d == 1:
        return H[start_l[1]] < H[start_l[3]] and L[start_l[0]] < L[start_l[2]]
    else:
        return L[start_l[1]] > L[start_l[3]] and H[start_l[0]] > H[start_l[2]]


class _Seg:
    """与原版 Seg 逐行对应（包括向下段创新低时 vertex 拼接两次的写法），只是改为数组取值。"""

    def __init__(self, A, start_l):
        self.A = A
        self.start = start_l[0]
        if A.C2[start_l[0]] == 0:
            print("error init!")
        self.d = - A.C2[start_l[0]]

        self.finished = False
        self.vertex = start_l
        self.gap = False
        if self.d == 1:
            self.cur_extreme = A.H[start_l[3]]
            self.cur_extreme_pos = start_l[3]
            self.prev_extreme = A.H[start_l[1]]
        else:
            self.cur_extreme = A.L[start_l[3]]
            self.cur_extreme_pos = start_l[3]
            self.prev_extreme = A.L[start_l[1]]

    def grow(self, new_l):
        A = self.A
        L, H = A.Lf, A.Hf
        if 1 == self.d:  # rising seg
            if H[new_l[1]] >= self.cur_extreme:  # new extreme
                if L[new_l[0]] > self.prev_extreme:
                    self.gap = True
                else:
                    self.gap = False
                self.prev_extreme = self.cur_extreme
                self.cur_extreme = A.H[new_l[1]]
                self.cur_extreme_pos = new_l[1]

            else:  # no new extreme two cases to finish
                v = self.vertex
                if (self.gap == False and L[new_l[1]] < L[v[-1]]) or \
                        (self.gap == True and (H[v[-1]] < H[v[-3]]) and (L[v[-2]] < L[v[-4]])):
                    self.finished = True
                    self.vertex = [i for i in self.vertex if i <= self.cur_extreme_pos]
                    return True, self.vertex[-1]

            # seg continued
            self.vertex = self.vertex + new_l
            return False, 0

        else:
            if L[new_l[1]] <= self.cur_extreme:  # new extreme
                if H[new_l[0]] < self.prev_extreme:
                    self.gap = True
                else:
                    self.gap = False
                self.vertex = self.vertex + new_l
                self.prev_extreme = self.cur_extreme
                self.cur_extreme = A.L[new_l[1]]
                self.cur_extreme_pos = new_l[1]
            else:  # no new extreme two cases to finish
                v = self.vertex
                if (self.gap == False and H[new_l[1]] > H[v[-1]]) or \
                        (self.gap == True and (L[v[-1]] > L[v[-3]]) and (H[v[-2]] > H[v[-4]])):
                    self.finished = True
                    self.vertex = [i for i in self.vertex if i <= self.cur_extreme_pos]
                    return True, self.vertex[-1]

            # seg continued
            self.vertex = self.vertex + new_l
            return False, 0

    def getrange(self):
        if self.d == 1:
            return [self.A.L[self.start], self.cur_extreme, self.d]
        else:
            return [self.A.H[self.start], self.cur_extreme, self.d]

    def lines(self):
        r = self.getrange()
        return [(self.start, r[0]), (self.vertex[-1], r[1])]


def _pivot_to_db_str(p, tt_values, tt_by_dt):
    """与原版 Pivot1.to_db_str 输出完全相同的字符串；
    df1[df1['datetime']==x]['trade_time'].values[0]（取第一条匹配）改为查预先建好的字典。"""
    infoDict = {}
    infoDict['enter_d'] = str(p.enter_d)
    infoDict['zd'] = str(p.zd)
    infoDict['zg'] = str(p.zg)
    infoDict['dd'] = str(p.dd)
    infoDict['gg'] = str(p.gg)
    infoDict['start_index'] = str(p.start_index)
    infoDict['end_index'] = str(p.end_index)
    infoDict['start_time'] = tt_values[p.start_index]
    infoDict['end_time'] = tt_values[p.end_index]

    infoDict['size'] = str(p.size)
    infoDict['enter_force'] = str(p.enter_force)
    infoDict['leave_force'] = str(p.leave_force)
    infoDict['prev2_leave_force'] = str(p.prev2_force)
    infoDict['finished'] = str(p.finished)
    infoDict['leave_start_time'] = _first_tt(tt_by_dt, p.leave_start_time)
    infoDict['leave_end_time'] = _first_tt(tt_by_dt, p.leave_end_time)
    infoDict['leave_d'] = str(p.leave_d)
    infoDict['leave_start_price'] = str(p.leave_start_price)
    infoDict['leave_end_price'] = str(p.leave_end_price)
    infoDict['prev2_end_price'] = str(p.prev2_end_price)
    infoDict['mean'] = str(p.mean)
    infoDict['aft_l_price'] = str(p.aft_l_price)
    infoDict['finished'] = str(p.finished)
    infoDict['trend'] = str(p.trend)
    infoDict['level'] = str(p.level)
    return str(infoDict)


def _first_tt(tt_by_dt, key):
    try:
        return tt_by_dt[key]
    except (KeyError, TypeError):
        raise IndexError('index 0 is out of bounds for axis 0 with size 0')


def _build_tt_by_dt(df1):
    """datetime 值 -> 第一条该值所在行的 trade_time（与布尔筛选后取 values[0] 一致）。"""
    m = {}
    for k, v in zip(df1['datetime'].tolist(), df1['trade_time'].tolist()):
        if k not in m:
            m[k] = v
    return m


def buy_sell(code, date, dft, freq, level, lines):
    # 原版用 global df1 / od_list，原模块里的 get_pivot、买卖点等函数都靠它们，这里在同样的时机写回。
    df1 = dft
    _o.df1 = df1
    # print('df1', df1)
    if len(df1) <= 60:
        print('error!')
        return
    # remove those within 3 bars
    df1 = df1.reset_index(drop=True)
    _o.df1 = df1
    # print(df1)
    od_list = [0]
    _o.od_list = od_list
    if level == 0:
        print('od_list_before:')
        _judge_iterative(df1.iloc[:, 0].tolist(), df1.iloc[:, 1].tolist(), df1['od'].tolist(), od_list, 0, 0, 1)
        print('od_list_after:')
    else:
        for line in lines:
            od_list.append(line['end_index'])

    A = _Arr(df1)

    # generate seg
    start = 0
    while start < len(od_list) - 5:
        if _check_init_seg(A, od_list[start:start + 4]):
            break
        else:
            start = start + 1

    lines = []
    # np.where(np.array(od_list) == x)[0][0]：od_list 中第一个等于 x 的位置
    first_pos = {}
    for idx, v in enumerate(od_list):
        if v not in first_pos:
            first_pos[v] = idx

    i = start
    end = False
    while i <= len(od_list) - 4:
        se = _Seg(A, od_list[i:i + 4])
        label = False
        while label == False and i <= len(od_list) - 6:
            i = i + 2
            label, start = se.grow(od_list[i + 2:i + 4])
            if se.vertex[-1] > od_list[-3]:
                end = True

                lines += [se.lines()]
                break
        if end:
            break
        i = first_pos[se.vertex[-1]]
        lines += [se.lines()]
    low_list = df1.iloc[se.vertex[-1]:, 0]
    high_list = df1.iloc[se.vertex[-1]:, 1]

    low_extre = low_list.min()
    high_extre = high_list.max()
    if se.finished == True:
        if lines[-1][0][1] < lines[-1][1][1]:  # d==1
            lines += [[(se.vertex[-1], lines[-1][1][1]), (low_list.idxmin(), low_extre)]]
        else:
            lines += [[(se.vertex[-1], lines[-1][1][1]), (high_list.idxmax(), high_extre)]]

    else:
        if lines[-1][0][1] < lines[-1][1][1]:  # d==1
            if low_extre > lines[-1][0][1]:
                lines[-1] = [(lines[-1][0][0], lines[-1][0][1]), (high_list.idxmax(), high_extre)]
            else:
                if low_list.idxmin() - se.vertex[-1] >= 10:
                    lines += [[(se.vertex[-1], lines[-1][1][1]), (low_list.idxmin(), low_extre)]]
        else:

            if high_extre < lines[-1][0][1]:
                lines[-1] = [(lines[-1][0][0], lines[-1][0][1]), (low_list.idxmin(), low_extre)]
            else:
                if high_list.idxmax() - se.vertex[-1] >= 10:
                    lines += [[(se.vertex[-1], lines[-1][1][1]), (high_list.idxmax(), high_extre)]]

    lines_arr = _o.cook_lines_arr(lines, df1)
    a, tails = _o.get_pivot(lines)
    pro_a = _o.process_pivot(a)
    pro_a_arr = []
    if len(pro_a) > 0:
        tt_values = df1['trade_time'].values
        tt_by_dt = _build_tt_by_dt(df1)
        for p in pro_a:
            pro_a_arr.append(_pivot_to_db_str(p, tt_values, tt_by_dt))
    tailsDict = _o.cook_tails_dict(tails, df1)

    buy_list = []
    signal, interval = _o.buy_point1(pro_a, tails)
    db_freq = '30min'
    if level == 3:
        db_freq = 'D'
    elif level == 2:
        db_freq = '30min'
    elif level == 1:
        db_freq = '5min'
    elif level == 0:
        db_freq = '1min'
    if signal:
        buy_list.append({'type': 'buy', 'subType': 'buy1', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('buy'),
                             subType=str('buy1'), freq=str(db_freq), weiInfo=str(pro_a[-1].get_wei_info(tails)))
    signal, interval = _o.buy_point3_des(pro_a, tails)
    if signal:
        buy_list.append({'type': 'buy', 'subType': 'buy3', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('buy'),
                             subType=str('buy3'), freq=str(db_freq), weiInfo=str(pro_a[-1].get_wei_info(tails)))
    signal, interval = _o.buy_point23(pro_a, tails)
    if signal:
        buy_list.append({'type': 'buy', 'subType': 'buy23', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('buy'),
                             subType=str('buy23'), freq=str(db_freq), weiInfo=str(pro_a[-1].get_wei_info(tails)))
    signal, interval = _o.buy_point2_2(pro_a, tails)
    if signal:
        buy_list.append({'type': 'buy', 'subType': 'buy2', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('buy'),
                             subType=str('buy2'), freq=str(db_freq), weiInfo=str(pro_a[-1].get_wei_info(tails)))
    signal, interval = _o.sell_point1_2(pro_a, tails)
    if signal:
        buy_list.append({'type': 'sell', 'subType': 'sell1', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('sell'),
                             subType=str('sell1'), freq=str(db_freq), weiInfo=str(pro_a[-1].get_wei_info(tails)))

    signal, interval = _o.sell_point3_ris_2(pro_a, tails)
    if signal:
        buy_list.append({'type': 'sell', 'subType': 'sell3', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('sell'),
                             subType=str('sell3'), freq=str(db_freq), weiInfo=str(pro_a[-1].get_wei_info(tails)))
    signal, interval = _o.sell_point2_2(pro_a, tails)
    if signal:
        buy_list.append({'type': 'sell', 'subType': 'sell2', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('sell'),
                             subType=str('sell2'), freq=str(db_freq), weiInfo=str(pro_a[-1].get_wei_info(tails)))
    signal, interval = _o.seg_buy(lines[-5:])
    if signal:
        buy_list.append({'type': 'buy', 'subType': 'seg_buy', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('buy'),
                             subType=str('seg_buy'), freq=str(db_freq),
                             weiInfo=str(_o.get_seg_wei_info(lines, True, interval)))

    signal, interval = _o.seg_sell(lines[-5:])
    if signal:
        buy_list.append({'type': 'sell', 'subType': 'seg_sell', 'code': code, 's_price': interval})
        _o.create_day_record(code=str(code), date=str(date), type=str('sell'),
                             subType=str('seg_sell'), freq=str(db_freq),
                             weiInfo=str(_o.get_seg_wei_info(lines, False, interval)))

    print('buy_list_arr', buy_list)
    return df1, lines_arr, pro_a_arr, tailsDict, buy_list
