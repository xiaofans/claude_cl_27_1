# -*- coding: utf-8 -*-
"""
Step 4：线段（L62、L65、L67、L71、L77、L78、L79、L81、2007-09-05 / 09-10 / 09-19 答疑）。

输入是笔的端点序列 P[0..n]（第 i 笔 = P[i] → P[i+1]），输出是线段：每段从一个端点到另一个端点，至少三笔。

一段线段（以向上为例，向下把价格取负同样处理）从起点 s 出发。什么时候结束，看特征序列（L67）：
    · 特征序列：与线段方向相反的笔（向上线段的向下笔），每一笔当成一根K线 [低, 高]；
    · 假设的转折点 T：当前的顶（L71 第10段"假设某转折点是两线段的分界点，然后对此用线段划分的两种情况去考察"）；
    · 第一元素：T 之前"待破坏的顶点"出发的那一笔——T 之前最高的那个顶。之前没创新高的顶不算
      （2007-09-19 答疑：3 还没 1 高，不构成待破坏的顶点，它的那一笔不看成特征序列的元素）；
    · 第二元素：从 T 出发的第一笔。它与第一元素分属转折点前后，彼此不做包含处理（L71 第12段）；
    · T 之后的元素之间可以包含（L71 第12段），按向上方向合并（高高）：被第二元素包含的并进去；
    · 第三元素：之后第一根高点、低点都更低的元素——特征序列顶分型成立。
      ① 第一、二元素之间没有缺口：线段在 T 结束（第一种情况，L67 第7段）；
      ② 有缺口：还要看从 T 开始的反向走势的特征序列（向上笔，严格按包含处理，L78 第20段）出现底分型，
         线段才在 T 结束（第二种情况，L67 第9段）；这个底分型不分情况、不要求封闭缺口（L67 第10段）。
         它就是下一段被再下一段破坏，所以下一段同时在分型的最低点结束（L77 第28段）。

标准模式（ChanConfig.segment_standard=True，默认；2026-11-13 对照原文的例题改成这样）——"只要找到其特征序列就可以"
（L79 第24段）：
    1. 分型成立，线段就结束，不再是"暂定"。第一种情况："第一种类型笔破坏后延伸出标准的特征序列分型，那显然满足线段
       破坏的标准"（L79 第24段）、"如果ABC的回拉是第一种情况，那么原来的下跌肯定结束了"（2007-09-05 答疑2）、
       "新的线段一定形成，前线段一定结束"（L71 第6段）。分型没成立之前创出新高，假设的转折点作废，原线段延续
       （L71 第10段、L78 第19段）。
    2. 新的一段出生时就是三笔：合并后的第二元素、中间那一笔、第三元素（L79 第24段"34、56……合并为36（指区间），
       所以78显然和12、36构成底分型"）。它的顶是第三元素的终点，不是原始的最高点——合并进第二元素的那几笔当成一笔，
       里面更高的点不算顶。原文的例题：L79 上图（2007-09-10 答疑4 同一张图，"当然是03 38 811"）里 4 比 8 高，
       第二段仍在 8 结束；L77 第33–34段的 81-82 段，82 比破坏笔的顶低。所以线段的终点可以不是段内的最高（最低）点，
       用线段构造中枢时按 L78 第22段取实际高低点（Segment.high / low）。
    3. 第三元素之后被它包含的同类元素并进第三元素（L79 第26段"由于9-10是78的包含关系，所以可以认为线段二延伸到了10，
       而后面的10-11，只有一笔，因此必须再看两笔"；ChanConfig.segment_third_inclusion）：顶还是第三元素的高点
       （"该线段在该顶分型的高点处结束，该高点是该线段的终点"，L67 第7段），但 89、9-10 不再当成特征序列的元素，
       从 10 出发的那一笔才算转折点之后的第一笔。只对刚出生的那个第三元素这样做：转折点之后的元素"是可以应用包含
       关系的"（L71 第12段）；线段里以后的顶不这样合并（L67 情况1 的图：顶之后的向上笔落在创出顶的那一笔里，
       线段照样在顶结束）。
    4. 第二种情况里，第二特征序列的分型先于新高成立就算数：先看分型，再看是不是创了新高。L81 图一、图二最后一笔都
       高过了 3，"如果５高于７，都是３段"。第二特征序列分型的中间元素要是转折点之后的最低点（下一段在它那里结束）。
    5. 新的一段出生之后，起点即使被越过也照样延伸，起点不是段内极值（L78 第16段"线段的开始点并不是最高点的情况"）。
    与原文字面不同的地方：L71 第7段说"第三笔完全在第一笔的范围内"时看先破第一笔的结束位置还是开始位置；L79 上图
    正是这种图形（56 在 34 里，78 没破 4，之后跌破了 3），原文按合并后的元素（36）判为分型成立、三段。这里照 L79。
    第 3 条与 L71 第6段的字面（"第三笔破点第一笔的结束位置，那么，新的线段一定形成"）也不同，同样照 L79。

旧做法（segment_standard=False）——分型成立后线段只是暂定结束：
    · 线段 A 在 T 结束后，下一段 B 从 T 出发。B 还没成立（原始极值离 T 不足三笔）时，价格若先越过 T，A 延续到越过的
      地方；B 一旦成立（三笔以上、创出 T 之后的新极值），A 才固定。
    · 第二种情况先看新高、后看分型：第三元素自己创了新高就不算分型。
    · B 没创出新极值、却由"破坏笔 + 走势 + 反弹"合成（L77 第33–34段；ChanConfig.segment_compound）。
    · ChanConfig.segment_extreme_endpoints=True 时改用 chan_v3 的做法：不固定，越过就回退，让端点始终是
      段内极值。代价是很久以前的线段也可能被改动，所以这个模式下不标"已确认"。

第三元素何时算"出现"：那一笔成立（出现在笔的序列里）就算——2026-10-18 确认的方案 A，与 chan_v3 相同。

实现：划分是笔端点序列 P 上从左到右的确定过程，每个判断只用到已经读到的端点。所以：
    · 增量 = 批量：逐笔喂入和一次处理全部端点，结果相同；
    · 笔的最后一两个端点会变（延伸、撤销），这时退回到"第一次读到那个端点之前"的快照，重新往后算；
    · 端点 P[0..f] 不会再变（f 由 Step 3 的笔确认定理给出）时，快照里已经固定的线段就不可能再变——这就是
      线段的"已确认"（SegmentStatus.CONFIRMED）。标准模式下线段一结束就固定，确认只取决于依据的笔。
"""
from collections import Counter
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .enums import Direction
from .move import Move
from .stage import Stage


# ============================================================================ 枚举
class SegmentStatus(Enum):
    """一段线段的确认程度。"""
    OPEN = 'open'              # 最后一段：终点随新的极值移动
    ENDED = 'ended'            # 已经结束，但还可能被改动（下一段还没成立，或依据的笔还没确认）
    CONFIRMED = 'confirmed'    # 已确认：下一段已成立，且依据的笔都已确认——以后任何K线都改变不了它

    @property
    def label(self) -> str:
        return {SegmentStatus.OPEN: '进行中', SegmentStatus.ENDED: '已结束', SegmentStatus.CONFIRMED: '已确认'}[self]


