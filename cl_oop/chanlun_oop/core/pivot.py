# -*- coding: utf-8 -*-
"""
Step 5：中枢（L17、L18、L20、L23 答疑、L33、L54、L57、L63、L64 答疑、2007-05-21 答疑、2007-07-31 答疑）。

最低级别的中枢由线段构成（L63、L64 答疑）：以某个周期的K线图为显微镜，三段连续线段的重叠就是这个周期级别的中枢
（1 分钟图 → 1 分钟中枢）。笔只能构成"类中枢"（L64、L66 答疑；L83：用笔构造中枢"稳定性极差"），作为选项提供
（ChanConfig.stroke_pivots，2026-10-18 确认）。

中枢检测只认 Move 接口（start / end / high / low / direction / is_open / is_confirmed），喂线段、喂笔规则相同：

    · 成立（L18 第5段）：三段连续走势有重叠，区间 [ZD, ZG] = [max(三段低点), min(三段高点)]；递归出的级别上，
      这三段不能有不足次级别的连接段（LevelMove.sub，L54 第19段："g0d1 只是一段线段"，见 core/recursion.py）；
      重叠只有一个价位也算（L54 第9段及答疑："只要有重叠就是"）。"次级别的前三个走势类型都是完成的
      才构成该级别的缠中说禅走势中枢"——第三段必须已经结束，不能是最后那段进行中的。
    · 延伸（L20 中心定理一）：其后的段只要与 [ZD, ZG] 有重叠，中枢就延伸；区间只由前三段决定，延伸时不改写
      （2007-05-21 答疑4："延伸的只看前三段的区间，后面都是震荡"）。
    · Z 走势段与 GG / G / D / DD（L20 第6段）：与中枢形成方向一致的段（震荡的第 1、3、5……段），
      GG = max(gn)、G = min(gn)、D = max(dn)、DD = min(dn)。离开段不算震荡。
    · 离开与第三类买卖点（L18 中枢定理三、L20 第9段、L61 第9段）：碰到中枢的最后一段终点在区间外，是离开段；
      紧接着的一段完全不碰 [ZD, ZG]，就是回试（回抽）不回中枢——向上离开为第三类买点（回试低点 > ZG），
      向下离开为第三类卖点（回抽高点 < ZD），中枢结束。回试那一段还在进行时只是候选。
      "一个第三类买卖点，至少需要有5段次级别的，前三段构成中枢，第四段离开中枢，第5段构成第三类买卖点"（L61）：
      形成中枢的第三段自己就越出区间、第四段又不回来时，中枢同样结束，但不构成第三类买卖点。
    · 两个中枢之间的连接（L54 第11段："两个同级别中枢之间必须有次级别的走势连接"，两个括弧紧挨着的分解"是不被
      允许的"；ChanConfig.pivot_link，2026-11-24 改）：有离开段时，离开段就是连接，下一个中枢从回试那一段开始找；
      没有自己的离开段时（第三段越出、第四段不回），第四段就是连接；第五段又顺着第三段越出的方向走，是进入下一个中枢
      的那一段（见下面"中枢从哪三段开始"），下一个中枢从第六段开始找，两个中枢之间隔着第四、第五两段（2026-11-30；
      2026-11-24 起原来从第五段开始）。所以前一个中枢的最后一段和后一个中枢的第一段之间至少隔着一段，两个中枢不共用
      任何一段。
      不按 L61 第9段往前组合（"74点是69-72这个中枢的第三类卖点"：后一个中枢从前一个中枢的离开段开始，两者之间没有
      连接）。L61 这段与 L54 第11段字面上冲突，取 L54：中枢的划分不能为了凑出第三类买卖点而改；L61 是作者在 74 那一刻
      用结合律换了一种分解来看，程序只保留一种分解，两个中枢同时存在就违反 L54 第11段。pivot_link=False 为旧做法
      （从回试那一段开始找，必要时按 L61 往前组合）。
    · 升级（L33 第2段）：中枢延伸出 6 段，连同形成中枢的 3 段共 9 段，就构成高一级别的中枢；
      区间按 3+3+3 组合后重新确定（2007-07-31 答疑7、10）。2026-10-18 确认：这里只做标记，Step 6 再组合。
    · 前后两个中枢（L20 中心定理二）：后 DD > 前 GG 为上涨及其延续，后 GG < 前 DD 为下跌及其延续，
      否则两者的震荡区间重叠，形成高一级别的中枢（级别延续定理二）。同样只做标记。

中枢从哪三段开始：按时间从左到右找有重叠的三段，但进入段不算（L23 答疑25："如果是向上的走势，里面的中枢一定是
下-上-下的，向下的相反"；ChanConfig.pivot_skip_enter，2026-11-13 改）。方向不必等 Step 6 才知道：
    · 三段 a、b、c 没有重叠，当且仅当 c 整个在 a 之上（或之下）——a 与 b、b 与 c 各有公共端点，三个区间没有公共部分
      只能是 a、c 不相交；这时走势正朝 b 的方向走，b 是顺势的一段。
    · 所以下一组候选从 c 开始（往后挪两段），不是从 b 开始：从 b 开始的三段 b、c、d 是"上下上"（向上时），
      b 正是进入这个中枢的那一段，把它算进来会多出本不存在的中枢（b 之后回试不破 b 的起涨区，其实只是一段上涨），
      或者把区间算偏。
    · 前一个中枢结束后从回试那一段开始找，它与离开方向相反，方向自然是对的。没有自己的离开段时（第三段越出、第四段
      不回），第四段（回试）是连接，第五段又顺着越出的方向——它是进入段，下一组候选从第六段开始（2026-11-30）。原来
      从第五段开始，"方向自然是对的"在这种情形不成立：688248.SH 2025-09 的一路上涨 34.46→60.85 里，每个 1 分钟中枢都是
      第三段冲出去、第四段回踩不回来，下一个中枢又从冲出去方向的第五段起算，个个是上下上，Z 走势段取的是冲出去的那几段，
      GG 被抬到突破的高点，后一个的 DD 总在前一个的 GG 之下——一串扩张，成了高一级别的中枢，相邻两个中枢之间只隔一段、
      分组又分不开，留下连接 45.63→41.91（用户指出）。从第六段开始，同一段上涨里的中枢是下上下 [43.20, 45.63]、
      [49.24, 51.63]，各自有离开段、第三类买点，前后依次上涨（41.91 > 40.89，47.57 > 47.31），是一段 1 分钟上涨。
    · 划分起点是选定的转折点时（ChanConfig.pivot_enter_first，start_at 给定时自动打开，2026-11-30），从起点出发的第一段
      就是进入段——起点是此后没被越过的最低点，第一段正是 L23 答疑25 说的"低部回拉的第一段"——第一组候选从第二段开始。
      L23 答疑25 问的正是这种情形：次级别上从底部起已经三段重叠，为什么还不算中枢？答：方向要对，向上的走势里一定是
      下-上-下。L54 第13–20段的每一种分解也都是 g0d1 +（…）。原来这一段照常参与，各级的第一个中枢都从起点那一段开始
      （12 组数据 36 个级别里 34 个），603052.SH 的 5 分钟中枢 [14.95, 17.01] 就是从 11.40 起的上下上，前面没有进入段。
    · 从第一根K线开始时，第一段不知道从哪里来，可能只是一段走势的后半截，照常参与（L57 的图从下跌途中的低点 1 画起，
      12、23、34 构成的中枢是上下上，正是下跌里的方向，进入段在图外）。
pivot_skip_enter=False 时恢复旧做法：第一组有重叠的三段（与 chan_v3 的 find_pivots 相同），没有离开段时从第五段开始。

按结合律改组（ChanConfig.pivot_assoc，2026-11-25）：让进入中枢的走势在转折点结束。
    L99 第5–6段："如果中阴状态中从前面的背驰点开始已经构成相应的中枢，例如在a+b+c+d+e+f后又有g\\h，f\\g\\h构成1分钟中枢，
    那么整个的划分就可以变成a+b+c+d+e+（f+g+h），这样，原来的线段类上涨就可以保持了……划分的原则很明确，就是必须保证
    中枢的确立，在这前提下，可以根据结合律，使得连接中枢的走势保持最完美的形态。"
    2007-05-21 答疑4（问：同级分解相邻两段的连接点是否就是共同的高点或低点）："通过结合律，都可以把归到你说的这种标准
    形式上，也就是连接点都是高、低点。"
    L54 第7–9段：中枢按结合律换一种分组（[d1,g1] 换成 [d1,g2]），"也并不影响前面关于g3就是第三类卖点的分析。而这种分解，
    比较符合一般的习惯，所以是可以采取的"——换分组是允许的，前提是结论不变。
找到有重叠的三段 a、b、c 以后：b（先看）或 a 的终点是从前一个中枢（不改组时）的第一段以来、顺着这一段方向的严格新极值
（走势还在往那个方向走，这一两段还是进入中枢的走势；极值要是这一段自己的终点，同价不算），从这个极值起的三段都已完成、
有重叠、而且都没越过它（它是转折点——L99 的"背驰点"，f、g、h 都在 e 的终点之下），中枢就改从这个极值起算（挪两段 /
一段）。数据最开头的第一段不知道从哪里来，它的终点不算。L54 自己的例子 d1 不是转折点（其后 d2 更低），不改。
Step 6 的分界点、上一级的转折点就够得着这个极值。"必须保证中枢的确立"：改组只换一种分解来描述，结论都不变——
    · 这个中枢的结束、离开段、回试（第三类买卖点）、下一个中枢从哪里找都不变，其后的中枢原样不动；
    · 有没有 9 段（L33）不变：L99 第6段"如果后面包括d+e+f延伸出9段，然后又直接上去了，划分中，必须首先保证5分钟中枢的
      成立"——从 d 起正好 9 段时不能改从 f 起（只剩 7 段）；
    · 与前一个、后一个中枢的关系（L20 中心定理二）不变：改组会换掉 Z 走势段，GG、DD 跟着变，扩张（高一级别的中枢，
      级别延续定理二）可能变成上涨、下跌，或者反过来。前后两个中枢都能改组时，先定前一个。
区间、震荡段数、GG / DD 会变。中枢还在延伸、回试那一段还在走时照从左到右找到的三段描述，结束（回试那一段走完、没回
中枢）以后才改组；改组定下来要等回试那一段确认；改组前后 GG、DD 不一样的，还要等后一个中枢把两者的差别盖住（它已确认的
Z 走势段的 DD 不高于、GG 不低于两种分解的 GG、DD，以后关系就不会再不同）或者结束。这些段记在 PivotSpec.dep：它们确认
以后，区间才算确认、中枢才算确认。
pivot_assoc=False 时不改组（2026-11-25 之前的做法）。

当下性：中枢依据的段还会变，中枢就跟着变。依据的段都已确认，中枢就不会再变：
    · 区间已确认（zone_confirmed）：前三段都已确认，中枢的存在和 [ZD, ZG] 不会再变（可能继续延伸）；
      pivot_link=False 时，紧接着前一个中枢的还要等第四段确认（决定要不要按 L61 重新组合）；按结合律改组要看的段
      （PivotSpec.dep）也要都已确认；
    · 已确认（PivotStatus.CONFIRMED）：回试那一段、结合律要看的段也已确认，第三类买卖点和整个中枢都不会再变。
"""
from collections import Counter
from enum import Enum
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .enums import Direction
from .stage import Stage


