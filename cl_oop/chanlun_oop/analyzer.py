# -*- coding: utf-8 -*-
"""
ChanAnalyzer —— 门面（Facade）。

使用者只和这一个类打交道：喂K线，取结果。内部按顺序驱动各级处理组件（Stage）：

    RawBar ─KLineMerger→ MergedBar ─FractalDetector→ Fractal ─StrokeBuilder→ Stroke ─SegmentBuilder→ Segment
           ─PivotDetector→ Pivot ─TrendTypeBuilder→ TrendType（及中枢组 PivotGroup）─DivergenceTracker→ 背驰
           ─BSPTracker→ 一、二、三类买卖点 → ...
    RawBar ─MacdCalculator→ MACD（DIF、DEA、柱子；动力学的辅助，比较力度用；背驰另用一个大周期的，L50 第2段）

两种用法：
    an = ChanAnalyzer.from_dataframe(df)          # 批量：一次喂完一张K线表
    an = ChanAnalyzer(); an.feed(bar) ...         # 增量：逐根喂（实盘、无未来函数回测）
两种用法的结果完全相同——批量只是循环调用增量接口，这正是"当下分析与事后分析结果一样"（L65 第9段）。

一个分析器分析一个周期：Step 1–8（包含处理、分型、笔与 L91 笔状态、线段、中枢、走势类型、背驰、三类买卖点），
MACD 从专题 L25 起使用；Step 11 的同级别分解是可选的（ChanConfig.same_level）。多个周期的联立（Step 9：
L91 笔状态矩阵、跨周期区间套）在 chanlun_oop/multilevel.py 的 MultiLevelAnalyzer：每个周期一个 ChanAnalyzer，
大周期的K线走完才喂进去。
"""
from collections import Counter, defaultdict
from typing import Any, Callable, Dict, List, Mapping, NamedTuple, Optional

from .config import ChanConfig
from .core.bar import MergedBar, RawBar, make_raw_bar
from .core.enums import MergeAction
from .core.fractal import Fractal, FractalDetector
from .core.bsp import BSPEvent, BSPoint, BSPTracker
from .core.divergence import DivergenceEvent, DivergenceRecord, DivergenceTracker, Leave
from .core.macd import MacdCalculator, period_for
from .core.merger import KLineMerger, MergeEvent
from .core.pivot import Pivot, PivotDetector, PivotEvent, level_label
from .core.same_level import SameLevelTracker, SLEvent, SLUnit
from .core.segment import Segment, SegmentBuilder, SegmentEvent
from .core.stroke import Stroke, StrokeBuilder, StrokeEvent
from .core.stroke_state import StrokeState
from .core.trend import Level, PivotGroup, TrendEvent, TrendType, TrendTypeBuilder, recursive_levels


class UpdateResult(NamedTuple):
    """喂一根K线之后各级发生了什么。"""
    raw: RawBar
    merge: MergeEvent
    fractal: Optional[Fractal] = None             # 新出现的分型
    stroke: Optional[StrokeEvent] = None          # 有新分型时，笔的划分对它做了什么（含"不采用"）
    state: Optional[StrokeState] = None           # 处理完这根K线后的 L91 笔状态
    state_changed: bool = False
    segment: Optional[SegmentEvent] = None        # 笔变了时，线段的划分变了什么（没有变化也给出空事件）
    pivot: Optional[PivotEvent] = None            # 线段变了时，中枢变了什么（没有变化也给出空事件）
    trend: Optional[TrendEvent] = None            # 线段变了时，走势类型变了什么（没有变化也给出空事件）
    divergence: Optional[DivergenceEvent] = None  # 笔变了时，背驰记录变了什么（没有变化也给出空事件）
    bsp: Optional[BSPEvent] = None                # 笔变了时，买卖点变了什么（没有变化也给出空事件）
    same_level: Optional[SLEvent] = None          # 线段变了时，同级别分解变了什么（ChanConfig.same_level=True 时）