class EndCase(Enum):
    """线段按哪种情况结束（L67）。"""
    CASE1 = 'case1'              # 第一种情况：第一、二元素之间没有缺口，特征序列分型一出现就结束
    CASE2 = 'case2'              # 第二种情况：有缺口，等到反向走势的特征序列也出现分型
    CASE2_NEXT = 'case2_next'    # 第二种情况里的下一段：由第二特征序列的分型同时确认（L77 第28段）

    @property
    def label(self) -> str:
        return {EndCase.CASE1: '第一种情况', EndCase.CASE2: '第二种情况',
                EndCase.CASE2_NEXT: '第二种情况·同时确认'}[self]


# ============================================================================ 特征序列
def _num(x: float) -> str:
    """价格写成最短的形式：12.80 → 12.8，30.00 → 30。"""
    return ('%.4f' % x).rstrip('0').rstrip('.')


@dataclass(frozen=True)
class FeatureElement:
    """特征序列的一个元素：一笔（或包含处理后合并起来的几笔），当成一根K线（L67 第3段）。
    first / last：元素第一笔的起点、最后一笔的终点在笔端点序列里的序号；count：合并了几笔。"""
    low: float
    high: float
    first: int
    last: int
    count: int = 1

    def interval(self) -> str:
        return '[%s, %s]' % (_num(self.low), _num(self.high))

    def to_list(self) -> list:
        return [self.low, self.high, self.first, self.last, self.count]


class SegmentEnd(NamedTuple):
    """一段线段是怎样结束的（判定依据，给解释、可视化、测试用）。价格都是真实价格。

    case      结束情况
    turn      转折点（线段终点）在笔端点序列里的序号
    decided   判定时读到的最后一个端点序号（第三元素 / 第二序列分型的最后一笔的终点）
    e1/e2/e3  特征序列分型的三个元素。CASE2_NEXT 时是第二特征序列的底（顶）分型
    gap       第一、二元素之间有缺口（第二种情况）
    second    第二种情况：反向走势特征序列（已做包含处理）的分型三元素
    next_end  第二种情况同时确认的下一段终点（没有则 None）
    base      转折点之后的第一笔从哪个端点出发。一般就是转折点（None）；标准模式下，创出转折点的那一笔是出生时的
              第三元素、又并入了之后被它包含的元素时（L79 第26段），是并入的最后一笔的终点
    """
    case: EndCase
    turn: int
    decided: int
    e1: FeatureElement
    e2: FeatureElement
    e3: FeatureElement
    gap: bool = False
    second: Optional[Tuple[FeatureElement, FeatureElement, FeatureElement]] = None
    next_end: Optional[int] = None
    base: Optional[int] = None

    def explain(self, direction: Direction) -> str:
        up = direction is Direction.UP
        word = '顶' if up else '底'
        if self.case is EndCase.CASE2_NEXT:
            a, b, c = self.e1, self.e2, self.e3
            return ('前一段按第二种情况结束时，这一段的特征序列（已严格做包含处理）出现%s分型 %s、%s、%s，'
                    '这一段同时在分型的%s点结束，不再区分第一、二种情况（L67 第10段、L77 第28段）。') % (
                word, a.interval(), b.interval(), c.interval(), '高' if up else '低')
        head = '第一元素 %s（转折点之前最%s的%s出发的一笔），第二元素 %s%s，' % (
            self.e1.interval(), '高' if up else '低', '顶' if up else '底', self.e2.interval(),
            '（并入了之后被它包含的 %d 笔）' % (self.e2.count - 1) if self.e2.count > 1 else '')
        if self.base is not None and self.base != self.turn:
            head = ('创出转折点的那一笔是这一段出生时的第三元素，之后到端点 #%d 的几笔被它包含、并了进去（L79 第26段），'
                    '从那里出发的才算转折点之后的第一笔；' % self.base) + head
        third = '第三元素 %s 高点、低点都更%s，特征序列%s分型成立' % (
            self.e3.interval(), '低' if up else '高', word)
        if self.case is EndCase.CASE1:
            return head + '两者之间没有缺口；' + third + '——第一种情况，线段在转折点结束（L67 第7段）。'
        a, b, c = self.second
        tail = ('下一段同时在%s结束（L77 第28段）' % ('分型的最低点' if up else '分型的最高点')
                if self.next_end is not None else '下一段的终点仍按它自己的特征序列判断')
        return (head + '两者之间有缺口；' + third + '。第二种情况，还要看反向走势的特征序列：它出现%s分型 %s、%s、%s'
                '（不分情况、不要求封闭缺口，L67 第9–10段），线段在转折点结束；%s。') % (
            '底' if up else '顶', a.interval(), b.interval(), c.interval(), tail)


def _real(lo_q: float, hi_q: float, d: int) -> Tuple[float, float]:
    """规整化价格区间（乘过方向 d）→ 真实价格区间 (low, high)。"""
    return (lo_q, hi_q) if d > 0 else (-hi_q, -lo_q)


def _elem(lo_q, hi_q, d, first, last, count=1) -> FeatureElement:
    lo, hi = _real(lo_q, hi_q, d)
    return FeatureElement(lo, hi, first, last, count)


def _second_sequence(P: Sequence[float], peak: int, k: int, d: int):
    """转折点之后反向走势的特征序列（规整化后是向上笔），严格按包含处理（L78 第20段），向下合并：取高低、低低。
    返回 [(高, 低, 低点所在端点序号, 第一笔起点, 最后一笔终点, 笔数)]（规整化价格）。"""
    seq = []
    for t in range(peak + 1, k, 2):
        h, l = P[t + 1] * d, P[t] * d
        if seq and ((h <= seq[-1][0] and l >= seq[-1][1]) or (h >= seq[-1][0] and l <= seq[-1][1])):
            H, L, i, f0, _, c = seq[-1]
            seq[-1] = (min(h, H), min(l, L), i if L <= l else t, f0, t + 1, c + 1)
        else:
            seq.append((h, l, t, t, t + 1, 1))
    return seq


def _second_fractal(seq):
    """第二特征序列里第一个（规整化后的）底分型：返回三元素的下标，没有则 None。"""
    for j in range(len(seq) - 2):
        a, b, c = seq[j], seq[j + 1], seq[j + 2]
        if b[0] < a[0] and b[1] < a[1] and c[0] > b[0] and c[1] > b[1]:
            return j
    return None


def check_end(P: Sequence[float], s: int, d: int, peak: int, k: int):
    """线段 [s → peak]（方向 d）读到第 k 个端点时能否在 peak 结束（与 chan_v3.segment_ends 等价）。
    返回 None（不能）、True（在 peak 结束）、int（第二种情况：本段在 peak 结束，下一段同时在该端点结束）。"""
    if peak - s < 3 or k - peak < 3:                       # 至少三笔；转折点之后至少三笔才有第三元素
        return None
    T = P[peak] * d
    e1h = max(P[j] * d for j in range(s + 1, peak - 1, 2))    # 待破坏的顶点：T 之前段内最高的顶
    low2 = P[peak + 1] * d                                 # 第二元素（合并后）的低点
    gap = low2 > e1h
    for t in range(peak + 3, k + 1, 2):                    # 之后每根特征元素（反向笔）的终点
        l = P[t] * d
        if l >= low2:                                      # 被第二元素包含：合并（高高），低点抬高
            low2 = l
            continue
        if P[t - 1] * d >= T:                              # 与 T 一样高、低点更低：包含了第二元素，合并后不变
            continue
        if not gap:                                        # 第三元素出现，第一种情况
            return True
        seq = _second_sequence(P, peak, k, d)
        j = _second_fractal(seq)
        if j is None:
            return None
        b = seq[j + 1][2]
        return b if P[b] * d == min(P[i] * d for i in range(peak + 1, b + 1)) else True
    return None


