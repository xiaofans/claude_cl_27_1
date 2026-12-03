# -*- coding: utf-8 -*-
"""
chan_v3 —— 缠论结构计算（按走势类型递归的重写版，已对照《教你炒股票》108 课原文自查）

    K线 ─包含处理→ 合并K线 ─分型→ 笔 ─特征序列→ 线段 ─连续三段重叠→ 本图最低级别的中枢、走势类型
        ─走势类型当作次级别走势→ 上一级别的中枢、走势类型 ─→ ……

级别按原文递归（63、64 课）：1 分钟图上，线段构成 1 分钟级别的中枢，1 分钟走势类型再构成 5 分钟级别，
依此类推；线段以上各级别只按中枢、走势类型的递归定义来，和笔、线段无关。
    本级别中枢     = 至少三段连续次级别走势类型的重叠部分（17、20 课）
    本级别走势类型 = 至少三段次级别走势类型，至少包含一个本级别中枢（17 课分解定理二）；盘整一个中枢，
                     趋势两个以上依次同向、互不重叠的中枢；不能含更高级别的中枢，一旦含了，
                     就要在两个中枢之间的背驰点（极值处）分开（43 课分解原则）
    标准分解       = 上涨走势里的中枢是“下上下”，下跌走势里的中枢是“上下上”（20、23、48、64 课，
                     57 课的示范），走势类型的第一段是进入段 a（a+A+b+B+c）；
                     找不到时 a 不存在，中枢从第一段开始（20 课回升、回调形成的中枢都算，33 课 a、c 不必然存在）
    分解           = 任何走势都分解成同级别走势类型的连接（17 课分解定理一），中间不留单段的次级别走势。
                     背驰点定下之后，下一段就从背驰点开始（43 课 (a+A+b+B+c)+C，99 课 a+b+c+d+e+(f+g+h)）：
                     它不会“不成立”，还没有中枢就被反向越过了起点，就改朝越过的方向走；只走了一段次级别走势
                     就到了极值、又必须结束时，从起点取三段（不重叠取五段）次级别走势构成这一段。
                     所以走势类型的起点、终点不一定是段内极值，相邻两段也可能同向
                     （结合律，35 课；43 课答疑“有了结合律，方向都不是最重要的”）
笔、线段里没有中枢（64、65 课），所以中枢从线段开始，不从笔开始。

名词：Point 转折点 · Move 一段走势 · Pivot 中枢 · Center 中枢组 · Trend 走势类型 · Level 级别

用法：
    res = analyze(df)                     # df：trade_time / high / low 三列，按时间排好的 1 分钟K线
    lv = res.level('5min')
    t = lv.trends[-1]                     # 最新的 5 分钟级别走势类型
    t.kind, t.state                       # '上涨趋势' / '下跌趋势' / '盘整' / '未成形'；'confirmed' / 'ended' / 'open'
    t.move.low, t.move.high               # 段内实际的最低、最高价（两端不一定是极值）；t.grouped / t.anchored 见 Trend
    p = lv.pivots[-1]                     # 最近一个 5 分钟级别中枢
    p.zd, p.zg, third_point(p, lv.moves)  # 中枢区间；第三类买卖点（没有则 None，p.side 是离开的方向）
    analyze(daily_df, freq='D')           # 日线数据：级别依次叫 D / W / M
"""
from dataclasses import dataclass
from functools import lru_cache
from typing import List

LEVEL_NAMES = ['1min', '5min', '30min', 'D', 'W', 'M', 'Q', 'Y']


# ============================================================================ 基本对象
@dataclass
class Point:
    """转折点：第 i 根原始K线的最高价（顶）或最低价（底）。"""
    i: int
    time: str
    price: float
    top: bool


@dataclass
class Move:
    """一段走势：从一个转折点到下一个转折点。笔、线段、各级别走势类型都是 Move。
    lo / hi：段内实际的最低、最高价；lo_at / hi_at：它们所在的转折点。一般就是两端；从定下来的背驰点出发、
    按结合律分组的走势类型（见 split_legs）两端不一定是段内极值，这时要用实际的区间
    （78 课标准化的意思：用段的实际区间构造中枢）。None 表示就是两端。"""
    start: Point
    end: Point
    lo: float = None
    hi: float = None
    lo_at: Point = None
    hi_at: Point = None

    @property
    def dir(self):
        return 1 if self.end.price > self.start.price else -1

    @property
    def high(self):
        return self.hi if self.hi is not None else max(self.start.price, self.end.price)

    @property
    def low(self):
        return self.lo if self.lo is not None else min(self.start.price, self.end.price)

    @property
    def high_point(self):
        if self.hi_at is not None:
            return self.hi_at
        return self.end if self.end.price > self.start.price else self.start

    @property
    def low_point(self):
        if self.lo_at is not None:
            return self.lo_at
        return self.end if self.end.price < self.start.price else self.start


