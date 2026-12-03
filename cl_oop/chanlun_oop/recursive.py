# -*- coding: utf-8 -*-
"""
RecursiveAnalyzer —— 从最小级别的线段递归出各级别（Step 9，2026-11-01 改为原文的递归路线）。

只在最基本的图（1 分钟K线）上画分型、笔、线段；往上每一级都由下一级的走势类型递归得到（L63 第5段、L35 第4段、
2007-07-11 答疑7；规则见 core/recursion.py）：

    1 分钟K线 ─ChanAnalyzer→ 分型、笔、线段 ─→ 1 分钟中枢、走势类型、背驰、买卖点        （第 1 级，'1分钟'）
                                     └─ 1 分钟走势类型 ─LevelMoveBuilder→ 5 分钟的次级别走势
                                         ─→ 5 分钟中枢、走势类型、背驰、买卖点            （第 2 级，'5分钟'）
                                             └─ 5 分钟走势类型 ─→ 30 分钟的次级别走势 ─→ ……（'30分钟'、'日线'……）

每一级是一个"级别视图"，接口与 ChanAnalyzer 相同（segments 是构成本级中枢的次级别走势，strokes 是再下一级的走势，
pivots、trend_types、divergences、bsps、div_macd……），所以 Step 7、8 的组件、Step 10 的操作程式、Step 11 的同级别分解
都不用改。所有序号都是 1 分钟K线的序号（没有别的周期的K线），bar_span / base_index 都是恒等映射。

    ra = RecursiveAnalyzer.from_dataframe(df_1min, depth=4)
    ra['5分钟'].pivots                     # 三个 1 分钟走势类型重叠构成的 5 分钟中枢
    ra['5min'].bsps                        # '5min' 也认：指 5 分钟级别
    ra.nest()                              # 当下的区间套：从最高一级的离开往下，各级同一个极值上的离开（L27 第5段）
    ra.chain('5分钟', p)                   # 事后：某一级的背驰点往下逐级同一个极值上的背驰点
    ra.describe_now()

比较力度用该级别对应周期的 MACD（L63 第6段，2026-11-01 确认）：1 分钟级别 1 分钟 MACD、5 分钟级别 5 分钟 MACD、
30 分钟级别 30 分钟 MACD、日线级别日线 MACD——都在 1 分钟K线上按交易时段分组计算。c 里面的下一层（区间套）用再下一级的。

多周期联立（MultiLevelAnalyzer：每个周期各画各的线段）保留作对照，见 docs/step09 第9节。
"""
from collections import OrderedDict, defaultdict
from dataclasses import replace
from typing import Any, Callable, Dict, List, NamedTuple, Optional

from .analyzer import ChanAnalyzer, UpdateResult
from .config import ChanConfig
from .core.bsp import BSPTracker
from .core.divergence import DivergenceTracker
from .core.macd import MacdCalculator
from .core.multilevel import CrossNest, link_points, live_chain, point_chain
from .core.pivot import PivotDetector, level_label
from .core.recursion import ALIASES, LEVEL_PERIOD, LevelMoveBuilder, ladder_from
from .core.same_level import SameLevelTracker
from .core.trend import TrendTypeBuilder


class RecUpdate(NamedTuple):
    """喂一根 1 分钟K线之后：at 它的序号；results 各级（级别名 → UpdateResult；第 1 级是 ChanAnalyzer 的结果，往上各级的
    segment 字段是次级别走势的变化 MoveEvent，没有被触发的级别各字段为 None）；changes、nest 与 MultiUpdate 对齐（不用）。"""
    at: int
    results: Dict[str, UpdateResult]
    changes: tuple = ()
    nest: Optional[CrossNest] = None


