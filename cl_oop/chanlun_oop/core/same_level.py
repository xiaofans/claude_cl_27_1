# -*- coding: utf-8 -*-
"""
Step 11：同级别分解（L38 第2–8段、L39 第4–6段、L40 第2–3段、L42 答疑3、L43 第10–13段、L23 答疑25、
L38 答疑11/12、L42 答疑14/16、L45 答疑2/4）。

原文（L38 第2段）："所谓同级别分解，就是把所有走势按一固定级别的走势类型进行分解。"第3、5段给了规则：
    · "在这种同级别的分解中，是不需要中枢延伸或扩展的概念的，对30分钟来说，只要5分钟级别的三段上下上或下上下类型
      有价格区间的重合就构成中枢。如果这5分钟次级别延伸出6段，那么就当成两个30分钟盘整类型的连接，在这种分解中，
      是允许盘整+盘整情况的。"
    · "在某级别中，不定义中枢延伸，允许该级别上的盘整+盘整连接；与此同时，规定该级别以下的所有级别，都允许中枢延伸，
      不允许盘整+盘整连接；至于该级别以上级别，根本不考虑。"
    · L42 答疑3："一个30分钟的趋势，如果有N个30分钟的不延伸的中枢……只会被30分钟的同级别分解看成一个趋势。如果其中有
      一个中枢延伸出6段，那就自然被分解成两个30分钟的盘整。"
分在哪里，原文给的是原则而不是算法：
    · L38 答疑11："背驰、盘整背驰，都是走势分段的依据"；答疑12："级别分解中的起点……必须是前面走势类型的结束点"；
    · L43 第10段："前后两个走势类型，就以该背驰点为分界"；第13段：小级别背驰引发转折、其后的中枢与 B 重合时，
      "如果一定要按30分钟级别来进行同级别分解，那么该分解点就是那1分钟的背驰点"；
    · L38 第8段的程式："必然首先出现向上的第一段走势类型，根据其内部结构可以判断其背驰或盘整背驰结束点"。
所以下面的规则是实现约定（Step 6 第6节说过：不用背驰的机械版本会退化成一长串盘整+盘整），依据都写在旁边。

单位：以某个周期的K线图为显微镜，线段是次级别的走势（Step 5：三段线段的重叠就是这个图的级别的中枢，L63）。
同级别分解把线段组合成这个级别的走势类型（SLUnit），一上一下交替，首尾相接（L39 第4段："Ai当I为奇数时是向下的，
为偶数时是向上的"）。以向上的一段为例（向下对称），它的线段记为 x1（向上）、x2、x3……：

一、中枢（不延伸）
    三段连续线段有价格区间的重合（L38 第3段），恰好三段，[ZD, ZG] = [max(三段低点), min(三段高点)]；
    震荡区间 [DD, GG] 取其中与中枢形成方向一致的第 1、3 段（Z 走势段，L20 第6段；同 Step 5 的约定 15）。
    走势类型里的中枢是"下上下"（L23 答疑25："如果是向上的走势，里面的中枢一定是下-上-下的"）：
    第一个候选是 (x2, x3, x4)，进入段 b = x1；三段没有重叠（x4 不回到 x1 的高点以下）就往后挪两段——
    L39 第4段："如果A2升破a的高点而A3不跌回a的高点，这样可以把a+A1+A2+A3当成一个a`"。
    中枢之后的第一段向上线段是离开段 c；接着的候选从 c 之后那一段开始（两个中枢之间至少隔一段 c）。

二、结束（"背驰、盘整背驰，都是走势分段的依据"）
    1. 最小的一段（三段）：x3 不超过 x1 的高点（不创新高），或超过但力度弱于 x1（盘整背驰），且 (x1, x2, x3) 有重叠
       （上下上本身就是中枢）——在 x3 的终点结束。这就是"延伸出6段……当成两个盘整"：六段都重叠时分成 3+3。
       （"不创新高"与"盘整背驰"并列，L38 第8段"不创新高或者盘整背驰"；L38 答疑6："如果连新高都创不出，那力度就最弱"）
    2. 离开段 c 对进入段 b（围绕同一个中枢的两段，L61 第5段；力度用 MACD 的黄白线和柱子面积，同 Step 7）：
       · c 不超过 b 以来的最高点（不创新高）——结束；终点放在此前的最高点（连接点在高低点，2007-05-21 答疑4），
         放过去以后这一段至少还要有三段、有中枢，否则留在 c 的终点；
       · c 创新高、力度弱于 b——结束于 c 的终点：只有一个中枢是盘整背驰，两个以上是趋势背驰；
       · c 创新高、力度不弱：看其后的回头 r——
           r 回到中枢的区间（≤ ZG）：结束于 c 的终点（L43 第13段：小级别的背驰引发的转折，分解点就是那个点；
             同级别分解不延伸中枢，r 不能算进这个中枢）；
           r 回到中枢的震荡区间（ZG < r ≤ GG）：其后的中枢必与它扩张，同样结束于 c 的终点（L43 第13段 B+c+C）；
           r 不碰震荡区间：第三类买点，这段走势继续，下一个中枢从 r 开始找。
    3. 新的中枢与前一个中枢的震荡区间重叠（扩张，L20 中心定理二）：同级别分解里"更大就分解成小的"（L38 答疑12），
       结束于两者之间的最高点（c 或新中枢的中间那段）；不重叠就是趋势（L42 答疑3：不延伸的中枢连成一个趋势）。

三、推翻（当下的结束是暂定的）
    一段的结束定下以后，在下一段结束之前，价格越过了它的极值（向上的一段：最高点）——这段没有结束，继续，
    下一段作废。依据：L42 答疑16"盘整背驰一定跌破，而跌破不一定都是盘整背驰"；没有跌破反而越过，说明判断的背驰不成立。
    继续以后，越过之前的位置都不能再作为结束点（可以结束在越过的那一段）。数据开头的第一段同样：起点被越过就从新的
    极值处重新开始。
    推翻不连锁（实现约定）：继续的那一段不再因为越过更前一段的极值而推翻更前一段。连锁时，一次大的振荡（一段线段跌破
    前面几段的低点、下一段又创新高）会把前面好几段一路并成一段；不连锁的代价是继续的那一段里可能有越过它起点的价位。

四、确认
    一段已结束、其后的一段也已结束、依据的线段都已确认、比较力度用的 MACD 都已走完——以后不会再变（SLStatus.CONFIRMED；
    推翻不连锁，所以其后一段定下就够了。26 只股票的 1 分钟、5 分钟线上逐根检查，没有一次确认之后又变）。

当下性：分解只依赖线段与 MACD（纯函数 decompose）；SameLevelTracker 逐根更新，只从可能变化的那一段重算，结果与当时的
全量重算相同（测试逐根核对）。结束是在决定它的那段线段结束（或回头碰到中枢）时定下的，策略只能在那之后用。
"""
from collections import Counter
from enum import Enum
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .divergence import Comparison, DivKind, DivState, Leg, compare_legs, unit_name
from .enums import Direction
from .move import Move
from .pivot import _key, _same
from .stage import Stage