# ---------------------------------------------------------------------------- 标准模式的判定
def _after_turn(P: Sequence[float], d: int, base: int, T: float, k: int):
    """转折点（顶的值 T，规整化价格）之后的特征元素，读到端点 k：第二元素是从端点 base 出发的那一笔（base 一般就是
    转折点），它与之后被它包含的元素合并（L71 第12段，高高）。返回 (low2, last2, cnt2, t)：合并后第二元素的低点、
    它最后一笔的终点、合并了几笔，第三元素那一笔的终点（还没出现为 None）。"""
    low2, last2, cnt2 = P[base + 1] * d, base + 1, 1
    for t in range(base + 3, k + 1, 2):
        l = P[t] * d
        if l >= low2 or P[t - 1] * d >= T:                 # 被第二元素包含；或与 T 一样高、低点更低（包含了第二元素）
            if l >= low2:
                low2 = l
            last2, cnt2 = t, cnt2 + 1
            continue
        return low2, last2, cnt2, t
    return low2, last2, cnt2, None


def _second_fractal_low(seq):
    """第二特征序列里第一个"中间元素是转折点之后最低点"的底分型（规整化）：返回三元素的下标，没有则 None。
    下一段要在这个分型的最低点结束（L77 第28段），所以中间元素得是转折点以来最低的。"""
    lo = None
    for j in range(len(seq) - 2):
        a, b, c = seq[j], seq[j + 1], seq[j + 2]
        lo = a[1] if lo is None else min(lo, a[1])
        if b[0] < a[0] and b[1] <= lo and b[1] < a[1] and c[0] > b[0] and c[1] > b[1]:
            return j
    return None


def std_end(P: Sequence[float], d: int, base: int, T: float, e1h: float, k: int):
    """标准模式：方向 d 的线段，顶的值 T、之前待破坏的顶点 e1h（都是规整化价格，即乘过 d），转折点之后的第一笔从端点
    base 出发，读到端点 k 时能否在顶结束。
    返回 None，或 (EndCase.CASE1 / CASE2, low2, last2, cnt2, t, seq, j)：
        low2 / last2 / cnt2  合并后第二元素的低点、最后一笔的终点、合并的笔数；t  第三元素那一笔的终点；
        seq / j              第二种情况：第二特征序列（_second_sequence）与分型第一个元素的下标。"""
    if k - base < 3:                                       # 转折点之后至少三笔才有第三元素
        return None
    gap = P[base + 1] * d > e1h                            # 第一、二元素之间有缺口（第二种情况）
    low2, last2, cnt2, t = _after_turn(P, d, base, T, k)
    if t is None:
        return None
    if not gap:
        return EndCase.CASE1, low2, last2, cnt2, t, None, None
    seq = _second_sequence(P, base, k, d)
    j = _second_fractal_low(seq)
    if j is None:
        return None
    return EndCase.CASE2, low2, last2, cnt2, t, seq, j


def compound_end(P: Sequence[float], h: int, d: int, k: int) -> Optional[int]:
    """L77 第33–34段：方向 d 的一段还只有第一笔 S（终点 h，段内极值），读到第 k 个端点时，h 之后是不是已经有
    "走势 X（反向、符合线段标准）+ 把 X 线段破坏了的走势 R（同向、符合线段标准）"。是就返回 R 当前的终点
    （这一段由 S + X + R 合成，终点在 R 的极值处），否则 None。调用时 h 之后的端点都没有越过 h、也没有越过这一段的起点。"""
    if k - h < 6:
        return None
    pa = h + 1                                             # X 的极值：h 之后反方向最极端的点（同价取先）
    for j in range(h + 3, k + 1, 2):
        if (P[j] - P[pa]) * -d > 0:
            pa = j
    if pa - h < 3 or k - pa < 3:                           # X 至少三笔并创出它第一笔之后的新极值；R 至少三笔
        return None
    pr = pa + 1                                            # R 的极值
    for j in range(pa + 3, k + 1, 2):
        if (P[j] - P[pr]) * d > 0:
            pr = j
    if pr - pa < 3:                                        # R 创出它第一笔之后的新极值（成立）
        return None
    if not check_end(P, h, -d, pa, k):                     # X 被 R 线段破坏（特征序列分型）
        return None
    return pr


def explain_end(P: Sequence[float], s: int, d: int, peak: int, k: int) -> SegmentEnd:
    """check_end 成立时，整理出判定依据（只在线段结束那一刻调用一次）。"""
    T = P[peak] * d
    tops = list(range(s + 1, peak - 1, 2))
    j1 = max(tops, key=lambda j: (P[j] * d, j))            # 最高的顶（同价取后一个，离 T 最近）
    e1 = _elem(P[j1 + 1] * d, P[j1] * d, d, j1, j1 + 1)
    low2, last2, cnt2 = P[peak + 1] * d, peak + 1, 1
    gap = low2 > max(P[j] * d for j in tops)
    for t in range(peak + 3, k + 1, 2):
        l = P[t] * d
        if l >= low2 or P[t - 1] * d >= T:
            if l >= low2:
                low2 = l
            last2, cnt2 = t, cnt2 + 1
            continue
        e2 = _elem(low2, T, d, peak, last2, cnt2)
        e3 = _elem(l, P[t - 1] * d, d, t - 1, t)
        if not gap:
            return SegmentEnd(EndCase.CASE1, peak, k, e1, e2, e3)
        seq = _second_sequence(P, peak, k, d)
        j = _second_fractal(seq)
        trio = tuple(_elem(x[1], x[0], d, x[3], x[4], x[5]) for x in seq[j:j + 3])
        b = seq[j + 1][2]
        nxt = b if P[b] * d == min(P[i] * d for i in range(peak + 1, b + 1)) else None
        return SegmentEnd(EndCase.CASE2, peak, k, e1, e2, e3, True, trio, nxt)
    raise ValueError('explain_end: 线段 [%d → %d] 读到端点 %d 时并不能结束' % (s, peak, k))


class FeatureView(NamedTuple):
    """一段线段此刻的特征序列：离结束还差什么（给可视化、给想提前看线段结束条件的策略）。价格都是真实价格。

    turn            当前的转折点（段内极值）在笔端点序列里的序号
    before          转折点之前的特征元素（与线段反向的笔，未做包含处理）
    e1              before 里第一元素的下标：待破坏的顶点出发的那一笔（2007-09-19 答疑）；没有则 None
    e2 / e3         第二元素（合并后）、第三元素（出现了才有）
    gap             第一、二元素之间有缺口（第二种情况）；第二元素还没出现时为 None
    second          有缺口时，转折点之后反向走势的特征序列（已严格做包含处理）
    second_fractal  second 里分型中间元素的下标（出现了才有）"""
    direction: Direction
    turn: int
    before: Tuple[FeatureElement, ...] = ()
    e1: Optional[int] = None
    e2: Optional[FeatureElement] = None
    e3: Optional[FeatureElement] = None
    gap: Optional[bool] = None
    second: Tuple[FeatureElement, ...] = ()
    second_fractal: Optional[int] = None