@dataclass
class Pivot:
    """中枢。
    parts：从第一段起，连续碰到 [ZD, ZG] 的各段（至少三段）。最后一段若终点落在区间外，它就是离开段
           （只有三段时第三段兼作离开段）；终点还在区间内，说明中枢仍在延伸。
    ZG/ZD：前三段的重叠区间（延伸只看前三段的区间，52 课）。ZD 可以等于 ZG：重叠只有一个价位也是中枢（54 课）。
    GG/DD：中枢震荡的最高、最低点，不含离开段。原文按与中枢方向一致的 Z 走势段计算（20 课），
           标准分解下两者相同。
    first：第一段在本级别 moves 里的序号，moves[first - 1] 是进入段。"""
    first: int
    parts: List[Move]
    zg: float
    zd: float
    left: bool

    @property
    def leave(self):
        return self.parts[-1] if self.left else None

    @property
    def side(self):
        """离开到了哪一边：1 向上（离开段终点在 ZG 之上），-1 向下，None 还没离开。
        相邻的次级别走势可能同向（按结合律分组的走势类型），离开段本身的方向不一定就是离开的方向。"""
        if not self.left:
            return None
        return 1 if self.leave.end.price > self.zg else -1

    @property
    def swings(self):
        return self.parts[:-1] if self.left else self.parts

    @property
    def gg(self):
        return max(m.high for m in self.swings)

    @property
    def dd(self):
        return min(m.low for m in self.swings)

    @property
    def start(self):
        return self.parts[0].start

    @property
    def end(self):
        return self.swings[-1].end

    @property
    def upgraded(self):
        """中枢延伸出 6 段以上，连同形成中枢的三段共 9 段，就构成高一级别的中枢（33 课）。
        走势类型（含进行中的）会在这之前分开（trend_rules 的 ③ 和截断），划分结果里不会出现，留着供检查用。"""
        return len(self.swings) >= 9


@dataclass
class Center:
    """中枢组：震荡区间（DD~GG）有重叠的相邻同级别中枢，构成高一级别的中枢，在本级别也看成一个中枢
    （17 课答疑、中枢中心定理二）。按 43 课分解原则，走势类型里不会再有这种重叠（trend_rules 的截断），
    这里只是兜底。"""
    pivots: List[Pivot]

    @property
    def gg(self):
        return max(p.gg for p in self.pivots)

    @property
    def dd(self):
        return min(p.dd for p in self.pivots)


@dataclass
class Trend:
    """走势类型。move：起点到终点（lo / hi 是段内实际的最低、最高价）；parts：其中的次级别走势；
    pivots：其中的本级别中枢（标准分解）。
    state：confirmed 其后已有两段走势类型结束，基本不会再变 / ended 已在终点结束，但其后的走势类型
           还没站稳，仍可能被延续（最近完成的两段）/ open 进行中。
    anchored：出发时起点已经定下来（前一段因 43 课截断、按结合律分组而确定，或退到了确定的段），前一段不能再延续，
              这段也就不会“不成立”：还没有中枢就被反向越过起点时改向，所以起点不一定是段内极值，
              也可能与前一段同向（见 split_legs ①）。
    grouped：极值之前只有一段次级别走势、又必须结束，从起点取三段（或五段）次级别走势构成的段
             （见 split_legs ②），终点不一定是段内极值。"""
    move: Move
    parts: List[Move]
    pivots: List[Pivot]
    state: str
    grouped: bool = False
    anchored: bool = False

    @property
    def centers(self):
        return merge_centers(self.pivots)

    @property
    def kind(self):
        cs = self.centers
        if not cs:
            return '未成形'
        d = self.move.dir
        if len(cs) >= 2 and all(beyond(b, a, d) for a, b in zip(cs, cs[1:])):
            return '上涨趋势' if d == 1 else '下跌趋势'
        return '盘整'


@dataclass
class Level:
    name: str
    moves: List[Move]        # 组成本级别的次级别走势
    trends: List[Trend]      # 本级别走势类型，首尾相接
    tail: Point = None       # 进行中那段之后、价格已越过它起点的极值点（见 upper_index），没有则 None

    @property
    def pivots(self):
        return [p for t in self.trends for p in t.pivots]


@dataclass
class ChanResult:
    bars: list               # 包含处理后的K线
    strokes: List[Point]     # 笔的端点
    segments: List[Point]    # 线段的端点
    levels: List[Level]

    def level(self, name):
        """按名字取级别；数据不够、没有这个级别时返回 None。"""
        return next((lv for lv in self.levels if lv.name == name), None)


def further(a, b, d):
    """价格 a 是否比 b 更往 d 方向（d=1 向上，d=-1 向下）。"""
    return (a - b) * d > 0


def beyond(b, a, d):
    """中枢（组）b 是否完全在 a 的 d 方向一侧，震荡区间不重叠。向上：b.DD > a.GG（中枢中心定理二）。"""
    return b.dd > a.gg if d == 1 else b.gg < a.dd


