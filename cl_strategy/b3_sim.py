# -*- coding: utf-8 -*-
"""
日线三买 + 次级别一买：买卖规则、组合回测、统计。读 b3_walk.py 产出的逐时点记录（out/rec2），不再跑引擎。

级别：L3 = 日线级别，L2 = 次级别（30 分钟），L1（5 分钟）、L0（1 分钟线段）用来做区间套。

建仓前提（三买成立，不考虑中枢扩张）
    某时点筛选为真（日线三买 + 次级别两个依次抬高的中枢，同 YQQJT2026_8）→ 记下日线中枢 Z3（ZG、ZD）、
    离开段高点 H、三买回抽段（L3 当前段）的起点。之后只要 L3 最后的信号仍是 buy3、仍是同一个中枢、
    同一段回抽，并且回抽低点和现价都高于 ZG，三买就一直有效；一旦碰到 ZG 就作废（那是中枢扩张，不做）。

入场：回抽段里的次级别第一类买点 + 区间套
    ① L2（次级别）背驰：回抽里至少有 1 个 L2 中枢（回抽是一个完整的次级别走势）；取最后一个中枢 B，
       进入 B 的那段 b，离开 B 以后到现在的这一段 c（从 B 的离开段起点算到当前低点）。
       c 创出低于 b 的新低、跌破 B 的 ZD，且 c 的力度弱于 b → 背驰。
       回抽里有两个依次走低的 L2 中枢时就是“趋势背驰”（a+A+b+B+c），只有一个时是“盘整背驰”。
       力度 = 涨跌幅 ÷ 经历的 1 分钟 K 线根数（与引擎 seg_force 同一思路）。
    ② L1 区间套：当前 L2 下跌段内部，L1 也背驰（同样的比较，在下一级别上）——背驰段里的背驰段；
    ③ L0 转折：最新的 1 分钟线段已经掉头向上。
    三者同时满足，下一根 1 分钟 K 线开盘买入（涨停开盘买不到就放弃）。每段 L2 下跌段只买一次，每个三买最多两次。

出场（第三类买点买卖法 + 区间套），全部 T+1：
    a. 一买失败：跌破入场那段 L2 下跌段的低点 → 卖出；
    b. 三买失败：入场后的次级别向上走势（L3 新的一段）结束时没有超过 H → 卖出；
    c. 上移背驰：价格超过 H 以后，L2 出现向上背驰（与入场对称）且 L1 也向上背驰 → 卖出；
    d. 第三类卖点：价格超过 H 以后 L2 出现三卖，或 L3 出现一卖/三卖 → 卖出。
    信号在某时点收盘后出现，下一根 K 线开盘成交；当天买的挪到下一个交易日开盘；跌停开盘顺延。
成本：佣金双边万 2.5、印花税卖出万 5、滑点双边万 5。组合：100 万，最多 10 只，每只按前一日净值的 1/10 买入。

对照组（只改一处）：
    筛选口径：S = 原筛选（L3 至少 2 个中枢）；S1 = 主策略（日线三买，L3 1 个中枢起算）；S2 = 次级别 ≥2 个抬高的中枢；
          B3 = 只要日线三买（不看次级别中枢，判断时点多数只有收盘）
    入场：A 主策略；A2 不等 L0 掉头；B 只做趋势背驰（两个走低的 L2 中枢）；A0 回抽里没有 L2 中枢时，
          直接拿前一段 L2 下跌段比较；E 改用引擎自带的 L2 buy1；M 的 L2 背驰改用 30 分钟 MACD 柱面积。
"""
import gzip
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
OUT = os.path.join(HERE, 'out')
REC = os.path.join(OUT, 'rec2')
START_DAY = 20230103
END_DAY = 20261030
BASE_DAY = 20220101              # 价格数组从这天开始保留（回抽段、MACD 预热都够用）
COST_BUY = 0.00025 + 0.0005
COST_SELL = 0.00025 + 0.0005 + 0.0005
MAX_POS = 10
INIT_CASH = 1000000.0
LIMIT = 0.097                    # 主板涨跌停 10%，开盘价离昨收 ≥ 9.7% 视为涨停/跌停，成交不了
MAX_ENTRIES_PER_SETUP = 2
SEG_TYPES = ('seg_buy', 'seg_sell')
SCREENS = {'S1': '日线三买 + 次级别两个抬高的中枢（主策略）',
           'S': '原筛选（另要求日线级别至少 2 个中枢）',
           'S2': '日线三买 + 次级别至少两个抬高的中枢',
           'B3': '只要日线三买（不看次级别中枢）',
           'S1e': '同 S1，但“回抽不破 ZG”按引擎判断（回抽段当前端点高于 ZG）',
           'Se': '同 S，但“回抽不破 ZG”按引擎判断',
           'B3e': '同 B3，但“回抽不破 ZG”按引擎判断',
           'Q1': '回抽中直接找（不等引擎标三买）：离开段里次级别恰好两个抬高的中枢',
           'Q2': '回抽中直接找：离开段里次级别至少两个抬高的中枢',
           'Q0': '回抽中直接找：不看离开段的次级别中枢'}