class RecLevel:
    """递归出的一级（第 2 级起）。接口对齐 ChanAnalyzer：

    segments        构成本级中枢的次级别走势（LevelMove：下一级的走势类型、中枢组按中枢分出的组；sub 的是次级别以下
                    的连接，不算一段走势，core/recursion.py）
    strokes         再下一级的走势（下一级的 segments）：背驰里 c 的下一层（区间套）
    pivots / trend_types / pivot_groups / divergences / divergence / bsps / live_bsps / same_level_units
    macd / div_macd 本级别对应周期的 MACD（L63 第6段），在 1 分钟K线上分组计算"""

    def __init__(self, depth: int, label: str, config: ChanConfig, lower, base_freq: str, symbol: str = ''):
        self.depth = depth
        self.label = label
        self.freq = label
        self.symbol = symbol
        self.config = config
        self.lower = lower
        self.base_freq = base_freq
        self.move_builder = LevelMoveBuilder(config, label)
        self.pivot_detector = PivotDetector(config, 'move', label)
        self.trend_builder = TrendTypeBuilder(config, label)
        period = LEVEL_PERIOD.get(label)
        self.macd = MacdCalculator(config, period=period, base=base_freq)
        self.div_macd = self.macd
        self.divergence_tracker = DivergenceTracker(config, self.macd, lower.div_macd)
        self.bsp_tracker = BSPTracker(config)
        self.same_level_tracker = SameLevelTracker(config, label) if config.same_level else None
        self._n = 0
        self._listeners = defaultdict(list)            # type: Dict[str, List[Callable]]

    # ------------------------------------------------------------------ 推进
    def _feed_macd(self, raw) -> None:
        if self._n == 0 and self.macd.period is not None and not _period_ok(raw, self.macd.period):
            # 时间不是日期时间（测试用的序号）：并不成大周期，退回下一级的 MACD
            self.macd = self.div_macd = self.divergence_tracker.macd = self.lower.div_macd
            self.bsp_tracker.macd = self.macd
        if self.macd is not self.lower.div_macd:
            self.macd.update(raw)
        self._n += 1

    def step(self, raw, triggered: bool) -> UpdateResult:
        """一根 1 分钟K线：MACD 每根都更新；下一级的走势变了（triggered）才更新本级的结构。"""
        self._feed_macd(raw)
        if not triggered:
            return UpdateResult(raw, None)
        at = raw.index
        lower = self.lower
        mv = self.move_builder.update(lower.segments, lower.trend_types, at).event
        pv = tr = sl = None
        moves = self.move_builder.moves
        if mv.changes:
            pv = self.pivot_detector.update(moves, at).event
            tr = self.trend_builder.update(moves, self.pivot_detector.pivots, at).event
        dv = self.divergence_tracker.update(moves, lower.segments, self.pivot_detector.pivots,
                                            self.trend_builder.trend_types, at).event
        bp = self.bsp_tracker.update(moves, self.pivot_detector.pivots, self.divergence_tracker, dv, at).event
        if self.same_level_tracker is not None and mv.changes:
            sl = self.same_level_tracker.update(moves, self.div_macd, at).event
        r = UpdateResult(raw, None, None, None, None, False, mv, pv, tr, dv, bp, sl)
        if self._listeners:
            for name, ev in (('segment', mv), ('pivot', pv), ('trend_type', tr), ('divergence', dv), ('bsp', bp),
                             ('same_level', sl)):
                if ev is not None and ev.changes:
                    self._emit(name, ev)
            self._emit('bar', r)
        return r

    # ------------------------------------------------------------------ 观察者
    EVENTS = ('bar', 'segment', 'pivot', 'trend_type', 'divergence', 'bsp', 'same_level')

    def on(self, event: str, callback: Callable) -> None:
        if event not in self.EVENTS:
            raise ValueError('未知事件 %r，可选：%s' % (event, ', '.join(self.EVENTS)))
        self._listeners[event].append(callback)

    def _emit(self, event: str, payload) -> None:
        for cb in self._listeners.get(event, ()):
            cb(self, payload)

    # ------------------------------------------------------------------ 结果（与 ChanAnalyzer 同名）
    @property
    def raw_bars(self):
        return self.lower.raw_bars

    @property
    def segments(self):
        return self.move_builder.moves

    moves = segments

    @property
    def strokes(self):
        return self.lower.segments

    @property
    def pivots(self):
        return self.pivot_detector.pivots

    @property
    def trend_types(self):
        return self.trend_builder.trend_types

    @property
    def pivot_groups(self):
        return self.trend_builder.groups

    def decomposition(self) -> list:
        return self.trend_builder.decomposition()

    @property
    def divergences(self):
        return self.divergence_tracker.records

    @property
    def divergence(self):
        return self.divergence_tracker.leave

    @property
    def bsps(self):
        return self.bsp_tracker.points

    @property
    def live_bsps(self):
        return self.bsp_tracker.live

    @property
    def same_level_units(self):
        return self.same_level_tracker.units if self.same_level_tracker is not None else []

    def summary(self) -> dict:
        M = self.segments
        return {
            'level': self.label, 'depth': self.depth, 'moves': len(M),
            'moves_split': sum(1 for m in M if m.split),
            'moves_sub': sum(1 for m in M if getattr(m, 'sub', False)),
            'moves_confirmed': sum(1 for m in M if m.is_confirmed),
            'pivots': len(self.pivots), 'pivots_confirmed': sum(1 for p in self.pivots if p.is_confirmed),
            'pivots_upgraded': sum(1 for p in self.pivots if p.upgraded),
            'trend_types': len(self.trend_types), 'trends': sum(1 for t in self.trend_types if t.is_trend),
            'divergence_leaves': len(self.divergences),
            'bsps': len(self.bsps), 'bsps_ended': sum(1 for p in self.bsps if p.was_ended),
            'divergence_macd': self.div_macd.label,
        }

    def __repr__(self) -> str:
        s = self.summary()
        return 'RecLevel(%s: 次级别走势 %d 段，中枢 %d 个，走势类型 %d 段（趋势 %d），买卖点 %d 个)' % (
            self.label, s['moves'], s['pivots'], s['trend_types'], s['trends'], s['bsps'])