LEVEL_NAMES = {'1min': '1分钟', '5min': '5分钟', '15min': '15分钟', '30min': '30分钟', '60min': '60分钟',
               'D': '日线', 'W': '周线', 'M': '月线'}


def level_label(freq: str) -> str:
    """K线周期 → 线段构成的中枢的级别名（L63：以 1 分钟图为显微镜，线段构成的就是 1 分钟中枢）。"""
    return LEVEL_NAMES.get(freq, freq or '')


def _num(x: float) -> str:
    return ('%.4f' % x).rstrip('0').rstrip('.')


# ============================================================================ 枚举
class PivotStatus(Enum):
    """中枢的确认程度。"""
    EXTENDING = 'extending'    # 延伸中：还没有不回中枢的回试，或者回试那一段还在进行
    ENDED = 'ended'            # 已结束：回试那一段已结束、没回到中枢（第三类买卖点），但依据的段还可能变
    CONFIRMED = 'confirmed'    # 已确认：依据的段（含回试那一段）都已确认，以后任何K线都改变不了它

    @property
    def label(self) -> str:
        return {PivotStatus.EXTENDING: '延伸中', PivotStatus.ENDED: '已结束', PivotStatus.CONFIRMED: '已确认'}[self]


class PivotRelation(Enum):
    """与前一个中枢的关系（L20 中心定理二）。"""
    UP = 'up'            # 后 DD > 前 GG：上涨及其延续
    DOWN = 'down'        # 后 GG < 前 DD：下跌及其延续
    EXPAND = 'expand'    # 震荡区间重叠：形成高一级别的中枢（级别延续定理二）

    @property
    def label(self) -> str:
        return {PivotRelation.UP: '上涨', PivotRelation.DOWN: '下跌', PivotRelation.EXPAND: '扩张'}[self]


def relation_of(prev, cur) -> PivotRelation:
    """L20 中心定理二：两个同级别中枢（有 gg、dd 属性）的关系。相等算重叠（定理里上涨、下跌都是严格不等号）。"""
    if cur.dd > prev.gg:
        return PivotRelation.UP
    if cur.gg < prev.dd:
        return PivotRelation.DOWN
    return PivotRelation.EXPAND


class ThirdPoint(NamedTuple):
    """第三类买卖点（L20 第9段）。

    kind    1 第三类买点（向上离开后回试，低点不跌破 ZG），-1 第三类卖点（向下离开后回抽，高点不升破 ZD）
    price   回试的最低点 / 回抽的最高点
    point   该点所在的转折点（分型）
    back    回试（回抽）那一段在走势序列里的序号
    status  'candidate' 回试还在进行（还可能回到中枢）/ 'ended' 已结束 / 'confirmed' 已确认
    bound   比较的边界：买点是 ZG，卖点是 ZD"""
    kind: int
    price: float
    point: object
    back: int
    status: str
    bound: float

    @property
    def label(self) -> str:
        return '第三类买点' if self.kind > 0 else '第三类卖点'

    @property
    def is_candidate(self) -> bool:
        return self.status == 'candidate'

    @property
    def is_confirmed(self) -> bool:
        return self.status == 'confirmed'


# ============================================================================ 检测（纯函数）
def _is_open(m) -> bool:
    return bool(getattr(m, 'is_open', False))


def _high_point(m):
    p = getattr(m, 'high_point', None)
    return p if p is not None else (m.start if m.start.price >= m.end.price else m.end)


def _low_point(m):
    p = getattr(m, 'low_point', None)
    return p if p is not None else (m.start if m.start.price <= m.end.price else m.end)


class PivotSpec(NamedTuple):
    """检测出的一个中枢：parts = moves[first:stop]（碰到中枢的各段，含离开段）；back 是紧接着不碰中枢的那一段。
    shift：按结合律往后挪了几段（0 没挪；1、2，模块说明）；dep：中枢怎么取还要看到第几段（结合律要看的段，可能在后一个
    中枢里；不小于段数 = 还要看以后的段；-1 = 只看前三段和 back），增量检测、区间确认、中枢确认都要等到这一段。"""
    first: int
    stop: int
    zg: float
    zd: float
    left: bool
    back: Optional[int]
    shift: int = 0
    dep: int = -1