class ChanAnalyzer:
    """缠论分析门面。

    事件（观察者模式，策略、可视化可订阅）：
        'bar'           每根原始K线处理完：        callback(analyzer, UpdateResult)
        'fractal'       出现新分型：               callback(analyzer, Fractal)
        'stroke'        笔的划分变了（新笔、延伸、撤销……，不含"不采用"）：callback(analyzer, StrokeEvent)
        'stroke_state'  L91 笔状态变了：           callback(analyzer, StateTransition)
        'segment'       线段的划分变了（新结束、延伸、推翻、确认……）：callback(analyzer, SegmentEvent)
        'pivot'         中枢变了（成立、延伸、离开、第三类买卖点、确认……）：callback(analyzer, PivotEvent)
        'stroke_pivot'  笔的类中枢变了（ChanConfig.stroke_pivots=True 时）：callback(analyzer, PivotEvent)
        'trend_type'    走势类型变了（成立、种类变化、结束、并入中枢组、确认……）：callback(analyzer, TrendEvent)
        'divergence'    背驰记录变了（新的离开、进入背驰段、不成立、结束、结局）：callback(analyzer, DivergenceEvent)
        'bsp'           买卖点变了（出现、移动、成立、确认、失效、撤销、改类、结局）：callback(analyzer, BSPEvent)
        'same_level'    同级别分解变了（一段结束、被推翻、作废、新的一段、确认；ChanConfig.same_level=True 时）：
                        callback(analyzer, SLEvent)
    """
    EVENTS = ('bar', 'fractal', 'stroke', 'stroke_state', 'segment', 'pivot', 'stroke_pivot', 'trend_type',
              'divergence', 'bsp', 'same_level')

    def __init__(self, config: Optional[ChanConfig] = None, symbol: str = '', freq: str = ''):
        self.config = config if config is not None else ChanConfig()
        self.symbol = symbol
        self.freq = freq
        self.raw_bars = []                                   # type: List[RawBar]
        self.merger = KLineMerger(self.config)
        self.fractal_detector = FractalDetector(self.config)
        self.stroke_builder = StrokeBuilder(self.config)
        self.segment_builder = SegmentBuilder(self.config)
        self.pivot_detector = PivotDetector(self.config, 'segment', level_label(freq))
        self.stroke_pivot_detector = PivotDetector(self.config, 'stroke') if self.config.stroke_pivots else None
        self.trend_builder = TrendTypeBuilder(self.config, level_label(freq))   # Step 6 走势类型（标准分解）
        self.macd = MacdCalculator(self.config)              # MACD：每根原始K线一次（L25 第2段：12、26、9）
        p = period_for(freq, self.config.divergence_macd)    # Step 7 背驰：中枢层、线段层看大一些的周期（L50 第2段）
        self.div_macd = MacdCalculator(self.config, period=p, base=freq) if p and p != freq else self.macd
        self.divergence_tracker = DivergenceTracker(self.config, self.div_macd, self.macd)
        self.bsp_tracker = BSPTracker(self.config)           # Step 8 买卖点（线段层的 MACD 跟背驰跟踪器走）
        self.same_level_tracker = (SameLevelTracker(self.config, level_label(freq))   # Step 11 同级别分解（可选）
                                   if self.config.same_level else None)
        self._listeners = defaultdict(list)                  # type: Dict[str, List[Callable]]

    # ------------------------------------------------------------------ 输入
    def feed(self, bar: Any) -> UpdateResult:
        """喂一根已走完的原始K线。bar 可以是 RawBar，或含 time/open/high/low/close[/volume] 的映射。
        序号由分析器统一编排（从 0 连续递增），价格按 config.price_decimals 规整。"""
        return self._process(self._to_raw(bar))

    def _process(self, raw: RawBar) -> UpdateResult:
        """流水线：一根原始K线依次经过各级处理组件。"""
        self.raw_bars.append(raw)
        self.macd.update(raw)                                          # 动力学辅助：MACD
        if self.div_macd is not self.macd:
            if len(self.raw_bars) == 1 and not self._period_ok(raw):   # 时间不是日期时间（测试用的序号）：并不成大周期
                self.div_macd = self.divergence_tracker.macd = self.macd
            else:
                self.div_macd.update(raw)
        bars = self.merger.bars
        ev = self.merger.update(raw)                                   # Step 1 包含处理
        frac = self.fractal_detector.update(bars, ev)                  # Step 2 分型
        su = self.stroke_builder.update(bars, ev, frac)                # Step 3 笔、L91 笔状态
        sg = pv = spv = tr = dv = bp = sl = None
        if su.event is not None and su.event.action.changes:          # Step 4 线段：只在笔变了时才可能变
            sg = self.segment_builder.update(self.stroke_builder, raw.index).event
            if sg.changes:                                             # Step 5 中枢：只在线段变了时才可能变
                segs = self.segment_builder.segments
                pv = self.pivot_detector.update(segs, raw.index).event
                tr = self.trend_builder.update(segs, self.pivot_detector.pivots, raw.index).event  # Step 6
            if self.stroke_pivot_detector is not None:                 # 笔的类中枢（可选）
                spv = self.stroke_pivot_detector.update(self.stroke_builder.strokes, raw.index).event
            dv = self.divergence_tracker.update(self.segment_builder.segments, self.stroke_builder.strokes,
                                                self.pivot_detector.pivots, self.trend_builder.trend_types,
                                                raw.index).event                                   # Step 7 背驰
            bp = self.bsp_tracker.update(self.segment_builder.segments, self.pivot_detector.pivots,
                                         self.divergence_tracker, dv, raw.index).event              # Step 8 买卖点
            if self.same_level_tracker is not None and sg.changes:                                 # Step 11
                sl = self.same_level_tracker.update(self.segment_builder.segments, self.div_macd, raw.index).event
        result = UpdateResult(raw, ev, frac, su.event, su.state, su.state_changed, sg, pv, tr, dv, bp, sl)
        if self._listeners:
            if frac is not None:
                self._emit('fractal', frac)
            if su.event is not None and su.event.action.changes:
                self._emit('stroke', su.event)
            if su.state_changed:
                self._emit('stroke_state', self.stroke_builder.tracker.log[-1])
            if sg is not None and sg.changes:
                self._emit('segment', sg)
            if pv is not None and pv.changes:
                self._emit('pivot', pv)
            if spv is not None and spv.changes:
                self._emit('stroke_pivot', spv)
            if tr is not None and tr.changes:
                self._emit('trend_type', tr)
            if dv is not None and dv.changes:
                self._emit('divergence', dv)
            if bp is not None and bp.changes:
                self._emit('bsp', bp)
            if sl is not None and sl.changes:
                self._emit('same_level', sl)
            self._emit('bar', result)
        return result

    def _period_ok(self, raw: RawBar) -> bool:
        """这根K线的时间能不能并进背驰用的大周期（div_macd.period）。"""
        from .data.resample import Resampler
        try:
            Resampler.period_key(raw.time, self.div_macd.period)
            return True
        except (AttributeError, TypeError, ValueError):
            return False

    def feed_dataframe(self, df) -> 'ChanAnalyzer':
        """批量喂入一张K线表（列：time 或 trade_time、open、high、low、close、volume 或 vol）。
        与逐根 feed 完全等价（同样的规整函数、同样的处理顺序），只是省掉了逐根的类型判断。"""
        from .data.base import normalize_frame
        df = normalize_frame(df)
        dec = self.config.price_decimals
        o, h, l, c = ([round(x, dec) for x in df[col].tolist()] for col in ('open', 'high', 'low', 'close'))
        bad = next((k for k, (hh, ll) in enumerate(zip(h, l)) if hh < ll), None)
        if bad is not None:
            raise ValueError('第 %d 行K线最高价低于最低价：%s' % (bad, df.iloc[bad].to_dict()))
        v = [float(x) for x in df['volume'].tolist()]
        base = len(self.raw_bars)
        for k, (t, oo, hh, ll, cc, vv) in enumerate(zip(df['time'].tolist(), o, h, l, c, v)):
            self._process(RawBar(base + k, t, oo, hh, ll, cc, vv))
        return self

    @classmethod
    def from_dataframe(cls, df, config: Optional[ChanConfig] = None, symbol: str = '', freq: str = '') -> 'ChanAnalyzer':
        return cls(config, symbol, freq).feed_dataframe(df)

    def _to_raw(self, bar: Any) -> RawBar:
        i, dec = len(self.raw_bars), self.config.price_decimals
        if isinstance(bar, RawBar):
            if bar.index == i:
                return bar
            return make_raw_bar(i, bar.time, bar.open, bar.high, bar.low, bar.close, bar.volume, dec)
        if isinstance(bar, Mapping):
            t = bar.get('time', bar.get('trade_time'))
            v = bar.get('volume', bar.get('vol', 0.0))
            return make_raw_bar(i, t, bar['open'], bar['high'], bar['low'], bar['close'], v, dec)
        raise TypeError('不支持的K线类型: %r' % type(bar))

    # ------------------------------------------------------------------ 观察者
    def on(self, event: str, callback: Callable) -> None:
        if event not in self.EVENTS:
            raise ValueError('未知事件 %r，可选：%s' % (event, ', '.join(self.EVENTS)))
        self._listeners[event].append(callback)

    def _emit(self, event: str, payload) -> None:
        for cb in self._listeners.get(event, ()):
            cb(self, payload)

    # ------------------------------------------------------------------ 结果
    @property
    def merged_bars(self) -> List[MergedBar]:
        return self.merger.bars

    @property
    def fractals(self) -> List[Fractal]:
        return self.fractal_detector.fractals

    @property
    def strokes(self) -> List[Stroke]:
        return self.stroke_builder.strokes

    @property
    def segments(self) -> List[Segment]:
        """线段：已结束的各段 + 最后一段（进行中，可能还不足三笔）。"""
        return self.segment_builder.segments

    @property
    def pivots(self) -> List[Pivot]:
        """线段构成的中枢（最低级别中枢，L63）：按时间顺序，最后一个可能还在延伸。"""
        return self.pivot_detector.pivots

    @property
    def stroke_pivots(self) -> List[Pivot]:
        """笔构成的类中枢（ChanConfig.stroke_pivots=True 时才有，否则为空）。"""
        return self.stroke_pivot_detector.pivots if self.stroke_pivot_detector is not None else []

    @property
    def trend_types(self) -> List[TrendType]:
        """走势类型（Step 6 标准分解）：首尾相接，每个盘整单独一段；最后一段进行中。"""
        return self.trend_builder.trend_types

    @property
    def pivot_groups(self) -> List[PivotGroup]:
        """中枢组：相邻、彼此扩张的盘整（或已有 9 段的盘整），高一级的中枢（L20 走势级别延续定理二）。"""
        return self.trend_builder.groups

    def decomposition(self) -> list:
        """标准分解：走势类型的连接，同一个中枢组里的盘整合成一段扩张（L38 第3段：非同级别分解不允许盘整+盘整）。"""
        return self.trend_builder.decomposition()

    def levels(self, depth: int = 3) -> List[Level]:
        """单图递归（可选路线）：本图的走势类型当作上一级的次级别走势，逐级找中枢、分解（L35 第5段、
        2007-07-11 答疑7），最多 depth 层。
        按需现算，不随K线增量维护。"""
        return recursive_levels(self.segments, self.pivots, level_label(self.freq), depth, self.config,
                                self.trend_builder)

    @property
    def divergences(self) -> List[DivergenceRecord]:
        """背驰（Step 7）：中枢的每一次离开一条记录（DivergenceRecord），按出现的先后。"""
        return self.divergence_tracker.records

    @property
    def divergence(self) -> Optional[Leave]:
        """当下：最后一个中枢的离开（c 对 b 的比较和 c 里面的区间套；没有离开段为 None）。"""
        return self.divergence_tracker.leave

    @property
    def bsps(self) -> List[BSPoint]:
        """买卖点（Step 8）：一、二、三类买卖点和盘整背驰点（BSPoint），按出现的先后；失效、撤销的也保留（看 status）。"""
        return self.bsp_tracker.points

    @property
    def live_bsps(self) -> List[BSPoint]:
        """当下有效的买卖点（候选、已成立、已确认）。"""
        return self.bsp_tracker.live

    @property
    def same_level_units(self) -> List[SLUnit]:
        """同级别分解（Step 11，ChanConfig.same_level=True 时才有，否则为空）：这个图的级别的走势类型，一上一下首尾相接，
        最后一段可能还没结束。"""
        return self.same_level_tracker.units if self.same_level_tracker is not None else []

    @property
    def stroke_state(self) -> Optional[StrokeState]:
        """当下的 L91 笔状态：(1,1) 向上笔延伸中、(1,0) 向上笔出现顶分型构造、(-1,1)、(-1,0)。"""
        return self.stroke_builder.state

    def summary(self) -> dict:
        n_raw, n_merged = len(self.raw_bars), len(self.merged_bars)
        tops = sum(1 for f in self.fractals if f.is_top)
        st = self.stroke_state
        segs = self.segments
        return {
            'symbol': self.symbol, 'freq': self.freq,
            'raw_bars': n_raw, 'merged_bars': n_merged,
            'merged_away': n_raw - n_merged,
            'merge_ratio': round((n_raw - n_merged) / n_raw, 4) if n_raw else 0.0,
            'fractals': len(self.fractals), 'tops': tops, 'bottoms': len(self.fractals) - tops,
            'strokes': len(self.strokes), 'stroke_mode': self.config.stroke_mode.value,
            'stroke_state': st.code if st else None,
            'segments': len(segs), 'segments_confirmed': sum(1 for x in segs if x.is_confirmed),
            'segment_last': (segs[-1].direction.label + ('（不足三笔）' if not segs[-1].is_established else ''))
                            if segs else None,
            'pivots': len(self.pivots), 'pivots_confirmed': sum(1 for x in self.pivots if x.is_confirmed),
            'third_points': sum(1 for x in self.pivots if x.third is not None and not x.third.is_candidate),
            'pivot_last': ('%s [%s, %s]' % (self.pivots[-1].status.label, self.pivots[-1].zd, self.pivots[-1].zg))
                          if self.pivots else None,
            'stroke_pivots': len(self.stroke_pivots),
            'trend_types': len(self.trend_types),
            'trend_types_confirmed': sum(1 for x in self.trend_types if x.is_confirmed),
            'trends': sum(1 for x in self.trend_types if x.is_trend),
            'pivot_groups': len(self.pivot_groups),
            'trend_last': ('%s（%s）' % (self.trend_types[-1].name, self.trend_types[-1].status.label))
                          if self.trend_types else None,
            'divergence_leaves': len(self.divergences),
            'divergence_candidates': sum(1 for r in self.divergences if r.was_candidate),
            'divergence_now': (self.divergence.comparison.state.label if self.divergence is not None and
                               self.divergence.comparison is not None else None),
            'divergence_macd': self.div_macd.label,
            'bsps': len(self.bsps),
            'bsps_ended': dict(sorted(Counter(p.kind.value for p in self.bsps if p.was_ended).items())),
            'bsp_last': (lambda q: '%s %s（%s）' % (q.kind.short, q.price, q.status.label) if q else None)(
                next((x for x in reversed(self.bsps) if x.is_live), None)),
            'same_level_units': len(self.same_level_units),
            'same_level_trends': sum(1 for u in self.same_level_units if u.is_trend),
            'config': self.config.to_dict(),
        }

    def __repr__(self) -> str:
        s = self.summary()
        return ('ChanAnalyzer(%s %s: 原始K线 %d → 合并K线 %d，分型 %d，%s %d 笔，线段 %d 段（已确认 %d），'
                '中枢 %d 个（已确认 %d），走势类型 %d 段（趋势 %d，中枢组 %d），当下 %s)') % (
            self.symbol, self.freq, s['raw_bars'], s['merged_bars'], s['fractals'],
            self.config.stroke_mode.label, s['strokes'], s['segments'], s['segments_confirmed'], s['pivots'],
            s['pivots_confirmed'], s['trend_types'], s['trends'], s['pivot_groups'], s['stroke_state'])