def overlap(a, b):
    """两个中枢（组）的震荡区间有重叠：前后两个同级别中枢这样，就构成高一级别的中枢（中枢中心定理二）。"""
    return not beyond(b, a, 1) and not beyond(b, a, -1)


# ============================================================================ 总流程
def analyze(df, freq='1min', bi='old', max_levels=4):
    """df：按时间排好的K线（trade_time / high / low）；freq：这批K线的周期 = 线段构成的最低级别的名字。
    bi：'old' 老笔（77 课，缠中说禅自己一直用的）；'new' 新笔（81 课，放宽了分型间的K线数）。"""
    bars = merge_bars(df['high'].tolist(), df['low'].tolist())
    strokes = build_strokes(bars, df['trade_time'].astype(str).tolist(), new=(bi == 'new'))
    segments = upper_points(strokes, segment_can_end, segment_ends)
    points = segments                                    # 线段构成本图最低级别的中枢（63、64 课）
    moves = [Move(a, b) for a, b in zip(points, points[1:])]
    levels = []
    for name in LEVEL_NAMES[LEVEL_NAMES.index(freq):][:max_levels]:
        if len(points) < 5:                              # 不够形成一个中枢
            break
        info = {}
        legs, current = split_legs([p.price for p in points], *trend_rules(moves), info=info)
        trends = make_trends(points, moves, legs, current, info)
        if not trends:
            break
        idx = upper_index([p.price for p in points], legs, current)   # 本级别走势类型的端点 = 上一级别的转折点
        tail = points[idx[-1]] if len(idx) > len(leg_index(legs, current)) else None
        levels.append(Level(name, moves, trends, tail))
        points, moves = [points[i] for i in idx], [span(points, moves, a, b) for a, b in zip(idx, idx[1:])]
    return ChanResult(bars, strokes, segments, levels)


# ============================================================================ K线：包含处理、分型
@dataclass
class Bar:
    """包含处理后的K线。hi_i / lo_i：最高价、最低价所在的原始K线序号（同价取先出现的）。"""
    high: float
    low: float
    hi_i: int
    lo_i: int


def merge_bars(highs, lows):
    """包含处理（62、65 课）：相邻两根K线，一根的高低点都在另一根之内，就合并成一根，合并后再与下一根比（顺序原则）。
    方向看前两根合并后的K线：向上取高高、低高，向下取高低、低低。"""
    bars = []
    for i, (h, l) in enumerate(zip(highs, lows)):
        if bars and ((h <= bars[-1].high and l >= bars[-1].low) or (h >= bars[-1].high and l <= bars[-1].low)):
            b = bars[-1]
            pick = max if len(bars) < 2 or b.high > bars[-2].high else min
            hi, lo = pick(b.high, h), pick(b.low, l)
            bars[-1] = Bar(hi, lo, b.hi_i if hi == b.high else i, b.lo_i if lo == b.low else i)
        else:
            bars.append(Bar(h, l, i, i))
    return bars


def fractals(bars):
    """分型：中间那根比左右两根都高是顶分型（1），都低是底分型（-1）。返回 [(合并K线序号, 1/-1)]。"""
    out = []
    for k in range(1, len(bars) - 1):
        a, b, c = bars[k - 1], bars[k], bars[k + 1]
        if b.high > a.high and b.high > c.high:
            out.append((k, 1))
        elif b.low < a.low and b.low < c.low:
            out.append((k, -1))
    return out


# ============================================================================ 笔
def build_strokes(bars, times, new=False):
    """笔：顶、底分型交替相连，每一笔都要满足 _is_stroke 的条件。
    修正（77 课的划分步骤）：
        · 出现更高的顶（更低的底），且仍能与前一端点成笔：上一笔延伸到这里；一样高的保留先出现的；
        · 反向分型离得太近成不了笔，却比上上个同类端点还极端：说明上一笔判早了，退回去用它替换。
    最后一笔的终点尚未确认，会随后续K线变化。"""
    pts = []                                             # [(合并K线序号, 1=顶 / -1=底)]
    for k, t in fractals(bars):
        if not pts:
            pts.append((k, t))
            continue
        j, tj = pts[-1]
        if t == tj:
            if further(_px(bars, k, t), _px(bars, j, t), t) and (len(pts) == 1 or _is_stroke(bars, pts[-2][0], k, t, new)):
                pts[-1] = (k, t)
        elif _is_stroke(bars, j, k, t, new):
            pts.append((k, t))
        elif (len(pts) >= 2 and further(_px(bars, k, t), _px(bars, pts[-2][0], t), t)
              and (len(pts) < 3 or not further(_px(bars, j, tj), _px(bars, pts[-3][0], tj), tj))
              and (len(pts) < 3 or _is_stroke(bars, pts[-3][0], k, t, new))):
            pts.pop()
            pts[-1] = (k, t)
    return [_point(bars, times, k, t) for k, t in pts]