def _has_sub(moves: Sequence, i: int) -> bool:
    return any(getattr(m, 'sub', False) for m in moves[i:i + 3])


def _grow(moves: Sequence, i: int, n: int) -> Optional[PivotSpec]:
    """moves[i:i+3] 有重叠就成立中枢，往后延伸到第一段不碰区间的为止；没有重叠返回 None。"""
    a, b, c = moves[i], moves[i + 1], moves[i + 2]
    if getattr(a, 'sub', False) or getattr(b, 'sub', False) or getattr(c, 'sub', False):
        return None                                               # 不足次级别的连接段不参与构成中枢（L54 第19段）
    zg, zd = min(a.high, b.high, c.high), max(a.low, b.low, c.low)
    if zd > zg:
        return None
    j = i + 3
    while j < n and moves[j].low <= zg and moves[j].high >= zd:  # 与区间有重叠：延伸（L20 中心定理一）
        j += 1
    left = not (zd <= moves[j - 1].end.price <= zg)               # 碰到中枢的最后一段终点在区间外
    return PivotSpec(i, j, zg, zd, left, j if j < n else None)   # 不碰中枢的那一段：回试 / 回抽


def _link_text(this: str, skip: bool) -> str:
    """没有离开段的中枢与下一个中枢之间的连接（L54 第11段；skip：第五段是进入段，也算连接，L23 答疑25）。"""
    if skip:
        return '；%s和下一段（顺着越出的方向，是进入段，L23 答疑25）是它和下一个中枢之间的连接（L54 第11段）' % this
    return '；%s就是它和下一个中枢之间的连接（L54 第11段）' % this


def _lower_pivot(moves: Sequence, i: int) -> bool:
    """moves[i:i+3] 是下一级同一个中枢组按中枢分出的三组（LevelMove.split，units 的最后一个相同），而且重叠：下一级已经
    把它们分成构成这一级中枢的组（L33 第2段、L54 第19段）。最低一级（线段）没有下一级的分组，总是 False。"""
    three = moves[i:i + 3]
    if len(three) < 3 or not all(getattr(m, 'split', False) and getattr(m, 'units', None) for m in three):
        return False
    u = three[0].units[-1]
    if three[1].units[-1] is not u or three[2].units[-1] is not u:
        return False
    return max(m.low for m in three) <= min(m.high for m in three)


def next_start(spec: PivotSpec, link: bool = True, enter5: bool = True, moves: Optional[Sequence] = None) -> int:
    """中枢 spec 之后，下一个中枢从哪一段开始找（spec.back 不为 None）。
    link=True（L54 第11段：两个同级别中枢之间必须有次级别的走势连接）：有离开段时离开段就是连接，从回试那一段开始——
    回试与离开方向相反，方向自然是对的；没有自己的离开段时（形成中枢的第三段越出区间、第四段不回来），第四段（回试）
    是连接，第五段又顺着第三段越出的方向走，是进入下一个中枢的那一段（L23 答疑25：向上的走势里中枢一定是下-上-下），
    从第六段开始（enter5，2026-11-30；False 时从第五段开始，2026-11-24 的做法）。例外：第五、六、七段是下一级同一个中枢组
    按中枢分出的三组、而且重叠（_lower_pivot，要给 moves）——下一级已经把它们分成构成这一级中枢的组（L33 第2段、L54
    第19段），那是扩张出来的高一级中枢，没有方向可言（2007-02 答疑："盘整哪里有什么方向"），照旧从第五段开始。
    link=False：旧做法，都从回试那一段开始。"""
    if link and spec.stop - spec.first == 3:
        if enter5 and not (moves is not None and _lower_pivot(moves, spec.back + 1)):
            return spec.back + 2
        return spec.back + 1
    return spec.back


def _new_extreme(moves: Sequence, ref: int, j: int) -> bool:
    """moves[j] 的终点是不是从 moves[ref] 起、顺着 moves[j] 方向的严格新极值（同价不算），而且就是这一段自己的极值。"""
    m = moves[j]
    seed = moves[ref].start.price if ref < len(moves) else m.start.price
    if m.direction is Direction.UP:
        return m.end.price > max([seed] + [x.high for x in moves[ref:j]]) and m.end.price >= m.high
    return m.end.price < min([seed] + [x.low for x in moves[ref:j]]) and m.end.price <= m.low


def _swings_of(moves: Sequence, spec: PivotSpec) -> list:
    parts = moves[spec.first:spec.stop]
    return parts[:-1] if spec.left and spec.stop - spec.first >= 4 else parts      # 离开段不算震荡（Pivot.swings）


def _osc(moves: Sequence, spec: PivotSpec, confirmed: bool = False) -> Optional[Tuple[float, float]]:
    """中枢 spec 的 (DD, GG)：Z 走势段（与第一段同向的震荡段）的最低、最高（L20 第6段，同 Pivot.dd / gg）。
    confirmed=True 只看已确认的 Z 走势段（没有就是 None）：以后延伸只会让 DD 更低、GG 更高。"""
    z = [m for m in _swings_of(moves, spec)[0::2] if not confirmed or getattr(m, 'is_confirmed', False)]
    return (min(m.low for m in z), max(m.high for m in z)) if z else None


def _rel(a: Tuple[float, float], b: Tuple[float, float]) -> PivotRelation:
    """relation_of 的 (DD, GG) 版本：a 在前、b 在后。"""
    if b[0] > a[1]:
        return PivotRelation.UP
    if b[1] < a[0]:
        return PivotRelation.DOWN
    return PivotRelation.EXPAND


def _upgraded(moves: Sequence, spec: PivotSpec) -> bool:
    """已完成的震荡达到 9 段（同 Pivot.upgraded，L33 第2段）。"""
    return sum(1 for m in _swings_of(moves, spec) if not _is_open(m)) >= 9


def _associate(moves: Sequence, spec: PivotSpec, ref: int, n: int, completed: bool = True,
               link: bool = True, enter5: bool = True) -> Tuple[List[PivotSpec], int]:
    """按结合律改组的候选（模块说明）：spec 的第二段、第一段的终点是从 ref 起的新极值时，从那个极值起的三段——都已完成、
    重叠、没越过它（它是转折点），而且这个中枢的结束、离开段、回试、下一个中枢从哪里找、有没有 9 段都不变。返回
    (候选, dep)：候选按先挪两段、再挪一段排好，shift 标上；dep 是改不改要看到第几段（-1：没有这样的极值，用不着看）。
    与前后中枢的关系由 scan_pivots 再核对。"""
    i, dep, out = spec.first, -1, []
    for k in (2, 1):                                   # 先看第二段（往后挪两段，L99 的 d+e+f → f+g+h），再看第一段
        j = i + k
        if j - 1 <= ref or not _new_extreme(moves, ref, j - 1):
            continue                                   # 数据最开头的第一段不知道从哪里来：它的终点无所谓新不新
        if spec.back is not None and j + 3 > spec.stop:
            dep = max(dep, spec.back)                  # 改组后的前三段越过了这个中枢的结束：不可能不动它的结束
            continue
        if j + 3 > n or (completed and _is_open(moves[j + 2])):
            dep = max(dep, j + 2)                      # 极值之后的三段还没走完：暂时不改组
            continue
        x, three = moves[j - 1].end.price, moves[j:j + 3]
        if (min(m.low for m in three) < x) if moves[j - 1].direction is Direction.DOWN else (max(m.high for m in three) > x):
            dep = max(dep, j + 2)                      # 极值之后的三段又越过了它：它不是转折点（L99"从前面的背驰点开始"）
            continue
        alt = _grow(moves, j, n)
        if alt is None:
            dep = max(dep, j + 2)                      # 极值之后的三段没有重叠：不改组（这三段确认了就定了）
            continue
        if alt.stop != spec.stop or alt.back != spec.back:
            ends = [b for b in (alt.back, spec.back) if b is not None]
            dep = max(dep, min(ends) if ends else n)   # 改组会动到这个中枢的结束：不改（先结束的那个确认了就定了）
            continue
        dep = max(dep, spec.back if spec.back is not None else n)   # 其余的要等这个中枢结束（回试那一段）才定
        if spec.back is None or (completed and _is_open(moves[spec.back])):
            continue                                   # 还在延伸、回试那一段还在走：先照从左到右找到的三段，结束了再改
        if alt.left != spec.left or (alt.stop - alt.first >= 4) != (spec.stop - spec.first >= 4):
            continue                                   # 改组会动到离开段、第三类买卖点（至少 5 段，L61 第9段）：不改
        if next_start(alt, link, enter5, moves) != next_start(spec, link, enter5, moves):
            continue                                   # 改组会动到下一个中枢从哪里找：不改
        if _upgraded(moves, alt) != _upgraded(moves, spec):
            continue                                   # L99 第6段：d+e+f 延伸出 9 段时，必须首先保证 5 分钟中枢的成立
        out.append(alt._replace(shift=k))
    return out, dep


