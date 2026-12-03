# -*- coding: utf-8 -*-
"""
Step 3：笔（L62、L65、L69、L77、2007-09-18 博文、L91）。

成笔条件（同时满足）：
    1. 一顶一底，相邻（中间没有被采用的分型）                              L62 第6段、L65 第11–12段
    2. 距离：旧笔——两个分型之间至少一根合并K线不属于这两个分型（中间K线序号差 ≥ 4）  L62 第6段、L77 第11段
            新笔——不共用K线（序号差 ≥ 3），且两个极值K线之间至少 3 根原始K线       2007-09-18 第4段
    3. 价格：顶分型最高K线的区间至少有一部分高于底分型最低K线的区间（顶 K 线高点 > 底 K 线高点）  L77 第11段
    4. 终点是这一段的最高（最低）点——边角情形②，2026-10-17 确认（ChanConfig.stroke_require_extreme_end）
       例外（边角情形③，2026-11-13，ChanConfig.stroke_skip_blocked_extreme，默认关闭）：一个反向分型离上一端点太近、
       成不了笔，价格却已越过最后一笔的起点，撤销又做不成（或没开撤销）——这个极值永远当不了这一笔的终点。打开后，从
       同一个端点出发的笔不再受第 4 条限制；否则后面的同类分型都"不如它极端"，谁也成不了笔，等价格折回来再创新极值，
       最后一笔一延伸，就把这一整段反向走势吞进去，笔的起点不再是笔内的极值。

划分步骤（L77 第17–21段）的增量写法：分型按出现的先后逐个处理——
    · 同类、更极端（顶更高 / 底更低）：替换最后一个端点，最后一笔延伸（步骤二）；
    · 同类、不更极端（含相等）：不采用，保留先出现的（步骤二、三）；
    · 反类、满足成笔条件：新的一笔（步骤三）；
    · 反类、不满足，但已越过最后一笔的起点：边角情形①，撤销最后一笔、前一笔延伸过来（2026-10-17 确认）；
      撤销做不成时不采用；打开边角情形③时记下"越过"，以后从这个端点出发的笔不再受它限制；
    · 其它：不采用（L69 第2段打"X"的分型）。

当下性（L65 第9段、L69 第4–5段）：最后一笔的终点会随新的极值移动，属于"图形未完成"；
更早的笔只有在边角情形①连续发生时才会改变（见 StrokeStatus）。
"""
from abc import ABC, abstractmethod
from collections import Counter
from enum import Enum
from typing import List, NamedTuple, Optional, Sequence

from .bar import MergedBar
from .enums import Direction, FractalType, MergeAction, StrokeMode
from .fractal import Fractal
from .merger import MergeEvent
from .move import Move
from .stage import Stage
from .stroke_state import StateTracker, StrokeState


# ============================================================================ 枚举
class StrokeStatus(Enum):
    """一笔的确认程度（判定方法见 StrokeBuilder._refresh_status 的证明）。"""
    OPEN = 'open'              # 最后一笔：终点会随新的极值移动，也可能被撤销（边角情形①）
    ENDED = 'ended'            # 已经结束，但后面的笔还可能被撤销，撤销会把它的终点改到更极端的分型
    CONFIRMED = 'confirmed'    # 已确认：可以证明以后任何K线都改变不了它

    @property
    def label(self) -> str:
        return {StrokeStatus.OPEN: '进行中', StrokeStatus.ENDED: '已结束', StrokeStatus.CONFIRMED: '已确认'}[self]


class StrokeAction(Enum):
    """来了一个分型，笔的划分做了什么。"""
    START = 'start'              # 第一个分型：作为第一笔的候选起点
    MOVE_START = 'move_start'    # 还没有成笔时，出现更极端的同类分型：候选起点移过去
    NEW = 'new'                  # 成一笔新的
    EXTEND = 'extend'            # 同类、更极端：最后一笔的终点移到这里（L77 步骤二）
    UNDO = 'undo'                # 边角情形①：撤销最后一笔，前一笔延伸到这里
    UNDO_START = 'undo_start'    # 边角情形①发生在第一笔上：第一笔撤销，候选起点移到这里
    IGNORE = 'ignore'            # 不采用（L69 第2段：不符合笔所要求分型的规范，打"X"）

    @property
    def label(self) -> str:
        return {StrokeAction.START: '候选起点', StrokeAction.MOVE_START: '起点移动', StrokeAction.NEW: '新的一笔',
                StrokeAction.EXTEND: '延伸', StrokeAction.UNDO: '撤销上一笔', StrokeAction.UNDO_START: '撤销第一笔',
                StrokeAction.IGNORE: '不采用'}[self]

    @property
    def changes(self) -> bool:
        return self is not StrokeAction.IGNORE