def _px(bars, k, t):
    return bars[k].high if t == 1 else bars[k].low


def _raw(bars, k, t):
    return bars[k].hi_i if t == 1 else bars[k].lo_i


def _point(bars, times, k, t):
    i = _raw(bars, k, t)
    return Point(i, times[i], _px(bars, k, t), t == 1)


def _is_stroke(bars, j, k, t, new=False):
    """从分型 j 到分型 k（k 的类型是 t）能否成一笔：
        ① 老笔（77 课）：顶、底分型不共用K线，中间至少还有一根独立K线 —— 中间那根K线（合并后）序号至少差 4；
           新笔（81 课）：不共用K线（至少差 3），且顶、底所在的两根原始K线之间至少还有 3 根原始K线；
        ② 顶分型最高那根K线要有一部分高于底分型最低那根K线：顶的高点高于底的高点（77 课）；
        ③ 终点是这一笔里的最高（最低）点。"""
    if k - j < (3 if new else 4):
        return False
    if new and _raw(bars, k, t) - _raw(bars, j, -t) < 4:
        return False
    a, b = bars[j], bars[k]
    if t == 1:
        return b.high > a.high and b.high >= max(x.high for x in bars[j:k + 1])
    return a.high > b.high and b.low <= min(x.low for x in bars[j:k + 1])


# ============================================================================ 线段
def segment_can_end(P, s, d, peak, k):
    return peak - s >= 3                                 # 线段至少三笔（起点是段内极值，前三笔必然重叠）


def segment_ends(P, s, d, peak, k):
    """特征序列判断线段在最高点 T 结束（67、71、77、78、81 课；以向上线段为例，向下把价格取负同样处理）。
    特征元素是线段里的向下笔；T 处的顶分型：
        第一元素：T 之前的特征元素。之前没创新高的顶不算待破坏的顶点（81 课答疑），
                 所以它的高点是 T 之前、线段里最高的那个顶；
        第二元素：从 T 出发的第一笔。它与第一元素分属转折点前后，彼此不做包含处理（71 课）；
        第三元素：之后低点更低的向下笔。T 之后的元素之间可以包含（71 课），按向上方向合并：
                 被第二元素包含的，低点抬高；与 T 一样高、低点更低的，反过来包含了第二元素，合并后不变。
        · 第一、二元素之间没有缺口：顶分型一成立，线段在 T 结束（第一种情况）；
        · 有缺口：还要等 T 之后的反向走势的特征序列（向上笔，严格按包含处理，78 课）出现底分型（第二种情况）。
          这个底分型就是下一段被再下一段破坏，所以下一段同时在底分型的最低点结束，不再区分第一、二种情况
          （67、77 课）；只有分型的最低点不是 T 之后的最低点时（更低的点被并在分型之前的元素里），
          下一段的终点仍按它自己的特征序列判断。
    返回 False / True（在 T 结束）/ 下一段的终点下标（第二种情况，两段一起确认）。"""
    if peak - s < 3 or k - peak < 3:
        return False
    q = [d * p for p in P[s:k + 1]]
    top, end = peak - s, k - s
    gap = q[top + 1] > max(q[1:top - 1:2])               # 第二元素的低点 > 第一元素的高点
    low2 = q[top + 1]                                    # 第二元素（合并后）的低点
    for t in range(top + 3, end + 1, 2):                 # 之后每根向下笔的终点
        if q[t] >= low2:                                 # 被第二元素包含：合并，低点抬高
            low2 = q[t]
            continue
        if q[t - 1] >= q[top]:                           # 与 T 一样高、低点更低：包含了第二元素，合并后不变
            continue
        if not gap:                                      # 第三元素出现，顶分型成立
            return True
        b = _second_fractal(q, top, end)
        if b is None:
            return False
        return s + b if q[b] == min(q[top + 1:b + 1]) else True
    return False


def _second_fractal(q, top, end):
    """T 之后的反向走势，其特征序列（向上笔，向下合并）出现底分型时，返回分型最低点的下标，否则 None。"""
    seq = []                                             # [(高点, 低点, 低点所在下标)]，向下合并：取高低、低低
    for t in range(top + 1, end, 2):
        h, l = q[t + 1], q[t]
        if seq and ((h <= seq[-1][0] and l >= seq[-1][1]) or (h >= seq[-1][0] and l <= seq[-1][1])):
            H, L, i = seq[-1]
            seq[-1] = (min(h, H), min(l, L), i if L <= l else t)
        else:
            seq.append((h, l, t))
    for a, b, c in zip(seq, seq[1:], seq[2:]):
        if b[0] < a[0] and b[1] < a[1] and c[0] > b[0] and c[1] > b[1]:
            return b[2]
    return None