def _next_dep(moves: Sequence, specs: List[PivotSpec], nxt: Optional[PivotSpec], n: int) -> int:
    """一个中枢在 specs（不改组的和各个候选）之间怎么选，还要看后一个中枢 nxt（不改组的；None：还没有）看到第几段。
    各候选的 (DD, GG) 一样时用不着看；后一个中枢已确认的 Z 走势段已经把各候选的差别都盖住了（以后 DD 只会更低、GG
    只会更高，两边的关系不会再不同）时，看到那几段为止；否则要等后一个中枢结束（回试那一段）。"""
    oscs = [_osc(moves, s) for s in specs]
    dds, ggs = {o[0] for o in oscs}, {o[1] for o in oscs}
    if len(dds) == 1 and len(ggs) == 1:
        return -1
    if nxt is None:
        return n
    c = _osc(moves, nxt, confirmed=True)
    if c is not None and (len(ggs) == 1 or c[0] <= min(ggs)) and (len(dds) == 1 or c[1] >= max(dds)):
        z = [nxt.first + 2 * t for t, m in enumerate(_swings_of(moves, nxt)[0::2])
             if getattr(m, 'is_confirmed', False)]
        return max(z[-1], nxt.first + 2)               # 连同决定后一个中枢从哪里起的前三段
    return nxt.back if nxt.back is not None else n


def enters_first(config) -> bool:
    """从划分起点出发的第一段是不是进入段（ChanConfig.pivot_enter_first；None 时看 start_at 给没给）。"""
    v = getattr(config, 'pivot_enter_first', None)
    return bool(v) if v is not None else getattr(config, 'start_at', None) is not None


def scan_pivots(moves: Sequence, start: int = 0, completed: bool = True, regroup: bool = True,
                skip_enter: bool = True, link: bool = True, assoc: bool = True,
                ref: Optional[int] = None, prev: Optional[PivotSpec] = None, enter0: bool = False) -> List[PivotSpec]:
    """从 moves[start] 起从左到右找中枢（规则见模块说明）。start > 0 时，start 必须是前一个中枢的 next_start。

    completed  前三段都完成才构成中枢（L18 第5段）；False 只为与 chan_v3.find_pivots 逐个比对
    link       两个中枢之间必须有连接（L54 第11段，next_start）；这时不做下面的 regroup。
    regroup    只在 link=False 时生效。L61 第9段的重新组合：从前一个中枢的回试那一段开始的中枢，如果形成它的第三段
               自己就越出区间、第四段又不回来（只有 4 段，构不成第三类买卖点），就按结合律往前挪一段，把前一个中枢的
               离开段也组合进来（L61："74点是69-72这个中枢的第三类卖点"，69-70 正是 66-69 这个中枢的离开段）。
               只在挪过之后离开段、回试都不变时才挪。link=False、regroup=False 时与 chan_v3.find_pivots 相同。
    skip_enter 进入段不算中枢的第一段（L23 答疑25，见模块说明）：三段没有重叠时往后挪两段；没有离开段的中枢之后，
               顺着越出方向的第五段是进入段，下一个中枢从第六段找（next_start）。False 时逐段往后挪、从第五段找
               （旧做法，与 chan_v3.find_pivots 相同）。
    enter0     start == 0 时 moves[0] 是进入段（划分起点是选定的转折点，enters_first），从 moves[1] 找起。
    assoc      按结合律改组（模块说明）：中枢从进入它的那段走势的极值起算。ref：新极值从哪一段算起——前一个中枢（不改组时）
               的第一段（start > 0 时由调用者给出；不给就是 start）。prev：start 之前、调用者留着不动的那个中枢（核对与它的
               关系；调用者只在它怎么改组已经不再依赖 start 以后的段时才留着它）。"""
    n, out, i = len(moves), [], start
    if enter0 and start == 0:
        i = 1                                              # 起点是选定的转折点：从它出发的第一段是进入段（L23 答疑25）
    regroup = regroup and not link
    prev_back = start if start > 0 else None
    ref = start if ref is None else ref
    bases, cands = [], []          # 每个中枢不改组的样子；按结合律改组的候选（与前一个中枢的关系已核对）
    pb = (_grow(moves, prev.first - prev.shift, n) if prev.shift else prev) if prev is not None else None
    while i + 3 <= n:
        if completed and _is_open(moves[i + 2]):          # 前三段都完成才构成中枢（L18 第5段）
            break
        spec = _grow(moves, i, n)
        if spec is None:
            # 没有重叠：走势正朝 moves[i+1] 的方向走，它是顺势的一段（进入段），下一组候选从 moves[i+2] 开始。
            # 三段里有不足次级别的连接段（sub）时不是"没有重叠"，照旧逐段往后找。
            i += 2 if skip_enter and not _has_sub(moves, i) else 1
            continue
        if (regroup and i == prev_back and spec.left and spec.stop - spec.first == 3
                and spec.back is not None):
            alt = _grow(moves, i - 1, n)                   # 同一个离开段、同一个回试，只是中枢往前多组合一段
            if alt is not None and alt.left and alt.stop == spec.stop and alt.back == spec.back:
                spec = alt
        if assoc:
            base = spec
            cs, dep = _associate(moves, base, ref, n, completed, link, skip_enter)
            p_base, p_fin = (bases[-1], out[-1]) if bases else (pb, prev)
            if p_base is not None:
                # 改组不能改变前后两个中枢的关系（L20 中心定理二）：扩张就是高一级别的中枢（级别延续定理二），
                # "必须保证中枢的确立"（L99 第6段）；上涨、下跌也不能因为换了分解就变成扩张
                r0 = _rel(_osc(moves, p_base), _osc(moves, base))
                if bases and cands[-1]:                    # 前一个中枢：在它的候选里挑与这个中枢的关系也不变的
                    ok = [c for c in cands[-1] if _rel(_osc(moves, c), _osc(moves, base)) == r0]
                    nd = _next_dep(moves, [bases[-1]] + cands[-1], base, n)
                    out[-1] = (ok[0] if ok else bases[-1])._replace(dep=max(out[-1].dep, nd))
                    p_fin = out[-1]
                cs = [c for c in cs if _rel(_osc(moves, p_fin), _osc(moves, c)) == r0]
            bases.append(base)
            cands.append(cs)
            spec = (cs[0] if cs else base)._replace(dep=dep) if dep >= 0 else base
        out.append(spec)
        if spec.back is None:
            break
        prev_back = spec.back
        ref = spec.first - spec.shift                      # 新极值从前一个中枢（不改组时）的第一段算起
        i = next_start(spec, link, skip_enter, moves)      # 回试那一段；没有离开段时第六段（L54 第11段、L23 答疑25）
    if assoc and out and cands[-1]:                        # 最后一个中枢：后面还会有中枢，与它的关系还不知道
        nd = _next_dep(moves, [bases[-1]] + cands[-1], None, n)
        out[-1] = out[-1]._replace(dep=max(out[-1].dep, nd))
    return out