WATCH, CANDIDATE, DENIED = DivState.WATCH, DivState.CANDIDATE, DivState.DENIED
CONFIRM_DEPTH = 1     # 其后几段都已结束才确认（推翻不连锁，后一段结束、依据的线段确认以后就不会再变）


def _num(x: float) -> str:
    return ('%.4f' % x).rstrip('0').rstrip('.')


# ============================================================================ 枚举、值对象
class SLReason(Enum):
    """一段同级别走势类型为什么在这里结束。"""
    MIN_WATCH = 'min_watch'    # 最小的一段：第三段不创新高（新低）
    MIN_DIV = 'min_div'        # 最小的一段：第三段创新高但力度弱（盘整背驰）
    WATCH = 'watch'            # 离开段不创新高（新低）
    DIV = 'div'                # 离开段创新高、力度弱于进入段（盘整背驰 / 趋势背驰）
    RETURN = 'return'          # 离开段有力，但回头回到中枢的区间
    TOUCH = 'touch'            # 离开段有力，回头回到中枢的震荡区间
    EXPAND = 'expand'          # 新中枢与前一个中枢扩张

    @property
    def label(self) -> str:
        return {SLReason.MIN_WATCH: '三段·不创新高', SLReason.MIN_DIV: '三段·盘整背驰', SLReason.WATCH: '不创新高',
                SLReason.DIV: '背驰', SLReason.RETURN: '回到中枢', SLReason.TOUCH: '回到震荡区间',
                SLReason.EXPAND: '扩张'}[self]


class SLStatus(Enum):
    OPEN = 'open'              # 最后一段：还没有结束
    ENDED = 'ended'            # 已结束（暂定：在下一段结束之前可能被推翻）
    CONFIRMED = 'confirmed'    # 已确认：以后不会再变

    @property
    def label(self) -> str:
        return {SLStatus.OPEN: '进行中', SLStatus.ENDED: '已结束', SLStatus.CONFIRMED: '已确认'}[self]


class SLPivot(NamedTuple):
    """同级别分解里的中枢：线段 first..first+2（恰好三段，不延伸）。zd / zg 区间，dd / gg 震荡区间（Z 走势段）。
    minimal：最小的一段里上下上（向下为下上下）的三段，就是这段走势类型本身。"""
    first: int
    zd: float
    zg: float
    dd: float
    gg: float
    minimal: bool = False

    @property
    def last(self) -> int:
        return self.first + 2

    def zone_text(self) -> str:
        return '[%s, %s]' % (_num(self.zd), _num(self.zg))