# ============================================================================ 中枢
def find_pivots(moves, start=0, stop=None, d=None, lead=False):
    """在 moves[start:stop] 里从左到右找中枢。
    d：这些次级别走势所属走势类型的方向。按标准分解，中枢的第一段与 d 反向（上涨中“下上下”，
       下跌中“上下上”），与 d 同向的段只能是进入段、中枢之间的连接或离开段；d=None 不限方向。
    lead：允许第一个中枢从 moves[start] 开始，即进入段 a 不存在（见 leg_pivots）。
        · 连续三段有重叠 → 中枢成立，ZG/ZD = 三段高点中最低的、低点中最高的（重叠只有一个价位也算，54 课）；
        · 后面的段只要还碰到 [ZD, ZG]，中枢就延伸（中枢中心定理一）；
        · 碰到中枢的最后一段终点在区间外，是离开段，从它的下一段起找下一个中枢；
          终点还在区间内，说明中枢延伸到了 stop，到此为止。"""
    stop = len(moves) if stop is None else stop
    pivots, i = [], start
    while i + 3 <= stop:
        a, b, c = moves[i:i + 3]
        zg, zd = min(a.high, b.high, c.high), max(a.low, b.low, c.low)
        if (a.dir == d and not (lead and i == start)) or zd > zg:
            i += 1
            continue
        j = i + 3
        while j < stop and moves[j].low <= zg and moves[j].high >= zd:
            j += 1
        left = not (zd <= moves[j - 1].end.price <= zg)
        pivots.append(Pivot(i, moves[i:j], zg, zd, left))
        if not left:
            break
        i = j
    return pivots


def leg_pivots(moves, start, stop, d):
    """一段走势类型里的中枢：先按标准分解找；一个都找不到时，说明进入段 a 不存在（例如一口气冲到极值，
    回头的三段就是中枢），中枢从第一段开始找（20 课回升、回调形成的中枢都是中枢，33 课 a、c 不必然存在）。"""
    return find_pivots(moves, start, stop, d) or find_pivots(moves, start, stop, d, lead=True)


def merge_centers(pivots):
    """相邻中枢震荡区间重叠就并成一组（中枢扩展）；并进来的中枢若让这一组又碰到了前一组，前一组也并进来。"""
    out = []
    for p in pivots:
        out.append(Center([p]))
        while len(out) >= 2 and overlap(out[-2], out[-1]):
            out[-2].pivots.extend(out.pop().pivots)
    return out


def third_point(pivot, moves, final=False):
    """第三类买卖点（20 课）：一个次级别走势类型向上（下）离开中枢，然后以一个次级别走势类型回试（回抽），
    其低点不跌破 ZG（高点不升破 ZD）。返回回试段里离中枢最近的那个点（回试的最低点 / 回抽的最高点），没有返回 None。
        · 离开的方向看离开段终点在中枢哪一边（Pivot.side）；
        · 相邻的次级别走势可能同向（按结合律分组的走势类型）：离开之后与离开同向、不碰中枢的段，按结合律
          并进离开的走势，回试是其后第一段反向的次级别走势；
        · 回试段的端点不一定是段内极值，取段内实际的最低（最高）点。
    回试段若是 moves 的最后一段，它还在走，可能回到中枢；final=True 时不认这种。"""
    side = pivot.side
    if side is None:
        return None
    touch = lambda m: m.low <= pivot.zg and m.high >= pivot.zd
    k = pivot.first + len(pivot.parts)
    while k < len(moves) and moves[k].dir == side and not touch(moves[k]):
        k += 1
    if k >= len(moves) or touch(moves[k]):
        return None
    if final and k == len(moves) - 1:
        return None
    return moves[k].low_point if side == 1 else moves[k].high_point