class IgnoreReason(Enum):
    """分型不被采用（或成不了笔）的原因。"""
    NOT_BEYOND = 'not_beyond'                   # 同类，不比当前端点更极端；相等的保留先出现的（L77 第19、21段）
    SHARED_BARS = 'shared_bars'                 # 与上一端点共用K线（L62 第6段图3、L77 第9段；两种笔都不允许）
    NO_INDEPENDENT_BAR = 'no_independent_bar'   # 旧笔：两个分型之间没有独立K线（L62 第6段图4、L77 第11段）
    TOO_FEW_RAW_BARS = 'too_few_raw_bars'       # 新笔：两个极值K线之间不足 3 根原始K线（2007-09-18 第4段）
    PRICE_CONDITION = 'price_condition'         # 顶分型最高K线没有一部分高于底分型最低K线（L77 第11段）
    NOT_EXTREME = 'not_extreme'                 # 边角情形②：不是上一端点以来的最高（最低）点

    @property
    def label(self) -> str:
        return {IgnoreReason.NOT_BEYOND: '同类不更极端', IgnoreReason.SHARED_BARS: '共用K线',
                IgnoreReason.NO_INDEPENDENT_BAR: '无独立K线', IgnoreReason.TOO_FEW_RAW_BARS: '原始K线不足3根',
                IgnoreReason.PRICE_CONDITION: '顶不高于底', IgnoreReason.NOT_EXTREME: '不是极值'}[self]


class UndoNote(Enum):
    """价格越过了最后一笔的起点（满足边角情形①的前提），但撤销没有做成的原因。"""
    PREV_BEYOND = 'prev_beyond'   # 最后一笔的终点越过了再前一笔的起点：撤销后前一笔的起点就不是极值了
    INVALID = 'invalid'           # 前一笔延伸到这里不满足成笔条件

    @property
    def label(self) -> str:
        return '最后一笔的终点越过了再前一笔的起点' if self is UndoNote.PREV_BEYOND else '前一笔延伸过来不满足成笔条件'


# ============================================================================ 成笔标准（策略模式）
class StrokeRule(ABC):
    """成笔的距离条件。两种笔的价格条件、极值条件相同，由 StrokeBuilder 统一检查。
    a 是上一个端点、b 是候选分型：index 是中间那根合并K线的序号，raw 是极值所在原始K线的序号。"""
    mode = None              # type: StrokeMode

    @abstractmethod
    def gap_problem(self, a_index: int, a_raw: int, b_index: int, b_raw: int) -> Optional[IgnoreReason]:
        """满足距离条件返回 None，否则返回原因。"""

    @property
    def label(self) -> str:
        return self.mode.label


class OldStrokeRule(StrokeRule):
    """旧笔（L62 第6段、L77 第11段）：顶和底之间至少有一根K线不属于顶分型与底分型。
    顶分型占 [t-1, t+1]、底分型占 [b-1, b+1] 三根合并K线：不共用要 b-t ≥ 3，中间再有一根独立K线要 b-t ≥ 4。"""
    mode = StrokeMode.OLD

    def gap_problem(self, a_index, a_raw, b_index, b_raw):
        gap = b_index - a_index
        if gap < 3:
            return IgnoreReason.SHARED_BARS
        if gap < 4:
            return IgnoreReason.NO_INDEPENDENT_BAR
        return None


class NewStrokeRule(StrokeRule):
    """新笔（2007-09-18 博文第4段）：① 经过包含处理后不共用K线，"这一点绝对不能放松"；
    ② 顶分型中最高K线和底分型的最低K线之间（不包括这两K线），不考虑包含关系，至少有 3 根（包括 3 根）以上K线。"""
    mode = StrokeMode.NEW

    def gap_problem(self, a_index, a_raw, b_index, b_raw):
        if b_index - a_index < 3:
            return IgnoreReason.SHARED_BARS
        if abs(b_raw - a_raw) - 1 < 3:
            return IgnoreReason.TOO_FEW_RAW_BARS
        return None