# ============================================================================ 中枢
class Pivot:
    """一个中枢（实体：依据的段还会变时，同一个对象原地更新）。

    parts        碰到中枢的各段（含离开段），parts[:3] 决定区间
    swings       围绕中枢的震荡（不含离开段）；z 是其中的 Z 走势段（与第一段同向，L20 第6段）
    leave        离开段：碰到中枢的最后一段终点在区间外、而且不是形成中枢的前三段之一（L61 第9段）
    back         紧接着不碰中枢的那一段（回试 / 回抽），出现了中枢就结束；back_move 是那一段本身
    zg / zd      中枢区间（前三段，L18 第5段）；gg / g / d / dd：Z 走势段的指标（L20 第6段）
    high / low   全部震荡段的最高、最低价（"围绕中枢产生的任何瞬间波动"，L20 第1段）
    enter        进入段（中枢第一段的前一段，没有则 None）
    third        第三类买卖点（ThirdPoint；没有则 None）
    relation     与前一个中枢的关系（L20 中心定理二；第一个中枢为 None）
    status       PivotStatus；zone_confirmed：前三段都已确认
    created_at / ended_at / confirmed_at / upgraded_at：处理到第几根原始K线时成立、结束（第三类买卖点成立）、
                 确认、延伸到 9 段（回测只能在这之后使用）"""
    __slots__ = ('index', 'source', 'level', 'first', 'stop', 'parts', 'zg', 'zd', 'left', 'back', 'back_move',
                 'enter', 'status', 'zone_confirmed', 'third', 'relation', 'ref', 'regrouped', 'created_at',
                 'ended_at', 'confirmed_at', 'upgraded_at', 'link', 'skip', 'shift', 'dep', 'dep_move', 'found_move')

    def __init__(self, index: int, source: str, level: str, spec: PivotSpec, moves: Sequence, at: int):
        self.index = index
        self.source = source
        self.level = level
        self.status = PivotStatus.EXTENDING
        self.zone_confirmed = False
        self.third = None              # type: Optional[ThirdPoint]
        self.relation = None           # type: Optional[PivotRelation]
        self.ref = None                # 前一个中枢的 (GG, DD)
        self.regrouped = False         # 按 L61 往前组合了一段（从前一个中枢的离开段开始；只在 pivot_link=False 时）
        self.link = True               # 两个中枢之间必须有连接（L54 第11段，ChanConfig.pivot_link）
        self.skip = True               # 进入段不算中枢的第一段（L23 答疑25，ChanConfig.pivot_skip_enter）
        self.created_at = at
        self.ended_at = None           # type: Optional[int]
        self.confirmed_at = None       # type: Optional[int]
        self.upgraded_at = None        # type: Optional[int]
        self.set_spec(spec, moves)

    def set_spec(self, spec: PivotSpec, moves: Sequence) -> None:
        self.first, self.stop, self.zg, self.zd, self.left, self.back = spec[:6]
        self.shift, self.dep = spec.shift, spec.dep   # 按结合律往后挪了几段；区间确认要等到第几段
        self.dep_move = moves[spec.dep] if 0 <= spec.dep < len(moves) else None   # 那一段（还没有：None）
        self.found_move = moves[spec.first - spec.shift]   # 改组前的第一段（同一个中枢的标识）
        self.parts = list(moves[spec.first:spec.stop])
        self.back_move = moves[spec.back] if spec.back is not None else None
        self.enter = moves[spec.first - 1] if spec.first > 0 else None

    # ------------------------------------------------------------------ 结构
    @property
    def has_leave(self) -> bool:
        """有离开段：碰到中枢的最后一段终点在区间外，而且它不是形成中枢的前三段之一（L61 第9段）。"""
        return self.left and self.stop - self.first >= 4

    @property
    def swings(self) -> list:
        return self.parts[:-1] if self.has_leave else self.parts

    @property
    def leave(self):
        """离开段（没有则 None）。"""
        return self.parts[-1] if self.has_leave else None

    @property
    def side(self) -> Optional[int]:
        """碰到中枢的最后一段终点在区间哪一边：1 上方，-1 下方，None 在区间内（还没离开）。
        有离开段时就是离开的方向；没有离开段时（形成中枢的第三段自己越出区间）也照样给出。"""
        if not self.left:
            return None
        return 1 if self.parts[-1].end.price > self.zg else -1

    @property
    def direction(self) -> Direction:
        """中枢第一段的方向。向上（上下上）是回升形成的，向下（下上下）是回调形成的（L20 第6段）。"""
        return self.parts[0].direction

    @property
    def kind(self) -> str:
        return '上下上' if self.direction is Direction.UP else '下上下'

    @property
    def z(self) -> list:
        return self.swings[0::2]

    @property
    def gg(self) -> float:
        return max(m.high for m in self.z)

    @property
    def g(self) -> float:
        return min(m.high for m in self.z)

    @property
    def d(self) -> float:
        return max(m.low for m in self.z)

    @property
    def dd(self) -> float:
        return min(m.low for m in self.z)

    @property
    def high(self) -> float:
        return max(m.high for m in self.swings)

    @property
    def low(self) -> float:
        return min(m.low for m in self.swings)

    @property
    def count(self) -> int:
        """震荡段数（含进行中的那一段，不含离开段）。"""
        return len(self.swings)

    @property
    def done(self) -> int:
        """已完成的震荡段数。"""
        return sum(1 for m in self.swings if not _is_open(m))

    @property
    def start(self):
        return self.parts[0].start

    @property
    def end(self):
        """震荡的最后一段的终点。"""
        return self.swings[-1].end

    @property
    def upgraded(self) -> bool:
        """已完成的震荡达到 9 段（3 段 + 6 段延伸）：按 L33 构成高一级别的中枢（这里只标记）。"""
        return self.done >= 9

    def upgrade_zone(self) -> Optional[Tuple[float, float]]:
        """按 3+3+3 组合后的高一级中枢区间 (ZD, ZG)（2007-07-31 答疑7、10）：前 9 段每 3 段看成一个高一级的走势，
        三个走势的重叠区间。三组都有重叠时才有（返回 None 表示还不够 9 段或三组没有共同重叠）。"""
        sw = [m for m in self.swings if not _is_open(m)][:9]
        if len(sw) < 9:
            return None
        groups = (sw[0:3], sw[3:6], sw[6:9])
        zd = max(min(m.low for m in g) for g in groups)
        zg = min(max(m.high for m in g) for g in groups)
        return (zd, zg) if zd <= zg else None

    @property
    def is_confirmed(self) -> bool:
        return self.status is PivotStatus.CONFIRMED

    @property
    def is_quasi(self) -> bool:
        """由笔构成的类中枢（L64、L66 答疑）。"""
        return self.source == 'stroke'

    @property
    def unit(self) -> str:
        """构成中枢的次级别走势叫什么：笔（类中枢）、线段（最低级别中枢），单图递归往上是走势（Step 6）。"""
        return {'stroke': '笔', 'segment': '线段'}.get(self.source, '走势')

    @property
    def name(self) -> str:
        return '类中枢' if self.is_quasi else ('%s中枢' % self.level if self.level else '中枢')

    # ------------------------------------------------------------------ 输出
    def view(self) -> 'PivotView':
        return PivotView(self, self.index, self.first, self.count, self.zg, self.zd, self.gg, self.dd, self.has_leave,
                         self.side, self.third, self.status, self.zone_confirmed, self.relation, self.upgraded,
                         self.start, self.end)

    def explain(self) -> str:
        ids = [getattr(m, 'index', self.first + k) for k, m in enumerate(self.swings)]
        s = '%s #%d（%s）：%s #%d–#%d，区间 [ZD, ZG] = [%s, %s]，震荡区间 [DD, GG] = [%s, %s]，震荡 %d 段（延伸 %d 段），%s' % (
            self.name, self.index, self.kind, self.unit, ids[0], ids[-1], _num(self.zd), _num(self.zg),
            _num(self.dd), _num(self.gg), self.count, self.count - 3, self.status.label)
        if self.shift:
            s += '；按结合律改组（L99 第5–6段、2007-05-21 答疑4）：原来从%s #%d 起的三段，改从转折点（%s #%d 的起点）起算，' \
                 '进入中枢的走势在转折点结束；中枢的结束、回试、与前后中枢的关系都不变' % (
                     self.unit, getattr(self.parts[0], 'index', self.first) - self.shift, self.unit,
                     getattr(self.parts[0], 'index', self.first))
        if self.upgraded:
            zone = self.upgrade_zone()
            s += '；已有 9 段，构成高一级别的中枢（L33）%s' % (
                '，3+3+3 区间 [%s, %s]' % (_num(zone[0]), _num(zone[1])) if zone else '')
        if self.has_leave:
            s += '；离开段 %s #%d（向%s）' % (self.unit, getattr(self.leave, 'index', self.stop - 1),
                                        '上' if self.side > 0 else '下')
        elif self.back_move is not None:
            s += '；第三段越出区间、第四段 %s #%d 没有回到中枢，中枢结束，不足 5 段不构成第三类买卖点（L61 第9段）%s' % (
                self.unit, getattr(self.back_move, 'index', self.back),
                _link_text('这一段', self.skip) if self.link else '')
        if self.third is not None:
            t = self.third
            s += '；%s%s %s（%s #%d 回%s的%s点，%s %s）' % (
                t.label, '候选' if t.is_candidate else '', _num(t.price), self.unit,
                getattr(self.back_move, 'index', t.back), '试' if t.kind > 0 else '抽', '低' if t.kind > 0 else '高',
                'ZG' if t.kind > 0 else 'ZD', _num(t.bound))
        if self.relation is not None:
            s += '；与前一个中枢：%s' % self.relation.label
        return s

    def pending(self) -> str:
        """当下还差什么才能结束、确认（一句话，给盯盘看的）。"""
        name = '%s #%d' % (self.name, self.index)
        if self.status is PivotStatus.CONFIRMED:
            return '%s 已确认，以后不会再变。' % name
        t = self.third
        if self.status is PivotStatus.ENDED:
            what = t.label if t is not None else '不足 5 段，没有第三类买卖点'
            if self.back_move is not None and self.back_move.is_confirmed:     # 只差结合律要看的段（PivotSpec.dep）
                d = self.dep_move
                return '%s 已结束（%s）。从哪一段起算（按结合律改组，L54 第7–9段）不能改变它与后一个中枢的关系' \
                       '（L20 中心定理二），%s。' % (name, what, '要等后一个中枢出现' if d is None else
                                                    '要等%s #%d 确认' % (self.unit, getattr(d, 'index', self.dep)))
            return '%s 已结束（%s），等回%s那一段确认后就不会再变。' % (
                name, what, '试' if (self.side or 1) > 0 else '抽')
        last = self.parts[-1]
        idx = getattr(last, 'index', self.stop - 1)
        if t is not None and t.is_candidate:
            buy = t.kind > 0
            return '回%s那一段（%s #%d）还在进行：%s %s %s %s %s，是%s候选；这一段结束、仍不回中枢才成立（L20 第9段）。' % (
                '试' if buy else '抽', self.unit, t.back, '低点' if buy else '高点', _num(t.price), '>' if buy else '<',
                'ZG' if buy else 'ZD', _num(t.bound), t.label)
        if self.left and not self.has_leave:
            return '形成中枢的第三段（%s #%d）自己越出了区间：下一段如果不回到中枢，中枢就结束，但不足 5 段，' \
                   '不构成第三类买卖点（L61 第9段）%s。' % (
                       self.unit, idx, _link_text('那一段', self.skip) if self.link else '')
        if self.left:
            up = self.side > 0
            return '%s #%d 的终点在区间之%s（%s离开中）：它结束后，下一段回%s不碰 [%s, %s] 就是%s（L20 第9段）。' % (
                self.unit, idx, '上' if up else '下', '正在' if _is_open(last) else '', '试' if up else '抽',
                _num(self.zd), _num(self.zg), '第三类买点' if up else '第三类卖点')
        return '%s 延伸中：%s #%d 还在区间 [%s, %s] 附近，已震荡 %d 段（L20 中心定理一）。' % (
            name, self.unit, idx, _num(self.zd), _num(self.zg), self.count)

    def to_dict(self) -> dict:
        t = self.third
        return {
            'index': self.index, 'source': self.source, 'level': self.level, 'kind': self.kind,
            'first': self.first, 'stop': self.stop, 'count': self.count,
            'zg': self.zg, 'zd': self.zd, 'gg': self.gg, 'g': self.g, 'd': self.d, 'dd': self.dd,
            'high': self.high, 'low': self.low, 'left': self.left, 'side': self.side,
            'start': self.start.raw_index, 'end': self.end.raw_index,
            'third': None if t is None else {'kind': t.kind, 'price': t.price, 'raw_index': t.point.raw_index,
                                             'status': t.status},
            'status': self.status.value, 'zone_confirmed': self.zone_confirmed,
            'relation': self.relation.value if self.relation else None, 'upgraded': self.upgraded, 'shift': self.shift,
            'created_at': self.created_at, 'ended_at': self.ended_at, 'confirmed_at': self.confirmed_at,
        }

    def __repr__(self) -> str:
        return '%s#%d[%s %s:%s ZD=%s ZG=%s n=%d %s%s]' % (
            '类中枢' if self.is_quasi else '中枢', self.index, self.kind, self.first, self.stop, _num(self.zd),
            _num(self.zg), self.count, self.status.value, (' ' + self.third.label) if self.third else '')