class SLSpec(NamedTuple):
    """分解出的一段（纯数据）。start / end：第一段、最后一段线段的序号（end 为 None：还没结束）。
    decided_by：决定这次结束的最后一段线段（离开段、回头、新中枢的第三段……）；cmp：结束时的力度比较（没有则 None）；
    peak：这一段在自己方向上的极值（推翻用）；prev_peak：前一段的极值（这一段被越过就推翻前一段）；
    overturns：在这次分解里被推翻过几次；waiting：还没结束时在等什么（'min' / 'pivot' / 'leave' / 'pullback'）；
    cmp_raw：结束用到的最后一根原始K线（判断 MACD 是否已走完）；peak_moved：终点从 c 挪到了此前的极值。"""
    start: int
    end: Optional[int]
    direction: int
    reason: Optional[SLReason]
    pivots: Tuple[SLPivot, ...]
    cmp: Optional[Comparison]
    peak: Optional[float]
    prev_peak: Optional[float]
    decided_by: Optional[int]
    overturns: int
    waiting: Optional[str]
    cmp_raw: int = -1
    peak_moved: bool = False
    leave: Optional[int] = None      # 结束时比较的离开段 c（线段序号）
    enter: Optional[int] = None      # 进入段 b
    back: Optional[int] = None       # 回头 r（RETURN / TOUCH）
    other: Optional[SLPivot] = None  # 与最后一个中枢扩张的新中枢（EXPAND；属于其后的一段）
    resumed: bool = False            # 被推翻、继续过（继续时不再检查是否越过前一段：推翻不连锁）


class _Scan(NamedTuple):
    kind: str                          # 'end' / 'over' / 'open'
    end: Optional[int] = None
    reason: Optional[SLReason] = None
    pivots: Tuple[SLPivot, ...] = ()
    cmp: Optional[Comparison] = None
    decided_by: Optional[int] = None
    over: Optional[int] = None
    waiting: Optional[str] = None
    cmp_raw: int = -1
    peak_moved: bool = False
    leave: Optional[int] = None
    enter: Optional[int] = None
    back: Optional[int] = None
    other: Optional[SLPivot] = None


# ============================================================================ 分解（纯函数）
def pivot_at(segs: Sequence, j: int, minimal: bool = False) -> Optional[SLPivot]:
    """segs[j..j+2] 有价格区间的重合就是中枢（重叠只有一个价位也算，同 Step 5）。"""
    if j < 0 or j + 2 >= len(segs):
        return None
    a, m, z = segs[j], segs[j + 1], segs[j + 2]
    zd, zg = max(a.low, m.low, z.low), min(a.high, m.high, z.high)
    if zd > zg:
        return None
    return SLPivot(j, zd, zg, min(a.low, z.low), max(a.high, z.high), minimal)


def compare_moves(moves: Sequence, ib: int, ic: int, d: int, macd, kind: DivKind = DivKind.RANGE,
                  unit: str = '线段') -> Comparison:
    """moves[ic] 对 moves[ib]（同向 d）：c 要超过 moves[ib..ic-1] 的一切价位才算创新高（新低）；力度用 macd（Step 7 的
    compare_legs：黄白线、柱子面积有一样弱就是背驰段）。c 的段内极值不在终点上时（L78 第16段）按实际极值判断。"""
    b, c = moves[ib], moves[ic]
    rng = moves[ib:ic]
    before = max(m.high for m in rng) if d > 0 else min(m.low for m in rng)
    cp = compare_legs(1, kind, Leg(b.start, b.end, d, ib, ib + 1, unit), Leg(c.start, c.end, d, ic, ic + 1, unit),
                      before, macd)
    ext = c.high if d > 0 else c.low
    if ext != c.end.price:
        ne = (ext - before) * d > 0
        cp = cp._replace(new_extreme=ne, state=WATCH if not ne else (
            CANDIDATE if (cp.weaker[0] or cp.weaker[1]) else DENIED))
    return cp


def _open(s) -> bool:
    return bool(getattr(s, 'is_open', False))