# ============================================================================ 走势类型
def trend_rules(moves):
    """走势类型的规则（以上涨为例，下跌对称），交给 split_legs 使用。返回 (can_end, ends, cut, group)。
        · can_end：起点到最高点之间至少有一个中枢（leg_pivots）。没有中枢就被反向越过了起点，说明这段不成立
          （起点是定下来的背驰点时例外，见 split_legs）；
        · ends：最高点之后（没有再创新高）出现下面任一情况，本段就在最高点结束：
            ① 新形成的中枢（按“上下上”或“下上下”分解都算）回到了本段最后一个中枢（组）的震荡区间，
              两个中枢的震荡区间重叠，就有更大级别的中枢形成（71 课“对最后一个中枢的回拉”，中枢中心定理二），
              本段不能把它包进来，只能在两个中枢之间的极值处结束（43 课）；
            ② 新形成了两个以上中枢，后一个没有完全在前一个之上：高点之后已是盘整或下跌；
            ③ 新形成的中枢延伸到 9 段：已是更大级别的中枢（33 课），同样不能包进来；
          新中枢完全在上方、随后又创了新高，它才是上涨途中的下一个中枢，走势延续（走势级别延续定理）。
          ②③ 不要求最高点之前有中枢：一段次级别走势冲到极值后，其后已是反向的趋势或更大级别的中枢，
          这段也得结束；但它只有一段次级别走势，不成走势类型，就按 group 分组（见 split_legs）。
        · cut（截断）：按本段的分解，延伸到当前这一点会让本段含更大级别的中枢（相邻中枢震荡区间重叠，
          或中枢已有 9 段），本段就在最高点结束，而且这个终点确定下来，以后不再因为“被破坏才结束”而回退
          （43 课分解原则）。每来一个新的点都查：创新高时查的是延伸到新高，没创新高时查的是最高点之后的结构
          （它可能与最高点之前的几段连成中枢）；这样进行中的走势类型里也不会有更大级别的中枢。
        · group：从第 s 段起最少取几段次级别走势就有中枢——三段重叠就取三段（99 课 f+g+h），
          否则取五段（五段里第二到第四段必然重叠）。数据不够返回 None。"""
    @lru_cache(maxsize=None)
    def pivots(start, stop, d):
        return tuple(find_pivots(moves, start, stop, d))

    @lru_cache(maxsize=None)
    def mine(start, stop, d):
        return tuple(leg_pivots(moves, start, stop, d))

    def can_end(P, s, d, peak, k):
        return bool(mine(s, peak, d))

    def ends(P, s, d, peak, k):
        own = mine(s, peak, d)
        rev, fwd = pivots(peak, k, -d), pivots(peak, k, d)
        back_in = bool(own) and any(not beyond(p, merge_centers(own)[-1], d) for p in rev + fwd)  # ①
        stalled = any(not beyond(b, a, d) for ps in (rev, fwd) for a, b in zip(ps, ps[1:]))      # ②
        nine = any(p.upgraded for p in rev + fwd)                                             # ③
        return back_in or stalled or nine

    def upper_inside(ps):
        return any(p.upgraded for p in ps) or any(overlap(a, b) for a, b in zip(ps, ps[1:]))

    def cut(P, s, d, peak, k):
        return upper_inside(mine(s, k, d)) and not upper_inside(mine(s, peak, d))

    def group(s):
        for n in (3, 5):
            if s + n > len(moves):
                return None
            if find_pivots(moves, s, s + n):
                return s + n
        return None

    return can_end, ends, cut, group


def make_trends(points, moves, legs, current, info=None):
    """一段走势类型的结束要靠下一段成立来确认，而下一段本身也可能被再下一段推翻，
    所以其后有两段已结束才算 confirmed；最近完成的两段为 ended。
    info：split_legs 填的分组的段（groups）、从定下来的背驰点出发的段的起点（anchored）。"""
    info = info or {}
    groups, anchors = info.get('groups', set()), info.get('anchored', set())
    spans = [(s, e, 'confirmed' if n < len(legs) - 2 else 'ended') for n, (s, e) in enumerate(legs)]
    if current[1] > current[0]:
        spans.append((current[0], current[1], 'open'))
    trends = []
    for s, e, state in spans:
        stop = len(moves) if state == 'open' else e      # 进行中的走势类型包含到最新一段
        d = 1 if points[e].price > points[s].price else -1
        grouped = (s, e) in groups                       # 按结合律分组的段：上下上、下上下重叠都是中枢（38 课）
        pivots = find_pivots(moves, s, stop) if grouped else leg_pivots(moves, s, stop, d)
        trends.append(Trend(span(points, moves, s, e), moves[s:stop], pivots, state, grouped, s in anchors and not grouped))
    return trends


def leg_index(legs, current):
    """各段端点的下标（含进行中那段的当前极值）。"""
    idx = [legs[0][0] if legs else current[0]] + [e for _, e in legs]
    if current[1] > current[0]:
        idx.append(current[1])
    return idx


def leg_points(points, legs, current):
    """各段的端点（含进行中那段的当前极值）。"""
    return [points[i] for i in leg_index(legs, current)]


def span(points, moves, a, b):
    """第 a 到第 b 个转折点之间的一段，区间取其中各次级别走势的实际最低、最高价（同价取先出现的）。"""
    lo = min(moves[a:b], key=lambda m: m.low)
    hi = max(moves[a:b], key=lambda m: m.high)
    return Move(points[a], points[b], lo.low, hi.high, lo.low_point, hi.high_point)


def upper_index(P, legs, current):
    """上一级别的转折点下标 = 本级别各段端点；进行中那段之后，价格若已越过它的起点，再补上越过之后的极值。
    这时进行中那段已含中枢（否则越过起点就不成立，早已重新划分），只是结束还要等其后的走势确认（①②③）。
    在此之前它的终点停在原来的极值，上一级别若只看各段端点，就看不到越过起点之后的价格，会停在过去。
    例如 001317：30min 进行中的一段 62.92 → 37.73，中枢 [42.66, 61.80] 已向上离开，价格到了 71.70；
    补上 71.70，日线级别才看得到中枢 [39.50, 55.19] 被向上离开。"""
    idx = leg_index(legs, current)
    s, e = current
    if e > s and e + 1 < len(P):
        d = 1 if P[e] > P[s] else -1
        k = max(range(e + 1, len(P)), key=lambda j: -d * P[j])
        if further(P[k], P[s], -d):
            idx.append(k)
    return idx