class PivotView(NamedTuple):
    """事件发生那一刻一个中枢的样子（不随以后的变化而变）；pivot 是那个活的 Pivot 对象。"""
    pivot: Pivot
    index: int
    first: int
    count: int
    zg: float
    zd: float
    gg: float
    dd: float
    left: bool                    # 有离开段（Pivot.has_leave）
    side: Optional[int]
    third: Optional[ThirdPoint]
    status: PivotStatus
    zone_confirmed: bool
    relation: Optional[PivotRelation]
    upgraded: bool
    start: object
    end: object


class PivotEvent(NamedTuple):
    """一次段的变化之后，中枢变了什么（各中枢都是当时的快照 PivotView）。

    formed          新成立的中枢
    removed         因为段的变化不再成立的中枢
    extended        延伸了（震荡段数增加）
    left            出现了离开段
    third           第三类买卖点有变化：出现候选、成立、确认
    ended           结束：回试那一段结束、没回到中枢（第三类买卖点成立）
    reopened        已结束的中枢又回到延伸中（回试被改动，回到了中枢）
    zone_confirmed  前三段都已确认，区间不会再变
    confirmed       已确认
    upgraded        延伸到 9 段（L33），按 3+3+3 构成高一级别的中枢（只标记）
    text            人读的说明（事件生成时写好）"""
    formed: Tuple[PivotView, ...] = ()
    removed: Tuple[PivotView, ...] = ()
    extended: Tuple[PivotView, ...] = ()
    left: Tuple[PivotView, ...] = ()
    third: Tuple[PivotView, ...] = ()
    ended: Tuple[PivotView, ...] = ()
    reopened: Tuple[PivotView, ...] = ()
    zone_confirmed: Tuple[PivotView, ...] = ()
    confirmed: Tuple[PivotView, ...] = ()
    upgraded: Tuple[PivotView, ...] = ()
    text: str = ''

    @property
    def changes(self) -> bool:
        return bool(self.formed or self.removed or self.extended or self.left or self.third or self.ended
                    or self.reopened or self.zone_confirmed or self.confirmed or self.upgraded)

    def explain(self) -> str:
        return self.text


