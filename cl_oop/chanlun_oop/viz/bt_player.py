# -*- coding: utf-8 -*-
"""
Step 10 回放页的数据（DATA.bt）：一只股票、一个原文的操作程式，按它的每一个决定重放。

    rep = BacktestReplay(df_1min, strategy='B3@5min', symbol='002440.SZ')
    data = rep.build()        # 放进回放页（AlgorithmPlayer 的 bt_data）

一步 = 程式记下的一个决定（入场、继续持有、出场……，ChanProgram / SameLevelProgram 的 notes），记下那一刻操作级别的
次级别走势、中枢、买卖点（只到当下，没有未来），以及这个决定下的单在哪根K线、什么价格成交。
递归路线（默认，Step 9）：横轴是 1 分钟K线的序号，K线按操作级别并成几根一组画（1 分钟级别 1 根、5 分钟级别 5 根……；
最后一组只画到当下）；多周期联立（route='multi'）：横轴是操作级别的K线序号。
最下面是整段回测的权益曲线（与买入持有对照），跟着回放走到当下。同一遍里另跑几个程式与买入持有，页面上列出对照。
"""
import re
from typing import Dict, List, Optional, Sequence

from ..backtest import Backtester, BuyAndHold, ChanProgram, L25Program, L39Program, SameLevelProgram, Strategy
from ..backtest.l25 import L25_EXITS
from ..backtest.library import ENTRIES, EXITS
from ..core.bsp import BSStatus
from ..core.pivot import PivotStatus
from ..core.segment import SegmentStatus
from ..data.base import normalize_frame

_SG = {SegmentStatus.CONFIRMED: 'c', SegmentStatus.ENDED: 'e', SegmentStatus.OPEN: 'o', 'confirmed': 'c', 'ended': 'e',
       'open': 'o'}
REC_WINDOW = {'1分钟': 480, '5分钟': 2400, '30分钟': 9600, '日线': 36000}   # 递归路线：图上默认显示多少根 1 分钟K线
REC_GROUP = {'1分钟': 1, '5分钟': 5, '30分钟': 30, '日线': 120}         # 几根 1 分钟K线画成一根（只是画法）
_PV = {PivotStatus.CONFIRMED: 'c', PivotStatus.ENDED: 'e', PivotStatus.EXTENDING: 'x'}
_BS = {BSStatus.CANDIDATE: 'c', BSStatus.ENDED: 'e', BSStatus.CONFIRMED: 'k', BSStatus.FAILED: 'f', BSStatus.REVOKED: 'r'}

# 决定的代码 → 引用哪几段原文（回放页的"原文依据"）
NOTE_QUOTES = {
    'E1': ['L79-12', 'L49-17', 'L86-21'], 'E1+': ['L79-12', 'L79-13'], 'E1N': ['L79-12', 'L27-5'],
    'E2': ['L79-13', 'L49-10'], 'E3': ['L49-9', 'L80-28', 'L53-7'], 'E4': ['L80-28', 'L80-21'], 'IN-': [],
    'U1': ['L38-8'], 'D2': ['L38-8'], 'UP': ['L38-8'], 'D1': ['L38-8'], 'U2': ['L38-8'], 'DN': ['L38-8'],
    'HOLD': ['L38-8'], 'WAIT': ['L38-8'], 'OUT': ['L38-8'],
    'P1': ['L39-5', 'L45-a2'], 'P2': ['L39-5', 'L45-a2'], 'RV': ['L42-a16', 'L80-28'], 'RV-': ['L42-a16', 'L39-1'],
    # 专题 2（L25Program）：入场的代码就是入场的种类
    'B2': ['L25-7', 'L17-13', 'L86-21'], 'B3R': ['L24-10'], 'FAR': ['L49-7'], 'AGAIN': ['L79-15'], 'MV': ['L20-9'],
    'X0': ['L20-9', 'L80-28'], 'XN': ['L27-5', 'L61-5', 'L25-7'], 'XS': ['L25-7', 'L49-10', 'L24-10'],
}
L25_QUOTES = {'B3': ['L25-7', 'L79-14', 'L86-18'], 'E1+': ['L79-13', 'L49-9']}
ENTRY_QUOTES = {'B1': ['L17-13', 'L53-7'], 'B2': ['L86-21', 'L17-13'], 'B3': ['L79-11', 'L79-14', 'L49-7'],
                'B3A': ['L79-11', 'L79-14'], 'B3N': ['L24-10', 'L79-11'], 'PB': ['L49-5'],
                'NEST': ['L27-5', 'L61-7'], 'SL': ['L38-8']}
