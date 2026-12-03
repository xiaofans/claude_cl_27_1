# -*- coding: utf-8 -*-
"""
MultiLevelAnalyzer —— 多级别联立的门面（Step 9）。

每个周期一个 ChanAnalyzer（多周期联立，2026-10-24 确认；docs/00 第6节），同一份最小周期的K线按时间推进：

    1 分钟K线 ─→ ChanAnalyzer('1min')
              └─ BarAggregator('5min')  ─走完一根─→ ChanAnalyzer('5min')
              └─ BarAggregator('30min') ─走完一根─→ ChanAnalyzer('30min')
    之后：L91 笔状态矩阵（StateMatrix）、当下的跨周期区间套（live_chain）

喂到第 i 根最小周期K线时，大周期只看到在此之前已经走完的K线——没有未来函数（L65 当下性）。每一级的结果与单独用
ChanAnalyzer 分析该周期的K线表完全相同（测试检查），多出来的是"联立"：

    ml = MultiLevelAnalyzer.from_dataframe(df_1min, ('1min', '5min', '30min'))
    ml['5min'].bsps                         # 每一级就是一个 ChanAnalyzer
    ml.matrix.code()                        # L91 笔状态矩阵：'1min(1,0) 5min(1,1) 30min(1,1)'
    ml.pairs()                              # 相邻两级的组合：L91 第14–16段的阶段与等级
    ml.nest()                               # 当下的跨周期区间套（L27 第5段）
    ml.chain('30min', p)                    # 事后：某一级的背驰点往下逐级同一个极值上的背驰点、各自成立的时刻
    ml.describe_now()                       # 当下各级的状态，一段文字

时间对照：各级的K线序号都是该级自己的；bar_span(级别, k) 给出第 k 根K线由哪几根最小周期K线组成，base_index(级别, k)
给出它走完（被喂进该级分析器）时的最小周期K线序号，level_index(级别, i) 给出最小周期第 i 根K线属于该级的第几根。
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

from .analyzer import ChanAnalyzer, UpdateResult
from .config import ChanConfig
from .core.multilevel import (CrossNest, MatrixChange, PairDiag, StateMatrix, link_points, live_chain, point_chain,
                              small_to_large, sweep_pair, turn_checks)
from .data.aggregate import BarAggregator
from .data.resample import DAY_FREQS, MINUTE_FREQS

_ORDER = {f: k for k, f in enumerate(list(MINUTE_FREQS) + list(DAY_FREQS))}


class MultiUpdate(NamedTuple):
    """喂一根最小周期K线之后：at 它的序号；results 这一根上被喂了新K线的各级（级别 → UpdateResult）；
    changes 笔状态矩阵的变化；nest 当下的区间套（这一根上变了才给，否则 None）。"""
    at: int
    results: Dict[str, UpdateResult]
    changes: Tuple[MatrixChange, ...]
    nest: Optional[CrossNest] = None


class MultiLevelAnalyzer:
    """多级别联立门面。freqs 从小到大（第一个是喂进来的K线的周期）；config 各级共用，configs 可按级别单独给。

    事件：'bar'（每根最小周期K线，MultiUpdate）、'matrix'（某一级笔状态变了，MatrixChange）、
         'nest'（当下的区间套变了，CrossNest）。各级自己的事件用 ml[级别].on(...) 订阅。"""
    EVENTS = ('bar', 'matrix', 'nest')

    def __init__(self, freqs: Sequence[str] = ('1min', '5min', '30min'), config: Optional[ChanConfig] = None,
                 symbol: str = '', configs: Optional[Dict[str, ChanConfig]] = None, track_nest: bool = True):
        freqs = tuple(freqs)
        if not freqs:
            raise ValueError('至少要一个周期')
        for f in freqs:
            if f not in _ORDER:
                raise ValueError('不支持的周期 %r' % f)
        if list(freqs) != sorted(freqs, key=_ORDER.get) or len(set(freqs)) != len(freqs):
            raise ValueError('周期要从小到大、不重复：%r' % (freqs,))
        self.freqs = freqs
        self.base = freqs[0]
        self.symbol = symbol
        self.config = config if config is not None else ChanConfig()
        configs = configs or {}
        self.levels = {f: ChanAnalyzer(configs.get(f, self.config), symbol, f) for f in freqs}   # type: Dict[str, ChanAnalyzer]
        self.aggs = {f: BarAggregator(f) for f in freqs[1:]}
        self.spans = {f: [] for f in freqs}            # 每根K线由哪几根最小周期K线组成 (第一根, 最后一根)
        self.closed_at = {f: [] for f in freqs}        # 每根K线走完、被喂进去时的最小周期K线序号
        self._last = {f: [] for f in freqs}            # spans 的"最后一根"，二分查找用
        self.matrix = StateMatrix(freqs)
        self.track_nest = track_nest
        self.nest_log = []                             # type: List[Tuple[int, CrossNest]]
        self._nest = CrossNest((), ())
        self._listeners = defaultdict(list)            # type: Dict[str, List[Callable]]

    # ------------------------------------------------------------------ 输入
    def feed(self, bar: Any) -> MultiUpdate:
        """喂一根已走完的最小周期K线（RawBar 或含 time/open/high/low/close[/volume] 的映射）。"""
        an0 = self.levels[self.base]
        r0 = an0.feed(bar)
        return self._after_base(r0)

    def _after_base(self, r0: UpdateResult) -> MultiUpdate:
        i = r0.raw.index
        self.spans[self.base].append((i, i))
        self.closed_at[self.base].append(i)
        self._last[self.base].append(i)
        results = {self.base: r0}
        changes = []
        if r0.state_changed:
            changes.append(self._record(self.base, i))
        for f in self.freqs[1:]:
            for d, first, last in self.aggs[f].update(r0.raw, i):
                rf = self.levels[f].feed(d)
                self.spans[f].append((first, last))
                self.closed_at[f].append(i)
                self._last[f].append(last)
                results[f] = rf
                if rf.state_changed:
                    changes.append(self._record(f, i))
        nest = None
        if self.track_nest and self._nest_may_change(results):
            ch = live_chain(self, self.freqs)
            if ch.signature != self._nest.signature:
                self._nest = ch
                self.nest_log.append((i, ch))
                nest = ch
        up = MultiUpdate(i, results, tuple(changes), nest)
        if self._listeners:
            for c in changes:
                self._emit('matrix', c)
            if nest is not None:
                self._emit('nest', nest)
            self._emit('bar', up)
        return up

    def _record(self, level: str, i: int) -> MatrixChange:
        an = self.levels[level]
        t = an.stroke_builder.tracker.log[-1]
        ref = None
        if an.strokes:
            st = an.strokes[-1]
            up = st.end.price >= st.start.price
            ref = (self.extreme_base(level, st.start.raw_index, 1 if up else -1, st.start.price),
                   self.extreme_base(level, st.end.raw_index, -1 if up else 1, st.end.price))
        return self.matrix.record(i, level, t.frm, t.to, t.passed, len(an.raw_bars) - 1, ref)

    @staticmethod
    def _nest_may_change(results: Dict[str, UpdateResult]) -> bool:
        if len(results) > 1:                           # 有大周期K线走完
            return True
        return any(r.divergence is not None for r in results.values())   # 笔变了（背驰记录更新过）

    def iter_feed(self, df):
        """逐根喂入最小周期的K线表，每喂一根给出它的 MultiUpdate（回放、逐根观察用；与逐根 feed 等价）。"""
        from .data.base import normalize_frame
        from .core.bar import RawBar
        df = normalize_frame(df)
        an0 = self.levels[self.base]
        dec = an0.config.price_decimals
        o, h, l, c = ([round(x, dec) for x in df[col].tolist()] for col in ('open', 'high', 'low', 'close'))
        v = [float(x) for x in df['volume'].tolist()]
        base = len(an0.raw_bars)
        for k, (t, oo, hh, ll, cc, vv) in enumerate(zip(df['time'].tolist(), o, h, l, c, v)):
            if hh < ll:
                raise ValueError('第 %d 行K线最高价低于最低价' % k)
            yield self._after_base(an0._process(RawBar(base + k, t, oo, hh, ll, cc, vv)))

    def feed_dataframe(self, df) -> 'MultiLevelAnalyzer':
        """批量喂入最小周期的K线表；与逐根 feed 等价。"""
        for _ in self.iter_feed(df):
            pass
        return self

    @classmethod
    def from_dataframe(cls, df, freqs: Sequence[str] = ('1min', '5min', '30min'),
                       config: Optional[ChanConfig] = None, symbol: str = '', **kw) -> 'MultiLevelAnalyzer':
        return cls(freqs, config, symbol, **kw).feed_dataframe(df)

    # ------------------------------------------------------------------ 观察者
    def on(self, event: str, callback: Callable) -> None:
        if event not in self.EVENTS:
            raise ValueError('未知事件 %r，可选：%s' % (event, ', '.join(self.EVENTS)))
        self._listeners[event].append(callback)

    def _emit(self, event: str, payload) -> None:
        for cb in self._listeners.get(event, ()):
            cb(self, payload)

    # ------------------------------------------------------------------ 时间对照
    def __getitem__(self, freq: str) -> ChanAnalyzer:
        return self.levels[freq]

    @property
    def raw_bars(self):
        """最小周期的原始K线。"""
        return self.levels[self.base].raw_bars

    def bar_span(self, freq: str, k: int) -> Tuple[int, int]:
        """该级第 k 根K线由哪几根最小周期K线组成：(第一根, 最后一根)。"""
        return self.spans[freq][k]

    def base_index(self, freq: str, k: int) -> int:
        """该级第 k 根K线走完（被喂进该级分析器）时的最小周期K线序号。"""
        return self.closed_at[freq][k]

    def level_index(self, freq: str, i: int) -> int:
        """最小周期第 i 根K线属于该级的第几根（还没走完的那一根 = 已走完的根数）。"""
        return bisect_left(self._last[freq], i)

    def extreme_base(self, freq: str, k: int, side: int, price: Optional[float] = None) -> int:
        """该级第 k 根K线的最低价（side > 0，买点）/ 最高价（side < 0，卖点）出现在哪根最小周期K线（同价取先出现的）。"""
        a, b = self.spans[freq][k]
        bars = self.raw_bars
        if price is None:
            price = min(x.low for x in bars[a:b + 1]) if side > 0 else max(x.high for x in bars[a:b + 1])
        for i in range(a, b + 1):
            if (side > 0 and bars[i].low <= price + 1e-9) or (side < 0 and bars[i].high >= price - 1e-9):
                return i
        return b

    def time_of(self, i: int):
        return self.raw_bars[i].time

    def pending(self, freq: str):
        """该级当下还没走完的那根K线（AggBar），最小周期或没有时为 None。"""
        return self.aggs[freq].pending if freq in self.aggs else None

    # ------------------------------------------------------------------ 联立
    @property
    def states(self) -> Dict[str, Any]:
        """当下各级的 L91 笔状态。"""
        return dict(self.matrix.states)

    def pairs(self) -> List[PairDiag]:
        """当下相邻两级的组合（L91 第12–16段）。"""
        return self.matrix.pairs()

    def nest(self, top: Optional[str] = None) -> CrossNest:
        """当下的跨周期区间套（L27 第5段）：top 默认最大一级。"""
        if top is None:
            return self._nest if self.track_nest else live_chain(self, self.freqs)
        return live_chain(self, self.freqs, top)

    def chain(self, freq: str, point) -> list:
        """事后：某一级的背驰点往下，各级同一个极值上的背驰点及其成立时刻（ChainNode 列表）。"""
        return point_chain(self, freq, point)

    def links(self, higher: str, lower: str):
        """大一级每个买卖点与小一级同一个极值上的买卖点（L35 第13段、L17 第15段）。"""
        return link_points(self, higher, lower)

    def turn_checks(self, higher: str, lower: str):
        """L91 第13段、L102 第11段的检验（见 core.multilevel.turn_checks）。"""
        return turn_checks(self.matrix, self, higher, lower)

    def sweep(self, higher: str, lower: str):
        """小警告的经过与大一级每一笔里到过的阶段（见 core.multilevel.sweep_pair）。"""
        return sweep_pair(self.matrix, self, higher, lower)

    def small_to_large(self, higher: str, lower: str):
        """L44 小背驰-大转折定理的检验（见 core.multilevel.small_to_large）。"""
        return small_to_large(self, higher, lower)

    def adjacent(self) -> List[Tuple[str, str]]:
        """相邻两级（大一级, 小一级）。"""
        return [(hi, lo) for lo, hi in zip(self.freqs, self.freqs[1:])]

    # ------------------------------------------------------------------ 当下
    def position(self, freq: str) -> Optional[str]:
        """当下价格在该级最后一个中枢的哪里（L49 第一利润最大定理的三种情形）：'above' / 'inside' / 'below'。"""
        an = self.levels[freq]
        if not an.pivots or not self.raw_bars:
            return None
        P = an.pivots[-1]
        x = self.raw_bars[-1].close
        return 'above' if x > P.zg else ('below' if x < P.zd else 'inside')

    def describe_now(self) -> str:
        """当下各级的状态：笔状态矩阵、相邻两级的组合、各级最后一个中枢与离开、有效的买卖点、区间套。"""
        if not self.raw_bars:
            return '还没有数据'
        i = len(self.raw_bars) - 1
        lines = ['当下：%s 第 %d 根K线（%s）收盘 %s' % (self.base, i, str(self.time_of(i))[:16], self.raw_bars[-1].close),
                 'L91 笔状态矩阵：' + self.matrix.code()]
        for p in reversed(self.pairs()):
            lines.append('  ' + p.text())
        word = {'above': '中枢之上', 'inside': '中枢之中', 'below': '中枢之下'}
        for f in reversed(self.freqs):
            an = self.levels[f]
            part = ['%s：' % f]
            if an.pivots:
                P = an.pivots[-1]
                part.append('最后一个中枢 #%d [%s, %s]，当下在%s' % (P.index, P.zd, P.zg, word[self.position(f)]))
            else:
                part.append('还没有中枢')
            rec = an.divergence_tracker.current
            if rec is not None and rec.last is not None:
                part.append('；离开 c 对 b：%s%s' % (rec.last.kind.label, rec.last.state.label))
            live = [q for q in an.live_bsps if q.kind.cls in (1, 2, 3)][-2:]
            if live:
                part.append('；最近有效的点：' + '、'.join('%s %s（%s）' % (q.kind.short, q.price, q.status.label)
                                                      for q in live))
            lines.append('  ' + ''.join(part))
        ch = self.nest()
        if ch.nodes:
            lines.append('区间套（L27 第5段）：' + ch.text())
        return '\n'.join(lines)

    def summary(self) -> dict:
        out = {'symbol': self.symbol, 'freqs': list(self.freqs), 'base_bars': len(self.raw_bars),
               'bars': {f: len(self.levels[f].raw_bars) for f in self.freqs},
               'matrix': self.matrix.code(), 'state_changes': self.matrix.counts(),
               'nest_changes': len(self.nest_log)}
        for f in self.freqs:
            s = self.levels[f].summary()
            out[f] = {k: s.get(k) for k in ('strokes', 'segments', 'pivots', 'bsps', 'bsps_ended')}
        return out

    def __repr__(self) -> str:
        return 'MultiLevelAnalyzer(%s, %s, %d bars)' % (self.symbol or '—', '/'.join(self.freqs), len(self.raw_bars))