_TOO_CLOSE = (IgnoreReason.SHARED_BARS, IgnoreReason.NO_INDEPENDENT_BAR, IgnoreReason.TOO_FEW_RAW_BARS)


def make_rule(mode: StrokeMode) -> StrokeRule:
    return OldStrokeRule() if mode is StrokeMode.OLD else NewStrokeRule()


# ============================================================================ 笔
class Stroke(Move):
    """一笔：两个相邻的、一顶一底的分型（L62 第6段）。起点底分型的是向上笔，起点顶分型的是向下笔。

    实体：最后一笔的终点会被 StrokeBuilder 改到更极端的分型上（延伸）；status 随后续笔的出现而提升。
    skip_upto：边角情形③（见 __init__ 里的说明、ChanConfig.stroke_skip_blocked_extreme）。
    created_at / confirmed_at：这一笔成立、被确认时，处理到第几根原始K线（回测只能在这之后使用）。"""
    __slots__ = ('index', '_start', '_end', 'mode', 'status', 'created_at', 'confirmed_at', 'skip_upto')

    def __init__(self, index: int, start: Fractal, end: Fractal, mode: StrokeMode, created_at: int):
        self.index = index
        self._start = start
        self._end = end
        self.mode = mode
        self.status = StrokeStatus.OPEN
        self.created_at = created_at
        self.confirmed_at = None            # type: Optional[int]
        self.skip_upto = None               # type: Optional[int]
        # 边角情形③：起点之后到第 skip_upto 根合并K线为止有一个成不了笔的极值（太近、已越过前一笔的起点、撤销做不成），
        # 判断"终点是不是极值"时这一截不算；None 表示没有这种情况（终点就是整笔的极值）。

    @property
    def start(self) -> Fractal:
        return self._start

    @property
    def end(self) -> Fractal:
        return self._end

    @property
    def is_confirmed(self) -> bool:
        return self.status is StrokeStatus.CONFIRMED

    @property
    def is_open(self) -> bool:
        return self.status is StrokeStatus.OPEN

    @property
    def direction(self) -> Direction:
        return Direction.UP if self._start.is_bottom else Direction.DOWN

    @property
    def top(self) -> Fractal:
        return self._end if self._end.is_top else self._start

    @property
    def bottom(self) -> Fractal:
        return self._start if self._start.is_bottom else self._end

    @property
    def high(self) -> float:
        return self.top.price

    @property
    def low(self) -> float:
        return self.bottom.price

    @property
    def gap(self) -> int:
        """两个分型中间K线的序号差（旧笔 ≥ 4，新笔 ≥ 3）。"""
        return self._end.index - self._start.index

    @property
    def bar_count(self) -> int:
        """从起点分型中间K线到终点分型中间K线（含两端）的合并K线根数。"""
        return self.gap + 1

    @property
    def raw_count(self) -> int:
        """从起点极值K线到终点极值K线（含两端）的原始K线根数。"""
        return self._end.raw_index - self._start.raw_index + 1

    def explain(self) -> str:
        return '%s笔 #%d：%s %s（原始K线 #%d）→ %s %s（原始K线 #%d），合并K线 %d 根，%s' % (
            self.direction.label, self.index, self._start.type.label, self._start.price, self._start.raw_index,
            self._end.type.label, self._end.price, self._end.raw_index, self.bar_count, self.status.label)

    def to_dict(self) -> dict:
        return {'index': self.index, 'direction': int(self.direction), 'mode': self.mode.value,
                'start': self._start.to_dict(), 'end': self._end.to_dict(), 'status': self.status.value,
                'created_at': self.created_at, 'confirmed_at': self.confirmed_at, 'skip_upto': self.skip_upto}

    def __repr__(self) -> str:
        return '%s笔#%d[%s@raw%d → %s@raw%d %s]' % (
            self.direction.label[-1], self.index, self._start.price, self._start.raw_index,
            self._end.price, self._end.raw_index, self.status.value)