def feature_view(P: Sequence[float], s: int, d: int, peak: int, k: int, std=None) -> FeatureView:
    """线段 [s → peak]（方向 d）读到第 k 个端点时的特征序列状态。判定逻辑与 check_end / std_end 相同，只是不要求能结束。
    std：标准模式下这一段的标准化状态 (待破坏的顶点所在端点, 它的值（真实价格）, 转折点之后第一笔出发的端点)；
    没有就按原始的顶算（旧做法）。"""
    D = Direction.UP if d > 0 else Direction.DOWN
    before = tuple(_elem(min(P[i] * d, P[i + 1] * d), max(P[i] * d, P[i + 1] * d), d, i, i + 1)
                   for i in range(s + 1, peak, 2))
    tops = list(range(s + 1, peak - 1, 2))
    base, T = peak, P[peak] * d
    if std is not None and std[0] is not None:
        j1 = (std[0] - s - 1) // 2
        for i in range(std[0] + 2, peak - 1, 2):           # 同价的顶取后一个（离转折点最近）
            if P[i] * d >= std[1] * d:
                j1 = (i - s - 1) // 2
        e1h, base = std[1] * d, std[2]
    elif tops:
        j1 = max(range(len(tops)), key=lambda j: (P[tops[j]] * d, j))
        e1h = max(P[j] * d for j in tops)
    else:
        return FeatureView(D, peak, before, None)
    if base + 1 > k:
        return FeatureView(D, peak, before, j1)
    gap = P[base + 1] * d > e1h
    low2, last2, cnt2, t = _after_turn(P, d, base, T, k)
    e3 = _elem(P[t] * d, P[t - 1] * d, d, t - 1, t) if t is not None else None
    e2 = _elem(low2, T, d, peak, last2, cnt2 + (base - peak) // 2)
    second, sf = (), None
    if gap:
        seq = _second_sequence(P, base, k, d)
        second = tuple(_elem(x[1], x[0], d, x[3], x[4], x[5]) for x in seq)
        j = _second_fractal_low(seq) if std is not None else _second_fractal(seq)
        sf = j + 1 if j is not None else None
    return FeatureView(D, peak, before, j1, e2, e3, gap, second, sf)


def _std_of(info: Optional['SegmentEnd'], up: bool):
    """从结束依据还原 feature_view 要的标准化状态。"""
    if info is None or info.case is EndCase.CASE2_NEXT:
        return None
    return (info.e1.first, info.e1.high if up else info.e1.low, info.turn if info.base is None else info.base)


# ============================================================================ 线段
class Segment(Move):
    """一段线段：从笔端点 start_at 到 end_at，至少三笔，起止两笔同向（L77 第23–24段、L78 第5段）。

    high / low   段内实际的最高、最低价。一般就是两端；起点不是段内极值时（L78 第16段）不一样，
                 以后用线段构造中枢时用的是这个实际区间（L78 第22–23段的标准化）。
    end_info     怎样结束的（SegmentEnd）；最后一段为 None。
    created_at / confirmed_at：这一段出现、被确认时处理到第几根原始K线（回测只能在这之后使用）。"""
    __slots__ = ('index', '_start', '_end', 'start_at', 'end_at', '_high', '_low', 'high_at', 'low_at', 'status',
                 'end_info', 'created_at', 'confirmed_at', '_strokes', '_points', '_std')

    def __init__(self, index: int, start, end, start_at: int, end_at: int, high: float, low: float,
                 status: SegmentStatus, end_info: Optional[SegmentEnd], created_at: int, strokes=None,
                 points=None, high_at: int = None, low_at: int = None):
        self.index = index
        self._start = start
        self._end = end
        self.start_at = start_at
        self.end_at = end_at
        self._high = high
        self._low = low
        self.high_at = high_at              # 段内最高、最低价所在的笔端点序号（同价取先出现的）
        self.low_at = low_at
        self.status = status
        self.end_info = end_info
        self.created_at = created_at
        self.confirmed_at = None            # type: Optional[int]
        self._strokes = strokes
        self._points = points
        self._std = None                    # 标准模式下的标准化状态（feature_view 用），由 SegmentBuilder 维护

    # ------------------------------------------------------------------ Move 接口
    @property
    def start(self):
        return self._start

    @property
    def end(self):
        return self._end

    @property
    def is_confirmed(self) -> bool:
        return self.status is SegmentStatus.CONFIRMED

    @property
    def is_open(self) -> bool:
        return self.status is SegmentStatus.OPEN

    @property
    def direction(self) -> Direction:
        return Direction.UP if self._start.is_bottom else Direction.DOWN

    @property
    def high(self) -> float:
        return self._high

    @property
    def low(self) -> float:
        return self._low

    # ------------------------------------------------------------------ 线段自己的
    @property
    def stroke_count(self) -> int:
        return self.end_at - self.start_at

    @property
    def is_established(self) -> bool:
        """已成立：至少三笔（最后一段不足三笔时还在构造中）。"""
        return self.stroke_count >= 3

    @property
    def case(self) -> Optional[EndCase]:
        return self.end_info.case if self.end_info is not None else None

    @property
    def start_is_extreme(self) -> bool:
        """起点是不是段内极值。False 就是 L78 第16段"线段的开始点并不是最高点"的情况。"""
        return self._start.price == (self._low if self.direction is Direction.UP else self._high)

    @property
    def end_is_extreme(self) -> bool:
        """终点是不是段内极值。False：这一段出生时的第一笔是合并出来的（转折点之后被第二元素包含的几笔当成一笔），
        里面有比终点更极端的价格——L79 上图的 3-8 段（4 比 8 高）、L77 第33–34段的 81-82 段；或者第三元素之后被它
        包含的元素并了进来（L79 第26段），终点落在后一个较低的顶上。"""
        return self._end.price == (self._high if self.direction is Direction.UP else self._low)

    @property
    def strokes(self) -> list:
        """组成这一段的笔（Stroke 对象；没有关联笔序列时为空）。"""
        return list(self._strokes[self.start_at:self.end_at]) if self._strokes is not None else []

    @property
    def high_point(self):
        """段内最高点所在的笔端点（分型）。起点不是极值时，向下线段的最高点不在起点（L78 第16段）。"""
        return self._points[self.high_at] if self._points is not None and self.high_at is not None else None

    @property
    def low_point(self):
        return self._points[self.low_at] if self._points is not None and self.low_at is not None else None

    def view(self) -> 'SegmentView':
        """此刻的快照。"""
        return SegmentView(self, self.index, self.direction, self._start, self._end, self.start_at, self.end_at,
                           self._high, self._low, self.status, self.end_info)

    def feature_view(self) -> Optional[FeatureView]:
        """这一段此刻的特征序列状态（需要关联的笔端点）。已结束的线段看的是结束那一刻读到的端点为止。"""
        if self._points is None:
            return None
        P = [p.price for p in self._points]
        d = 1 if self.direction is Direction.UP else -1
        k = self.end_info.decided if self.end_info is not None else len(P) - 1
        return feature_view(P, self.start_at, d, self.end_at, k, self._std)

    def explain(self) -> str:
        head = '%s线段 #%d：%s（端点 #%d）→ %s（端点 #%d），%d 笔，%s' % (
            self.direction.label, self.index, self._start.price, self.start_at, self._end.price, self.end_at,
            self.stroke_count, self.status.label)
        if self.end_info is not None:
            head += '，%s' % self.end_info.case.label
        if not self.start_is_extreme:
            head += '；起点不是段内极值（段内%s %s，L78 第16段）' % (
                '最低' if self.direction is Direction.UP else '最高',
                self._low if self.direction is Direction.UP else self._high)
        if not self.end_is_extreme:
            head += '；终点不是段内极值（段内%s %s：出生时合并成一笔的那几笔里有更极端的价格，L79 第24–26段、L77 第33–34段）' % (
                '最高' if self.direction is Direction.UP else '最低',
                self._high if self.direction is Direction.UP else self._low)
        return head

    def to_dict(self) -> dict:
        info = self.end_info
        return {
            'index': self.index, 'direction': int(self.direction),
            'start': self._start.to_dict() if hasattr(self._start, 'to_dict') else self._start.price,
            'end': self._end.to_dict() if hasattr(self._end, 'to_dict') else self._end.price,
            'start_at': self.start_at, 'end_at': self.end_at, 'high': self._high, 'low': self._low,
            'status': self.status.value, 'case': info.case.value if info else None,
            'created_at': self.created_at, 'confirmed_at': self.confirmed_at,
        }

    def __repr__(self) -> str:
        return '%s段#%d[%s@p%d → %s@p%d %s%s]' % (
            self.direction.label[-1], self.index, self._start.price, self.start_at, self._end.price, self.end_at,
            self.status.value, (' ' + self.end_info.case.value) if self.end_info else '')


# ============================================================================ 事件
class SegmentView(NamedTuple):
    """事件发生那一刻一段线段的样子（不随以后的变化而变）。segment 是那个活的 Segment 对象：
    进行中、已结束的线段以后还可能延伸、被推翻；要当时的样子看这里的字段，要现在的样子看 segment。"""
    segment: 'Segment'
    index: int
    direction: Direction
    start: object
    end: object
    start_at: int
    end_at: int
    high: float
    low: float
    status: SegmentStatus
    end_info: Optional[SegmentEnd]

    @property
    def case(self) -> Optional[EndCase]:
        return self.end_info.case if self.end_info is not None else None


class SegmentEvent(NamedTuple):
    """一次笔的变化之后，线段的划分变了什么（给可视化回放、策略）。各段都是当时的快照（SegmentView）。

    ended      这次新结束的线段（已结束，带 end_info）
    removed    这次被撤掉的线段（暂定的结束被推翻后，下一段就不存在了）
    confirmed  这次被确认的线段
    opened     最后一段（进行中）是新出现的
    extended   最后一段的终点移动了（含被推翻后又变回进行中的那一段）
    reopened   已结束、又变回进行中的线段：被划分过程推翻（revoked），或者它依据的笔变了（延伸、撤销）
    revoked    暂定的结束被推翻、前一段延续了几次（L71 第7段、L78 第19段）
    kept       起点被越过、但因前一段已固定而继续延伸的次数（L78 第16段）
    kept_start 推翻暂定的结束时，延续的那一段里出现了比它起点更极端的价格、但它前面一段已固定的次数
               （它的起点从此不是段内极值，同样是 L78 第16段的情况）
    restarted  第一段方向判反、从段内极值重新开始的次数
    text       人读的说明（事件生成时写好）
    """
    ended: Tuple[SegmentView, ...] = ()
    removed: Tuple[SegmentView, ...] = ()
    confirmed: Tuple[SegmentView, ...] = ()
    opened: Optional[SegmentView] = None
    extended: Optional[SegmentView] = None
    reopened: Tuple[SegmentView, ...] = ()
    revoked: int = 0
    kept: int = 0
    kept_start: int = 0
    restarted: int = 0
    text: str = ''

    @property
    def changes(self) -> bool:
        return bool(self.ended or self.removed or self.confirmed or self.opened or self.extended
                    or self.reopened or self.revoked or self.kept or self.kept_start or self.restarted)

    def explain(self) -> str:
        return self.text


def _event_text(ev: SegmentEvent) -> str:
    parts = []
    if ev.revoked:
        parts.append('下一段还没成立（极值离转折点不足三笔）就被反向越过了起点，说明前一段并没有结束，'
                     '前一段延续到越过的地方（L71 第7段、L78 第19段）。')
        if ev.kept_start:
            parts.append('延续的这一段里有比它的起点更极端的价格，但它前面一段的结束早已确认、不能再往前退，'
                         '所以它的起点从此不是段内极值（L78 第16、18段）。')
    elif ev.reopened:
        parts.append('笔的变化（最后一笔延伸或被撤销）推翻了之前的判定：%s又变回进行中。' % '、'.join(
            '线段 #%d' % v.index for v in ev.reopened))
    if ev.restarted:
        parts.append('第一段还没成立就被越过了起点：方向判反了，改从段内极值反向重新开始。')
    for v in ev.ended:
        parts.append('%s线段 #%d 在 %s（端点 #%d）结束：%s' % (
            v.direction.label, v.index, v.end.price, v.end_at, v.end_info.explain(v.direction)))
    if ev.kept:
        parts.append('最后一段的起点被越过了，但它对前一段的破坏早已确认（它已成立），这一笔破坏没能发展成'
                     '线段，最后一段继续延伸，起点不再是段内极值（L78 第16、18段）。')
    for v in ev.confirmed:
        parts.append('线段 #%d 已确认：它的结束已经固定（特征序列分型已成立、后一段已成立），依据的笔也都已确认，'
                     '以后不会再变（L78 第18段）。' % v.index)
    if not parts and ev.extended is not None:
        v = ev.extended
        parts.append('最后一段%s线段 #%d 的终点移到 %s（端点 #%d）%s。' % (
            v.direction.label, v.index, v.end.price, v.end_at, '' if v.end_at - v.start_at >= 3 else '，还不足三笔'))
    if not parts and ev.opened is not None:
        v = ev.opened
        parts.append('出现新的一段：%s线段 #%d 从 %s（端点 #%d）开始。' % (
            v.direction.label, v.index, v.start.price, v.start_at))
    return ''.join(parts)


class SegmentUpdate(NamedTuple):
    """SegmentBuilder.update 的返回值。"""
    event: Optional[SegmentEvent]


# ============================================================================ 划分过程的状态
class _State:
    """划分过程的全部可变状态。读到某个端点之前拷贝一份（快照），端点变了就从快照接着算。

    legs   已结束的线段 [(起点序号, 终点序号, SegmentEnd)]
    fixed  legs[:fixed] 已固定，任何情况下都不会再改（标准模式：一结束就固定；旧做法：后一段已成立）
    s/d    当前这一段的起点、方向；peak 当前的顶所在端点（旧做法：段内极值）；over 已成立的当前段被反向越过起点的最远点
    k      下一个要读的端点序号
    counts 统计（结束情况、推翻、继续、重来……）
    标准模式另有：
    base     转折点之后的第一笔从哪个端点出发。一般等于 peak；创出顶的那一笔是出生时的第三元素、又并入了之后被它包含的
             元素时（L79 第26段），是并入的最后一笔的终点
    prev_at  待破坏的顶点（之前那个顶；出生时是合并后第二元素的终点）所在的端点，prev 是它的值（真实价格），
             prev_end 是从它出发的第一元素那一笔的终点。prev_at 为 None 表示这一段还不足三笔（只有第一段会这样）
    y3       刚出生的线段：（合并后的）第三元素的起点价格。下一笔不越过它、再下一笔又不创新高，就是被第三元素包含；
             None 表示已经不在这个阶段"""
    __slots__ = ('legs', 'fixed', 's', 'd', 'peak', 'over', 'k', 'counts', 'base', 'prev', 'prev_at', 'prev_end', 'y3')

    def __init__(self):
        self.legs = []       # type: List[Tuple[int, int, Optional[SegmentEnd]]]
        self.fixed = 0
        self.s = 0
        self.d = 0
        self.peak = 0
        self.over = None     # type: Optional[int]
        self.k = 1
        self.counts = Counter()
        self.base = 0
        self.prev = None     # type: Optional[float]
        self.prev_at = None  # type: Optional[int]
        self.prev_end = None  # type: Optional[int]
        self.y3 = None       # type: Optional[float]

    def copy(self) -> '_State':
        c = _State.__new__(_State)
        c.legs, c.fixed, c.s, c.d, c.peak, c.over, c.k = list(self.legs), self.fixed, self.s, self.d, \
            self.peak, self.over, self.k
        c.base, c.prev, c.prev_at, c.prev_end, c.y3 = self.base, self.prev, self.prev_at, self.prev_end, self.y3
        c.counts = Counter(self.counts)
        return c


# ============================================================================ 划分
class SegmentBuilder(Stage):
    """线段的增量划分。输出序列 segments（= items）：已结束的各段 + 最后一段（进行中）。

    update(stroke_builder, at)：笔的划分变了之后调用（ChanAnalyzer 自动调用），返回 SegmentUpdate；
    process(endpoints, permanent)：对一串笔端点一次性划分（与逐笔 update 结果相同）。
    stats（划分过程里各种动作的次数，见下）：end_case1 / end_case2 / end_case2_next（按各情况判定结束的次数；
            最终各段的结束情况看 Segment.case）、kept（起点被越过而继续，L78 第16段）、restart（第一段方向判反）、
            absorb（标准模式：第三元素之后被它包含的元素并进来，L79 第26段）；
            旧做法另有 revoke（暂定的结束被推翻）、kept_start（推翻时前一段起点不再是极值）、
            compound（破坏笔 + 走势 + 反弹合成一段，L77 第33–34段），这时 end_* 之和 − revoke = 最终已结束的段数。
    counts：violations（已确认的线段被改动——应当永远是 0）。"""
    name = 'segment'

    def __init__(self, config=None):
        super().__init__(config)
        self.fix = not self.config.segment_extreme_endpoints
        self.std = self.fix and getattr(self.config, 'segment_standard', True)       # 标准模式（见模块说明）
        self.absorb = getattr(self.config, 'segment_third_inclusion', True)          # 第三元素之后的包含（L79 第26段）
        self.compound = self.fix and not self.std and getattr(self.config, 'segment_compound', True)
        self._pts = []                      # 笔端点（分型）
        self._px = []                       # 端点价格
        self._st = _State()
        self._snaps = {}                    # type: Dict[int, _State]
        self._frontier = 0                  # 读到过的最远端点
        self._permanent = -1                # 序号 <= 它的端点不会再变
        self._snap_floor = -1               # 序号 <= 它的端点不留快照（不会再变，用不到）
        self._confirmed = 0                 # 序号小于它的线段已确认
        self._marked = 0                    # 序号小于它的 Segment 对象已标为确认（以后不再检查）
        self._strokes = None
        self._at = -1
        self.counts = Counter()

    def reset(self) -> None:
        super().reset()
        self._pts, self._px = [], []
        self._st = _State()
        self._snaps = {}
        self._frontier = 0
        self._permanent = -1
        self._snap_floor = -1
        self._confirmed = 0
        self._marked = 0
        self._at = -1
        self.counts = Counter()

    # ------------------------------------------------------------------ 查询
    @property
    def segments(self) -> List[Segment]:
        return self._items

    @property
    def endpoints(self) -> list:
        """线段的端点（笔端点里的分型），含最后一段的当前极值。"""
        S = self._items
        return ([S[0].start] + [s.end for s in S]) if S else []

    @property
    def last(self) -> Optional[Segment]:
        return self._items[-1] if self._items else None

    def confirmed(self) -> List[Segment]:
        return [s for s in self._items if s.is_confirmed]

    @property
    def stats(self) -> Counter:
        """产生当前划分的那条过程里各种动作的次数（端点变化时随快照回退，所以不含已被笔的变化抹掉的过程）。
        end_* 含后来被推翻的暂定结束，最终各段的结束情况看 Segment.case。"""
        return self._st.counts

    # ------------------------------------------------------------------ 主流程
    def update(self, stroke_builder, at: int = -1) -> SegmentUpdate:
        """笔的端点变了：同步端点，退回到变化处的快照，往后重新划分，再整理出线段对象和事件。"""
        self._at = at
        self._strokes = stroke_builder.strokes
        before = self._st.counts.copy()
        self._sync(stroke_builder.endpoints)
        fu = stroke_builder._final_upto
        self._set_permanent(fu if fu >= 1 else -1)
        return SegmentUpdate(self._publish(before))

    def process(self, endpoints: Sequence, permanent: int = -1, strokes=None) -> List[Segment]:
        """一次性划分。permanent：序号不超过它的端点已经不会再变（例如 StrokeBuilder._final_upto；
        不知道就给 -1，这时不标已确认）。结果与逐笔 update 的最终结果相同。"""
        self.reset()
        self._strokes = strokes
        self._snap_floor = permanent                       # 只需要 permanent+1 处的快照
        self._sync(endpoints)
        self._set_permanent(permanent)
        self._publish(Counter())
        return self._items

    # ------------------------------------------------------------------ 端点同步与快照
    def _sync(self, new: Sequence) -> None:
        old = self._pts
        m = min(len(old), len(new))
        j = m - 1
        while j >= 0 and old[j] is not new[j]:
            j -= 1
        i = j + 1                                          # 第一个变了的端点
        if i < len(old):
            self._restore(i)
        del old[i:], self._px[i:]
        for p in new[i:]:
            old.append(p)
            self._px.append(p.price)
        self._run()

    def _restore(self, i: int) -> None:
        """端点 i 变了（或被删掉）：退回到第一次读它之前。"""
        if i <= self._permanent:
            self.counts['violations'] += 1                 # 不应发生：已确定的端点变了
        if i <= 1 or i not in self._snaps:
            self._st = _State()                            # 方向要用 P[1] 定，第 0、1 个端点变了就从头来
            self._snaps = {}
            self._frontier = 0
            return
        self._st = self._snaps[i].copy()
        for k in [k for k in self._snaps if k > i]:
            del self._snaps[k]
        self._frontier = i

    def _set_permanent(self, f: int) -> None:
        """端点 P[0..f] 已不会再变：f+1 处快照里固定的线段就是已确认的（见模块说明）。"""
        if f <= self._permanent:
            return
        self._permanent = f
        self._snap_floor = max(self._snap_floor, f)
        for k in [k for k in self._snaps if k <= f]:       # 再也用不到了
            del self._snaps[k]
        if not self.fix or f < 1:
            return
        snap = self._snaps.get(f + 1)
        fixed = snap.fixed if snap is not None else (self._st.fixed if f + 1 >= len(self._px) else None)
        if fixed is not None and fixed > self._confirmed:
            self._confirmed = min(fixed, len(self._st.legs))

    # ------------------------------------------------------------------ 划分过程
    def _run(self) -> None:
        if self.std:
            self._run_std()
        else:
            self._run_legacy()

    # ---- 标准模式
    def _run_std(self) -> None:
        """从当前状态往后读端点，直到读完。每一步对应模块说明"标准模式"里的一条。"""
        P, st = self._px, self._st
        n = len(P)
        if n < 2:
            return
        if st.d == 0:
            st.d = 1 if P[1] > P[0] else -1                # 第一笔的方向
        while st.k < n:
            k, s, d, peak = st.k, st.s, st.d, st.peak
            if k > self._frontier:                         # 第一次读这个端点：先留快照（已定的端点不必留）
                if k > self._snap_floor:
                    self._snaps[k] = st.copy()
                self._frontier = k
            x = P[k]
            # ① 特征序列分型成立：线段在当前的顶结束。先于"创新高"判断——第二特征序列分型的第三元素那一笔
            #    可以高过转折点，分型在它越过转折点之前就已经成立了（L81 图一、图二）
            if st.prev_at is not None:
                res = std_end(P, d, st.base, P[peak] * d, st.prev * d, k)
                if res is not None:
                    self._std_finish(res, k)
                    continue
            # ② 创新高：假设的转折点作废，原线段延续（L71 第10段、L78 第19段），顶移到这里
            if (x - P[peak]) * d > 0:
                if st.over is not None:
                    if st.legs:                            # 出生后起点被越过又创新高：继续，起点不是极值（L78 第16段）
                        st.counts['kept'] += 1
                    else:                                  # 第一段：越过点比起点更极端，方向判反了
                        self._std_restart(st.over)
                        continue
                if peak > s:                               # 原来的顶成为待破坏的顶点（2007-09-19 答疑）
                    st.prev, st.prev_at, st.prev_end = P[peak], peak, st.base + 1
                st.peak, st.base, st.y3, st.over, st.k = k, k, None, None, k + 1
                continue
            # ③ 刚出生的线段：第三元素之后被它包含的同类元素并进去（L79 第26段）。顶不变，转折点之后的第一笔往后挪
            if st.y3 is not None:
                if k == st.base + 1:
                    if (x - st.y3) * d < 0:                # 这一笔越过了第三元素的起点：之后的元素不会被它包含了
                        st.y3 = None
                else:                                      # k == base + 2，没创新高：这一笔落在第三元素里
                    st.counts['absorb'] += 1
                    st.base, st.y3, st.k = k, P[k - 1], k + 1
                    continue
            # ④ 反向越过了起点
            if (x - P[s]) * -d > 0:
                if st.legs or st.prev_at is not None:      # 已成立：记下（只影响 kept 的统计和事件）
                    if st.over is None or (x - P[st.over]) * -d > 0:
                        st.over = k
                else:                                      # 第一段还没成立就被越过：方向判反了
                    self._std_restart(k)
                    continue
            st.k = k + 1

    def _std_restart(self, x: int) -> None:
        """第一段在 x 处被反向越过了起点：从段内极值反向重来。"""
        P, st = self._px, self._st
        s, d = st.s, st.d
        st.counts['restart'] += 1
        s2 = max(range(s, x), key=lambda j: d * P[j])
        st.s, st.d, st.peak, st.base, st.over, st.k = s2, -d, s2, s2, None, s2 + 1
        st.prev = st.prev_at = st.prev_end = st.y3 = None

    def _std_finish(self, res, k: int) -> None:
        """特征序列分型成立：当前这一段在顶结束（第二种情况连同下一段），新的一段带着标准化的三笔出生。"""
        P, st = self._px, self._st
        s, d, peak, base = st.s, st.d, st.peak, st.base
        case, low2, last2, cnt2, t, seq, j = res
        T, e1h = P[peak] * d, st.prev * d
        j1, j1e = st.prev_at, st.prev_end
        if j1e == j1 + 1:
            for i in range(j1 + 2, peak - 1, 2):           # 同价的顶取后一个（离转折点最近）
                if P[i] * d >= e1h:
                    j1, j1e = i, i + 1
        e1 = _elem(P[j1e] * d, e1h, d, j1, j1e)
        e2 = _elem(low2, T, d, peak, last2, cnt2 + (base - peak) // 2)
        e3 = _elem(P[t] * d, P[t - 1] * d, d, t - 1, t)
        at = base if base != peak else None
        y3 = self.absorb
        if case is EndCase.CASE1:
            st.counts['end_case1'] += 1
            st.legs.append((s, peak, SegmentEnd(EndCase.CASE1, peak, k, e1, e2, e3, base=at)))
            # 新的一段：合并后的第二元素（peak → last2）、中间一笔、第三元素（t-1 → t）
            st.s, st.d = peak, -d
            st.prev, st.prev_at, st.prev_end = low2 * d, last2, last2 + 1
            st.peak, st.base, st.y3 = t, t, (P[t - 1] if y3 else None)
            st.over, st.k = None, t + 1
        else:
            a, b, c = seq[j], seq[j + 1], seq[j + 2]
            trio = tuple(_elem(x[1], x[0], d, x[3], x[4], x[5]) for x in (a, b, c))
            r, b_last, c_end = b[2], b[4], c[4]
            st.counts['end_case2'] += 1
            st.counts['end_case2_next'] += 1
            st.legs += [(s, peak, SegmentEnd(EndCase.CASE2, peak, k, e1, e2, e3, True, trio, r, at)),
                        (peak, r, SegmentEnd(EndCase.CASE2_NEXT, r, k, *trio))]
            # 再下一段：第二特征序列分型的中间元素（r → b_last）、中间一笔、第三元素（→ c_end）
            st.s = r
            st.prev, st.prev_at, st.prev_end = b[0] * d, b_last, b_last + 1
            st.peak, st.base, st.y3 = c_end, c_end, (P[c_end - 1] if y3 else None)
            st.over, st.k = None, c_end + 1
        st.fixed = len(st.legs)                            # 分型成立就结束，不再是暂定

    # ---- 旧做法（segment_standard=False）与 chan_v3 模式（segment_extreme_endpoints=True）
    def _run_legacy(self) -> None:
        """从当前状态往后读端点，直到读完。每个分支对应原文的一条规则，见模块说明"旧做法"。"""
        P, st = self._px, self._st
        n = len(P)
        if n < 2:
            return
        if st.d == 0:
            st.d = 1 if P[1] > P[0] else -1                # 第一笔的方向
        while st.k < n:
            k, s, d, peak = st.k, st.s, st.d, st.peak
            if k > self._frontier:                         # 第一次读这个端点：先留快照（已定的端点不必留）
                if k > self._snap_floor:
                    self._snaps[k] = st.copy()
                self._frontier = k
            x = P[k]
            if (x - P[peak]) * d > 0:                      # 创新的极值
                if st.over is not None:                    # 已成立的当前段，起点被越过后又创新极值
                    if self.fix and st.legs:               # 前一段已固定：继续，起点不再是极值（L78 第16段）
                        st.counts['kept'] += 1
                        st.over = None
                    else:                                  # chan_v3：越过点会被包进本段，本段不成立
                        self._exceeded(st.over)
                        continue
                st.peak = k
                if self.fix and st.legs and k - s >= 3 and st.fixed < len(st.legs):
                    st.fixed = len(st.legs)                # 当前段成立：前一段的结束确认（L78 第18段）
                st.k = k + 1
                continue
            if self.compound and st.legs and peak - s == 1:
                e = compound_end(P, peak, d, k)            # L77 第33–34段：破坏笔 + 走势 + 反弹合成一段
                if e is not None:
                    st.counts['compound'] += 1
                    st.peak = e                            # 终点在反弹的终点（不是段内极值，L78 第22段）
                    if st.fixed < len(st.legs):
                        st.fixed = len(st.legs)            # 当前段成立：前一段的结束确认
                    continue                               # 按成立的段重新处理这个端点
            if (x - P[s]) * -d > 0:                        # 反向越过了起点
                if peak - s >= 3:                          # 已成立：记下，等它在当前极值处结束
                    if st.over is None or (x - P[st.over]) * -d > 0:
                        st.over = k
                else:                                      # 还没成立就被越过：前一段没有结束
                    self._exceeded(k)
                    continue
            r = check_end(P, s, d, peak, k)
            if r is True:
                info = explain_end(P, s, d, peak, k)
                st.counts['end_' + info.case.value] += 1
                st.legs.append((s, peak, info))
                st.s, st.d, st.peak, st.over, st.k = peak, -d, peak, None, peak + 1
            elif r:
                info = explain_end(P, s, d, peak, k)
                a, b, c = info.second
                nxt = SegmentEnd(EndCase.CASE2_NEXT, r, k, a, b, c)
                st.counts['end_case2'] += 1
                st.counts['end_case2_next'] += 1
                st.legs += [(s, peak, info), (peak, r, nxt)]
                if self.fix:
                    st.fixed = len(st.legs) - 1            # 下一段已成立（≥3 笔），本段的结束确认
                st.s, st.peak, st.over, st.k = r, r, None, r + 1
            else:
                st.k = k + 1

    def _exceeded(self, x: int) -> None:
        """当前段在 x 处被反向越过了起点、不成立。"""
        P, st = self._px, self._st
        s, d = st.s, st.d
        if not st.legs:                                    # 第一段：方向判反了，从段内极值反向重来
            st.counts['restart'] += 1
            s2 = max(range(s, x), key=lambda j: d * P[j])
            st.s, st.d, st.peak, st.over, st.k = s2, -d, s2, None, s2 + 1
            return
        st.counts['revoke'] += 1
        while True:                                        # 前一段延续到 x；它若也被越过了起点，继续往前退
            ps, pe, _ = st.legs.pop()
            dp = -d
            lo = max(range(ps, pe + 1), key=lambda j: -dp * P[j])     # 前一段起点一侧的极值
            worst = None
            for j in range(pe + 1, x):
                if (P[j] - P[lo]) * -dp > 0 and (worst is None or (P[j] - P[worst]) * -dp > 0):
                    worst = j
            if worst is None or (self.fix and st.legs and len(st.legs) <= st.fixed):
                if worst is not None:                      # 再前一段已固定：前一段起点不再是极值，照样延续
                    st.counts['kept_start'] += 1
                st.s, st.d, st.peak, st.over, st.k = ps, dp, x, None, x + 1
                return
            if not st.legs:
                st.s, st.d, st.peak, st.over, st.k = worst, dp, worst, None, worst + 1
                return
            st.counts['revoke_deep'] += 1
            d, x = dp, worst

    # ------------------------------------------------------------------ 线段对象
    def _std_state(self, info, is_open: bool, up: bool):
        """标准模式下一段线段的标准化状态（给 Segment.feature_view）。"""
        if not self.std:
            return None
        if is_open:
            st = self._st
            return (st.prev_at, st.prev, st.base) if st.prev_at is not None else None
        return _std_of(info, up)

    def _publish(self, before: Counter) -> SegmentEvent:
        """把划分同步到 Segment 对象。

        对象的身份由起点决定：起点没变，就还是原来那个对象，终点、状态、end_info 原地更新
        （和笔一样：最后一段延伸、进行中变成已结束、暂定的结束被推翻又变回进行中，都是同一个对象）；
        起点变了才换新对象。已确认的对象永远不动，也不再检查（只从第一个未确认的对象往后比）。"""
        S, P, pts, st = self._items, self._px, self._pts, self._st
        base = self._marked
        if len(st.legs) < base:
            self.counts['violations'] += 1                     # 不应发生：已确认的线段被撤掉了
            base = self._marked = len(st.legs)
        specs = [(s, e, info, False) for s, e, info in st.legs[base:]]
        if len(P) >= 2 and st.peak > st.s:
            specs.append((st.s, st.peak, None, True))
        ended, confirmed, reopened = [], [], []
        opened = extended = None
        i = base
        while i < len(S) and i - base < len(specs):
            seg = S[i]
            s, e, info, is_open = specs[i - base]
            if seg.start_at != s or seg._start is not pts[s]:
                break
            was_open, old_end, old_info = seg.is_open, (seg.end_at, seg._end), seg.end_info
            seg.end_at, seg._end, seg.end_info = e, pts[e], info
            seg._std = self._std_state(info, is_open, pts[s].is_bottom)
            seg.high_at, seg.low_at = _extremes(P, s, e)
            seg._high, seg._low = P[seg.high_at], P[seg.low_at]
            seg.status = SegmentStatus.OPEN if is_open else SegmentStatus.ENDED
            moved = old_end != (e, pts[e])
            if is_open:
                if not was_open:
                    reopened.append(seg)
                if moved or not was_open:
                    extended = seg
            elif was_open or moved or old_info is None or old_info.case is not info.case:
                ended.append(seg)
            i += 1
        removed = tuple(x.view() for x in S[i:])
        del S[i:]
        for idx in range(i, base + len(specs)):
            s, e, info, is_open = specs[idx - base]
            hi, lo = _extremes(P, s, e)
            seg = Segment(idx, pts[s], pts[e], s, e, P[hi], P[lo], SegmentStatus.OPEN if is_open else SegmentStatus.ENDED,
                          info, self._at, self._strokes, pts, hi, lo)
            seg._std = self._std_state(info, is_open, pts[s].is_bottom)
            S.append(seg)
            if is_open:
                opened = seg
            else:
                ended.append(seg)
        for seg in S[self._marked:self._confirmed]:
            seg.status = SegmentStatus.CONFIRMED
            seg.confirmed_at = self._at
            confirmed.append(seg)
        self._marked = max(self._marked, self._confirmed)
        after = self._st.counts
        ev = SegmentEvent(tuple(x.view() for x in ended), removed, tuple(x.view() for x in confirmed),
                          opened.view() if opened is not None else None,
                          extended.view() if extended is not None else None,
                          tuple(x.view() for x in reopened),
                          max(0, after['revoke'] - before['revoke']), max(0, after['kept'] - before['kept']),
                          max(0, after['kept_start'] - before['kept_start']),
                          max(0, after['restart'] - before['restart']))
        return ev._replace(text=_event_text(ev))


def _extremes(P: Sequence[float], s: int, e: int) -> Tuple[int, int]:
    """P[s..e] 里最高、最低价的位置（同价取先出现的）。"""
    hi = lo = s
    for j in range(s + 1, e + 1):
        if P[j] > P[hi]:
            hi = j
        elif P[j] < P[lo]:
            lo = j
    return hi, lo


def build_segments(endpoints: Sequence, config=None, permanent: int = -1, strokes=None) -> List[Segment]:
    """便捷函数：在笔端点序列上划分线段。"""
    return SegmentBuilder(config).process(endpoints, permanent, strokes)