MINOR = ('E1+', 'HOLD', 'WAIT', 'RV-', 'FAR', 'AGAIN', 'MV')
LABEL = {'IN': '入场', 'IN-': '放弃入场', 'E1': 'E1 不能新高 / 盘整背驰', 'E1+': '越过、继续持有', 'E1N': 'E1N 小一级提前看到',
         'E2': 'E2 背驰卖出', 'E3': 'E3 二卖 / 三卖', 'E4': 'E4 依据没有了', 'U1': '向上第一段结束·卖',
         'D2': '向下第二段·买回', 'UP': '向上段运作结束·卖', 'D1': '向下第一段·买回', 'U2': '向上第二段·卖',
         'DN': '向下段运作结束·买回', 'HOLD': '继续持有', 'WAIT': '观望', 'OUT': '上涨背驰·卖', 'END': '数据结束',
         'P1': 'Ai+2 对 Ai 盘整背驰·买', 'P2': 'Ai+2 对 Ai 不创新高 / 盘整背驰·卖', 'RV': '依据的结束被推翻·卖',
         'RV-': '前面的结束被推翻·程式退回',
         'B2': '二买·买入', 'B3': '第一个中枢的三买·买入', 'B3R': '背驰后回补（B 的三买）', 'FAR': '离点位已远·不买',
         'AGAIN': '同一个依据·不再买', 'MV': '三买改动·跟到新点', 'X0': 'X0 收盘跌回 ZG', 'XN': 'XN 区间套背驰',
         'XS': 'XS 30 分钟一卖 / 盘卖'}


def make_strategy(name: str) -> Strategy:
    """'B3@5min'、'B3+x@30min'、'SL@5min'、'L38@5min'、'L39@5min'、'L39s@5min'、'L25@30min'、'BH' → 策略对象。
    SL / L38：L38 第8段的程式，单位是线段 / 同级别分解的走势类型；L39s / L39：L39 第5段的程式，单位同上（Step 11）；
    L25：专题 2 的程式（L25 第7段，backtest/l25.py），后缀 -n / -f / -r / -s 去掉区间套 / 远近 / 回补 / X0，
    L25B3 / L25B2 只用一种入场。"""
    if name == 'BH':
        return BuyAndHold()
    m = re.fullmatch(r'L25(B2|B3)?(?:-([nfrs]+))?@(\w+)', name or '')
    if m:                                       # 专题 2：L25@30min、L25-n@30min、L25B3@30min……
        off = set(m.group(2) or '')
        return L25Program(m.group(3), entries=(m.group(1),) if m.group(1) else ('B2', 'B3'), nest_exit='n' not in off,
                          near='f' not in off, reenter='r' not in off, stop='s' not in off)
    m = re.fullmatch(r'([A-Z0-9]+s?)(\+x)?@(\w+)', name or '')
    if not m:
        raise ValueError('看不懂的程式名 %r：写成 入场@级别（例如 B3@5min、B3+x@30min、SL@5min、L38@5min）' % name)
    entry, nested, level = m.group(1), bool(m.group(2)), m.group(3)
    if entry == 'SL':
        return SameLevelProgram(level)
    if entry == 'L38':
        return SameLevelProgram(level, unit='type')
    if entry in ('L39', 'L39s'):
        return L39Program(level, unit='type' if entry == 'L39' else 'segment')
    if entry not in ENTRIES:
        raise ValueError('入场方式只能是 %s、SL、L38、L39、L39s' % '、'.join(ENTRIES))
    return ChanProgram(level, entry, nested_exit=nested)