# ============================================================================ 事件
class StrokeEvent(NamedTuple):
    """来了一个分型，笔的划分做了什么（给上一级的线段、给可视化回放）。

    fractal   本次处理的分型
    anchor    与它比较的端点（处理前的最后一个端点）
    stroke    新建的 / 延伸的 / 撤销后被延伸的那一笔（对象引用）
    removed   边角情形①中被撤销的那一笔
    replaced  被替换掉的端点：延伸、起点移动时是原来的终点（起点），撤销时是被延伸那一笔原来的终点
    reason    成不了笔 / 不被采用的原因；UNDO 时是"为什么与上一端点成不了笔"
    undo_note 满足边角情形①的前提、但撤销没做成的原因
    gap       与 anchor 中间K线的序号差；raw_gap：两个极值K线之间的原始K线根数（不含两端）
    extreme   边角情形②时，上一端点以来更极端的那个价格
    """
    action: StrokeAction
    fractal: Fractal
    anchor: Optional[Fractal] = None
    stroke: Optional[Stroke] = None
    removed: Optional[Stroke] = None
    replaced: Optional[Fractal] = None
    reason: Optional[IgnoreReason] = None
    undo_note: Optional[UndoNote] = None
    gap: Optional[int] = None
    raw_gap: Optional[int] = None
    extreme: Optional[float] = None
    mode: StrokeMode = StrokeMode.OLD

    def explain(self) -> str:
        """人读的说明（文档、回放页面、调试用）。"""
        f, a = self.fractal, self.anchor
        head = _fx(f)
        A = self.action
        if A is StrokeAction.START:
            return '%s：第一个分型，作为第一笔的候选起点。' % head
        if A is StrokeAction.MOVE_START:
            return '%s：还没有成笔，它比候选起点 %s 更%s，起点移到这里（L77 步骤二）。' % (
                head, _fx(self.replaced), _more(f))
        if A is StrokeAction.EXTEND:
            s = self.stroke
            return '%s：比%s笔 #%d 的终点 %s 更%s，这一笔延伸到这里，原来那个%s不再是端点（L77 步骤二）。' % (
                head, s.direction.label, s.index, self.replaced.price, _more(f), '顶' if f.is_top else '底')
        if A is StrokeAction.NEW:
            s = self.stroke
            dist = ('中间有 %d 根独立K线' % (self.gap - 3)) if self.mode is StrokeMode.OLD else \
                ('两个极值K线之间有 %d 根原始K线' % self.raw_gap)
            return '%s：与上一端点 %s 相隔 %d 根合并K线，%s，顶高于底，是这一段的最%s点 → 成一笔：%s笔 #%d（%s → %s）。' % (
                head, _fx(a), self.gap, dist, '高' if f.is_top else '低', s.direction.label, s.index, a.price, f.price)
        if A in (StrokeAction.UNDO, StrokeAction.UNDO_START):
            r = self.removed
            tail = ('前一笔 #%d 延伸到这里' % self.stroke.index) if A is StrokeAction.UNDO else '候选起点移到这里'
            return '%s：与上一端点 %s 成不了笔（%s），但它已越过%s笔 #%d 的起点 %s，说明那一笔没有完成 → 撤销 #%d，%s（边角情形①）。' % (
                head, _fx(a), _reason_text(self), r.direction.label, r.index, self.replaced.price, r.index, tail)
        text = '%s：%s，不采用。' % (head, _reason_text(self))
        if self.undo_note is not None:
            text += '它已越过最后一笔的起点，但撤销做不成：%s。' % self.undo_note.label
        return text


def _fx(f) -> str:
    return '%s #%d（%s，原始K线 #%d）' % (f.type.label, f.index, f.price, f.raw_index)


def _more(f) -> str:
    return '高' if f.is_top else '低'