class PivotUpdate(NamedTuple):
    """PivotDetector.update 的返回值。"""
    event: Optional[PivotEvent]


def _name(v: PivotView) -> str:
    return '%s #%d' % (v.pivot.name, v.index)


def _ids(v: PivotView, a: int, b: int) -> str:
    p = v.pivot
    return '、'.join('#%d' % getattr(m, 'index', p.first + k) for k, m in enumerate(p.parts[a:b], a))


def _event_text(ev: PivotEvent) -> str:
    parts = []
    for v in ev.removed:
        parts.append('%s 依据的%s变了，不再成立。' % (_name(v), v.pivot.unit))
    for v in ev.formed:
        p = v.pivot
        parts.append('%s %s 三段（%s）有重叠，%s 成立：区间 [ZD, ZG] = [max(三段低点), min(三段高点)] = [%s, %s]'
                     '（L18 第5段、L20 第6段）。' % (p.unit, _ids(v, 0, 3), p.kind, _name(v), _num(v.zd), _num(v.zg)))
        if p.regrouped:
            parts.append('它从前一个中枢的离开段开始：从回试那一段开始组合只有 4 段，构不成第三类买卖点，'
                         '按结合律往前组合一段（L61 第9段）。')
        if v.relation is not None and p.ref is not None:
            gg, dd = p.ref
            if v.relation is PivotRelation.UP:
                parts.append('与前一个中枢相比，后DD %s > 前GG %s，是上涨及其延续（L20 中心定理二）。' % (
                    _num(v.dd), _num(gg)))
            elif v.relation is PivotRelation.DOWN:
                parts.append('与前一个中枢相比，后GG %s < 前DD %s，是下跌及其延续（L20 中心定理二）。' % (
                    _num(v.gg), _num(dd)))
            else:
                parts.append('与前一个中枢的震荡区间有重叠（前 [DD, GG] = [%s, %s]，后 [%s, %s]），两者构成高一级别的'
                             '中枢（L20 中心定理二、级别延续定理二），Step 6 再组合。' % (
                                 _num(dd), _num(gg), _num(v.dd), _num(v.gg)))
    for v in ev.extended:
        if v in ev.formed:
            continue
        p = v.pivot
        parts.append('%s %s 与区间 [%s, %s] 有重叠，%s 延伸到 %d 段（L20 中心定理一）；区间仍由前三段决定'
                     '（2007-05-21 答疑），震荡区间 [DD, GG] = [%s, %s]。' % (
                         p.unit, _ids(v, v.count - 1, v.count), _num(v.zd), _num(v.zg), _name(v), v.count,
                         _num(v.dd), _num(v.gg)))
    for v in ev.left:
        p = v.pivot
        up = v.side > 0
        parts.append('%s %s 的终点在区间之%s，离开 %s；接下来看回%s回不回到中枢（L18 中枢定理三）。' % (
            p.unit, _ids(v, len(p.parts) - 1, len(p.parts)), '上' if up else '下', _name(v), '试' if up else '抽'))
    for v in ev.third:
        t = v.third
        if t is None:
            continue
        p = v.pivot
        buy = t.kind > 0
        back = '回%s%s #%d' % ('试' if buy else '抽', p.unit, getattr(p.back_move, 'index', t.back))
        cmp_ = '低点 %s > ZG %s' % (_num(t.price), _num(t.bound)) if buy else '高点 %s < ZD %s' % (
            _num(t.price), _num(t.bound))
        if t.is_candidate:
            parts.append('%s 还在进行，目前%s，没有回到中枢：%s候选，要等这一段结束才算（L20 第9段）。' % (
                back, cmp_, t.label))
        elif v in ev.ended:                                 # 回试刚结束（已确认时另有一句"已确认"）
            parts.append('%s 已结束，%s，没有回到中枢：%s（L20 第9段）；%s 结束（L18 中枢定理三）。' % (
                back, cmp_, t.label, _name(v)))
    for v in ev.ended:
        if v.third is None:
            p = v.pivot
            parts.append('%s 形成中枢的第三段越出了区间，第四段（%s #%d）没有回到中枢，中枢结束；离开的是形成中枢的段，'
                         '不足 5 段，不构成第三类买卖点（L61 第9段）%s。' % (
                             _name(v), p.unit, getattr(p.back_move, 'index', p.back),
                             ('；第四段、第五段是它和下一个中枢之间的连接（L54 第11段），第五段顺着越出的方向，是进入段，'
                              '下一个中枢从第六段起找（L23 答疑25）' if p.skip else
                              '；第四段是它和下一个中枢之间的连接，下一个中枢从第五段起找（L54 第11段）') if p.link else ''))
    for v in ev.reopened:
        parts.append('%s 的回试被改动，又碰到了中枢区间：中枢继续延伸。' % _name(v))
    for v in ev.upgraded:
        zone = v.pivot.upgrade_zone()
        parts.append('%s 已有 9 段（3 段 + 6 段延伸），按 L33 构成高一级别的中枢%s；这里只做标记，Step 6 再组合。' % (
            _name(v), '，按 3+3+3 组合后的区间为 [%s, %s]（2007-07-31 答疑）' % (_num(zone[0]), _num(zone[1]))
            if zone else ''))
    for v in ev.zone_confirmed:
        if v in ev.confirmed:
            continue
        parts.append('%s 的前三段都已确认：区间 [%s, %s] 不会再变。' % (_name(v), _num(v.zd), _num(v.zg)))
    for v in ev.confirmed:
        parts.append('%s 已确认：依据的%s（含回%s那一段）都已确认，以后不会再变。' % (
            _name(v), v.pivot.unit, '试' if (v.side or 1) > 0 else '抽'))
    return ''.join(parts)