ENTRIES = {'A': 'L2 背驰 + L1 背驰 + L0 掉头（主策略）',
           'A2': 'L2 背驰 + L1 背驰（不等 L0 掉头）',
           'B': '只做趋势背驰（回抽里两个依次走低的 L2 中枢）',
           'A0': '回抽里没有 L2 中枢时也做（和前一段 L2 下跌段比）',
           'E': 'L2 用引擎自带的 buy1 + L1 背驰 + L0 掉头',
           'M': 'L2 背驰改用 30 分钟 MACD 柱面积比较',
           'A1': 'L2 背驰 + L1 背驰或 L1 已从低点掉头',
           'C2': '次级别二买：一买之后回落不破一买低点，L1 背驰或掉头时买'}
R_STOP = '一买失败（跌破背驰段低点）'
R_B3FAIL = '三买失败（反弹没过 H 就出现次级别卖点）'
R_TRAIL = '创新高后跌破前一个次级别低点'
R_TOPDIV = '上移背驰（过 H 后次级别一卖）'
R_SELL3 = '次级别第三类卖点'
R_L3 = '日线级别卖点（L3 一卖/三卖）'
R_END = '回测结束平仓'


# ---------------------------------------------------------------- 数据
class Px:
    """一只股票的 1 分钟线（2022 年起，够算回抽段和 MACD）；回测期（含前 5 个交易日）是其中的一段。"""

    def __init__(self, code):
        a = np.load(os.path.join(DATA, code + '.npz'))
        t = a['t']
        s0 = int(np.searchsorted(t, BASE_DAY * 10000))
        self.bt = t[s0:]
        self.bl, self.bh, self.bc = a['l'][s0:], a['h'][s0:], a['c'][s0:]
        self._m30 = None
        day = self.bt // 10000
        days = np.unique(day)
        k = max(0, int(np.searchsorted(days, START_DAY)) - 5)
        s = int(np.searchsorted(day, days[k]))
        self.code = code
        self.t = self.bt[s:]
        self.o, self.h, self.l, self.c = a['o'][s0 + s:], self.bh[s:], self.bl[s:], self.bc[s:]
        self.day = self.t // 10000
        cut = np.flatnonzero(np.diff(self.day)) + 1
        self.day_start = np.concatenate(([0], cut))
        self.day_end = np.concatenate((cut, [len(self.t)]))
        self.days = self.day[self.day_start]
        self.day_close = self.c[self.day_end - 1]
        prev = np.concatenate(([np.nan], self.day_close[:-1]))
        self.prev_close_of_bar = np.repeat(prev, self.day_end - self.day_start)

    def idx(self, T):
        """时间 T 那根（或之前最后一根）K 线的下标。"""
        return int(np.searchsorted(self.t, T, side='right')) - 1

    def extreme(self, st, T, d):
        """st（不含）到 T（含）之间的最低价（d=-1）或最高价（d=1），以及出现的时间。"""
        i0 = int(np.searchsorted(self.bt, st, side='right'))
        i1 = int(np.searchsorted(self.bt, T, side='right'))
        if i1 <= i0:
            return None, None
        if d < 0:                                   # 同价取最后一次出现（双底时对齐到最近的那段）
            k = i1 - 1 - int(np.argmin(self.bl[i0:i1][::-1]))
            return float(self.bl[k]), int(self.bt[k])
        k = i1 - 1 - int(np.argmax(self.bh[i0:i1][::-1]))
        return float(self.bh[k]), int(self.bt[k])

    def macd30(self):
        """30 分钟 MACD 柱（2×(DIF−DEA)，12/26/9），按每根 30 分钟 K 线的最后一分钟时间索引。"""
        if self._m30 is None:
            t = self.bt
            hm = t % 10000
            buckets = np.array([1000, 1030, 1100, 1130, 1330, 1400, 1430, 1500])
            key = (t // 10000) * 10000 + buckets[np.minimum(np.searchsorted(buckets, hm), 7)]
            last = np.concatenate((np.flatnonzero(np.diff(key)), [len(key) - 1]))
            close = pd.Series(self.bc[last])
            dif = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
            dea = dif.ewm(span=9, adjust=False).mean()
            self._m30 = (t[last], (2 * (dif - dea)).to_numpy())
        return self._m30

    def macd_area(self, st, et, d, T):
        """[st, et] 这段经过的 30 分钟 K 线里与方向 d 同号的 MACD 柱面积；只用 T 以前已走完的 K 线。"""
        tt, hist = self.macd30()
        k0 = int(np.searchsorted(tt, st, side='left'))
        k1 = int(np.searchsorted(tt, min(et, T), side='right'))
        if k1 <= k0:
            return 0.0
        h = hist[k0:k1] * d
        return float(h[h > 0].sum())

    def nbars(self, t0, t1):
        return int(np.searchsorted(self.bt, t1, side='right') - np.searchsorted(self.bt, t0, side='right'))

    def next_day_first(self, i):
        d = int(np.searchsorted(self.days, self.day[i], side='right'))
        return int(self.day_start[d]) if d < len(self.days) else None

    def sell_index(self, i, entry_day):
        """在第 i 根开盘卖：当天买的挪到下一个交易日开盘；跌停开盘顺延到下一个交易日。"""
        if i is None or i >= len(self.t):
            return None
        if self.day[i] == entry_day:
            i = self.next_day_first(i)
        for _ in range(10):
            if i is None:
                return None
            pc = self.prev_close_of_bar[i]
            if not (pc == pc) or self.o[i] > pc * (1 - LIMIT):
                return i
            i = self.next_day_first(i)
        return i


def load_records(code):
    with gzip.open(os.path.join(REC, code + '.jsonl.gz'), 'rt', encoding='utf-8') as f:
        recs = [json.loads(x) for x in f]
    recs.sort(key=lambda r: (r['T'], r.get('k') == 'c'))
    return recs


# ---------------------------------------------------------------- 背驰
def force(px, st, sp, et, ep):
    return abs(ep / sp - 1) / max(px.nbars(st, et), 1)


def _strength(px, seg, measure, T):
    st, sp, et, ep = seg
    if measure == 'macd':
        return px.macd_area(st, et, 1 if ep > sp else -1, T)
    return force(px, st, sp, et, ep)


def _done_lines(lv):
    """已完成的线段（记录里的 lines 最后一条就是当前段 tail，去掉）。"""
    lines = lv.get('lines') or []
    t = lv['tail']
    if lines and lines[-1][0] == t['st']:
        return lines[:-1]
    return lines


def _lines_with_tail(lv):
    t = lv['tail']
    return _done_lines(lv) + [[t['st'], t['sp'], t['et'], t['ep']]]


def diverge(px, lv, t_from, d, seg, ext, ext_t, allow_nopiv=False, measure='slope', T=None):
    """lv 级别上，走到极值 ext（时间 ext_t）的这段同向走势，相对前一个同向段是否背驰。
    seg = [起点时间, 起点价]：当前这一段（方向 d，-1 向下 / 1 向上）的起点。
    有中枢（起点在 t_from 以后、seg 以前）：取最后一个 B；b = 进入 B 的同向段（B 从回抽起点直接开始时用 B 的第一段），
        c = 从 B 的离开段起点到极值；c 创新极值、离开 B（跌破 ZD / 升破 ZG），且力度弱于 b。
    没中枢（allow_nopiv）：b = seg 之前、t_from 以后的前一段同向段。
    力度：涨跌幅 ÷ 1 分钟 K 线根数（measure='slope'）或 30 分钟 MACD 柱面积（'macd'）。返回背驰信息或 None。"""
    lines = _lines_with_tail(lv)
    sst, ssp = seg
    pivs = [p for p in (lv.get('piv') or []) if t_from <= p['st'] <= sst]
    if pivs:
        P = pivs[-1]
        b = next((l for l in lines if l[2] == P['st'] and (l[3] - l[1]) * d > 0), None) or \
            next((l for l in lines if l[0] == P['st'] and (l[3] - l[1]) * d > 0), None)
        if b is None:
            return None
        cst, csp = (P['lst'], P['lsp']) if (P['lst'] <= sst and (P['lsp'] - ext) * d < 0) else (sst, ssp)
        edge = P['zd'] if d < 0 else P['zg']
        if not ((ext - b[3]) * d > 0 and (ext - edge) * d > 0):
            return None
        kind = '盘整背驰'
        if len(pivs) >= 2 and ((pivs[-1]['zg'] < pivs[-2]['zd']) if d < 0 else (pivs[-1]['zd'] > pivs[-2]['zg'])):
            kind = '趋势背驰'
        npiv, Pinfo = len(pivs), [P['zg'], P['zd'], P['st'], P['et']]
    else:
        if not allow_nopiv:
            return None
        prev = [l for l in lines if l[0] >= t_from and l[2] <= sst and (l[3] - l[1]) * d > 0]
        if not prev:
            return None
        b = prev[-1]
        if (ext - b[3]) * d <= 0:
            return None
        cst, csp, kind, npiv, Pinfo = sst, ssp, '无中枢', 0, None
    c = [cst, csp, ext_t, ext]
    fb, fc = _strength(px, b, measure, T), _strength(px, c, measure, T)
    if fc >= fb:
        return None
    return {'kind': kind, 'b': b, 'c': c, 'P': Pinfo, 'npiv': npiv, 'fb': fb, 'fc': fc}


TOL = 0.003                      # 价格容差：引擎线段端点与 1 分钟最低/最高价对齐时允许 0.3% 的差


def _near(a, b):
    return abs(a - b) <= TOL * abs(b)


def _turned(tail, d, ext, ext_t):
    """tail 是否已经从极值 ext 处反向（方向 -d），按时间或价格对齐。"""
    return tail['d'] == -d and (tail['st'] >= ext_t or _near(tail['sp'], ext))


def _leg_into(lv, d, ext, ext_t):
    """lv 级别上走到极值 ext（时间 ext_t）的同向段的起点 [时间, 价格]：当前段同向且在 ext_t 以前开始，
    或者当前段已经从这个极值反向（上一段就是走到极值的那段）。否则 None。"""
    t = lv['tail']
    lines = _done_lines(lv)
    if t['d'] == d:
        return [t['st'], t['sp']] if t['st'] < ext_t else None
    if lines and _turned(t, d, ext, ext_t) and (lines[-1][3] - lines[-1][1]) * d > 0 and lines[-1][0] < ext_t:
        return [lines[-1][0], lines[-1][1]]
    return None


# ---------------------------------------------------------------- 三买
def _last_type(buy):
    t = ''
    for b in buy:
        if b not in SEG_TYPES:
            t = b
    return t


def _is_setup(r, screen):
    screen = screen.rstrip('e')
    if screen != 'B3':
        return bool(r.get(screen))
    l3 = r.get('l3')
    return bool(l3 and l3.get('piv') and _last_type(l3['buy']) == 'buy3' and l3['tail']['d'] == -1
                and l3['tail']['ep'] > l3['piv'][-1]['zg'])


def _early_setup(r, px, need):
    """不等引擎标出三买：日线级别（L3）最后一个中枢 B3 的离开段向上、离开段高点 H 在 ZG 之上，现在正从 H 回抽，
    回抽的实际最低价还在 ZG 之上——这就是正在形成的三买，回抽里的次级别一买就是三买点。
    引擎要等回抽走出足够的次级别结构才把 L3 当前段改成向下，那时回抽低点往往已经过去，所以这里直接用 L3 的离开段
    和价格判断。need：'eq2' 离开段里次级别恰好两个依次抬高的中枢（同筛选），'ge2' 至少两个，None 不要求。"""
    l3 = r['l3']
    if not l3.get('piv'):
        return None
    P = l3['piv'][-1]
    t = l3['tail']
    if not P['lep'] > P['lsp']:
        return None
    if not ((t['d'] == 1 and t['st'] == P['lst']) or (t['d'] == -1 and t['st'] == P['let'] and P['lst'] < P['let'])):
        return None
    T = r['T']
    H, H_t = px.extreme(P['lst'], T, 1)
    if H is None or H <= P['zg'] or H_t >= T:
        return None
    lo, _ = px.extreme(H_t, T, -1)
    if lo is None or lo <= P['zg']:
        return None
    g = [q for q in (r['l2'].get('piv') or []) if P['lst'] <= q['st'] <= H_t]
    rising = all(g[i]['zg'] >= g[i - 1]['zg'] and g[i]['zd'] >= g[i - 1]['zd'] for i in range(1, len(g)))
    if need == 'eq2' and not (len(g) == 2 and rising):
        return None
    if need == 'ge2' and not (len(g) >= 2 and rising):
        return None
    # 回抽起点：L2 上从 H 开始的那一段的起点（引擎的端点时间），找不到就用 H 出现的时间
    cand = [x for x in _lines_with_tail(r['l2']) if x[0] >= P['lst'] and abs(x[1] - H) <= 0.005 * H and x[3] < x[1]]
    pull_st = cand[-1][0] if cand else H_t
    return {'zg': P['zg'], 'zd': P['zd'], 'gg': P['gg'], 'dd': P['dd'], 'zst': P['st'], 'zet': P['et'],
            'H': H, 'pull_st': min(pull_st, H_t), 'lst': P['lst'], 'g2': g, 'np3': l3.get('np'), 't_S': T,
            'n_entries': 0}


def _setup_from(r):
    z = r['l3']['piv'][-1]
    tail = r['l3']['tail']
    scr = r.get('scr') or {}
    return {'zg': z['zg'], 'zd': z['zd'], 'gg': z['gg'], 'dd': z['dd'], 'zst': z['st'], 'zet': z['et'],
            'H': tail['sp'], 'pull_st': tail['st'], 'lst': scr.get('lst'), 'g2': scr.get('g2', []),
            'np3': scr.get('np3', r['l3'].get('np')), 't_S': r['T'], 'n_entries': 0}


def _setup_valid(s, r, px, strict=True):
    l3 = r.get('l3')
    if not l3 or _last_type(l3['buy']) != 'buy3' or not l3.get('piv'):
        return False
    z = l3['piv'][-1]
    t = l3['tail']
    if not (z['st'] == s['zst'] and abs(z['zg'] - s['zg']) < 1e-9 and t['st'] == s['pull_st'] and t['d'] == -1
            and r['px'] > s['zg'] and t['ep'] > s['zg']):
        return False
    if not strict:                                          # 引擎口径：只看回抽段当前端点
        return True
    lo, _ = px.extreme(s['pull_st'], r['T'], -1)
    return lo is not None and lo > s['zg']                  # 回抽最低价一直在 ZG 之上（不考虑中枢扩张）


def _entry_sig(r, s, px, variant, strict=True):
    """返回 (入场信息, 止损价) 或 None。止损价 = 背驰段（c）的实际最低价。"""
    l2, l1, l0 = r.get('l2'), r.get('l1'), r.get('l0')
    if not (l2 and l1 and l0):
        return None
    T = r['T']
    t2 = l2['tail']
    if t2['d'] != -1 or t2['st'] < s['pull_st']:
        return None
    lo, lo_t = px.extreme(t2['st'], T, -1)                   # 这段 L2 下跌段到现在的最低点
    if lo is None or (strict and lo <= s['zg']):
        return None
    measure = 'macd' if variant == 'M' else 'slope'
    if variant == 'C2':
        return _entry_2buy(r, s, px, lo, lo_t, strict)
    if variant == 'E':
        if _last_type(l2['buy']) != 'buy1':
            return None
        dv2 = {'kind': '引擎 buy1', 'b': None, 'c': [t2['st'], t2['sp'], lo_t, lo], 'P': None, 'npiv': 0}
    else:
        dv2 = diverge(px, l2, s['pull_st'], -1, [t2['st'], t2['sp']], lo, lo_t,
                      allow_nopiv=(variant == 'A0'), measure=measure, T=T)
        if dv2 is None or (variant == 'B' and dv2['kind'] != '趋势背驰'):
            return None
    # L1 区间套：走到同一个低点的 L1 段，相对前一个 L1 下跌段也背驰（比较范围从 L2 中枢 B 开始）
    seg1 = _leg_into(l1, -1, lo, lo_t)
    t_from1 = dv2['P'][2] if dv2.get('P') else t2['st']
    dv1 = diverge(px, l1, t_from1, -1, seg1, lo, lo_t, allow_nopiv=True, T=T) if seg1 else None
    if dv1 is None:
        if variant == 'A1' and _turned(l1['tail'], -1, lo, lo_t):      # 对照：L1 不要求背驰，已从低点掉头即可
            dv1 = {'kind': 'L1 已掉头', 'b': None, 'c': None, 'fb': None, 'fc': None}
        else:
            return None
    if variant != 'A2':                                      # L0：1 分钟线段已经从低点掉头向上
        if not (_turned(l0['tail'], -1, lo, lo_t) or _turned(l1['tail'], -1, lo, lo_t)):
            return None
    return {'l2': dv2, 'l1': dv1}, lo


def _entry_2buy(r, s, px, lo, lo_t, strict):
    """对照组 C2：次级别第二类买点。回抽的最低点 L 是一个次级别一买（L2 在 L 处背驰），之后反弹、再回落，
    这次回落的低点高于 L，并且 L1 在这个低点背驰或已经掉头、L0 掉头向上。止损 = L。"""
    l2, l1, l0 = r['l2'], r['l1'], r['l0']
    T = r['T']
    t2 = l2['tail']
    lp, lp_t = px.extreme(s['pull_st'], T, -1)              # 回抽到现在的最低点
    if lp is None or (strict and lp <= s['zg']) or not (t2['st'] > lp_t and lo > lp):
        return None
    seg = next((x for x in reversed(_lines_with_tail(l2)) if x[3] < x[1] and x[0] < lp_t <= x[2]), None)
    if seg is None:
        return None
    dv_b1 = diverge(px, l2, s['pull_st'], -1, [seg[0], seg[1]], lp, lp_t, allow_nopiv=True, T=T)
    if dv_b1 is None:
        return None
    seg1 = _leg_into(l1, -1, lo, lo_t)
    dv1 = diverge(px, l1, t2['st'], -1, seg1, lo, lo_t, allow_nopiv=True, T=T) if seg1 else None
    turned1 = _turned(l1['tail'], -1, lo, lo_t)
    if dv1 is None and not turned1:
        return None
    if not (_turned(l0['tail'], -1, lo, lo_t) or turned1):
        return None
    dv_b1 = dict(dv_b1, kind='二买（一买' + dv_b1['kind'] + '）')
    return {'l2': dv_b1, 'l1': dv1 or {'kind': 'L1 已掉头', 'b': None, 'c': None, 'fb': None, 'fc': None}}, lp


# ---------------------------------------------------------------- 单只股票
def stock_trades(code, recs, px, screen='S1', variant='A'):
    trades = []
    setup = None
    pos = None
    used = set()
    seen = set()                 # 出现过、且至少有一个时点有效的三买
    strict = not screen.endswith('e')
    entries = {}
    for r in recs:
        T = r['T']
        if 'err' in r or 'l3' not in r:
            continue
        # ---- 持仓：先看止损是否已经发生，再看信号出场
        if pos is not None:
            ti = px.idx(T)
            if pos['stop_i'] is not None and pos['stop_i'] <= ti:
                _close(pos, px, pos['stop_i'], pos['stop_px'], R_STOP, trades)
                pos = None
            else:
                pos['maxh'] = max(pos['maxh'], float(px.h[pos['ei']:ti + 1].max()))
                reason = _exit_signal(r, pos, px)
                if reason:
                    k = px.sell_index(ti + 1, pos['entry_day'])
                    if k is not None and (pos['stop_i'] is None or k < pos['stop_i']):
                        _close(pos, px, k, px.o[k], reason, trades)
                        pos = None
                    elif pos['stop_i'] is not None:
                        _close(pos, px, pos['stop_i'], pos['stop_px'], R_STOP, trades)
                        pos = None
        # ---- 三买是否成立/仍有效
        if screen.startswith('Q'):
            ns = _early_setup(r, px, {'Q1': 'eq2', 'Q2': 'ge2'}.get(screen))
            if ns is not None:
                ns['n_entries'] = entries.get((ns['zst'], ns['pull_st']), 0)
                seen.add((ns['zst'], ns['pull_st']))
            setup = ns
        elif _is_setup(r, screen):
            ns = _setup_from(r)
            key = (ns['zst'], ns['pull_st'])
            if setup is None or key != (setup['zst'], setup['pull_st']):
                ns['n_entries'] = entries.get(key, 0)       # 同一个三买（同一中枢、同一段回抽）累计入场次数
                setup = ns
        if not screen.startswith('Q'):
            if setup is not None and not _setup_valid(setup, r, px, strict):
                setup = None
            if setup is not None:
                seen.add((setup['zst'], setup['pull_st']))
        # ---- 入场
        if pos is None and setup is not None and setup['n_entries'] < MAX_ENTRIES_PER_SETUP:
            sig = _entry_sig(r, setup, px, variant, strict)
            if sig is None:
                continue
            info, stop = sig
            leg = (setup['zst'], setup['pull_st'], r['l2']['tail']['st'])
            if leg in used:
                continue
            ei = px.idx(T) + 1
            if ei >= len(px.t) or px.day[ei] > END_DAY:
                continue
            pc = px.prev_close_of_bar[ei]
            if pc == pc and px.o[ei] >= pc * (1 + LIMIT):
                continue                                    # 涨停开盘，买不到
            if px.o[ei] <= stop:
                continue                                    # 开盘已经跌破背驰段低点
            stop = stop * (1 - TOL)                         # 跌破背驰段低点 0.3% 才算一买失败（避开 1 跳的假破）
            used.add(leg)
            setup['n_entries'] += 1
            entries[(setup['zst'], setup['pull_st'])] = setup['n_entries']
            entry_day = int(px.day[ei])
            si, spx = _stop_exit(px, ei, stop, entry_day)
            pos = {'code': code, 'sig_T': T, 'ei': ei, 'entry_T': int(px.t[ei]), 'entry_px': float(px.o[ei]),
                   'entry_day': entry_day, 'stop': stop, 'stop_i': si, 'stop_px': spx, 'H': setup['H'],
                   'maxh': float(px.o[ei]), 'setup': {k: v for k, v in setup.items() if k != 'g2'},
                   'g2': setup['g2'], 'sig': info, 'l3_tail_at_entry': r['l3']['tail']['st'],
                   'snap': {lv: {k: r[lv].get(k) for k in ('lines', 'piv', 'tail', 'buy')} for lv in ('l1', 'l2', 'l3')},
                   'ty2': _last_type(r['l2']['buy']), 'ty3': _last_type(r['l3']['buy'])}
    if pos is not None:
        if pos['stop_i'] is not None:
            _close(pos, px, pos['stop_i'], pos['stop_px'], R_STOP, trades)
        else:
            k = len(px.t) - 1
            _close(pos, px, k, px.c[k], R_END, trades)
    return trades, len(seen)


def _stop_exit(px, ei, stop, entry_day):
    """入场后第一次跌破 stop 的出场（下标、价格）。"""
    hit = np.flatnonzero(px.l[ei:] < stop)
    if len(hit) == 0:
        return None, None
    j = ei + int(hit[0])
    k = px.sell_index(j, entry_day)
    if k is None:
        return None, None
    if k == j:                                   # 当根 K 线跌破：按止损价成交（开盘就低于止损价则按开盘价）
        return k, min(float(px.o[k]), stop)
    return k, float(px.o[k])


def _exit_signal(r, pos, px):
    l3, l2, l1 = r.get('l3'), r.get('l2'), r.get('l1')
    if not (l3 and l2 and l1):
        return None
    t3 = l3['tail']
    ty3, ty2 = _last_type(l3['buy']), _last_type(l2['buy'])
    if ty3 in ('sell1', 'sell3') and ty3 != pos['ty3']:          # 入场后新出现的日线级别一卖/三卖
        return R_L3
    above = pos['maxh'] > pos['H']
    if ty2 == 'sell1' and ty2 != pos['ty2']:                     # 入场后新出现的次级别一卖
        return R_TOPDIV if above else R_B3FAIL
    # b. 入场后的次级别向上走势结束（L3 出现新的向下段），高点没过 H
    if t3['d'] == -1 and t3['st'] > pos['entry_T'] and t3['sp'] <= pos['H']:
        return R_B3FAIL
    # b'. 次级别结构转弱：入场后最近一段已完成的 L2 下跌段的低点被跌破（反弹的次级别走势被破坏）
    downs = [x for x in _done_lines(l2) if x[3] < x[1] and x[0] >= pos['entry_T']]
    if downs:
        lo_after, _ = px.extreme(downs[-1][2], r['T'], -1)
        if lo_after is not None and lo_after < downs[-1][3] * (1 - TOL):
            return R_TRAIL if above else R_B3FAIL
    if ty2 == 'sell3' and ty2 != pos['ty2']:
        return R_SELL3
    if not above:
        return None
    # c. 上移背驰：L2 当前向上段（入场以后）对前一个同向段背驰，L1 在其中也背驰
    t2 = l2['tail']
    if t2['d'] == 1:
        hi, hi_t = px.extreme(t2['st'], r['T'], 1)
        if hi is not None and hi > pos['H']:
            dv2 = diverge(px, l2, pos['entry_T'], 1, [t2['st'], t2['sp']], hi, hi_t, allow_nopiv=True, T=r['T'])
            seg1 = _leg_into(l1, 1, hi, hi_t) if dv2 is not None else None
            if seg1 is not None and diverge(px, l1, t2['st'], 1, seg1, hi, hi_t, allow_nopiv=True,
                                            T=r['T']) is not None:
                return R_TOPDIV
    return None


def _close(pos, px, k, price, reason, trades):
    gross = float(price) / pos['entry_px']
    net = gross * (1 - COST_SELL) / (1 + COST_BUY) - 1
    pos.update({'exit_i': int(k), 'exit_T': int(px.t[k]), 'exit_px': float(price), 'reason': reason,
                'ret': net, 'gross': gross - 1,
                'mfe': max(pos['maxh'], float(px.h[pos['ei']:k + 1].max())) / pos['entry_px'] - 1,
                'mae': float(px.l[pos['ei']:k + 1].min()) / pos['entry_px'] - 1,
                'hold_days': int(np.searchsorted(px.days, px.day[k]) - np.searchsorted(px.days, pos['entry_day']))})
    trades.append(pos)


# ---------------------------------------------------------------- 组合
def portfolio(trades, pxs, cal):
    """按入场时间依次分配：最多 MAX_POS 只，每只按前一日净值的 1/MAX_POS（不超过现金）。逐日按收盘价计净值。"""
    by_entry_day = {}
    for tr in sorted(trades, key=lambda x: (x['entry_T'], x['code'])):
        tr.pop('skipped', None)
        by_entry_day.setdefault(tr['entry_day'], []).append(tr)
    cash = INIT_CASH
    hold = []
    taken = []
    curve = []
    last_eq = INIT_CASH
    close_idx = {c: (p.days, p.day_close) for c, p in pxs.items()}

    def close_on(code, d):
        days, cl = close_idx[code]
        k = int(np.searchsorted(days, d, side='right')) - 1
        return float(cl[k]) if k >= 0 else np.nan

    for d in cal:
        todays = [('buy', tr['entry_T'], tr) for tr in by_entry_day.get(d, [])]
        todays += [('sell', h['tr']['exit_T'], h) for h in hold if h['tr']['exit_T'] // 10000 == d]
        todays.sort(key=lambda x: (x[1], 0 if x[0] == 'sell' else 1))
        for kind, _, obj in todays:
            if kind == 'sell':
                if obj in hold:
                    cash += obj['shares'] * obj['tr']['exit_px'] * (1 - COST_SELL)
                    hold.remove(obj)
            else:
                if len(hold) >= MAX_POS:
                    obj['skipped'] = True
                    continue
                alloc = min(cash, last_eq / MAX_POS)
                if alloc < last_eq / MAX_POS * 0.5:
                    obj['skipped'] = True
                    continue
                shares = alloc / (obj['entry_px'] * (1 + COST_BUY))
                cash -= alloc
                hold.append({'tr': obj, 'shares': shares})
                taken.append(obj)
        eq = cash + sum(h['shares'] * close_on(h['tr']['code'], d) for h in hold)
        curve.append((d, eq, len(hold)))
        last_eq = eq
    return curve, taken


def stats(curve, taken, all_trades):
    eq = np.array([c[1] for c in curve])
    days = [c[0] for c in curve]
    r = eq[1:] / eq[:-1] - 1
    years = (pd.Timestamp(str(days[-1])) - pd.Timestamp(str(days[0]))).days / 365.25
    cagr = (eq[-1] / INIT_CASH) ** (1 / years) - 1
    peak = np.maximum.accumulate(eq)
    dd = eq / peak - 1
    sharpe = r.mean() / r.std() * np.sqrt(244) if r.std() > 0 else 0.0
    rets = np.array([t['ret'] for t in taken]) if taken else np.array([])
    all_rets = np.array([t['ret'] for t in all_trades]) if all_trades else np.array([])
    wins = rets[rets > 0]
    loss = rets[rets <= 0]
    out = {
        'final': float(eq[-1] / INIT_CASH), 'total_return': float(eq[-1] / INIT_CASH - 1), 'cagr': float(cagr),
        'max_dd': float(dd.min()), 'sharpe': float(sharpe),
        'calmar': float(cagr / -dd.min()) if dd.min() < 0 else None,
        'n_trades': len(taken), 'n_signals': len(all_trades),
        'win_rate': float((rets > 0).mean()) if len(rets) else None,
        'avg_ret': float(rets.mean()) if len(rets) else None,
        'avg_win': float(wins.mean()) if len(wins) else None,
        'avg_loss': float(loss.mean()) if len(loss) else None,
        'profit_factor': float(wins.sum() / -loss.sum()) if len(loss) and loss.sum() < 0 else None,
        'avg_hold_days': float(np.mean([t['hold_days'] for t in taken])) if taken else None,
        'exposure': float(np.mean([c[2] for c in curve]) / MAX_POS),
        'signal_avg_ret': float(all_rets.mean()) if len(all_rets) else None,
        'signal_win_rate': float((all_rets > 0).mean()) if len(all_rets) else None,
        'years': years,
    }
    yearly = {}
    s = pd.Series(eq, index=pd.to_datetime([str(x) for x in days]))
    prev = INIT_CASH
    for y, g in s.groupby(s.index.year):
        yearly[int(y)] = float(g.iloc[-1] / prev - 1)
        prev = g.iloc[-1]
    out['yearly'] = yearly
    reasons = {}
    for t in taken:
        x = reasons.setdefault(t['reason'], [0, 0.0])
        x[0] += 1
        x[1] += t['ret']
    out['reasons'] = {k: {'n': v[0], 'avg': v[1] / v[0]} for k, v in reasons.items()}
    return out


def benchmarks(cal, pxs):
    out = {}
    for code, name in (('000300.SH', '沪深300'), ('000001.SH', '上证指数')):
        p = os.path.join(DATA, '_index_%s.csv' % code)
        if os.path.exists(p):
            d = pd.read_csv(p, dtype={'trade_date': str}).set_index('trade_date')['close']
            d.index = d.index.astype(int)
            d = d.reindex(cal).ffill()
            out[name] = (d / d.iloc[0]).tolist()
    m = []
    for code, p in pxs.items():
        s = pd.Series(p.day_close, index=p.days).reindex(cal).ffill()
        if s.iloc[0] == s.iloc[0]:
            m.append((s / s.iloc[0]).values)
    out['样本等权持有'] = np.nanmean(np.array(m), axis=0).tolist()
    return out


def run(combos=None, codes=None, verbose=True):
    if codes is None:
        codes = sorted(f[:-9] for f in os.listdir(REC) if f.endswith('.jsonl.gz'))
    if combos is None:
        combos = [('Q1', 'A'), ('Q1', 'M'), ('Q1', 'A1'), ('Q1', 'A2'), ('Q1', 'B'), ('Q1', 'A0'), ('Q1', 'C2'),
                  ('Q2', 'A'), ('Q2', 'A1'), ('Q0', 'A'), ('Q0', 'M'), ('Q0', 'A1'), ('Q0', 'C2'),
                  ('S1', 'A'), ('S1', 'M'), ('S1', 'A2'), ('S1', 'B'), ('S1', 'A0'), ('S1', 'E'), ('S', 'A'),
                  ('S2', 'A'), ('B3', 'A'), ('B3', 'M'), ('S1e', 'A'), ('Se', 'A'), ('B3e', 'A'), ('B3e', 'M'),
                  ('S1', 'C2'), ('S2', 'C2'), ('B3', 'C2'), ('S1e', 'C2'), ('B3e', 'C2')]
    pxs = {c: Px(c) for c in codes}
    cal = sorted(set(int(d) for p in pxs.values() for d in p.days if START_DAY <= d <= END_DAY))
    recs = {c: load_records(c) for c in codes}
    res = {}
    for scr, v in combos:
        all_trades = []
        n_setups = 0
        for c in codes:
            tr, ns = stock_trades(c, recs[c], pxs[c], scr, v)
            all_trades += tr
            n_setups += ns
        curve, taken = portfolio(all_trades, pxs, cal)
        st = stats(curve, taken, all_trades)
        st['n_setups'] = n_setups
        res[(scr, v)] = {'stats': st, 'curve': curve, 'trades': all_trades, 'taken': taken}
        if verbose:
            print('%-3s %-3s 三买 %4d 次  年化 %6.2f%%  总收益 %7.2f%%  最大回撤 %6.2f%%  夏普 %5.2f  交易 %3d（信号 %3d）'
                  '胜率 %s  平均 %s  持有 %s 天'
                  % (scr, v, n_setups, st['cagr'] * 100, st['total_return'] * 100, st['max_dd'] * 100, st['sharpe'],
                     st['n_trades'], st['n_signals'], _pct(st['win_rate']), _pct(st['avg_ret']),
                     '-' if st['avg_hold_days'] is None else '%.1f' % st['avg_hold_days']))
    return res, pxs, cal


def _pct(x):
    return '-' if x is None else '%.1f%%' % (x * 100)


if __name__ == '__main__':
    run()