def _reason_text(ev: StrokeEvent) -> str:
    r, a = ev.reason, ev.anchor
    if a is not None and a.type is ev.fractal.type and r is not IgnoreReason.NOT_BEYOND:   # 延伸被拒绝
        what = ('顶分型最高K线没有一部分高于底分型最低K线（L77 第11段）' if r is IgnoreReason.PRICE_CONDITION
                else '终点不是这一段的极值，之前已有 %s（边角情形②）' % ev.extreme)
        return '比当前端点 %s 更%s，但最后一笔延伸到这里后，%s' % (a.price, _more(ev.fractal), what)
    if r is IgnoreReason.NOT_BEYOND:
        return '同类分型，不比当前端点 %s 更%s（相等的保留先出现的，L77 第19、21段）' % (a.price, _more(ev.fractal))
    if r is IgnoreReason.SHARED_BARS:
        return '与上一端点只隔 %d 根合并K线，两个分型共用K线（L62 第6段、L77 第9段）' % ev.gap
    if r is IgnoreReason.NO_INDEPENDENT_BAR:
        return '与上一端点相隔 3 根合并K线，两个分型之间没有独立K线（旧笔，L77 第11段）'
    if r is IgnoreReason.TOO_FEW_RAW_BARS:
        return '两个极值K线之间只有 %d 根原始K线，不足 3 根（新笔，2007-09-18 第4段）' % ev.raw_gap
    if r is IgnoreReason.PRICE_CONDITION:
        return '顶分型最高K线没有一部分高于底分型最低K线（L77 第11段）'
    if r is IgnoreReason.NOT_EXTREME:
        return '不是上一端点以来的最%s点，之前已有 %s（边角情形②：笔的终点必须是极值）' % (
            '高' if ev.fractal.is_top else '低', ev.extreme)
    return ''


class StrokeUpdate(NamedTuple):
    """StrokeBuilder.update 的返回值。"""
    event: Optional[StrokeEvent]          # 这根K线上有分型时才有
    state: Optional[StrokeState]          # 处理完这根K线后的 L91 笔状态（还没有笔时为 None）
    state_changed: bool = False


class _Decision(NamedTuple):
    action: StrokeAction
    reason: Optional[IgnoreReason] = None
    undo_note: Optional[UndoNote] = None
    gap: Optional[int] = None
    raw_gap: Optional[int] = None
    extreme: Optional[float] = None
    blocked: bool = False            # 边角情形③：太近成不了笔、已越过最后一笔的起点、撤销做不成


class _Probe:
    """假想的分型：假如最新这根合并K线成为反向分型的中间K线（计算 L91 状态用，不会被采纳）。"""
    __slots__ = ('type', 'index', 'price', 'raw_index', 'middle')

    def __init__(self, ftype: FractalType, bar: MergedBar):
        self.type = ftype
        self.index = bar.index
        self.middle = bar
        if ftype is FractalType.TOP:
            self.price, self.raw_index = bar.high, bar.high_raw
        else:
            self.price, self.raw_index = bar.low, bar.low_raw

    @property
    def is_top(self) -> bool:
        return self.type is FractalType.TOP