def scan_unit(segs: Sequence, k0: int, d: int, macd, f: int = -1, prev_peak: Optional[float] = None) -> _Scan:
    """从线段 k0 起、方向 d 的一段同级别走势类型（规则见模块说明）。f：结束点不能早于线段 f（被推翻过）。
    prev_peak：前一段的极值，这一段还没结束时有线段越过它，返回 'over'（推翻前一段）。"""
    n = len(segs)

    def done(i: int) -> bool:
        return i < n and not _open(segs[i])

    def beyond(i: int) -> bool:
        if prev_peak is None:
            return False
        s = segs[i]
        return s.low < prev_peak if d > 0 else s.high > prev_peak

    def ext(i: int) -> float:
        return segs[i].high if d > 0 else segs[i].low

    def more(a: float, b: float) -> bool:
        return (a - b) * d > 0

    pivots = []                                            # type: List[SLPivot]
    # ---------------------------------------------------------------- 1. 最小的一段：x1, x2, x3
    for i in (k0 + 1, k0 + 2):
        if i >= n:
            return _Scan('open', waiting='min')
        if beyond(i):
            return _Scan('over', over=i)
    if not done(k0 + 2):
        return _Scan('open', waiting='min')
    p0 = pivot_at(segs, k0, True)
    if p0 is not None and k0 + 2 >= f:
        cp = compare_moves(segs, k0, k0 + 2, d, macd)
        if cp.state is not DENIED:
            r = SLReason.MIN_WATCH if cp.state is WATCH else SLReason.MIN_DIV
            return _Scan('end', k0 + 2, r, (p0,), cp, k0 + 2, cmp_raw=segs[k0 + 2].end.raw_index,
                         leave=k0 + 2, enter=k0)
    # ---------------------------------------------------------------- 2. 下上下的中枢、离开段、回头
    b, j = k0, k0 + 1
    while True:
        for i in (j, j + 1, j + 2):
            if i >= n:
                return _Scan('open', pivots=tuple(pivots), waiting='pivot', enter=b)
            if beyond(i):
                return _Scan('over', over=i)
        if not done(j + 2):
            return _Scan('open', pivots=tuple(pivots), waiting='pivot', enter=b)
        p = pivot_at(segs, j)
        if p is None:                                      # L39 第4段：A3 不跌回 a 的高点，a+A1+A2+A3 当成一个 a`
            b, j = j + 1, j + 2
            continue
        if pivots:                                         # 3. 与前一个中枢扩张
            q = pivots[-1]
            if (p.dd <= q.gg) if d > 0 else (p.gg >= q.dd):
                e = None                                   # 两个中枢之间的最高点（向下：最低点）
                for x in range(q.last + 1, j + 2, 2):
                    if e is None or more(ext(x), ext(e)):
                        e = x
                if e is not None and e >= f:
                    return _Scan('end', e, SLReason.EXPAND, tuple(pivots), None, j + 2,
                                 cmp_raw=segs[j + 2].end.raw_index, other=p)
        pivots.append(p)
        c = j + 3
        if c >= n or not done(c):
            return _Scan('open', pivots=tuple(pivots), waiting='leave', enter=b, leave=c if c < n else None)
        kind = DivKind.TREND if len(pivots) >= 2 else DivKind.RANGE
        cp = compare_moves(segs, b, c, d, macd, kind)
        if cp.state is not DENIED and c >= f:
            e, moved = c, False
            if cp.state is WATCH:                          # 不创新高：终点放到此前的极值处（2007-05-21 答疑4）
                ep = None
                for q in range(k0, c, 2):
                    if ep is None or more(ext(q), ext(ep)):
                        ep = q
                if ep is not None and ep > k0 and ep >= f and (
                        (ep == k0 + 2 and p0 is not None) or any(pp.last < ep for pp in pivots)):
                    e, moved = ep, True
            keep = tuple(pp for pp in pivots if pp.last < e) if moved else tuple(pivots)
            if moved and not keep:
                keep = (p0,)
            reason = SLReason.WATCH if cp.state is WATCH else SLReason.DIV
            return _Scan('end', e, reason, keep, cp, c, cmp_raw=segs[c].end.raw_index, peak_moved=moved,
                         leave=c, enter=b)
        r = c + 1
        if r >= n:
            return _Scan('open', pivots=tuple(pivots), cmp=cp, waiting='pullback', enter=b, leave=c)
        rs = segs[r]
        reached = rs.low <= p.gg if d > 0 else rs.high >= p.dd
        if reached and c >= f:
            inzone = rs.low <= p.zg if d > 0 else rs.high >= p.zd
            return _Scan('end', c, SLReason.RETURN if inzone else SLReason.TOUCH, tuple(pivots), cp, r,
                         cmp_raw=segs[c].end.raw_index, leave=c, enter=b, back=r)
        if beyond(r):
            return _Scan('over', over=r)
        if not done(r):
            return _Scan('open', pivots=tuple(pivots), cmp=cp, waiting='pullback', enter=b, leave=c)
        b, j = c, r                                        # 第三类买点：继续，下一个中枢从 r 开始


def _peak(segs: Sequence, a: int, e: int, d: int) -> float:
    rng = segs[a:e + 1]
    return max(s.high for s in rng) if d > 0 else min(s.low for s in rng)


def decompose(segs: Sequence, macd, keep: Sequence[SLSpec] = (), prefix: int = 0) -> Tuple[List[SLSpec], int]:
    """同级别分解：线段 → 一段段同级别的走势类型（SLSpec），以及第一段之前没有分进去的线段数 prefix。
    keep：已经定下、不会再变的前几段（增量用），从紧接着的那一段接着分解；结果与从头分解相同。"""
    n = len(segs)
    units = list(keep)
    if n == 0:
        return [], 0
    if units:
        last = units[-1]
        k, d, f, pk = last.end + 1, -last.direction, -1, last.peak
        resumed = False
    else:
        k = prefix
        if k >= n:
            return [], prefix
        d = int(segs[k].direction)
        f, pk = -1, segs[k].start.price                   # 数据开头：起点被越过就从新的极值处重新开始
        resumed = False
    over = Counter()
    while k < n:
        res = scan_unit(segs, k, d, macd, f, None if resumed else pk)
        if res.kind == 'over':
            x = res.over
            if not units:
                k = x + 1
                pk = segs[x].low if d > 0 else segs[x].high
                f, prefix = -1, k
                continue
            u = units.pop()                                # 推翻前一段：它继续，结束点不能早于 x
            over[u.start] += 1
            k, d, f, pk, resumed = u.start, u.direction, x, u.prev_peak, True
            continue
        if res.kind == 'open':
            units.append(SLSpec(k, None, d, None, res.pivots, res.cmp, None, pk, None, over[k], res.waiting,
                                leave=res.leave, enter=res.enter, resumed=resumed))
            break
        e = res.end
        peak = _peak(segs, k, e, d)
        units.append(SLSpec(k, e, d, res.reason, res.pivots, res.cmp, peak, pk, res.decided_by, over[k], None,
                            res.cmp_raw, res.peak_moved, res.leave, res.enter, res.back, res.other, resumed))
        k, d, f, pk, resumed = e + 1, -d, -1, peak, False
    return units, prefix