def upper_points(points, can_end, ends, cut=None):
    if len(points) < 3:
        return list(points)
    legs, current = split_legs([p.price for p in points], can_end, ends, cut)
    return leg_points(points, legs, current)


# ============================================================================ “被破坏才结束”的划分
def split_legs(P, can_end, ends, cut=None, group=None, info=None):
    """把转折点价格 P 划分成更大的段；线段、各级别走势类型都用它，区别只在 can_end / ends / cut / group。
    返回 (完成的段 [(起点, 终点)], 进行中的段 (起点, 当前极值))，都是 P 的下标。

        · 一段从起点出发，终点是段内的最高（最低）点；
        · 何时结束由 ends 判断（线段：特征序列分型；走势类型：之后的中枢回到最后一个中枢等）；
          线段第二种情况下 ends 会同时给出下一段的终点，两段一起确认；
        · 被破坏才算结束（77 课：线段必须被线段破坏才能确定完成；走势类型同理）：下一段在自己结束之前，
          若越过了这一段的终点，说明这一段其实没有结束——它延续到越过的地方；延续的区间里若又越过了
          这一段另一头的极值，继续往前退。这样一般的段，起点、终点都是段内极值；
        · 走势类型多一条（cut）：延续（或已有的后续结构）会让一段含更大级别的中枢时，不延续，
          这段的终点就此确定，以后不再回退（43 课：同级别分解的分解点就是那个背驰点）；
        · 定下来的背驰点之后，任何走势都要分解成同级别走势类型的连接，每段至少三段次级别走势
          （17 课分解定理一、二），不能留下单段的次级别走势。99 课：背驰点之后若已构成中枢 f+g+h，
          划分就是 a+b+c+d+e+(f+g+h)，前面的走势保持原样，f+g+h 是下一段走势类型的中枢。所以：
            ① 从定下来的背驰点出发的这一段（anchored）不会“不成立”：还没有中枢就被反向越过了起点，
              前一段又不能延续，它就改朝越过的方向走，起点不变，第一个中枢从起点开始（a 不存在）；
              它的起点因此不一定是段内极值（结合律，35 课）；
            ② 一段要在极值处结束（其后已是更大级别的中枢或反向的趋势），极值之前却只有一段次级别走势
              （一口气冲到极值）：就从起点取三段次级别走势 f+g+h 构成这一段（三段不重叠时取五段，group），
              终点因此不一定是段内极值。这样的段定下来。
    info 传入 dict 时填进 'groups'（②分组的段）和 'anchored'（①从定下来的背驰点出发的段的起点）。
    P 一般高低交替；更高级别里，按结合律分组、改了方向的走势类型会让相邻两段同向，所以这里不假设交替。"""
    legs, fixed = [], [0]                                # legs[:fixed[0]] 已确定，不再回退
    groups, anchors = set(), set()                       # anchors：出发时起点已定下来的段的起点

    def done(current):
        if info is not None:
            info['groups'] = {g for g in groups if g in legs}
            info['anchored'] = {s for s, _ in legs + [current] if s in anchors}
        return legs, current

    def take(b, g):                                      # 从 b 起按结合律取到 g，定下来
        legs.append((b, g))
        fixed[0] = len(legs)
        groups.add((b, g))
        return g, (-1 if P[g] > P[g - 1] else 1), g       # 下一段先按与这段最后一段反向，_scan 会按实际走向改

    s, d, peak, base = 0, (1 if P[1] > P[0] else -1), 0, None      # 新的一段：peak 先放在起点
    for _ in range(50 * len(P) + 100):                   # 每次回退都让某段的极值更极端，必然终止；这里只是保险
        if s + 1 >= len(P):                              # 起点已是最后一个点
            return done((s, s))
        anchored = group is not None and bool(legs) and fixed[0] == len(legs)   # 起点是定下来的背驰点
        if anchored:                                     # 定下来的点不会再回退，从它出发的段以后也都是 anchored
            anchors.add(s)
        status, x, d = _scan(P, s, d, peak, base, can_end, ends, cut, group is not None, anchored)
        base = None
        if status == 'open':
            return done((s, x))
        if status == 'group':                            # ② 要结束，极值之前却只有一段次级别走势
            g = group(s)
            if g is None:
                return done((s, x))
            s, d, peak = take(s, g)
        elif status in ('end', 'cut'):
            legs.append((s, x))
            if status == 'cut':
                fixed[0] = len(legs)
            s, d, peak = x, -d, x
        elif status == 'end2':                           # 线段第二种情况：本段与下一段一起结束
            legs += [(s, x[0]), x]
            s, peak = x[1], x[1]
        elif not legs:                                   # 第一段还没成形就被越过：方向判反了，改从段内极值反向重来
            s = max(range(s, x), key=lambda j: d * P[j])
            d, peak = -d, s
        else:
            r = _extend_previous(P, legs, d, x, fixed, cut)
            if r[0] == 'leg':
                _, s, d, peak = r
                continue
            _, b, d, x = r                               # 退到了已确定的段：从 b 出发的这一段在 x 处被越过
            e = max(range(b + 1, x), key=lambda j: d * P[j])
            if group is None or can_end(P, b, d, e, x):  # 它已有中枢：在自身极值处结束，也确定下来
                legs.append((b, e))
                fixed[0] = len(legs)
                s, d, peak = e, -d, e
            elif cut is not None and cut(P, b, -d, b + 1, x):   # 改向后会含更大级别的中枢：只能在这里分组
                g = group(b)
                if g is None:
                    return done((b, e))
                s, d, peak = take(b, g)
            else:                                        # ① 还没有中枢：起点不变，改朝越过的方向走
                s, d, peak, base = b, -d, x, e
    raise RuntimeError('split_legs 没有收敛')