class _Recorder(Strategy):
    """包住要重放的程式：它每记下一个决定，就照下那一刻操作级别的结构。"""

    def __init__(self, inner: Strategy, rep: 'BacktestReplay'):
        self.inner = inner
        self.name = inner.name
        self.rep = rep
        self.same_level_levels = getattr(inner, 'same_level_levels', ())   # 回测器据此给这些级别开同级别分解

    def describe(self) -> str:
        return self.inner.describe()

    def on_start(self, ctx):
        self.inner.on_start(ctx)

    def on_bar(self, ctx):
        n = len(ctx.result.notes)
        self.inner.on_bar(ctx)
        if len(ctx.result.notes) > n:
            self.rep._snap(ctx, n)

    def on_fill(self, ctx, fill):
        self.inner.on_fill(ctx, fill)

    def on_end(self, ctx):
        self.inner.on_end(ctx)


class BacktestReplay:
    """df：最小周期的K线表；strategy：要重放的程式（名字或 Strategy）；others：同一遍里另跑、只列结果的程式名；
    trade_from：预热到哪里（序号、日期；默认前 20 个交易日）；window：图上默认显示多少根操作级别的K线。"""

    def __init__(self, df, freqs: Sequence[str] = ('1min', '5min', '30min'), strategy='B3@5分钟', symbol: str = '',
                 name: str = '', others: Sequence[str] = (), config=None, chan_config=None, trade_from=None,
                 window: Optional[int] = None, warmup_days: int = 20, route: str = 'recursive', depth: int = 4):
        from ..core.recursion import ALIASES, ladder_from
        from ..core.pivot import level_label
        self.df = normalize_frame(df)
        self.freqs = tuple(freqs)
        self.route = route
        self.depth = depth
        self.focus = make_strategy(strategy) if isinstance(strategy, str) else strategy
        self.level = getattr(self.focus, 'level', self.freqs[-1])
        if route == 'recursive':
            self.level = ALIASES.get(self.level, self.level)
            names = ladder_from(level_label(self.freqs[0]), depth)
            if self.level not in names:
                raise ValueError('程式的操作级别 %s 不在递归出的级别 %s 里' % (self.level, '/'.join(names)))
            self.group = REC_GROUP.get(self.level, 1)
            window = window or REC_WINDOW.get(self.level, 2400)
        else:
            if self.level not in self.freqs:
                raise ValueError('程式的操作级别 %s 不在联立的周期 %s 里' % (self.level, '/'.join(self.freqs)))
            self.group = 1
            window = window or 200
        self.symbol = symbol
        self.name = name
        self.others = [o for o in others if o != self.focus.name]
        self.config = config
        self.chan_config = chan_config
        if trade_from is None:
            d = self.df['time'].dt.date
            days = d.drop_duplicates().tolist()
            trade_from = int((d >= days[warmup_days]).values.argmax()) if len(days) > warmup_days else 0
        self.trade_from = trade_from
        self.window = window
        self.snaps = []                # type: List[dict]
        self.run = None

    # ------------------------------------------------------------------ 跑一遍、照相
    def _rows(self, ml, a: int, b: int) -> dict:
        """操作级别 [a, b] 里的线段、中枢、买卖点（K线序号都是操作级别自己的）。"""
        an = ml[self.level]
        sg = []
        for s in reversed(an.segments):
            if s.end.raw_index < a:
                break
            sg.append([s.index, s.start.raw_index, s.start.price, s.end.raw_index, s.end.price, _SG[s.status]])
        sg.reverse()
        pv = []
        for p in reversed(an.pivots):
            if p.end.raw_index < a:
                break
            pv.append([p.index, p.start.raw_index, p.end.raw_index, p.zd, p.zg, _PV[p.status]])
        pv.reverse()
        bp = []
        for q in reversed(an.bsps):
            if q.point_at < a - 50:
                break
            if q.point_at < a:
                continue
            bp.append([q.index, q.kind.value, q.price, q.point_at, _BS[q.status],
                       q.ended_at if q.ended_at is not None else -1, q.closed_at if q.closed_at is not None else -1])
        bp.reverse()
        return {'sg': sg, 'pv': pv, 'bp': bp}

    def _snap(self, ctx, n0: int) -> None:
        ml = ctx.ml
        an = ml[self.level]
        now = len(an.raw_bars) - 1                     # 最后一根走完的操作级别K线
        hold = getattr(self.focus, 'hold', None)
        left = lo = now - self.window
        if hold is not None and getattr(hold, 'anchor', None) is not None:
            lo = min(lo, hold.anchor - 40)
            ops_point = hold.extra if getattr(self.focus, 'entry', '') in ('NEST', 'B3N') else hold.point
            pv = getattr(ops_point, 'pivot', None)
            if pv is not None:                             # 入场依据的中枢也要在图上
                lo = min(lo, pv.start.raw_index - 12)
        tr = ctx.broker.trade                              # 持仓中：这笔交易的买入也要在图上（同级别分解程式没有 hold）
        if tr is not None:
            lo = min(lo, ml.level_index(self.level, tr.entry_at) - 12)
        if lo < left:                                      # 递归路线的中枢可能跨很多根 1 分钟K线：往前多看一些
            left = max(lo, now - (20 if self.route == 'recursive' else 4) * self.window)
        a = max(0, left)
        pend = ml.pending(self.level) if hasattr(ml, 'pending') else None
        ghost = [now + 1, pend.open, pend.high, pend.low, pend.close] if pend is not None else None
        pg = None
        if self.group > 1:                                 # 递归路线：当下所在的那一组只画到当下
            g0 = now - now % self.group
            rb = an.raw_bars[g0:now + 1]
            pg = [g0, rb[0].open, max(x.high for x in rb), min(x.low for x in rb), rb[-1].close, now]
        rows = self._rows(ml, a, now)
        b = ctx.broker
        for code_i in range(n0, len(ctx.result.notes)):
            i, t, code, text = ctx.result.notes[code_i]
            self.snaps.append({'i': i, 't': str(t)[:16], 'code': code, 'text': text, 'a': a, 'now': now,
                               'ghost': ghost, 'pg': pg, 'pos': b.shares, 'cash': round(b.cash, 2), 'eq': round(b.equity, 2),
                               'orders': [o.id for o in b.history if o.placed_at == i], **rows})

    def build(self) -> dict:
        strategies = [_Recorder(self.focus, self)] + [make_strategy(o) for o in self.others]
        if not any(isinstance(s, BuyAndHold) for s in strategies):
            strategies.append(BuyAndHold())
        bt = Backtester(self.df, strategies, self.freqs, self.symbol, self.config, self.chan_config,
                        trade_from=self.trade_from, route=self.route, depth=self.depth)
        run = self.run = bt.run()
        ml = run.ml
        res = run[self.focus.name]
        init = run.config.initial_cash
        lv = self.level
        an = ml[lv]
        li = lambda i: ml.level_index(lv, i)                      # 基础K线 → 操作级别K线（还没走完的那根 = 已走完的根数）
        fills = res.broker.fills
        by_order = {}
        for f in fills:
            by_order.setdefault(f.order, []).append(f)
        marks = [[li(f.at), f.side, f.price, f.qty, f.tag, f.at, str(f.time)[:16]] for f in fills]
        steps = []
        need = set()
        for s in self.snaps:
            od = []
            for oid in s['orders']:
                o = res.broker.history[oid]
                fs = by_order.get(oid, [])
                od.append([o.side, o.size, o.tag, o.status] + ([li(fs[0].at), fs[0].price, sum(f.qty for f in fs),
                                                                 str(fs[0].time)[:16]] if fs else [None, None, 0, '']))
            unit = getattr(self.focus, 'unit', 'segment') == 'type'          # 单位是走势类型时，#k 不是线段的序号
            cmp_ = [int(x) for x in re.findall(r'#(\d+)', s['text'])[:2]] if s['code'] in (
                'E1', 'E1+', 'E1N', 'UP', 'DN', 'HOLD', 'WAIT', 'U2', 'D2', 'U1', 'D1', 'P1', 'P2') and not unit else []
            code = s['code']
            qs = list(NOTE_QUOTES.get(code, []))
            if isinstance(self.focus, L25Program) and code in L25_QUOTES:
                qs = list(L25_QUOTES[code])
            if code == 'IN':
                qs = ENTRY_QUOTES.get(getattr(self.focus, 'entry', 'SL'), [])
            if isinstance(self.focus, L39Program) and code in ('HOLD', 'WAIT'):
                qs = ['L39-5']
            b0 = max(s['now'] + 2, s['now'] + self.window // 8)
            for k in range(s['a'], s['now'] + 1):
                need.add(k)
            steps.append({'i': s['i'], 't': s['t'], 'c': code, 'x': s['text'], 'a': s['a'], 'b': b0, 'now': s['now'],
                          'g': s['ghost'], 'pg': s['pg'], 'pos': s['pos'], 'cash': s['cash'], 'eq': s['eq'],
                          'od': od, 'cmp': cmp_, 'q': qs, 'sg': s['sg'], 'pv': s['pv'], 'bp': s['bp']})
        if self.group > 1:                                     # 递归路线：几根 1 分钟K线一组（只是画法）
            g, R = self.group, an.raw_bars
            bars = []
            for key in sorted({k // g for k in need}):
                rb = R[key * g:min(len(R), key * g + g)]
                bars.append([key * g, rb[0].open, max(x.high for x in rb), min(x.low for x in rb), rb[-1].close,
                             str(rb[0].time)[5:16], key * g + len(rb) - 1])
        else:
            bars = [[k, b.open, b.high, b.low, b.close, str(b.time)[5:16]] for k, b in enumerate(an.raw_bars) if k in need]
        # 权益曲线：每天收盘一个点（策略、买入持有），横轴是操作级别K线
        bh = run.benchmark()
        eq = [[li(i), round(res.equity[i] / init, 5), round(bh.equity[i] / init, 5) if bh is not None else None]
              for i in run.day_ends if i >= run.trade_from]
        m = res.metrics(run)
        trades = [[t.index, li(t.entry_at), round(t.entry_price, 3), li(t.exit_at) if t.exit_at is not None else None,
                   round(t.exit_price, 3) if t.exit_price is not None else None, round(t.ret, 5),
                   '+'.join(f.tag for f in t.exits), str(t.entry.time)[:16]] for t in res.trades]
        others = []
        for r in run:
            mm = r.metrics(run)
            others.append([r.name, r.strategy.describe(), mm['total'], mm['trades'], mm['win'], mm['avg'], mm['mdd'],
                           mm['exposure']])
        start = next((j for j, s in enumerate(steps) if s['c'] in ('IN', 'B2', 'B3', 'B3R')), 0)
        meta = {
            'symbol': self.symbol, 'name': self.name, 'strategy': res.name, 'desc': res.strategy.describe(),
            'level': lv, 'freqs': list(run.freqs), 'config': run.config.describe(), 'init': init,
            'route': self.route, 'group': self.group,
            'from': str(run.times[0])[:16], 'to': str(run.times[-1])[:16], 'n': run.n, 'bars': len(an.raw_bars),
            'trade_from': str(run.times[run.trade_from])[:10] if run.trade_from < run.n else '',
            'metrics': {k: m[k] for k in ('total', 'ann', 'mdd', 'sharpe', 'trades', 'win', 'avg', 'median', 'exposure',
                                          'bench', 'fees', 'avg_days')},
            'exits': m['exits'], 'adjust': [[str(t)[:10], round(f, 4)] for _, t, f, _c in run.adjustments],
            'labels': LABEL, 'exit_names': {k: v[0] for k, v in list(EXITS.items()) + list(L25_EXITS.items())}, 'minor': list(MINOR),
            'start_step': start, 'entry': getattr(self.focus, 'entry', 'SL'),
        }
        return {'meta': meta, 'bars': bars, 'eq': eq, 'marks': marks, 'trades': trades, 'others': others,
                'steps': steps}