# ============================================================================ 实体
class SLUnit(Move):
    """同级别分解出的一段走势类型（实体：依据的线段还会变时，同一个对象原地更新）。
    kind：'盘整'（一个中枢，或最小的三段）/ '上涨' / '下跌'（两个以上中枢，依次同向、震荡区间不重叠）。
    created_at / ended_at / confirmed_at：处理到第几根原始K线时出现、结束（最近一次）、确认；revisions：结束点被推翻
    （当下看到的）次数。"""
    __slots__ = ('index', 'level', 'spec', '_segs', 'status', 'created_at', 'ended_at', 'confirmed_at', 'revisions',
                 'history')

    def __init__(self, index: int, level: str, spec: SLSpec, segs: Sequence, at: int):
        self.index = index
        self.level = level
        self.status = SLStatus.OPEN
        self.created_at = at
        self.ended_at = None           # type: Optional[int]
        self.confirmed_at = None       # type: Optional[int]
        self.revisions = 0
        self.history = []              # type: List[Tuple[int, Optional[int], Optional[str]]]   (K线, 结束线段, 原因)
        self.set_spec(spec, segs)

    def set_spec(self, spec: SLSpec, segs: Sequence) -> None:
        self.spec = spec
        self._segs = segs

    # ------------------------------------------------------------------ Move 接口
    @property
    def start(self):
        return self._segs[self.spec.start].start

    @property
    def end(self):
        e = self.spec.end if self.spec.end is not None else len(self._segs) - 1
        return self._segs[e].end

    @property
    def is_confirmed(self) -> bool:
        return self.status is SLStatus.CONFIRMED

    @property
    def is_open(self) -> bool:
        return self.spec.end is None

    @property
    def direction(self) -> Direction:
        return Direction.UP if self.spec.direction > 0 else Direction.DOWN

    @property
    def high(self) -> float:
        return max(s.high for s in self.segments)

    @property
    def low(self) -> float:
        return min(s.low for s in self.segments)

    # ------------------------------------------------------------------ 其他
    @property
    def first(self) -> int:
        return self.spec.start

    @property
    def last(self) -> int:
        return self.spec.end if self.spec.end is not None else len(self._segs) - 1

    @property
    def segments(self) -> list:
        return list(self._segs[self.first:self.last + 1])

    @property
    def segment_count(self) -> int:
        return self.last - self.first + 1

    @property
    def pivots(self) -> Tuple[SLPivot, ...]:
        return self.spec.pivots

    @property
    def reason(self) -> Optional[SLReason]:
        return self.spec.reason

    @property
    def is_trend(self) -> bool:
        """两个以上中枢、依次同向、震荡区间不重叠（L18 第7段、L20 中心定理二；L42 答疑3）。"""
        P = [p for p in self.spec.pivots if not p.minimal]
        if len(P) < 2:
            return False
        d = self.spec.direction
        return all((b.dd > a.gg) if d > 0 else (b.gg < a.dd) for a, b in zip(P, P[1:]))

    @property
    def kind(self) -> str:
        if self.is_trend:
            return '上涨' if self.spec.direction > 0 else '下跌'
        return '盘整'

    def name(self) -> str:
        return '%s #%d' % ('同级别', self.index)

    def label(self) -> str:
        return _label(self.index, self.spec.direction, self.kind)

    def explain(self) -> str:
        s = self._explain()
        u = unit_name(self._segs)
        return s.replace('线段', u) if u != '线段' else s     # 递归往上的级别：单位是次级别走势（Step 9）

    def _explain(self) -> str:
        sp = self.spec
        segs = self._segs
        a = '线段 #%d–#%d' % (self.first, self.last)
        s = '%s：%s，%s → %s，%d 段，%d 个中枢' % (self.label(), a, _num(self.start.price), _num(self.end.price),
                                             self.segment_count, len(sp.pivots))
        if sp.end is None:
            s += '，进行中（%s）' % WAITING_TEXT.get(sp.waiting, sp.waiting or '')
        else:
            s += '，%s' % end_text(sp, segs)
        if self.status is SLStatus.CONFIRMED:
            s += '；已确认'
        return s

    def view(self) -> 'SLUnitView':
        sp = self.spec
        return SLUnitView(self.index, sp.direction, sp.start, sp.end, self.start.raw_index, self.end.raw_index,
                          self.start.price, self.end.price, self.high, self.low, self.kind,
                          sp.reason.value if sp.reason else None, sp.pivots, self.status, sp.overturns, sp.waiting)

    def to_dict(self) -> dict:
        v = self.view()
        return {'index': v.index, 'direction': v.direction, 'first': v.first, 'last': v.last, 'start': v.start_raw,
                'end': v.end_raw, 'start_price': v.start_price, 'end_price': v.end_price, 'high': v.high,
                'low': v.low, 'kind': v.kind, 'reason': v.reason, 'status': v.status.value,
                'pivots': [list(p) for p in v.pivots]}

    def __repr__(self) -> str:
        return 'SLUnit(%s, seg %d..%s, %s)' % (self.label(), self.first, self.spec.end, self.status.value)