def _scan(P, s, d, peak, base, can_end, ends, cut=None, grouping=False, anchored=False):
    """从 peak 的下一个点往后看起点为 s、方向为 d 的这一段（新的一段 peak 就是 s）。
    base：这段另一头的极值（一般就是起点 s）。
    返回 (状态, 点, 方向)，状态为
    'end' 终点 / 'end2' (终点, 下一段终点) / 'cut' 终点 / 'exceeded' 反向越过另一头的那个点 /
    'group' 极值（要结束，极值之前却没有本段的中枢，见 split_legs ②）/ 'open' 当前极值。
    anchored：起点是定下来的背驰点，这段不会不成立——没有中枢就被反向越过时改向（split_legs ①）。"""
    base = s if base is None else base
    over = None                                          # 已反向越过另一头、正等本段在当前极值处结束
    k = peak + 1

    def finish(status):
        if grouping and not can_end(P, s, d, peak, k):
            return 'group', peak, d
        return status, peak, d

    while k < len(P):
        if further(P[k], P[peak], d):                    # 创新的极值
            if over is not None:                         # 越过另一头之后又创新极值：越过点会被包进本段，不成立
                return 'exceeded', over, d
            if cut is not None and cut(P, s, d, peak, k):
                return finish('cut')
            peak = k
            k += 1
            continue
        if further(P[k], P[base], -d):                   # 反向越过了另一头
            if can_end(P, s, d, peak, k):
                if over is None or further(P[k], P[over], -d):
                    over = k
            elif anchored:                               # 起点定了，不能不成立：改朝越过的方向走，起点不变
                if cut is not None and cut(P, s, -d, s + 1, k):   # 改向后会含更大级别的中枢：只能在这里分组
                    return finish('cut')
                d, base, peak = -d, peak, k
                k += 1
                continue
            else:                                        # 还没成形就越过了起点：不成立
                return 'exceeded', k, d
        if cut is not None and cut(P, s, d, peak, k):    # 极值之后的结构已让本段含更大级别的中枢
            return finish('cut')
        r = ends(P, s, d, peak, k)
        if r is True:
            return finish('end')
        if r:
            return 'end2', (peak, r), d
        k += 1
    return 'open', peak, d


def _extend_previous(P, legs, d, x, fixed=(0,), cut=None):
    """当前段（方向 d）在 x 处反向越过了另一头：前一段延续到 x。
    若前一段从原终点到 x 之间又越过了它自己另一头的极值，前一段也不成立，继续往前退。
    前一段若延续到 x 就会含更大级别的中枢（cut），也不延续，它的终点就此确定。
    返回 ('leg', 起点, 方向, 极值)：新的当前段；
         ('fixed', b, 方向, x)：退到了已确定的段，从 b 出发、这个方向的一段在 x 处被越过（split_legs ①）。"""
    while True:
        if len(legs) <= fixed[0]:
            return 'fixed', legs[-1][1], d, x
        ps, pe = legs.pop()
        dp = -d                                          # 前一段的方向
        lo = max(range(ps, pe + 1), key=lambda j: -dp * P[j])    # 前一段另一头的极值（一般就是起点）
        worst = None
        for k in range(pe + 1, x):
            if further(P[k], P[lo], -dp) and (worst is None or further(P[k], P[worst], -dp)):
                worst = k
        if worst is None:
            if cut is not None and cut(P, ps, dp, pe, x):
                legs.append((ps, pe))
                fixed[0] = len(legs)
                continue
            return 'leg', ps, dp, x
        if not legs:
            return 'leg', worst, dp, worst
        d, x = dp, worst