def _period_ok(raw, period: str) -> bool:
    from .data.resample import Resampler
    try:
        Resampler.period_key(raw.time, period)
        return True
    except (AttributeError, TypeError, ValueError):
        return False


class _Same:
    """恒等的时间对照：递归路线只有 1 分钟K线一种序号（给 core/multilevel.py 的区间套函数用）。"""

    def __init__(self, ra: 'RecursiveAnalyzer'):
        self._ra = ra

    def __len__(self) -> int:
        return len(self._ra.analyzer.raw_bars)

    def __getitem__(self, i: int) -> int:
        return i


class RecursiveAnalyzer:
    """从最小级别的线段递归出各级别的门面。depth：最多几级（1 分钟、5 分钟、30 分钟、日线……，到月线为止）；
    config 各级共用，configs 可按级别名单独给。第 1 级的背驰看第 1 级对应周期的 MACD（把 divergence_macd 改为与K线图相同）。

    事件：'bar'（每根 1 分钟K线，RecUpdate）；各级自己的事件用 ra[级别].on(...) 订阅。"""
    EVENTS = ('bar',)
    MAX_DEPTH = 6

    def __init__(self, config: Optional[ChanConfig] = None, symbol: str = '', depth: int = 4, base: str = '1min',
                 configs: Optional[Dict[str, ChanConfig]] = None):
        if not 1 <= depth <= self.MAX_DEPTH:
            raise ValueError('depth 要在 1–%d 之间' % self.MAX_DEPTH)
        first = level_label(base)
        if first not in LEVEL_PERIOD:
            raise ValueError('不支持的最基本的图 %r' % base)
        names = ladder_from(first, depth)
        names = tuple(n for n in names if n in LEVEL_PERIOD)          # 季线、年线没有对应周期的 MACD
        self.symbol = symbol
        self.base_freq = base
        self.config = config if config is not None else ChanConfig()
        configs = {ALIASES.get(k, k): v for k, v in (configs or {}).items()}
        self.freqs = names
        self.base = names[0]
        c0 = configs.get(names[0], self.config)
        if c0.divergence_macd:                                          # 第 1 级看自己周期的 MACD（L63 第6段）
            c0 = replace(c0, divergence_macd='')
        self.analyzer = ChanAnalyzer(c0, symbol, base)
        self.levels = OrderedDict([(names[0], self.analyzer)])         # type: Dict[str, Any]
        lower = self.analyzer
        self.upper = []                                                 # type: List[RecLevel]
        for d, nm in enumerate(names[1:], 2):
            lv = RecLevel(d, nm, configs.get(nm, self.config), lower, base, symbol)
            self.levels[nm] = lv
            self.upper.append(lv)
            lower = lv
        same = _Same(self)
        self.closed_at = {n: same for n in names}
        self._listeners = defaultdict(list)                             # type: Dict[str, List[Callable]]

    # ------------------------------------------------------------------ 输入
    def feed(self, bar: Any) -> RecUpdate:
        r0 = self.analyzer.feed(bar)
        raw = r0.raw
        results = OrderedDict([(self.base, r0)])
        trig = r0.segment is not None and r0.segment.changes
        for lv in self.upper:
            r = lv.step(raw, trig)
            results[lv.label] = r
            trig = r.segment is not None and r.segment.changes
        up = RecUpdate(raw.index, results)
        if self._listeners:
            self._emit('bar', up)
        return up

    def iter_feed(self, df):
        """逐根喂一张 1 分钟K线表，每根产出 RecUpdate。"""
        from .core.bar import RawBar
        from .data.base import normalize_frame
        df = normalize_frame(df)
        dec = self.analyzer.config.price_decimals
        o, h, l, c = ([round(x, dec) for x in df[col].tolist()] for col in ('open', 'high', 'low', 'close'))
        v = [float(x) for x in df['volume'].tolist()]
        base = len(self.analyzer.raw_bars)
        for k, (t, oo, hh, ll, cc, vv) in enumerate(zip(df['time'].tolist(), o, h, l, c, v)):
            yield self.feed(RawBar(base + k, t, oo, hh, ll, cc, vv))

    def feed_dataframe(self, df) -> 'RecursiveAnalyzer':
        for _ in self.iter_feed(df):
            pass
        return self

    @classmethod
    def from_dataframe(cls, df, depth: int = 4, config: Optional[ChanConfig] = None, symbol: str = '',
                       base: str = '1min', configs: Optional[Dict[str, ChanConfig]] = None) -> 'RecursiveAnalyzer':
        return cls(config, symbol, depth, base, configs).feed_dataframe(df)

    def on(self, event: str, callback: Callable) -> None:
        if event not in self.EVENTS:
            raise ValueError('未知事件 %r，可选：%s' % (event, ', '.join(self.EVENTS)))
        self._listeners[event].append(callback)

    def _emit(self, event: str, payload) -> None:
        for cb in self._listeners.get(event, ()):
            cb(self, payload)

    # ------------------------------------------------------------------ 级别
    def name_of(self, level: str) -> str:
        """'5min' → '5分钟'（周期写法指的是级别）；级别名原样。"""
        nm = ALIASES.get(level, level)
        if nm not in self.levels:
            raise KeyError('没有级别 %r（有：%s）' % (level, '、'.join(self.freqs)))
        return nm

    def __getitem__(self, level: str):
        return self.levels[self.name_of(level)]

    def __contains__(self, level: str) -> bool:
        return ALIASES.get(level, level) in self.levels

    def sub_level(self, level: str) -> Optional[str]:
        k = self.freqs.index(self.name_of(level))
        return self.freqs[k - 1] if k > 0 else None

    def reached(self) -> List[str]:
        """已经有中枢的级别（数据长度决定递归能到哪一级）。"""
        return [n for n in self.freqs if self.levels[n].pivots]

    def top(self) -> str:
        """有中枢的最高一级（都没有时是第 1 级）。"""
        r = self.reached()
        return r[-1] if r else self.base

    # ------------------------------------------------------------------ 时间对照（恒等）
    @property
    def raw_bars(self):
        return self.analyzer.raw_bars

    def bar_span(self, level: str, k: int):
        return k, k

    def base_index(self, level: str, k: int) -> int:
        return k

    def level_index(self, level: str, i: int) -> int:
        return i

    def extreme_base(self, level: str, k: int, side: int = 0, price: Optional[float] = None) -> int:
        return k

    def time_of(self, i: int):
        return self.analyzer.raw_bars[i].time

    # ------------------------------------------------------------------ 跨级别
    def nest(self, top: Optional[str] = None) -> CrossNest:
        """当下的区间套（L27 第5段、L61 第5–7段）：从 top（默认有中枢的最高一级）当下的离开起，逐级往下找终点是同一个极值
        的离开；最下面一级再接 Step 7 的 c 里面的线段层、笔层。"""
        return live_chain(self, self.freqs, self.name_of(top) if top else self.top())

    def chain(self, level: str, point) -> list:
        """事后：某一级的背驰点往下，逐级同一个极值上的背驰点（L27 第5段；买卖点级别定理，L35 第13段）。"""
        return point_chain(self, self.name_of(level), point)

    def links(self, higher: str, lower: str):
        return link_points(self, self.name_of(higher), self.name_of(lower))

    def position(self, level: str) -> Optional[str]:
        """当下价格相对该级别最后一个中枢的位置：'above' / 'below' / 'inside'（没有中枢为 None）。"""
        P = self[level].pivots
        if not P or not self.raw_bars:
            return None
        c = self.raw_bars[-1].close
        p = P[-1]
        return 'above' if c > p.zg else 'below' if c < p.zd else 'inside'

    def describe_now(self) -> str:
        lines = []
        pos = {'above': '之上', 'below': '之下', 'inside': '之中'}
        for n in self.freqs:
            lv = self.levels[n]
            P, T = lv.pivots, lv.trend_types
            if not P:
                lines.append('%s：还没有中枢（%d 段次级别走势）' % (n, len(lv.segments)))
                continue
            p = P[-1]
            t = T[-1] if T else None
            s = '%s：最后一个中枢 #%d [%s, %s]（%s），当下在中枢%s' % (
                n, p.index, p.zd, p.zg, p.status.label, pos[self.position(n)])
            if t is not None:
                s += '；当下的走势类型 %s（%s）' % (t.name, t.status.label)
            dv = lv.divergence
            if dv is not None and dv.comparison is not None:
                s += '；离开：%s' % dv.comparison.state.label
            lines.append(s)
        ns = self.nest()
        if ns.nodes:
            lines.append('区间套：' + ns.text())
        return '\n'.join(lines)

    def summary(self) -> dict:
        out = OrderedDict()
        out['symbol'] = self.symbol
        out['bars'] = len(self.raw_bars)
        out['levels'] = list(self.freqs)
        out['reached'] = self.reached()
        a = self.analyzer
        out[self.base] = {'segments': len(a.segments), 'pivots': len(a.pivots),
                          'pivots_upgraded': sum(1 for p in a.pivots if p.upgraded),
                          'trend_types': len(a.trend_types), 'trends': sum(1 for t in a.trend_types if t.is_trend),
                          'bsps': len(a.bsps), 'divergence_macd': a.div_macd.label}
        for lv in self.upper:
            out[lv.label] = lv.summary()
        return out

    def __repr__(self) -> str:
        parts = ['%s 中枢 %d' % (n, len(self.levels[n].pivots)) for n in self.freqs]
        return 'RecursiveAnalyzer(%s, %d 根 1 分钟K线：%s)' % (self.symbol, len(self.raw_bars), '，'.join(parts))