class SLUnitView(NamedTuple):
    """某一刻的快照（给事件、回放）。"""
    index: int
    direction: int
    first: int
    last: Optional[int]
    start_raw: int
    end_raw: int
    start_price: float
    end_price: float
    high: float
    low: float
    kind: str
    reason: Optional[str]
    pivots: Tuple[SLPivot, ...]
    status: SLStatus
    overturns: int
    waiting: Optional[str]

    def label(self) -> str:
        return _label(self.index, self.direction, self.kind)


def _label(index: int, direction: int, kind: str) -> str:
    """'#3（向上盘整）'、'#4（下跌）'：趋势本身有方向，盘整标上是向上还是向下的一段。"""
    return '#%d（%s）' % (index, kind if kind != '盘整' else ('向上盘整' if direction > 0 else '向下盘整'))


WAITING_TEXT = {
    'min': '等前三段走完',
    'pivot': '等下上下（向下为上下上）的三段构成中枢',
    'leave': '等离开中枢的那一段走完，与进入段比力度',
    'pullback': '离开段力度不弱，等回头：回到中枢的震荡区间就结束，不碰就是第三类买卖点',
}

REASON_QUOTE = {
    SLReason.MIN_WATCH: ('L38 第3段', '只要5分钟级别的三段上下上或下上下类型有价格区间的重合就构成中枢。'
                         '如果这5分钟次级别延伸出6段，那么就当成两个30分钟盘整类型的连接'),
    SLReason.MIN_DIV: ('L38 答疑11', '背驰、盘整背驰，都是走势分段的依据'),
    SLReason.WATCH: ('L38 第8段', '直到下一段向上的30分钟走势类型相对前一段向上的走势类型出现不创新高或者盘整背驰为止'),
    SLReason.DIV: ('L43 第10段', '前后两个走势类型，就以该背驰点为分界'),
    SLReason.RETURN: ('L43 第13段', '如果一定要按30分钟级别来进行同级别分解，那么该分解点就是那1分钟的背驰点'),
    SLReason.TOUCH: ('L43 第13段', '如果C和B有重合……如果一定要按30分钟级别来进行同级别分解，那么该分解点就是那1分钟的'
                     '背驰点'),
    SLReason.EXPAND: ('L38 答疑12', '同级别分解，当然都是同级别的中枢。不存在盘整中枢更大的问题。更大就分解成小的，'
                      '这才叫同级别分解'),
}


def end_text(sp: SLSpec, segs: Sequence) -> str:
    """为什么在这里结束（人读）。"""
    d = sp.direction
    up = d > 0
    hi = '高' if up else '低'
    r = sp.reason
    if r is None:
        return ''
    c, b = sp.leave, sp.enter
    if r in (SLReason.MIN_WATCH, SLReason.MIN_DIV):
        p = sp.pivots[0] if sp.pivots else None
        z = '，三段的重叠 %s 就是中枢' % p.zone_text() if p is not None else ''
        if r is SLReason.MIN_WATCH:
            return '第三段 #%d 没超过第一段 #%d 的%s点（不创新%s）%s：最小的一段，盘整' % (c, b, hi, hi, z)
        return '第三段 #%d 创新%s、力度弱于第一段 #%d（盘整背驰：%s）%s：最小的一段，盘整' % (
            c, hi, b, sp.cmp.force_text() if sp.cmp is not None else '', z)
    if r is SLReason.WATCH:
        s = '离开段 #%d 没超过进入段 #%d 以来的最%s点（不创新%s）' % (c, b, hi, hi)
        if sp.peak_moved:
            s += '，终点放在此前的最%s点、线段 #%d 的终点（连接点在高低点）' % (hi, sp.end)
        return s
    if r is SLReason.DIV:
        k = '趋势背驰' if sp.cmp is not None and sp.cmp.kind is DivKind.TREND else '盘整背驰'
        return '离开段 #%d 创新%s、力度弱于进入段 #%d（%s：%s）' % (c, hi, b, k, sp.cmp.force_text() if sp.cmp else '')
    if r in (SLReason.RETURN, SLReason.TOUCH):
        p = sp.pivots[-1]
        where = '中枢的区间 %s' % p.zone_text() if r is SLReason.RETURN else '中枢的震荡区间 [%s, %s]' % (
            _num(p.dd), _num(p.gg))
        return '离开段 #%d 力度不弱于 #%d，但其后的 #%d 回到了%s：在 #%d 的终点分开' % (c, b, sp.back, where, c)
    if r is SLReason.EXPAND:
        p, q = sp.other, sp.pivots[-1]
        return '新中枢（线段 #%d–#%d）与前一个中枢（#%d–#%d）的震荡区间重叠（扩张）：在两者之间的最%s点、线段 #%d 的终点分开' % (
            p.first, p.last, q.first, q.last, hi, sp.end)
    return r.label