# ============================================================================ 检测器
class PivotDetector(Stage):
    """中枢的增量检测（喂线段得到最低级别中枢；喂笔得到类中枢）。输出 pivots（= items）。

    update(moves, at)：段（或笔）变了之后调用（ChanAnalyzer 自动调用），返回 PivotUpdate(event)；
    process(moves)：一次性检测（与逐次 update 的最终结果相同）。
    增量：检测是 moves 上从左到右的确定过程，找到第一个变了的段，只保留完全依赖它之前各段的中枢，
    从最后一个保留的中枢之后（next_start）重新检测。counts['violations']：已确认的中枢被改动的次数（应当永远是 0）。"""
    name = 'pivot'

    def __init__(self, config=None, source: str = 'segment', level: str = ''):
        super().__init__(config)
        self.source = source
        self.level = level
        self.link = bool(getattr(self.config, 'pivot_link', True))
        self.skip = bool(getattr(self.config, 'pivot_skip_enter', True))
        self.assoc = bool(getattr(self.config, 'pivot_assoc', True))
        self._keys = []        # 每一段的 (起点, 终点, 高, 低, 进行中)
        self._specs = []       # type: List[PivotSpec]
        self._views = {}       # type: Dict[Pivot, PivotView]
        self._k0 = 0           # 序号小于它的中枢已确认
        self._at = -1
        self.counts = Counter()

    def reset(self) -> None:
        super().reset()
        self._keys, self._specs, self._views = [], [], {}
        self._k0 = 0
        self._at = -1
        self.counts = Counter()

    @property
    def pivots(self) -> List[Pivot]:
        return self._items

    @property
    def last(self) -> Optional[Pivot]:
        return self._items[-1] if self._items else None

    # ------------------------------------------------------------------ 主流程
    def update(self, moves: Sequence, at: int = -1) -> PivotUpdate:
        self._at = at
        old, n_old, n = self._keys, len(self._keys), len(moves)
        tail, k = [], n - 1                                 # 段只在尾部变：从后往前算到第一个没变的段为止
        while k >= 0:
            key = _key(moves[k])
            if k < n_old and _same(old[k], key):
                break
            tail.append(key)
            k -= 1
        changed = k + 1                                     # 第一个变了的段
        del old[changed:]
        old.extend(reversed(tail))
        P = self._items
        removed = []
        if changed < n_old or n != n_old or not self._specs:
            S = self._specs
            keep = len(S)                                   # 只依赖 changed 之前各段的中枢原样保留
            while keep and (S[keep - 1].back is None or max(S[keep - 1].back, S[keep - 1].dep) >= changed):
                keep -= 1
            start = next_start(S[keep - 1], self.link, self.skip, moves) if keep else 0
            specs = scan_pivots(moves, start, skip_enter=self.skip, link=self.link,
                                assoc=self.assoc, ref=S[keep - 1].first - S[keep - 1].shift if keep else 0,
                                prev=S[keep - 1] if keep else None, enter0=enters_first(self.config))
            i = keep
            for spec in specs:                                # 起点没变的中枢（改组前的起点没变也算），还是原来那个对象
                f = spec.first - spec.shift
                if i < len(P) and P[i].first - P[i].shift == f and P[i].found_move is moves[f]:
                    i += 1
                else:
                    break
            for p in P[i:]:
                if p.is_confirmed:
                    self.counts['violations'] += 1          # 不应发生：已确认的中枢被撤掉
                removed.append(self._views.pop(p, p.view()))
            del P[i:]
            self._k0 = min(self._k0, i)
            del S[keep:]
            S.extend(specs)
            for spec in S[len(P):]:
                P.append(Pivot(len(P), self.source, self.level, spec, moves, at))
        k0 = min(self._k0, len(P))                          # 已确认的中枢（总是前面一截）不会再变，不再检查
        for k in range(k0, len(P)):
            P[k].set_spec(self._specs[k], moves)
            self._refresh(P[k], moves, P[k - 1] if k else None)
        ev = self._event(removed, k0)
        while k0 < len(P) and P[k0].is_confirmed:
            k0 += 1
        self._k0 = k0
        return PivotUpdate(ev)

    def process(self, moves: Sequence, at: int = -1) -> List[Pivot]:
        self.reset()
        self.update(moves, at)
        return self._items

    def _refresh(self, p: Pivot, moves: Sequence, prev: Optional[Pivot]) -> None:
        """由各段的确认程度推出中枢的状态和第三类买卖点。"""
        at = self._at
        back = p.back_move
        if back is None or _is_open(back):
            status = PivotStatus.EXTENDING
        elif back.is_confirmed and (p.dep < 0 or (p.dep < len(moves) and moves[p.dep].is_confirmed)):
            status = PivotStatus.CONFIRMED                  # 按结合律怎么改组要看的段（PivotSpec.dep）也都已确认
        else:
            status = PivotStatus.ENDED
        k = max(p.first + 2, p.dep)                         # 前三段（结合律要看的段）都已确认，区间就不会再变；
        if not self.link and prev is not None and p.first <= prev.back <= p.first + 1:
            k = prev.back + 3                               # 紧接着前一个中枢的，还要等是否重新组合（L61）定下来
        p.zone_confirmed = k < len(moves) and bool(moves[k].is_confirmed)
        p.third = None
        if back is not None and p.has_leave:              # 至少 5 段：前三段成中枢、第四段离开、第五段回试（L61）
            buy = p.side > 0
            st = 'candidate' if _is_open(back) else ('confirmed' if back.is_confirmed else 'ended')
            p.third = ThirdPoint(1 if buy else -1, back.low if buy else back.high,
                                 _low_point(back) if buy else _high_point(back), p.back, st, p.zg if buy else p.zd)
        if status is PivotStatus.EXTENDING:
            p.ended_at = None
        elif p.ended_at is None:
            p.ended_at = at
        if status is PivotStatus.CONFIRMED and p.confirmed_at is None:
            p.confirmed_at = at
        if p.upgraded:
            if p.upgraded_at is None:
                p.upgraded_at = at
        else:
            p.upgraded_at = None
        p.relation = relation_of(prev, p) if prev is not None else None
        p.ref = (prev.gg, prev.dd) if prev is not None else None
        p.regrouped = prev is not None and p.first == prev.back - 1
        p.link = self.link
        p.skip = self.skip
        p.status = status

    def _event(self, removed: list, k0: int = 0) -> PivotEvent:
        formed, extended, left, third, ended, reopened, zconf, conf, upg = ([] for _ in range(9))
        for p in self._items[k0:]:
            v = p.view()
            o = self._views.get(p)
            if o is not None and o == v:
                continue
            self._views[p] = v
            if o is None:
                formed.append(v)
                if v.left:
                    left.append(v)
                if v.third is not None:
                    third.append(v)
                if v.status is not PivotStatus.EXTENDING:
                    ended.append(v)
                if v.zone_confirmed:
                    zconf.append(v)
                if v.status is PivotStatus.CONFIRMED:
                    conf.append(v)
                if v.upgraded:
                    upg.append(v)
                continue
            if v.count > o.count:
                extended.append(v)
            if v.left and not o.left:
                left.append(v)
            if v.third is not None and (o.third is None or o.third.status != v.third.status
                                        or o.third.price != v.third.price):
                third.append(v)
            if o.status is PivotStatus.EXTENDING and v.status is not PivotStatus.EXTENDING:
                ended.append(v)
            if o.status is not PivotStatus.EXTENDING and v.status is PivotStatus.EXTENDING:
                reopened.append(v)
            if v.zone_confirmed and not o.zone_confirmed:
                zconf.append(v)
            if v.status is PivotStatus.CONFIRMED and o.status is not PivotStatus.CONFIRMED:
                conf.append(v)
            if v.upgraded and not o.upgraded:
                upg.append(v)
        ev = PivotEvent(tuple(formed), tuple(removed), tuple(extended), tuple(left), tuple(third), tuple(ended),
                        tuple(reopened), tuple(zconf), tuple(conf), tuple(upg))
        return ev._replace(text=_event_text(ev))


def _key(m) -> tuple:
    units = getattr(m, 'units', None)
    return (m.start, m.end, m.high, m.low, _is_open(m), bool(getattr(m, 'sub', False)),     # sub：见 _grow
            bool(getattr(m, 'split', False)), units[-1] if units else None)                 # split、units：_lower_pivot


def _same(a, b) -> bool:
    return (a[0] is b[0] and a[1] is b[1] and a[2] == b[2] and a[3] == b[3] and a[4] == b[4] and a[5] == b[5]
            and a[6] == b[6] and a[7] is b[7])


def find_pivots(moves: Sequence, config=None, source: str = 'segment', level: str = '') -> List[Pivot]:
    """便捷函数：在一串走势（线段、笔）上检测中枢。"""
    return PivotDetector(config, source, level).process(moves)