# ============================================================================ 划分
class StrokeBuilder(Stage):
    """笔的增量划分。输出序列 strokes（= items），端点序列 endpoints。

    update(bars, merge_event, fractal) 每根原始K线调用一次：
        ① 新合并K线出现时，前一根定型，计入"最后一个端点之后"的区间极值（判断终点是否为极值用）；
        ② 有新分型就按 L77 的步骤处理，返回 StrokeEvent；
        ③ 计算 L91 笔状态（stroke_state 模块）。
    counts：各种动作、不采用原因、撤销未遂原因的次数；violations 应当永远是 0（撤销碰到了已确认的笔）。
    """
    name = 'stroke'

    def __init__(self, config=None):
        super().__init__(config)
        self.rule = make_rule(self.config.stroke_mode)
        self._points = []                    # type: List[Fractal]
        self._run_hi = None                  # 最后一个端点之后、已定型合并K线的最高价
        self._run_lo = None                  # ……最低价
        self._at = -1                        # 正在处理的原始K线序号
        self._final_upto = 0                 # 序号小于它的笔已确认
        self._blocked = None                 # 边角情形③：(端点, 合并K线序号)——从这个端点出发的笔，到这根K线为止不算极值
        self.tracker = StateTracker()
        self.counts = Counter()

    def reset(self) -> None:
        super().reset()
        self._points = []
        self._run_hi = self._run_lo = None
        self._at = -1
        self._final_upto = 0
        self._blocked = None
        self.tracker = StateTracker()
        self.counts = Counter()

    # ------------------------------------------------------------------ 查询
    @property
    def strokes(self) -> List[Stroke]:
        return self._items

    @property
    def endpoints(self) -> List[Fractal]:
        """当前采用的端点（分型）。第一笔成立之前只有一个候选起点。"""
        return self._points

    @property
    def last(self) -> Optional[Stroke]:
        return self._items[-1] if self._items else None

    @property
    def state(self) -> Optional[StrokeState]:
        return self.tracker.state

    def confirmed(self) -> List[Stroke]:
        return [s for s in self._items if s.is_confirmed]

    # ------------------------------------------------------------------ 主流程
    def update(self, bars: Sequence[MergedBar], event: MergeEvent, fractal: Optional[Fractal]) -> StrokeUpdate:
        self._at = event.raw.index
        if event.action is MergeAction.NEW and len(bars) >= 2:
            self._absorb(bars[-2])
        ev = None
        if fractal is not None and not self._before_start(fractal):
            d = self._decide(bars, fractal)
            self._count(d)
            ev = self._apply(bars, d, fractal, len(bars) - 2)
        changed = self.tracker.record(self._at, self._compute_state(bars))
        return StrokeUpdate(ev, self.tracker.state, changed)

    def _before_start(self, f: Fractal) -> bool:
        """划分起点（config.start_at）之前的分型不用：笔从起点及以后的第一个分型开始（L78 第8段）。"""
        s = getattr(self.config, 'start_at', None)
        return s is not None and f.raw_index < s

    def _absorb(self, bar: MergedBar) -> None:
        """一根合并K线定型：若在最后一个端点之后，计入区间极值。"""
        if not self._points or bar.index <= self._points[-1].index:
            return
        if self._run_hi is None or bar.high > self._run_hi:
            self._run_hi = bar.high
        if self._run_lo is None or bar.low < self._run_lo:
            self._run_lo = bar.low

    def _reset_running(self, bars: Sequence[MergedBar], upto: int) -> None:
        """端点变了：重新计算端点之后、到第 upto 根（已定型）为止的区间极值。"""
        self._run_hi = self._run_lo = None
        if self._points:
            for i in range(self._points[-1].index + 1, upto + 1):
                self._absorb(bars[i])

    def _count(self, d: _Decision) -> None:
        self.counts[d.action.value] += 1
        if d.action is StrokeAction.IGNORE:
            self.counts['ignore:' + d.reason.value] += 1
        if d.undo_note is not None:
            self.counts['undo_blocked:' + d.undo_note.value] += 1
        if d.blocked:
            self.counts['blocked_extreme'] += 1

    # ------------------------------------------------------------------ 判断（不改状态）
    def _decide(self, bars: Sequence[MergedBar], c) -> _Decision:
        P = self._points
        if not P:
            return _Decision(StrokeAction.START)
        last = P[-1]
        sign = 1 if c.type is FractalType.TOP else -1                   # 顶：更高为更极端；底：更低
        if c.type is last.type:                                          # L77 步骤二
            if (c.price - last.price) * sign <= 0:
                return _Decision(StrokeAction.IGNORE, IgnoreReason.NOT_BEYOND)
            if len(P) == 1:
                return _Decision(StrokeAction.MOVE_START)
            # 延伸后的这一笔同样要满足成笔条件。一般总是满足；只有撤销没做成、价格在附近来回越过端点时，
            # 延伸后的笔才可能"顶都在底的范围内"（L77 第11段），这时不延伸。
            problem, extreme = self._connect_problem(bars, P[-2], c, running=False)
            if problem is None:
                return _Decision(StrokeAction.EXTEND)
            return _Decision(StrokeAction.IGNORE, problem, extreme=extreme)
        gap, raw_gap = c.index - last.index, abs(c.raw_index - last.raw_index) - 1
        problem, extreme = self._connect_problem(bars, last, c, running=True)
        if problem is None:                                              # L77 步骤三
            return _Decision(StrokeAction.NEW, gap=gap, raw_gap=raw_gap)
        note = None
        if self.config.stroke_undo_on_exceed and len(P) >= 2 and (c.price - P[-2].price) * sign > 0:
            if len(P) == 2:                                              # 边角情形①发生在第一笔
                return _Decision(StrokeAction.UNDO_START, problem, gap=gap, raw_gap=raw_gap, extreme=extreme)
            if (last.price - P[-3].price) * -sign > 0:                   # 最后一笔的终点越过了再前一笔的起点
                note = UndoNote.PREV_BEYOND
            elif self._connect_problem(bars, P[-3], c, running=False)[0] is None:
                return _Decision(StrokeAction.UNDO, problem, gap=gap, raw_gap=raw_gap, extreme=extreme)
            else:
                note = UndoNote.INVALID
        blocked = (self.config.stroke_skip_blocked_extreme and problem in _TOO_CLOSE and len(P) >= 2
                   and (c.price - P[-2].price) * sign > 0)           # 边角情形③
        return _Decision(StrokeAction.IGNORE, problem, note, gap, raw_gap, extreme, blocked)

    def _connect_problem(self, bars, a, c, running: bool):
        """端点 a 与候选 c（反类）能否成一笔：返回 (None 或原因, 区间极值)。
        running=True 表示 a 是最后一个端点，区间极值用维护好的值；否则现算。"""
        problem = self.rule.gap_problem(a.index, a.raw_index, c.index, c.raw_index)
        if problem is not None:
            return problem, None
        top, bottom = (a, c) if a.type is FractalType.TOP else (c, a)
        if not top.middle.high > bottom.middle.high:                    # L77 第11段
            return IgnoreReason.PRICE_CONDITION, None
        if self.config.stroke_require_extreme_end:                       # 边角情形②
            if self._blocked_upto(a) is not None:                        # 边角情形③：极值当不了终点，② 不再适用
                return None, None
            if c.type is FractalType.TOP:
                ext = self._run_hi if running else max(b.high for b in bars[a.index + 1:c.index + 1])
                if ext is not None and c.price < ext:
                    return IgnoreReason.NOT_EXTREME, ext
            else:
                ext = self._run_lo if running else min(b.low for b in bars[a.index + 1:c.index + 1])
                if ext is not None and c.price > ext:
                    return IgnoreReason.NOT_EXTREME, ext
        return None, None

    def _blocked_upto(self, a) -> Optional[int]:
        """边角情形③：从端点 a 出发的笔，那个成不了笔的极值在第几根合并K线（没有则 None）。"""
        b = self._blocked
        if b is not None and b[0] is a:
            return b[1]
        for s in self._items[-2:]:                                       # 已经从 a 出发成了笔：记在笔上
            if s._start is a:
                return s.skip_upto
        return None

    # ------------------------------------------------------------------ 执行
    def _apply(self, bars, d: _Decision, f: Fractal, upto: int) -> StrokeEvent:
        P, S, A = self._points, self._items, d.action
        anchor = P[-1] if P else None
        stroke = removed = replaced = None
        if A is StrokeAction.START:
            P.append(f)
        elif A is StrokeAction.MOVE_START:
            replaced, P[0] = P[0], f
        elif A is StrokeAction.EXTEND:
            replaced, P[-1] = P[-1], f
            stroke = S[-1]
            stroke._end = f
        elif A is StrokeAction.NEW:
            stroke = Stroke(len(S), P[-1], f, self.rule.mode, self._at)
            stroke.skip_upto = self._blocked_upto(P[-1])
            P.append(f)
            S.append(stroke)
        elif A is StrokeAction.UNDO:
            if len(S) - 2 < self._final_upto:                            # 不应发生：被延伸的那一笔已确认
                self.counts['violations'] += 1
            removed = S.pop()
            P.pop()
            replaced, P[-1] = P[-1], f
            stroke = S[-1]
            stroke._end = f
        elif A is StrokeAction.UNDO_START:
            removed = S.pop()
            replaced = P[0]
            P[:] = [f]
        elif d.blocked:                                                  # 边角情形③：记在当前的最后一个端点上
            old = self._blocked_upto(anchor)
            self._blocked = (anchor, f.index if old is None else max(old, f.index))
        if A.changes:
            self._reset_running(bars, upto)
            self._refresh_status()
        return StrokeEvent(A, f, anchor, stroke, removed, replaced, d.reason, d.undo_note, d.gap, d.raw_gap,
                           d.extreme, self.rule.mode)

    def _refresh_status(self) -> None:
        """哪些笔已经不可能再变（已确认）。

        端点 P[0..k]，第 m 笔 = (P[m], P[m+1])。笔只有两种变法：最后一笔延伸（终点换成更极端的同类分型），
        或者最后一笔被撤销、前一笔延伸（边角情形①）。撤销第 m 笔的前提之一是它的终点 P[m+1] 没有越过 P[m-1]
        （否则撤销后前一笔的起点不是极值，见 _decide）；而笔的终点只会往更极端的方向移动。所以：
            一旦第 m 笔（m ≥ 1）的终点越过了 P[m-1]，第 m 笔就永远不会被撤销；
            于是它的起点 P[m] 再也不会变，第 m 笔之前的笔（要被改动，必须先撤销第 m 笔）也都不会再变。
        记 m* 为最近一笔"终点越过 P[m-1]"的笔，序号小于 m* 的笔都是已确认的。
        不允许撤销时（stroke_undo_on_exceed=False），笔只会延伸，除最后一笔外全部已确认。"""
        S, P, n = self._items, self._points, len(self._items)
        old = self._final_upto
        if not self.config.stroke_undo_on_exceed:
            self._final_upto = max(self._final_upto, n - 1)
        elif n >= 2:
            m = n - 1                                                    # 刚变化的总是最后一笔
            sign = 1 if P[m + 1].is_top else -1
            if (P[m + 1].price - P[m - 1].price) * sign > 0:
                self._final_upto = max(self._final_upto, m)
        for i in range(max(0, min(old, n - 2)), n):                      # 状态只可能在这一段里变化
            if i < self._final_upto:
                want = StrokeStatus.CONFIRMED
            elif i == n - 1:
                want = StrokeStatus.OPEN
            else:
                want = StrokeStatus.ENDED
            s = S[i]
            if s.status is not want:
                s.status = want
                if want is StrokeStatus.CONFIRMED:
                    s.confirmed_at = self._at

    # ------------------------------------------------------------------ L91 笔状态
    def _compute_state(self, bars: Sequence[MergedBar]) -> Optional[StrokeState]:
        """见 stroke_state 模块说明。"""
        if not self._items:
            return None
        s = self._items[-1]
        d, E, L = s.direction, s.end, bars[-1]
        ref = E.price                                                    # "创新高（新低）"比的是这一笔里实际到过的极值：
        if s.skip_upto is not None:                                      # 边角情形③的笔，那个成不了笔的极值也算
            x = bars[s.skip_upto]
            ref = max(ref, x.high) if d is Direction.UP else min(ref, x.low)
        if d is Direction.UP:
            if L.high > ref:
                return StrokeState(Direction.UP, 1)
            if self._run_lo is None or L.low <= self._run_lo:
                if self._decide(bars, _Probe(FractalType.BOTTOM, L)).action in _TAKEN:
                    return StrokeState(Direction.DOWN, 1)
            return StrokeState(Direction.UP, 0)
        if L.low < ref:
            return StrokeState(Direction.DOWN, 1)
        if self._run_hi is None or L.high >= self._run_hi:
            if self._decide(bars, _Probe(FractalType.TOP, L)).action in _TAKEN:
                return StrokeState(Direction.UP, 1)
        return StrokeState(Direction.DOWN, 0)

    # ------------------------------------------------------------------ 批量
    def process(self, bars: Sequence[MergedBar], fractals: Sequence[Fractal]) -> List[Stroke]:
        """对已经算好的合并K线和分型一次性划分（结果与逐根 update 相同，不计算笔状态）。
        分型出现那一刻，定型的合并K线正好到它的中间K线为止，所以按分型顺序推进即可。"""
        self.reset()
        j = 0
        for f in fractals:
            while j <= f.index:
                self._absorb(bars[j])
                j += 1
            if self._before_start(f):
                continue
            d = self._decide(bars, f)
            self._count(d)
            self._apply(bars, d, f, f.index)
        return self._items


_TAKEN = (StrokeAction.NEW, StrokeAction.UNDO, StrokeAction.UNDO_START)


def build_strokes(bars: Sequence[MergedBar], fractals: Sequence[Fractal], config=None) -> List[Stroke]:
    """便捷函数：在合并K线和分型上划分笔。"""
    return StrokeBuilder(config).process(bars, fractals)