# ============================================================================ 事件
class SLEvent(NamedTuple):
    """一次更新之后同级别分解变了什么。ended：新结束（或结束点变了）的段；overturned：(推翻前, 推翻后) 结束被推翻、
    继续延伸的段；removed：作废的段（前一段被推翻后，原来接在后面的那一段）；opened：新出现的最后一段；
    confirmed：新确认的段。"""
    ended: Tuple[SLUnitView, ...] = ()
    overturned: Tuple[Tuple[SLUnitView, SLUnitView], ...] = ()
    removed: Tuple[SLUnitView, ...] = ()
    opened: Optional[SLUnitView] = None
    confirmed: Tuple[SLUnitView, ...] = ()
    text: str = ''

    @property
    def changes(self) -> bool:
        return bool(self.ended or self.overturned or self.removed or self.opened or self.confirmed)

    def explain(self) -> str:
        return self.text


class SLUpdate(NamedTuple):
    event: SLEvent


class SameLevelTracker(Stage):
    """同级别分解（增量）：每次线段变了就从可能变化的那一段重算（结果与当时全量 decompose 相同）。

    units      同级别的走势类型（SLUnit），最后一段可能还没结束
    prefix     数据开头没有分进去的线段数
    log        (K线, 段序号, 'ended'/'overturned'/'removed'/'confirmed', 结束线段) 的记录（回放、统计用）"""
    name = 'same_level'

    def __init__(self, config=None, level: str = ''):
        super().__init__(config)
        self.level = level
        self.prefix = 0
        self._keys = []               # type: List[tuple]
        self._specs = []              # type: List[SLSpec]
        self._k0 = 0                  # 第一段没确认的
        self._views = {}              # type: Dict[int, SLUnitView]   每段最近一次变化后的快照（线段列表会变，旧的要先存下）
        self.log = []                 # type: List[Tuple[int, int, str, Optional[int]]]
        self.counts = Counter()

    def reset(self) -> None:
        super().reset()
        self.prefix = 0
        self._keys.clear()
        self._specs.clear()
        self._k0 = 0
        self._views.clear()
        self.log.clear()
        self.counts.clear()

    @property
    def units(self) -> List[SLUnit]:
        return self._items

    def ended(self) -> List[SLUnit]:
        return [u for u in self._items if u.spec.end is not None]

    # ------------------------------------------------------------------ 更新
    def update(self, segments: Sequence, macd, at: int = -1) -> SLUpdate:
        old, n_old, n = self._keys, len(self._keys), len(segments)
        tail, k = [], n - 1                                 # 线段只在尾部变（同 PivotDetector）
        while k >= 0:
            key = _key(segments[k])
            if k < n_old and _same(old[k], key):
                break
            tail.append(key)
            k -= 1
        changed = k + 1
        del old[changed:]
        old.extend(reversed(tail))
        S = self._specs
        final = _macd_final(macd)
        keep = len(S)                                       # 后一段已结束、都在 changed 之前定下的，原样保留
        while keep:
            i = keep - 1
            nxt = S[i + 1] if i + 1 < len(S) else None
            if (S[i].end is not None and nxt is not None and nxt.end is not None and nxt.decided_by is not None
                    and nxt.decided_by < changed and S[i].cmp_raw <= final and nxt.cmp_raw <= final):
                break
            keep -= 1
        if keep:
            specs, prefix = decompose(segments, macd, S[:keep], self.prefix)
        else:
            specs, prefix = decompose(segments, macd, (), 0)
        self.prefix = prefix
        ev = self._apply(specs, segments, at, final)
        return SLUpdate(ev)

    def process(self, segments: Sequence, macd, at: int = -1) -> List[SLUnit]:
        self.reset()
        self.update(segments, macd, at)
        return self._items

    def _apply(self, specs: List[SLSpec], segs: Sequence, at: int, final: int) -> SLEvent:
        U = self._items
        ended, overturned, removed, confirmed = [], [], [], []
        opened = None
        i = 0
        while i < len(specs) and i < len(U) and U[i].spec.start == specs[i].start and \
                U[i].spec.direction == specs[i].direction:
            u, sp = U[i], specs[i]
            old = u.spec
            if old != sp:
                before = self._views.get(u.index)
                u.set_spec(sp, segs)
                if old.end is not None and (sp.end is None or sp.end != old.end):
                    if u.status is SLStatus.CONFIRMED:
                        self.counts['violations'] += 1     # 不应发生：已确认的段又变了
                    u.revisions += 1
                    u.status = SLStatus.OPEN if sp.end is None else SLStatus.ENDED
                    if before is not None:
                        overturned.append((before, u.view()))
                    self.log.append((at, u.index, 'overturned', sp.end))
                if sp.end is not None and old.end != sp.end:
                    u.status = SLStatus.ENDED
                    u.ended_at = at
                    u.history.append((at, sp.end, sp.reason.value if sp.reason else None))
                    ended.append(u.view())
                    self.log.append((at, u.index, 'ended', sp.end))
                self._views[u.index] = u.view()
            else:
                u.set_spec(sp, segs)
                if u.spec.end is None:                     # 进行中的一段：终点随最后一段线段移动
                    self._views[u.index] = u.view()
            i += 1
        for u in U[i:]:
            if u.status is SLStatus.CONFIRMED:
                self.counts['violations'] += 1
            v = self._views.pop(u.index, None)
            if v is not None:
                removed.append(v)
            self.log.append((at, u.index, 'removed', u.spec.end))
        del U[i:]
        self._k0 = min(self._k0, i)
        for sp in specs[i:]:
            u = SLUnit(len(U), self.level, sp, segs, at)
            U.append(u)
            v = u.view()
            if sp.end is not None:
                u.status = SLStatus.ENDED
                u.ended_at = at
                u.history.append((at, sp.end, sp.reason.value if sp.reason else None))
                v = u.view()
                ended.append(v)
                self.log.append((at, u.index, 'ended', sp.end))
            else:
                opened = v
            self._views[u.index] = v
        self._specs = list(specs)
        # 确认：后一段也已结束、依据的线段都已确认、MACD 已走完
        k = self._k0
        while k < len(U):
            u = U[k]
            if u.status is SLStatus.CONFIRMED:
                k += 1
                continue
            after = U[k + 1:k + 1 + CONFIRM_DEPTH]
            if (u.spec.end is None or len(after) < CONFIRM_DEPTH or u.spec.cmp_raw > final
                    or any(x.spec.end is None or x.spec.decided_by is None or x.spec.cmp_raw > final for x in after)):
                break
            last = after[-1].spec.decided_by
            if not all(getattr(s, 'is_confirmed', True) for s in segs[u.spec.start:last + 1]):
                break
            u.status = SLStatus.CONFIRMED
            u.confirmed_at = at
            v = u.view()
            self._views[u.index] = v
            confirmed.append(v)
            self.log.append((at, u.index, 'confirmed', u.spec.end))
            k += 1
        self._k0 = k
        ev = SLEvent(tuple(ended), tuple(overturned), tuple(removed), opened, tuple(confirmed))
        if ev.changes:
            txt = _event_text(ev, U, segs)
            u = unit_name(segs)
            ev = ev._replace(text=txt.replace('线段', u) if u != '线段' else txt)
        return ev


def _macd_final(macd) -> int:
    """MACD 已走完的最后一根原始K线（大周期的最后一组还没走完时，它之前的都已走完）。"""
    if macd is None or not getattr(macd, 'dif', None):
        return -1
    n = len(macd.dif)
    g = macd.group[n - 1]
    if g == 0:
        return -1
    return macd.glast[g - 1]


def _event_text(ev: SLEvent, units: Sequence[SLUnit], segs: Sequence) -> str:
    parts = []
    for before, after in ev.overturned:
        hi = '高' if before.direction > 0 else '低'
        parts.append('%s 原来在线段 #%s 结束，其后价格越过了它的最%s点 %s：这段没有结束，继续（L42 答疑16："盘整背驰'
                     '一定跌破"——没有跌破反而越过，判断的背驰不成立）。' % (
                         before.label(), before.last, hi, _num(before.high if before.direction > 0 else before.low)))
    for v in ev.removed:
        parts.append('%s 作废（前一段被推翻，它就不存在了）。' % v.label())
    for v in ev.ended:
        u = units[v.index] if v.index < len(units) else None
        if u is None:
            continue
        sp = u.spec
        src, quote = REASON_QUOTE.get(sp.reason, ('', ''))
        parts.append('%s 结束：%s。%s："%s"。' % (u.label(), end_text(sp, segs), src, quote))
    if ev.opened is not None:
        v = ev.opened
        parts.append('新的一段 %s 从线段 #%d 开始（L38 答疑12："必须是前面走势类型的结束点"）。' % (v.label(), v.first))
    for v in ev.confirmed:
        parts.append('%s 已确认：其后一段已结束、依据的线段都已确认，以后不会再变。' % v.label())
    return ''.join(parts)


def same_level_units(segments: Sequence, macd, level: str = '') -> List[SLUnit]:
    """便捷函数：一次分解（与逐根增量的最终结果相同的前提是 MACD 已全部走完）。"""
    return SameLevelTracker(level=level).process(segments, macd)
