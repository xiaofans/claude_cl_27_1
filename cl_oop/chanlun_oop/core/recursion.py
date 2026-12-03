# -*- coding: utf-8 -*-
"""
Step 9：从最小级别的线段递归出各级别（L35 第4段、L63 第5段、L84 第21–24段、2007-07-11 答疑7、L33 第2段、L54 第18–19段）。

原文的路线只有一条：选定一个最基本的图（显微镜），只在它上面画分型、笔、线段；线段构成这个图的级别的中枢和走势类型，
再往上全靠中枢和走势类型的递归定义，不再画别的周期的线段。

    L63 第5段："我们把1分钟图作为最基本的图，那么就可以开始定义上一课程说的分型、笔、线段等等。有了线段，就可以定义
    1分钟的中枢，然后就是1分钟的走势类型，然后按照递归的方法，可以逐步定义5分钟、30分钟、日、周、月、季度、年的中枢和
    走势类型。"
    L35 第4段："三个最低级别走势类型之间，如果发生重叠关系……那么就形成了高一级别的缠中说禅中枢……这个过程可以逐级上推"；
    "不大严格地说，三个连续1分钟走势类型的重叠构成5分钟的中枢"。
    2007-07-11 答疑7："笔、段都是针对最低级别说的，有了最低级别，按中枢和走势类型的递归定义，后面的级别就可以严格推出来了。"
    L84 第21–24段：f1(a0)=a1 规定最低级别怎么构造；f2(an)=an+1 是中枢的递推，"自始至终没变"。

这个模块做 f2 的一步：本级别的走势类型 → 上一级的次级别走势（LevelMove）。上一级的中枢、走势类型、背驰、买卖点再用
Step 5–8 的同一套组件（它们只认 Move 接口，core/move.py），所以递归不需要别的代码。

一、本级别的走势类型 → 上一级的次级别走势（2026-11-24 改为按中枢划分，level_pieces）
    原则：上一级拿来构成中枢的每一段，都必须是一个本级别的走势类型——至少含一个本级别中枢（L18 第9段 技术分析基本原理二：
    任何级别任何完成的走势类型，必然包含一个以上的中枢；第6–7段：一个是盘整，两个以上依次同向是趋势），也不能含更大
    级别的中枢（L43 第11段 走势类型分解原则）。凑不成本级别走势类型的零头是次级别以下的连接，不算一段走势。
    先保证中枢的确立，在这前提下才谈连接点的形态（L99 第6段）。
    · 单位：不在中枢组里的走势类型（L43 第13段）。不把首尾同向的相邻两段合并——会把两个扩张的中枢（或 9 段的震荡）并进
      一段；分界点也不出 Step 6 找分界点的范围（前一个中枢的第三段结束到后一个中枢开始），出了就切开中枢（2026-11-24
      之前的做法：6 只股票和 603228.SH 的 1 分钟→5 分钟，505 个 1 分钟中枢被切开 115 个，41 段含更大级别的中枢，42 段只有
      一两段线段的零头被当成一段走势）。
    · 连接尽量少（2026-11-26）：相邻两块（中枢组整个一块，其余每段走势类型一块）的分界点在这个范围里挑，让连接最少
      （level_pieces）。Step 6 取的是范围里的极值；挪到别处只换一种组合（结合律，2007-05-21 答疑4），中枢都不拆开，所以
      只为少一段连接才挪：所有块合起来（2026-11-29 起一次动态规划）依次比较不合规的段（倒挂、首尾同为顶底拆不开、含了
      走势类型不能含的——整个 9 段震荡，或者两个依次同向的中枢方向却相反，_overreach，2026-11-28）、中枢组少了的组、
      连接、拆开的趋势（2026-11-30）、挪动、藏起来的极值。例如盘整 A 之后首尾都是底的盘整 B，原本只能拆出一段连接；把
      A、B 的分界点挪到 B 的起涨点，A 首尾同为顶、在中间的低点拆成两段走势。挪到趋势的起点另一侧（上涨从顶出发）、上涨
      又终于底就不行：会把上涨和其后的下跌并成一段（603052.SH 2026-03～07 的 60.87→44.38）；终于顶（首尾同为顶）时
      见下面"首尾同为顶"一条。
    · 中枢组（Step 6 规则 5：相邻、彼此扩张的盘整，或一个已有 9 段中枢的盘整）整个按中枢分组（2026-11-25，_partition）。
      它是高一级的中枢（L20 走势级别延续定理二；L33 第2段：6 段的延伸加上形成中枢本身的 3 段，就构成更大级别的中枢），
      不是一个本级别走势类型，要分成几个本级别走势类型，而且不受原来各段盘整之间分界点的限制：L54 第18段、第20段对同一段
      走势给了两种括弧，起点差两段；第11段括注：几个括弧构成高一级中枢时，括弧之间不要求次级别的连接。
      分法：首尾相接的一串组，每组 3/5/7 段（进入+中枢+离开）、恰好一个本级别中枢（_one_pivot：三段以上重叠的次级别走势，
      不含连接段；一组从 Step 5 的连接段开始时，像 Step 5 那样跳过它再数也行，L54 第13–16段两种分解）、不倒挂；凑不进组的
      单段只在两头，是连接。组里每个不到 9 段的中枢都要在某一组里成立——它自己的前三段，
      或者与它相差不超过两段、三段重叠出的区间与它完全相同的另一种组合（_anchors：同一个中枢按结合律换个组合，L99 第5–6段），
      或者它的第一段、第二段终点是转折点（从前一个中枢以来的新极值，其后三段重叠、没越过它）时从转折点起的三段（L99 第5段
      "整个的划分就可以变成a+b+c+d+e+（f+g+h）"，区间可以不同，2026-11-28；Step 5 只在结论都不变时才这样改组）；
      一组里不能有两个中枢（含两个扩张的中枢就含了高一级的中枢，L43 第11段）。9 段中枢的震荡按中枢拆组（L33 第2段"每3段
      构成一个5分钟的中枢"；L54 第19段"三个小括弧里的1分钟中枢重叠构成了大括弧里的5分钟高一级别中枢"）。
      挑法依次：够三组（三组相连才构成上一级的中枢）；连接最少；转折点尽量是真正的高低点（各组段内越出首尾的部分占振幅的
      比例之和最小，_hidden：2007-05-21 答疑4 连接点都是高、低点，L54 第19段括弧里的高低点就是端点）；组数最多；长组最少；
      第一个中枢的第一段是一个分组点。
      范围：组里第一段盘整的起点到最后一段的终点（两头可以在 Step 6 的范围里挪，见上一条）；最后一个中枢已有 9 段、震荡
      越过了 Step 6 的终点时（只有前三段决定区间，
      后面都是震荡，2007-05-21 答疑4 的追问），延到震荡结束之后、下一个走势类型第一个中枢开始之前，与原终点同为顶（底）
      的极值处（_group_end）。最后一个中枢组（当下还在走）分到 Step 6 的终点，最后一个中枢的震荡越过它时到震荡结束；最后
      一个中枢已有 9 段时只分到震荡结束，其后的离开另算（不耽误上一级中枢的成立）。
      之前一段盘整一段盘整往上拼，只有 9 段中枢的那段盘整自己拆组：扩张里的分界点卡在原来的走势类型之间，一段倒挂了几分钱
      的盘整就会拆出连接（603228.SH 2026-04 的 57.90→53.27）。
    · 连接（sub）：中枢组分组两头剩下的单段（L54 第18段 g0g5 = g0d1+{…}：g0d1 在括弧外，第5段说它是"1分钟以下级别"的
      线段，不是 1 分钟走势），以及下面偶数段拆出来的、没有中枢的那一段。不算一段走势，不参与构成上一级的中枢（中枢是至少
      三个连续次级别走势类型的重叠，L18 第5段），在上一级里属于某个走势类型的内部（L18 第16段 中枢定理一、第19段 中枢
      定理二，L37 第4段"b段可以小于次级别"）。图上画点线。
    · 首尾同为顶（或同为底）的走势类型（偶数段下一级走势，例如"上涨+盘整+下跌"中间那段盘整从顶到顶）：在与起点反向的极值
      处拆成两段，中枢的前三段不拆开；含中枢的一段是走势，另一段——返回或离开中枢的那段——没有中枢就是连接（L18 第19段
      中枢定理二：在盘整中，离开、返回中枢的走势类型必然是次级别以下的）。于是每一段都是奇数段下一级走势，首尾一底一顶，
      上一级一上一下交替。趋势（两个以上依次同向的中枢）这样拆，拆下的一段在第一个中枢之前（或最后一个之后），没有中枢
      就是连接；不拆就要留这段连接时，可以在两个中枢之间、整段真正的极值处拆（2026-11-30，条件见 _split_even）：例如
      上涨从顶出发，第一个中枢是在之前那段下跌途中形成的，跌到整段的最低点才止，这一截是下跌的尾巴（与 Step 6 规则 3c
      对称），在最低点拆开，两段各有中枢，都是走势（600410.SH 2024-05→08 的 4.87→3.43→9.55）。
    · 不倒挂（2026-11-25）：每一段（走势或连接）从底出发就终于更高的顶，从顶出发就终于更低的底——连接点是高、低点
      （2007-05-21 答疑4），相邻的次级别走势在高、低点处相接（L20 第6段 a1=b1、b2=c2；L54 第19段把括弧里的走势当线段，
      高低点就是端点）。偶数段拆两段时，两段都不倒挂优先；中枢组分组不用倒挂的组；终点被其后的趋势定死、仍然倒挂
      的奇数段（Step 6 规则 6 已经尽量避免），在中枢前三段之外、与起点反向和同向的极值处拆成三段（不倒挂优先，其次
      含中枢的段多，其次更极端）。之前把"逐级抬高的盘整从顶走到更高的底"当成允许的情形，上一级就会出现上升接上升。
      数据开头的第一段走势类型（数据从半截开始，起点不一定是它方向上的极值）实在拆不出不倒挂的段时，上一级从它之后开始。
    · 划分起点是选定的转折点时（pivot.enters_first，2026-11-30），起点出发的第一段是进入段（L23 答疑25：低部回拉的第一段；
      L54 第13–20段的每一种分解都是 g0d1 +（…））：Step 5 的中枢已经从第二段找起；分组时起点那一组按 Step 5 的找法数中枢
      （_start_pivots，方向要对），进入段放在第一组里（可以是几段，首尾是它的高低点时组长上限放宽），或者起点出发的第一段
      留在括弧外（L54 第18段 g0d1），这段不按连接算（_lead）；两种都分不成一串才照常（_partition）。
    · 方向按首尾的顶底（LevelMove.direction：从底出发向上）；不倒挂以后，与按首尾价格算的方向一致。
    · 最后一段走势类型之后：到与它的终点反向的极值为止，是进行中的那一段（有中枢是走势，没有是连接）。
    · 极值：不在中枢组里的走势类型，分界点用 Step 6 的，它已经在不切开中枢的范围里取了极值，只为少一段连接才挪；够不着
      的极值——落在某个中枢的前三段里，或者在走势自己的进入段、离开段里——留在走势里面。中枢组里按上面的挑法，转折点尽量
      落在高低点上。
    · 分解用的中枢（2026-11-30，Step 6 的 _plan，core/trend.py 模块说明 3.d）：中枢的第一段或第二段终点是转折点时，
      可以从转折点起换一种组合（L99 第5段），改组的三段撞上后一个扩张的中枢、后者只是它的延伸时，两者当成一个中枢。
      上面的分组、分界范围、连接、"中枢都在某一组里成立"都按分解用的中枢（_dp）：合成的那个在分组里是一个中枢，一组里
      不能既有改组的三段、又有被它吸收的那个（_block_pivots）；Step 6 把分界点放在后一个中枢的转折点上时，不放在那里
      时的分界点也是 Step 6 认可的，挑分法时都不算挪动（_plain_end），由连接、藏起来的极值来挑。
二、当下性
    · 最后一段是进行中的（'open'）；其余的，它所在的这一块的两个分界点都定了才确认，否则是已结束（'ended'）。各块的分界点
      一起挑（2026-11-29）：最后一段走势类型已确认的那几块（它之后的三个中枢都已确认，Step 6 第4.2节），组成、范围、各种
      起止的分法都不会再变；从其中最后一块的各个可能终点往回追，都经过同一个分界点，那个分界点就定了——以后怎么走都不会
      再改它（level_pieces）。走势类型的确认是前缀式的，所以已确认的总是前面一截。
    · 实体：起点没变的走势还是原来那个对象，原地更新（Step 5 的中枢检测靠对象同一性判断"段没变"）。
    · 增量 = 批量：update 从已确认的各段之后接着算（它们所属的走势类型、中枢组都不会再变；分组用到的每一组的判断、一截
      都已确认的分法，记下来复用），结果与从头计算相同（LevelMoveBuilder.verify 逐次核对）。
三、各级的名字
    以 1 分钟图为显微镜：线段构成 1 分钟中枢；三个 1 分钟走势类型的重叠构成 5 分钟中枢；再往上 30 分钟、日、周、月、季、年
    （L33 第3段；"名字可以随便取"，只是递归层次的简称，不等于该周期的K线——LADDER）。
    比较力度用该级别名字对应周期的 MACD（L63 第6段："日线的背驰，其实在1分钟图上也可以看出来，只不过是需要把所有相应
    对比段的MACD都加起来……因此就可以看日线图的MACD"；2026-11-01 确认）：1 分钟级别看 1 分钟、5 分钟级别看 5 分钟……
    都在 1 分钟K线上按交易时段分组计算（MacdCalculator.period），序号都是 1 分钟K线的序号。
"""
from collections import Counter
from typing import List, NamedTuple, Optional, Sequence, Tuple

from .enums import Direction
from .pivot import PivotRelation, _is_open, enters_first, scan_pivots
from .stage import Stage
from .trend import LADDER, LevelMove, TrendKind, _point, _turn_starts, next_level

GROUP = 3       # 一组至少三段次级别走势重叠，构成一个本级别中枢（L33 第2段、L54 第19段）
GROUP_MAX = 7   # 中枢组分出的一组最多几段：进入 + 三段中枢 + 离开，再加一段延伸

LEVEL_PERIOD = {'1分钟': '1min', '5分钟': '5min', '15分钟': '15min', '30分钟': '30min', '60分钟': '60min',
                '日线': 'D', '周线': 'W', '月线': 'M'}
"""级别的名字 → 比较力度用的 MACD 周期（L63 第6段；季线、年线没有对应的K线分组，不支持）。"""

ALIASES = {'1min': '1分钟', '5min': '5分钟', '15min': '15分钟', '30min': '30分钟', '60min': '60分钟', 'D': '日线',
           'W': '周线', 'M': '月线'}
"""周期写法 → 级别名字（策略里写 '5min' 也认，指的是 5 分钟级别，不是 5 分钟K线图）。"""


def ladder_from(label: str, depth: int) -> Tuple[str, ...]:
    """从 label 起往上 depth 级的名字（L33：1分钟、5分钟、30分钟、日、周、月、季、年）。"""
    out = [label]
    while len(out) < depth:
        out.append(next_level(out[-1]))
    return tuple(out)


# ============================================================================ 按中枢划分（纯函数）
class Piece(NamedTuple):
    """上一级的一段：下一级走势 lower[a:b]（端点 a → 端点 b）。
    kind   'move' 本级别走势类型（至少含一个本级别中枢）；'link' 次级别以下的连接（不算一段走势）
    unit   它属于第几段走势类型（Step 6 的 trend_types 序号）；中枢组整个重新分组出来的各段记在组的最后一段走势类型上
    group  中枢组（扩张的盘整，或 9 段中枢）按中枢分出来的
    cu     第 cu 段走势类型确认了，这一段才确认（它的两个端点都定下来了）；None：还不能确认"""
    a: int
    b: int
    kind: str
    unit: int
    group: bool
    cu: Optional[int] = None


def _dp(t) -> list:
    """一段走势类型的分解用中枢（Step 6 的 _plan，2026-11-30）：多数就是它的中枢；从转折点起换组合后与后一个扩张的中枢
    合并的，是一个（L99 第5段、L20 走势级别延续定理二）。没有 dpivots 的（构造的数据）就是 pivots。"""
    d = getattr(t, 'dpivots', None)
    return list(d) if d is not None else list(t.pivots)


def _is_top(lower: Sequence, k: int) -> bool:
    """下一级走势的第 k 个端点是不是顶：从它出发的那段向下（最后一个端点看最后一段是不是向上）。用走势自己的方向——线段
    按价格，上一级的走势按首尾的顶底（LevelMove.direction）——所以与端点的分型一致。"""
    if k < len(lower):
        return lower[k].direction is Direction.DOWN
    return lower[-1].direction is Direction.UP


def _overlap3(lower: Sequence, i: int) -> bool:
    """lower[i:i+3] 三段重叠（都是完成的、都不是连接段）：一个本级别中枢（L18 第5段）。"""
    a = lower[i:i + 3]
    if len(a) < 3 or any(getattr(m, 'sub', False) or _is_open(m) for m in a):
        return False
    return max(m.low for m in a) <= min(m.high for m in a)


def _start_pivots(lower: Sequence, b: int) -> list:
    """从划分起点起的 lower[:b] 按 Step 5 的找法找到的中枢：起点出发的第一段是进入段，三段没有重叠就往后挪两段（方向要对，
    L23 答疑25；pivot.enters_first）。"""
    return scan_pivots(lower[:b], 0, completed=True, regroup=False, skip_enter=True, link=True, assoc=False, enter0=True)


def _has_pivot(lower: Sequence, a: int, b: int, e0: bool = False) -> bool:
    """lower[a:b] 里有没有三段连续重叠的次级别走势（单独看，有没有一个本级别中枢）。
    e0：划分起点是选定的转折点（pivot.enters_first），从起点起的一截（a == 0）按 Step 5 的找法：起点出发的第一段是进入段，
    低部回拉里上下上的重叠不是中枢（L23 答疑25）。"""
    if e0 and a == 0:
        return bool(_start_pivots(lower, b))
    return any(_overlap3(lower, i) for i in range(a, b - 2))


def _one_pivot(lower: Sequence, a: int, b: int, conn: bool = False, e0: bool = False) -> bool:
    """lower[a:b] 单独看恰好是一个本级别中枢的盘整：按 Step 5 的找法（两个中枢之间必须有连接，L54 第11段）只找到一个。
    3–7 段里放不下 9 段的震荡，所以也不会含更大级别的中枢。
    conn：lower[a] 是 Step 5 某个中枢与下一个中枢之间的连接段（_conns）。从它数起，是把"离开 + 回试 + 继续"当成一个括弧
    （L54 第13段第一种分解）；Step 5 自己是跳过连接段、从回试那一段找下一个中枢（第14段第二种分解，第11段），Step 6 的
    走势类型也按这个分。两种"哪一种都可以"（第16段），有一种读法恰好一个中枢，这一组就成立（2026-11-26）。
    e0：划分起点是选定的转折点时，从起点起的那一组按 Step 5 的找法数（_start_pivots：进入段不算、方向要对，L23 答疑25）。
    别的组照旧逐段找：几个括弧构成高一级中枢时，括弧本身就是三段重叠，不论上下上还是下上下（L54 第18–20段）——没有离开
    段的中枢之后也照旧从第五段找（顺着越出方向的第五段是不是进入段，是 Step 5 按方向定的，pivot.next_start）。"""
    def count(i: int) -> int:
        if e0 and i == 0:
            return len(_start_pivots(lower, b))
        return len(scan_pivots(lower[i:b], 0, completed=True, regroup=False, skip_enter=False, link=True, assoc=False))
    return count(a) == 1 or (conn and b - a > GROUP and count(a + 1) == 1)


def _hidden(lower: Sequence, a: int, b: int) -> int:
    """lower[a:b] 当一段看，段内最高、最低越出首尾端点的部分占这段振幅的比例（百万分之几，整数便于精确比较）：0 就是首尾
    正好是这段的高、低点（2007-05-21 答疑4：连接点都是高、低点；L54 第19段：括弧里的走势当线段，高低点就是端点）。"""
    pa, pb = _point(lower, a).price, _point(lower, b).price
    hi = max(m.high for m in lower[a:b])
    lo = min(m.low for m in lower[a:b])
    rng = hi - lo
    if rng <= 0:
        return 0
    return int(round(1e6 * (max(0.0, hi - max(pa, pb)) + max(0.0, min(pa, pb) - lo)) / rng))


def _lead(pcs: Sequence, e0: bool, s: int) -> int:
    """划分起点是选定的转折点（e0）、这一串从起点开始（s == 0）、开头恰好一段连接、紧接着是走势时，这段连接就是起点出发的
    第一段（L54 第18段 g0g5 = g0d1+{…}：进入段 g0d1 在括弧外），返回 1：挑分法时不按连接算，排在藏起来的极值之后；否则 0。"""
    if not (e0 and s == 0) or len(pcs) < 2 or pcs[0][:2] != (0, 1) or pcs[0][2] != 'link' or pcs[1][2] != 'move':
        return 0
    return 1


def _bracket(lower: Sequence, j: int, L: int, memo: Optional[dict], conn: bool = False,
             e0: bool = False) -> Tuple[bool, int]:
    """lower[j:j+L] 能不能做一组（恰好一个本级别中枢、不倒挂），以及它藏起来的极值（_hidden）。conn、e0 见 _one_pivot。
    memo：这一组的最后一段已确认时记下结果（已确认的走势不会再变，序号也不变），下次直接用。"""
    k = j + L
    key = (j, L, conn, e0 and j == 0)
    if memo is not None:
        hit = memo.get(key)
        if hit is not None and hit[0] is lower[j] and hit[1] is lower[k - 1]:
            return hit[2]
    v = (not _inverted(lower, j, k) and _one_pivot(lower, j, k, conn, e0), _hidden(lower, j, k))
    if memo is not None and getattr(lower[k - 1], 'is_confirmed', False):
        memo[key] = (lower[j], lower[k - 1], v)
    return v


def _zone3(lower: Sequence, i: int, memo: Optional[dict] = None) -> Optional[Tuple[float, float]]:
    """lower[i:i+3] 三段的重叠区间（都是完成的、都不是连接段）；不重叠为 None。memo：三段都已确认的记下来。"""
    if memo is not None:
        hit = memo.get(('z3', i))
        if hit is not None and hit[0] is lower[i] and hit[1] is lower[i + 2]:
            return hit[2]
    a = lower[i:i + 3]
    if len(a) < 3 or any(getattr(m, 'sub', False) or _is_open(m) for m in a):
        return None
    lo, hi = max(m.low for m in a), min(m.high for m in a)
    v = (lo, hi) if lo <= hi else None
    if memo is not None and getattr(a[2], 'is_confirmed', False):
        memo[('z3', i)] = (a[0], a[2], v)
    return v


def _turn_regroups(lower: Sequence, p, s: int, e: int, memo: Optional[dict] = None, ref: int = 0) -> List[int]:
    """中枢 p 从转折点起换一种组合（L99 第5段，2026-11-28）：p 的第一段或第二段的终点，是从 ref（前一个中枢改组前的第一段，
    同 Step 5 的 _associate）起顺着那一段方向的严格新极值（同价不算，也是那一段自己的极值）——走势还在往那个方向走，这一两段
    还是进入中枢的走势；从它起的三段都已完成、有重叠、都没越过它（它是转折点）："a+b+c+d+e+f 后又有 g\\h，f\\g\\h 构成
    1 分钟中枢，那么整个的划分就可以变成 a+b+c+d+e+（f+g+h），这样，原来的线段类上涨就可以保持了"。
    返回这样的三段的第一段的序号（在 [s, e) 里；转折点就是 s 也行——这一组从转折点开始，2026-11-30）。区间可以与 p 不同：
    Step 5 的中枢只在结论（结束、离开段、第三类买卖点、下一个中枢从哪里找）都不变时才这样改组（core/pivot.py 的
    _associate），分组只要求每一组都是一个本级别走势类型，这里的中枢照样成立（第 6 段：先保证中枢的确立，在这前提下按
    结合律让连接中枢的走势保持最完美的形态）。判断同 Step 6（core/trend.py 的 _turn_starts）。"""
    return [j for j in _turn_starts(lower, p, ref) if s <= j and j + GROUP <= e]


def _conn_regroups(lower: Sequence, p, q, s: int, e: int, memo: Optional[dict] = None) -> List[int]:
    """中枢 p 从它前面的连接段起组合（L54 第11段括注，2026-11-29）。两个同级别中枢之间必须有次级别的走势连接（第11段），
    Step 5 因此从连接段之后找下一个中枢（next_start）；括注又说，三个次级别走势扩展成高一级中枢的情况与此不同，"允许
    三个括弧相加而之间没有次级别"。这里只认最确定的一种：从 q 的连接段（_conns：离开段；没有离开段时连接是第四、第五
    两段，取紧挨着 p 的那一段）起的三段下一级走势，本来就是下一级同一个中枢组按中枢分出的组（LevelMove.split，所属的
    走势类型相同）——下一级已经按 L33 第2段、L54 第19段把它们分成相连、重叠、构成这一级中枢的三组，在这一级把第一组当
    连接，与下一级的分法矛盾。条件：p 与 q 扩张（合起来是高一级的中枢），q 的连接段紧挨着 p 的第一段，这三段都已完成、
    有重叠，区间与 q 的不相交（是另一个中枢，不是 q 的延伸）。这三段也算 p 成立的一处，区间可以与 p 不同；返回
    [连接段的序号]（在 [s, e) 里），不是这样的返回 []。
    最低一级（线段）没有下一级的分组，不这样换：任意三段重叠就从连接段起组合，连接是少了，转折点却常常藏进组里
    （603052.SH 2024-02 的 11.40 藏进 14.10→15.44）。Step 5 的中枢不改，分组的挑法照旧。"""
    if q is None or getattr(p, 'relation', None) is not PivotRelation.EXPAND or getattr(q, 'back', None) is None:
        return []
    c = q.stop - 1 if getattr(q, 'has_leave', False) else q.back
    if not getattr(q, 'has_leave', False) and q.back + 2 == p.first:
        c = q.back + 1                             # 连接是第四、第五两段（2026-11-30）：紧挨着 p 的是第五段
    if c + 1 != p.first or c < s or c + GROUP > e or c + GROUP > len(lower):
        return []
    three = lower[c:c + GROUP]
    units = [getattr(m, 'units', None) for m in three]
    if not all(getattr(m, 'split', False) and u for m, u in zip(three, units)) or \
            not (units[0][-1] is units[1][-1] is units[2][-1]):
        return []                                  # 不是下一级同一个中枢组分出的三组
    z = _zone3(lower, c, memo)
    if z is None or not (z[0] > q.zg or z[1] < q.zd):
        return []
    return [c]


def _pivot_prevs(T: Sequence, u: int, b: int) -> dict:
    """T[u..b] 里各中枢（分解用的，_dp）的前一个中枢（可以在 T[u] 之前；数据里第一个中枢是 None）：{id(中枢): 中枢}。"""
    prev = None
    for k in range(u - 1, -1, -1):
        if _dp(T[k]):
            prev = _dp(T[k])[-1]
            break
    out = {}
    for k in range(u, b + 1):
        for q in _dp(T[k]):
            out[id(q)] = prev
            prev = q
    return out


def _pivot_refs(T: Sequence, u: int, b: int) -> dict:
    """T[u..b] 里各中枢（分解用的，_dp）按 L99 第5段改组时，新极值从哪一段算起：前一个中枢（可以在 T[u] 之前）改组前的
    第一段；数据里第一个中枢是 0。{id(中枢): 段序号}。同 Step 6 的 _plan。"""
    prev = None
    for k in range(u - 1, -1, -1):
        if _dp(T[k]):
            prev = _dp(T[k])[-1]
            break
    out = {}
    for k in range(u, b + 1):
        for q in _dp(T[k]):
            out[id(q)] = prev.first - getattr(prev, 'shift', 0) if prev is not None else 0
            prev = q
    return out


def _anchors(lower: Sequence, s: int, e: int, pivots: Sequence, memo: Optional[dict] = None,
             refs: Optional[dict] = None, prevs: Optional[dict] = None, e0: bool = False) -> List[List[int]]:
    """组里每个不到 9 段的本级别中枢（Step 5 的，图上画的那些）可以在哪几处成立：它自己的前三段；与它的第一段相差不超过
    两段、三段重叠出的区间与它完全相同的地方——同一个中枢按结合律换一种组合（L54 第18–20段同一段走势的两种分解、
    L99 第5–6段）；它的第一段或第二段终点是转折点时，从转折点起的三段（_turn_regroups，L99 第5段，区间可以不同，
    2026-11-28；refs 给出各中枢的新极值从哪一段算起，不给就不这样换）；与前一个中枢扩张、前面的连接段紧挨着它时，从连接段
    起的三段（_conn_regroups，L54 第11段括注，区间可以不同，2026-11-29；prevs 给出各中枢的前一个中枢，不给就不这样换）。
    每个中枢都要有一处整个落在某一组里：先保证中枢的确立（L99 第6段）。e0：划分起点出发的第一段是进入段，不在其中。"""
    out = []
    for p in pivots:
        z = (getattr(p, 'zd', None), getattr(p, 'zg', None))
        a = [i for i in range(max(s, p.first - 2, int(e0)), min(e - GROUP, p.first + 2) + 1)
             if i == p.first or (z[0] is not None and _zone3(lower, i, memo) == z)]
        if refs is not None and id(p) in refs:
            a += _turn_regroups(lower, p, s, e, memo, refs[id(p)])
        if prevs is not None and id(p) in prevs:
            a += _conn_regroups(lower, p, prevs[id(p)], s, e, memo)
        out.append(sorted(set(a)))
    return out


def _partition(lower: Sequence, s: int, e: int, first: int, anchors: Sequence[Sequence[int]] = (),
               memo: Optional[dict] = None, cores: Sequence[Sequence[int]] = (),
               conns: frozenset = frozenset(), e0: bool = False) -> Optional[list]:
    """中枢组（扩张的盘整，或 9 段中枢）的 [s, e) 整个按中枢分组：中间一串相连的组，每组 3/5/7 段、恰好一个本级别中枢
    （_one_pivot）、不倒挂；两头凑不进组的单段是连接。返回 [(a, b, 'move' / 'link')]，都是奇数段；一组也凑不出返回 None。
    L54 第18–19段：三个括弧首尾相连，括弧外的 g0d1 是连接；第11段括注：几个括弧构成高一级中枢时，括弧之间不要求次级别的
    连接。所以组与组之间不夹连接（夹了就不是连续的三段，构不成上一级的中枢），不管原来的走势类型在哪里分界。
    anchors：组里各个不到 9 段的本级别中枢可以成立的位置（_anchors，按时间顺序）。每个中枢都要在某一组里成立，一组里不能有
    两个（两个扩张的中枢合起来是高一级的中枢，L20 走势级别延续定理二；L43 第11段）。9 段中枢的震荡不受此限，按中枢拆组
    （L33 第2段），只是它自己（前三段或区间相同的另一种组合，cores）也不能与别的中枢同在一组。
    conns：Step 5 的连接段（_conns）；一组从连接段开始时，两种读法有一种恰好一个中枢就行（_one_pivot）。
    挑法依次：
      1. 够三组（三组相连才构成上一级的中枢，L54 第19段）；
      2. 连接最少；
      3. 各组藏起来的极值最少（_hidden 之和）：转折点尽量就是真正的高低点（2007-05-21 答疑4、L54 第19段）；
      4. 组数最多；多出 3 段的最少；中枢组第一个中枢的第一段 first 是一个分组点（进入段是连接，同 L54 第18段的 g0d1）。
    一次动态规划：状态是（端点，min(组数, 3)，前几个中枢已经成立），代价按上面的次序逐项比较（各项都是可加的，逐项比较
    与加法相容）。
    e0：划分起点是选定的转折点（pivot.enters_first）。从起点开始的那一组按 Step 5 的找法数中枢（_one_pivot）；它的进入段
    ——第一个中枢最早能成立的三段之前的各段，起点出发的低部回拉（L23 答疑25）——首尾就是它自己的高低点（_hidden 为 0）时
    当一段算，组长的上限随之放宽（2026-11-30）。例如 600715.SH 从 0.90 起的三根线段 0.90→1.76→1.38→2.45 有重叠，却是
    上下上，不是中枢；接着中枢 [2.01, 2.41]、延伸、离开到真正的高点 2.81，一共 9 段，按 7 段为限就只能截在 2.61。
    这一截从起点开始时，一串组从起点或第二段开始：进入段放在第一组里（低部回拉的第一段本身是一段次级别走势，L23 答疑25），
    或者起点出发的第一段留在括弧外（L54 第18段 g0g5 = g0d1+{…}，_lead），这段不按连接算，两种放法按其余各项挑（够三组、
    其余的连接、藏起来的极值）；都分不成一串时，才照常从后面开始、开头几段是连接。"""
    if e0 and s == 0:
        out = _partition_dp(lower, s, e, first, anchors, memo, cores, conns, e0, True)
        if out is not None:
            return out
    return _partition_dp(lower, s, e, first, anchors, memo, cores, conns, e0, False)


def _partition_dp(lower: Sequence, s: int, e: int, first: int, anchors: Sequence[Sequence[int]],
                  memo: Optional[dict], cores: Sequence[Sequence[int]], conns: frozenset, e0: bool,
                  only0: bool) -> Optional[list]:
    """_partition 的动态规划。only0：一串组只能从 s 或 s + 1 开始（s == 0 时；从 s + 1 开始，前面那段是 _lead）。"""
    A = [list(a) for a in anchors]
    m = len(A)
    late = [a[-1] for a in A]                       # 每个中枢最晚的一处：分界点越过它还没成立，就成立不了了
    ext = 0                                         # 起点那一组的进入段比一段多出几段
    if e0 and s == 0:
        f = min([a[0] for a in A[:1] if a] + [a[0] for a in cores[:1] if a], default=0)
        if f > 1 and f % 2 == 1 and _hidden(lower, 0, f) == 0:
            ext = f - 1

    def has(q: int, j: int, k: int) -> bool:
        return q < m and any(j <= i and i + GROUP <= k for i in A[q])
    st = {}                                         # 端点 → {(min(组数, 3), 已成立的中枢数): (代价, 上一个状态, 这一组)}
    for j in range(s, e):
        here = [(c, p, v[0], (j, c, p)) for (c, p), v in st.get(j, {}).items()]
        if (not m or late[0] >= j) and (not only0 or j <= s + 1):   # 从 j 起一串组，前面 j - s 段是连接
            free = int(only0 and j == s + 1)                         # 起点出发的第一段在括弧外（_lead）
            here.append((0, 0, (j - s - free, 0, free, 0, 0, 0 if j == first else 1), None))
        if not here:
            continue
        x = ext if j == 0 else 0
        for L in range(GROUP, GROUP_MAX + x + 1, 2):
            k = j + L
            if k > e:
                break
            ok, h = _bracket(lower, j, L, memo, j in conns, e0)
            if not ok:
                continue
            nu = sum(any(j <= i and i + GROUP <= k for i in a) for a in cores)
            if nu > 1:
                continue
            for c, p, c0, prev in here:
                if has(p, j, k):                    # 第 p 个中枢在这一组里成立
                    if nu or has(p + 1, j, k) or (p + 1 < m and late[p + 1] < k):
                        continue
                    p2 = p + 1
                elif p < m and late[p] < k:
                    continue
                else:
                    p2 = p
                key, cost = (min(c + 1, GROUP), p2), (c0[0], c0[1] + h, c0[2], c0[3] - 1, c0[4] + L - x - GROUP,
                                                      c0[5])
                d = st.setdefault(k, {})
                if key not in d or cost < d[key][0]:
                    d[key] = (cost, prev, (j, L))
    best = None
    for b, d in st.items():
        for (c, p), (cost, _, _) in d.items():
            if p == m:                              # 每个中枢都成立了；其后都是连接
                key = (-c, cost[0] + (e - b)) + cost[1:]
                if best is None or key < best[0]:
                    best = (key, (b, c, p))
    if best is None:
        return None
    chain, key = [], best[1]
    while key is not None:
        b, c, p = key
        _, key, (j, L) = st[b][c, p]
        chain.append((j, j + L))
    chain.reverse()
    a, b = chain[0][0], chain[-1][1]
    return ([(i, i + 1, 'link') for i in range(s, a)] + [(x, y, 'move') for x, y in chain] +
            [(i, i + 1, 'link') for i in range(b, e)])


def _group_end(lower: Sequence, T: Sequence, u: int) -> int:
    """9 段中枢的盘整 T[u] 到哪里为止：中枢已完成的震荡没越过 Step 6 的终点，就是终点；越过了（Step 6 把终点放在震荡中间的
    极值处），延到震荡结束之后、下一个走势类型第一个中枢开始之前，与原终点同为顶（底）的极值处（同价取先出现的）。"""
    t = T[u]
    P = _dp(t)[0]
    e, E = t.end_at, P.first + P.done
    if e >= E:
        return e
    n = len(lower)
    nxt = _dp(T[u + 1])[0].first if u + 1 < len(T) and _dp(T[u + 1]) else n
    top = _is_top(lower, e)
    best, bp = None, None
    for k in range(E, min(nxt, n) + 1):
        if _is_top(lower, k) != top:
            continue
        p = _point(lower, k).price
        if bp is None or (p > bp if top else p < bp):
            best, bp = k, p
    return E if best is None else best


def _inverted(lower: Sequence, a: int, b: int) -> bool:
    """lower[a:b]（奇数段，首尾一顶一底）倒挂：从顶出发终点却不低于起点，或从底出发终点不高于起点。偶数段不算。"""
    if (b - a) % 2 == 0:
        return False
    pa, pb = _point(lower, a).price, _point(lower, b).price
    return pb >= pa if _is_top(lower, a) else pb <= pa


def _cuts(k: int, keep: Sequence[Tuple[int, int]]) -> bool:
    """端点 k 落在某个中枢的前三段中间（keep：各中枢前三段的 [起, 止)）：在这里拆就拆开了那个中枢（L99 第6段）。"""
    return any(a < k < b for a, b in keep)


def _split_even(lower: Sequence, s: int, e: int, keep: Sequence[Tuple[int, int]],
                trend: Optional[Tuple[int, int, bool]] = None, e0: bool = False) -> list:
    """首尾同为顶（底）的一段 [s, e)（偶数段）：在与 s 反向的极值处拆成两段奇数段，不拆开任何中枢的前三段（keep）；
    有中枢的是走势，没有的是连接（L18 第19段 中枢定理二）。两段都不倒挂优先，其次两段都能有中枢，其次取更极端的点，
    同价取先出现的。找不到这样的拆点（中枢的前三段占满了两头）就不拆。
    trend = (第一个中枢的第一段, 最后一个中枢第三段的终点, 是不是上涨)：这一段是含两个以上依次同向中枢的趋势。在两个中枢
    之间拆，就把一段趋势拆成了两段（两个依次同向的中枢是一段趋势，L17 第8段、L18 第7段；标准分解不允许盘整+盘整，L38
    第3段），所以只在这样的点上拆（2026-11-30）：它是整段与 s 反向的真正极值（连接点是高、低点，2007-05-21 答疑4）；
    首尾方向不对的那一头拆下来的一截，首尾就是它自己的高低点（_hidden 为 0）。例如上涨从顶出发：第一个中枢是在下跌途中
    形成的，震荡没越过这个顶，跌到整段的最低点才止，这一截是之前那段下跌的尾巴——与 Step 6 规则 3c 对称（V 型顶上的
    中枢属于其后的下跌；V 型底下的中枢属于之前的下跌）。挑法里"拆开的趋势"排在连接之后（_cost）：不拆就要留连接时才拆
    （走势分解定理一，L17 第11段）。e0 见 _has_pivot。"""
    top = not _is_top(lower, s)                     # 拆点是顶
    x = max(m.high for m in lower[s:e]) if top else min(m.low for m in lower[s:e])
    head = trend is not None and _is_top(lower, s) == trend[2]      # 上涨从顶出发、下跌从底出发：开头方向不对
    best = None
    for k in range(s + 1, e, 2):
        if _cuts(k, keep):
            continue
        p = _point(lower, k).price
        if trend is not None and trend[0] < k < trend[1] and \
                (p != x or (_hidden(lower, s, k) if head else _hidden(lower, k, e))):
            continue
        key = (_inverted(lower, s, k) + _inverted(lower, k, e),
               -(_has_pivot(lower, s, k, e0) + _has_pivot(lower, k, e)), -p if top else p, k)
        if best is None or key < best[0]:
            best = (key, k)
    if best is None:
        return [(s, e, 'move')]
    k = best[1]
    return [(a, b, 'move' if _has_pivot(lower, a, b, e0) else 'link') for a, b in ((s, k), (k, e))]


def _split_odd(lower: Sequence, s: int, e: int, keep: Sequence[Tuple[int, int]], e0: bool = False) -> Optional[list]:
    """倒挂的奇数段 [s, e)：拆成 s→k1→k2→e 三段，三段都不倒挂，keep 里的各段（这一截第一个中枢开始到最后一个中枢的
    第三段结束）不拆开；含中枢的段多的优先，其次 k1、k2 更极端，其次更早。找不到就返回 None（不拆）。e0 见 _has_pivot。"""
    best = None
    for k1 in range(s + 1, e - 1, 2):
        if _cuts(k1, keep) or _inverted(lower, s, k1):
            continue
        p1, t1 = _point(lower, k1).price, _is_top(lower, k1)
        for k2 in range(k1 + 1, e, 2):
            if _cuts(k2, keep) or _inverted(lower, k1, k2) or _inverted(lower, k2, e):
                continue
            p2 = _point(lower, k2).price
            ext = (-p1 if t1 else p1) + (p2 if t1 else -p2)
            key = (-(_has_pivot(lower, s, k1, e0) + _has_pivot(lower, k1, k2) + _has_pivot(lower, k2, e)), ext, k1, k2)
            if best is None or key < best[0]:
                best = (key, k1, k2)
    if best is None:
        return None
    _, k1, k2 = best
    return [(a, b, 'move' if _has_pivot(lower, a, b, e0) else 'link') for a, b in ((s, k1), (k1, k2), (k2, e))]


def _plain(lower: Sequence, s: int, e: int, u: int, firsts, kind: Optional[TrendKind] = None,
           e0: bool = False) -> List[Piece]:
    """不拆组的一截 [s, e)：奇数段就是一段（有中枢是走势，没有是连接），倒挂的按 _split_odd 拆成三段；偶数段（首尾同为
    顶或底）按 _split_even 拆成两段。firsts：这一截里各中枢的第一段（它们的前三段不拆开）；kind：这段走势类型是什么
    （趋势在两个中枢之间拆的条件，_split_even）；e0 见 _has_pivot。"""
    if e <= s:
        return []
    keep = [(f, f + GROUP) for f in firsts]
    span = [(min(firsts), max(firsts) + GROUP)] if firsts else []
    if (e - s) % 2:
        if _inverted(lower, s, e):
            pcs = _split_odd(lower, s, e, span, e0)
            if pcs is not None:
                return [Piece(a, b, k, u, False) for a, b, k in pcs]
        return [Piece(s, e, 'move' if firsts or _has_pivot(lower, s, e, e0) else 'link', u, False)]
    trend = (span[0][0], span[0][1], kind is TrendKind.UP) if len(firsts) > 1 and kind is not None and \
        kind.is_trend else None
    return [Piece(a, b, k, u, False) for a, b, k in _split_even(lower, s, e, keep, trend, e0)]


def _group_last(T: Sequence, u: int) -> Optional[int]:
    """T[u] 是一个中枢组的第一段盘整时，组的最后一段的序号；否则 None。中枢组（Step 6 规则 5，TrendType.group）：相邻、
    彼此扩张的盘整，或者一个已有 9 段中枢的盘整。没有 group 属性的（构造的数据）只认 9 段中枢的盘整。"""
    t = T[u]
    if t.kind is not TrendKind.RANGE or not t.pivots:
        return None
    if not hasattr(t, 'group'):
        return u if _dp(t)[0].upgraded else None
    g = t.group
    if g is None or (u > 0 and getattr(T[u - 1], 'group', None) is g):
        return None
    b = u
    while b + 1 < len(T) and getattr(T[b + 1], 'group', None) is g:
        b += 1
    return b


def _conns(T: Sequence) -> frozenset:
    """Step 5 各中枢与下一个中枢之间的连接段（pivot.next_start，L54 第11段）：有离开段时是离开段；没有离开段（形成中枢的
    第三段越出区间、第四段不回来）时是第四段，以及顺着越出方向的第五段（进入段，下一个中枢从第六段找，2026-11-30）——
    第五段不是下一个中枢的第一段时才算。"""
    out = set()
    pv = [p for t in T for p in _dp(t)]                 # 分解用的中枢：合并的两个之间没有连接（Step 6 的 _plan）
    for k, p in enumerate(pv):
        back = getattr(p, 'back', None)
        if back is None:
            continue
        if getattr(p, 'has_leave', False):
            out.add(p.stop - 1)
            continue
        out.add(back)
        if k + 1 == len(pv) or back + 1 < pv[k + 1].first:
            out.add(back + 1)
    return frozenset(out)


def _blocks(T: Sequence, u: int = 0) -> List[Tuple[int, int, bool]]:
    """从第 u 段走势类型起分块：(第一段, 最后一段, 是不是中枢组)。中枢组（_group_last）整个是一块，其余每段走势类型一块。"""
    out = []
    while u < len(T):
        b = _group_last(T, u)
        out.append((u, u, False) if b is None else (u, b, True))
        u = u + 1 if b is None else b + 1
    return out


def _orig_end(lower: Sequence, T: Sequence, blk: Tuple[int, int, bool]) -> int:
    """一块原本的终点：Step 6 的终点；9 段中枢的震荡越过了它（不是最后一块）时到震荡结束之后（_group_end）。"""
    u, b, g = blk
    e = T[b].end_at
    if g and b + 1 < len(T):
        P = _dp(T[b])[0]
        if P.upgraded and P.first + P.done > e:
            e = _group_end(lower, T, b)
    return e


def _bounds(T: Sequence, blk: Tuple[int, int, bool], nxt: Tuple[int, int, bool], o: int) -> List[int]:
    """两块之间的分界点可以放在哪些端点：前一块最后一个中枢的第三段结束，到后一块第一个中枢开始——Step 6 找分界点的范围，
    每个中枢的前三段都不拆开（L99 第6段先保证中枢的确立；结合律，2007-05-21 答疑4）；后一块第一个中枢从转折点起换组合的
    几处也行（L99 第5段，TrendType.turns，2026-11-30）。中枢都按分解用的（_dp）。o：原本的分界点。"""
    a, b = _dp(T[blk[1]]), _dp(T[nxt[0]])
    P = a[-1] if a else None
    Q = b[0] if b else None
    if P is None or Q is None:
        return [o]
    out = list(range(P.first + GROUP, Q.first + 1)) + [j for j in getattr(T[nxt[0]], 'turns', ()) if j > Q.first]
    return out if o in out else [o]


def _plain_end(lower: Sequence, T: Sequence, blk: Tuple[int, int, bool], nxt: Tuple[int, int, bool], o: int
               ) -> Optional[int]:
    """Step 6 的分界点 o 是后一块第一个中枢从转折点起换组合的一处（L99 第5段，在它的第一段之后）时，不这样换时的分界点：
    范围（前一块最后一个中枢的第三段结束到后一块第一个中枢开始）里与 o 同为顶（底）的极值，同价取先。两处都是 Step 6
    认可的分界点，挑分法时都不算挪动（_cost），由连接、藏起来的极值来挑（2026-11-30）。不是这种情况返回 None。"""
    a, b = _dp(T[blk[1]]), _dp(T[nxt[0]])
    if not a or not b or o <= b[0].first:
        return None
    top, best, bp = _is_top(lower, o), None, None
    for k in range(a[-1].first + GROUP, b[0].first + 1):
        if _is_top(lower, k) != top:
            continue
        p = _point(lower, k).price
        if bp is None or (p > bp if top else p < bp):
            best, bp = k, p
    return best


def _partition_split(lower: Sequence, s: int, e: int, pivots: Sequence, refs: dict, memo: Optional[dict],
                     conns: frozenset, depth: int = 3, seen: Optional[dict] = None,
                     prevs: Optional[dict] = None, e0: bool = False) -> Optional[list]:
    """中枢组 [s, e) 整个分不成首尾相接的一串组时（_partition 返回 None），在两个中枢之间只能是连接的那一段处断开，前后
    各自按中枢分组（2026-11-29）。几个括弧构成高一级中枢时括弧之间允许没有次级别的连接（L54 第11段括注），所以一串组里
    不夹连接；可有时两个中枢之间的一段下一级走势放进哪一组都不行——例如前一个中枢的离开段，其后一口气走出下一个中枢的
    前三段：归前一组首尾同为顶（底），归后一组倒挂。这段就是两个中枢之间次级别以下的连接（L18 第16段 中枢定理一；
    L54 第11段；L54 第18段的 g0d1 也在括弧外）。原来这时退回各段走势类型照旧，9 段中枢九段以上的震荡会留在一段里（9 段的
    中枢已是上一级的中枢，L33 第2段；走势类型不能含更大级别的中枢，L43 第11段）。
    断点只取 Step 5 的连接段（_conns：前一个中枢的离开段，没有离开段时是第四、第五段），一个中枢的前三段不跨断点，两边都要有
    中枢。一边还分不成一串的，再往下断（最多 depth 层）；实在分不了的那一截记成 ('units', 起, 止)，由调用者照各段走势
    类型分（例如数据开头倒挂的那一截）。挑法：照走势类型分的段数最少，其次连接最少，其次藏起来的极值最少（_hidden
    之和），其次组多；一样好取断点靠前的。没有一个断点能让一边分成一串时返回 None。
    seen：各截 [a, b) 的结果（一截里有哪些中枢由 a、b 定，同一块的各种范围共用）。"""
    seen = {} if seen is None else seen

    def side(a: int, b: int, ps: list) -> list:
        if (a, b, depth) not in seen:
            an = _anchors(lower, a, b, [p for p in ps if not p.upgraded], memo, refs, prevs, e0)
            co = _anchors(lower, a, b, [p for p in ps if p.upgraded], memo, e0=e0)
            pcs = _partition(lower, a, b, ps[0].first, an, memo, co, conns, e0)
            if pcs is None and depth > 1:
                pcs = _partition_split(lower, a, b, ps, refs, memo, conns, depth - 1, seen, prevs, e0)
            seen[a, b, depth] = pcs if pcs is not None else [('units', a, b)]
        return seen[a, b, depth]

    best = None
    for c in sorted(x for x in conns if s + GROUP <= x < e - GROUP):
        left = [p for p in pivots if p.first + GROUP <= c]
        right = [p for p in pivots if p.first >= c + 1]
        if not left or not right or len(left) + len(right) != len(pivots):
            continue
        a, b = side(s, c, left), side(c + 1, e, right)
        if a == [('units', s, c)] and b == [('units', c + 1, e)]:
            continue
        pcs = a + [(c, c + 1, 'link')] + b
        free = _lead(pcs, e0, s)
        cost = (sum(x[2] - x[1] for x in pcs if x[0] == 'units'), sum(x[2] == 'link' for x in pcs) - free,
                sum(_hidden(lower, x[0], x[1]) for x in pcs if x[2] == 'move'), free, -sum(x[2] == 'move' for x in pcs))
        if best is None or cost < best[0]:
            best = (cost, pcs)
    return best[1] if best is not None else None


class _At:
    """中枢 p 由从转折点 j 起的三段成立（L99 第5段，TrendType.turns）：分组时它的第一段是 j、区间是这三段的，其余同 p。"""
    __slots__ = ('_p', 'first', 'zd', 'zg', 'shift')

    def __init__(self, p, j: int, lower: Sequence):
        three = lower[j:j + GROUP]
        self._p, self.first, self.shift = p, j, 0
        self.zd, self.zg = max(m.low for m in three), min(m.high for m in three)

    def __getattr__(self, name):
        return getattr(self._p, name)


def _block_pivots(lower: Sequence, T: Sequence, u: int, b: int, s: int, e: int) -> list:
    """T[u..b] 在 [s, e) 这一截里要成立的中枢（分解用的，_dp）：前三段整个在这一截里的；第一个中枢被起点 s 切开、s 正是它
    从转折点起换组合的一处时（TrendType.turns），它由从 s 起的三段成立（_At）——也要成立，也不能与别的中枢同在一组。"""
    ds = [p for k in range(u, b + 1) for p in _dp(T[k])]
    out = [p for p in ds if s <= p.first and p.first + GROUP <= e]
    if ds and ds[0].first < s and s in getattr(T[u], 'turns', ()) and s + GROUP <= e:
        out.insert(0, _At(ds[0], s, lower))
    return out


def _firsts(t, a: int, e: int) -> List[int]:
    """走势类型 t 在 [a, e) 这一截里各中枢（分解用的，_dp）前三段的第一段：前三段整个在这一截里的；第一个中枢的前三段
    被这一截的起点 a 切开、a 正是它从转折点起换组合的一处时（TrendType.turns，L99 第5段），它由从 a 起的三段成立。"""
    out = [p.first for p in _dp(t) if a <= p.first and p.first + GROUP <= e]
    d = _dp(t)
    if d and d[0].first < a and a in getattr(t, 'turns', ()) and a + GROUP <= e:
        out.insert(0, a)
    return out


def _units_pieces(lower: Sequence, T: Sequence, u: int, b: int, s: int, e: int, e0: bool = False) -> list:
    """[s, e) 照 Step 6 的各段走势类型分（中枢组分不成组时的退路）：[(端点, 端点, 'move' / 'link', 走势类型序号)]，
    都记在组的最后一段走势类型 b 上。"""
    out = []
    for k in range(u, b + 1):
        ek = e if k == b else min(e, T[k].end_at)
        if ek > s:
            out += [(p.a, p.b, p.kind, b) for p in _plain(lower, s, ek, k, _firsts(T[k], s, ek), T[k].kind, e0)]
            s = ek
    return out


def _block_pieces(lower: Sequence, T: Sequence, blk: Tuple[int, int, bool], a: int, e: int, memo: Optional[dict],
                  conns: frozenset, seen: Optional[dict] = None, e0: bool = False) -> list:
    """一块在 [a, e) 上分出的各段 [(端点, 端点, 'move' / 'link', 走势类型序号, 是不是中枢组分出的)]。
    seen：这一块断开分组时各截的结果（_partition_split；同一次 level_pieces 里同一块的各种范围共用）。
    e0：划分起点出发的第一段是进入段（pivot.enters_first，见 _partition、_has_pivot）。"""
    u, b, g = blk
    if not g:
        t = T[u]
        return [(p.a, p.b, p.kind, u, False) for p in _plain(lower, a, e, u, _firsts(t, a, e), t.kind, e0)]
    last = T[b]
    P = _dp(last)[0]
    E = P.first + P.done
    out, s = [], a
    if b + 1 == len(T):                             # 最后一个中枢组（当下还在走）：分到 Step 6 的终点，震荡越过它就到
        e = E if P.upgraded else max(E, e)          # 震荡结束；9 段中枢只到震荡结束，其后的离开另算（不耽误上一级中枢）
    if e > s:
        ps = _block_pivots(lower, T, u, b, s, e)
        f0 = ps[0].first if ps else _dp(T[u])[0].first
        refs, prevs = _pivot_refs(T, u, b), _pivot_prevs(T, u, b)
        an = _anchors(lower, s, e, [p for p in ps if not p.upgraded], memo, refs, prevs, e0)
        co = _anchors(lower, s, e, [p for p in ps if p.upgraded], memo, e0=e0)
        key = ('part', s, e, f0, tuple(map(tuple, an)), tuple(map(tuple, co)),
               tuple(c for c in sorted(conns) if s <= c < e), e0 and s == 0)
        hit = memo.get(key) if memo is not None else None
        if hit is not None and hit[0] is lower[s] and hit[1] is lower[e - 1]:
            pcs = hit[2]
        else:
            pcs = _partition(lower, s, e, f0, an, memo, co, conns, e0)
            if pcs is None:                         # 整个分不成一串：在中间只能是连接的那段处拆成前后几串
                pcs = _partition_split(lower, s, e, ps, refs, memo, conns, seen=seen, prevs=prevs, e0=e0)
            if memo is not None and getattr(lower[e - 1], 'is_confirmed', False):
                memo[key] = (lower[s], lower[e - 1], pcs)     # 这一截都已确认：分法不会再变
        if pcs is None:                             # 断开也分不成：各段走势类型照旧，都记在组的最后一段上
            pcs = [('units', s, e)]
        for x in pcs:
            if x[0] == 'units':
                out += [(y[0], y[1], y[2], y[3], False) for y in _units_pieces(lower, T, u, b, x[1], x[2], e0)]
            else:
                out.append((x[0], x[1], x[2], b, True))
        s = e
    if b + 1 == len(T):                             # 震荡之后：到与原终点同为顶（底）的极值处（_group_end）
        e2 = _group_end(lower, T, b)
        if e2 > s:
            out += [(p.a, p.b, p.kind, b, False) for p in _plain(lower, s, e2, b, (), e0=e0)]
    return out


def _overreach(lower: Sequence, x: tuple, pivots: Sequence) -> bool:
    """一段走势 x = (a, b, 'move', …) 含了一个走势类型不能含的（2026-11-28）：
    · 某个中枢的整个 9 段震荡：9 段的中枢已经是上一级的中枢（L33 第2段，2007-07-31 答疑7），走势类型不能含更大级别的中枢
      （L43 第11段）；
    · 两个依次同向的中枢，首尾的顶底却是反方向：两个以上依次同向的中枢是趋势，向上的是上涨（L17 第8段、L18 第7段），
      连接点是高低点（2007-05-21 答疑4），上涨从底出发、到顶为止；含两个依次上升的中枢、却从顶出发到底为止的一段，
      是把"上涨 + 下跌（或盘整）"两个走势类型硬并成了一个。
    pivots：这一块的本级别中枢（Step 5 的）。分界点不出 _bounds 的范围，别的块的中枢不会整个落进来。"""
    a, b = x[0], x[1]
    if x[2] != 'move':
        return False
    ins = [p for p in pivots if a <= p.first and p.first + GROUP <= b]
    if any(p.done >= 3 * GROUP and p.first + 3 * GROUP <= b for p in ins):
        return True
    up = not _is_top(lower, a)
    return any((q.dd > p.gg and not up) or (q.gg < p.dd and up) for p, q in zip(ins, ins[1:]))


def _cost(lower: Sequence, pcs: list, moved: bool, ref: Optional[int],
          pivots: Sequence = (), free: int = 0) -> Tuple[int, int, int, int, int, int, int]:
    """一块分出的各段的代价，逐项比较：不合规的段数——倒挂、首尾同为顶（底）拆不开（上一级要一上一下、连接点是高低点）、
    含了走势类型不能含的（_overreach）；中枢组比原本的分法少了的组（够三组的不能少于三组：三组相连才构成上一级的中枢，
    L54 第19段；ref 是原本的组数，不是中枢组为 None）；连接数；拆开的趋势（不是中枢组的一段趋势，中枢分在了几段走势里，
    多出几段算几，_split_even，2026-11-30：两个依次同向的中枢本是一段趋势，所以排在连接之后、挪动之前）；分界点挪没挪；
    藏起来的极值（走势的 _hidden 之和）；起点出发的第一段留在括弧外（_lead，free 为 1）时，这段不按连接算，记在最后一项。
    pivots：这一块的本级别中枢。"""
    held = sum(x[2] == 'move' and any(x[0] <= p.first and p.first + GROUP <= x[1] for p in pivots) for x in pcs)
    return (sum(_inverted(lower, x[0], x[1]) or (x[1] - x[0]) % 2 == 0 or _overreach(lower, x, pivots) for x in pcs),
            max(0, min(GROUP, ref) - sum(x[2] == 'move' for x in pcs)) if ref is not None else 0,
            sum(x[2] == 'link' for x in pcs) - free, max(0, held - 1) if ref is None else 0, int(moved),
            sum(_hidden(lower, x[0], x[1]) for x in pcs if x[2] == 'move'), free)


def level_pieces(lower: Sequence, trend_types: Sequence, memo: Optional[dict] = None,
                 start: Optional[Tuple[int, int]] = None, e0: bool = False) -> List[Piece]:
    """纯函数：本级别的走势（lower）与走势类型 → 上一级的各段（模块说明第一节）。
    memo：_bracket 的缓存（LevelMoveBuilder 跨次复用）；start = (u, s)：从第 u 段走势类型、端点 s 接着算（前面的各段已确认，
    由调用者留着；u 必须是一个中枢组或一段走势类型的开头）。
    分块（_blocks：中枢组整个一块，其余每段走势类型一块），各块的终点在 Step 6 找分界点的范围里（_bounds）一起挑
    （2026-11-29，原来从左到右逐块定、只往后看一块）：所有块合起来不合规的段最少（倒挂、拆不开、_overreach）、中枢组不比
    原本少组（够三组的仍够三组）、连接最少、拆开的趋势最少（2026-11-30）、挪动最少、藏起来的极值最少（_cost，各项可加，
    一次动态规划），一样时用原本的分界点（_orig_end）、其次靠前的。哪几块的各段确认见下面的注释（Piece.cu）。
    e0：划分起点是选定的转折点，lower[0] 是进入段（pivot.enters_first；Step 5 的中枢已经这样找，这里分组、判断有没有中枢
    也一样，见 _partition、_has_pivot）。"""
    T = trend_types
    if not T:
        return []
    n = len(lower)
    conns = _conns(T)
    u0, s = (0, T[0].start_at) if start is None else start
    B = _blocks(T, u0)
    K = len(B)
    orig = [_orig_end(lower, T, blk) for blk in B]
    R = [_bounds(T, B[k], B[k + 1], orig[k]) if k + 1 < K else [orig[k]] for k in range(K)]
    alt = [_plain_end(lower, T, B[k], B[k + 1], orig[k]) if k + 1 < K else None for k in range(K)]
    cache, split, sides = {}, {}, {}

    def pieces(k: int, a: int, e: int) -> list:
        if (k, a, e) not in split:
            split[k, a, e] = _block_pieces(lower, T, B[k], a, e, memo, conns, sides.setdefault(k, {}), e0)
        return split[k, a, e]

    def block(k: int, a: int, e: int):
        if (k, a, e) not in cache:
            ref = sum(x[2] == 'move' for x in pieces(k, T[B[k][0]].start_at, orig[k])) if B[k][2] else None
            pv = [p for u in range(B[k][0], B[k][1] + 1) for p in _dp(T[u])]
            pcs = pieces(k, a, e)
            cache[k, a, e] = (_cost(lower, pcs, e != orig[k] and e != alt[k], ref, pv, _lead(pcs, e0, a)), pcs)
        return cache[k, a, e]

    # 各块的终点一起挑（2026-11-29，原来只往后看一块）：V[k][e] = 第 0..k 块、第 k 块止于 e 时代价最小的分法（逐项比较，
    # 各项都可加）；back[k][e] = 那时第 k-1 块止于哪里。一样时取原本的分界点、其次靠前的。
    # 第 f 块的最后一段走势类型已确认（它之后的三个中枢都已确认，Step 6 第4.2节）：第 f 块及以前的组成、范围、各种起止的
    # 分法都不会再变（最后一块除外：它后面还会有走势类型），这几块的 V、back 记在 memo 里，下次接着用。
    f = max((k for k in range(K - 1) if T[B[k][1]].is_confirmed), default=-1)
    fp = [(B[k], tuple(R[k]), orig[k], alt[k]) for k in range(K)]
    V, back = [], []
    hit = memo.get('vit') if memo is not None else None
    if hit is not None and hit[0] == (u0, s):
        j = 0
        while j < len(hit[1]) and j <= f and hit[1][j] == fp[j]:
            j += 1
        V, back = list(hit[2][:j]), list(hit[3][:j])
    def forward(k: int) -> None:                    # 算第 k 块的 V、back（前一块的已算好）
        Vk, bk = {}, {}
        prev = sorted(V[k - 1].items(), key=lambda it: (it[1], it[0] != orig[k - 1], it[0])) if k else ()
        for e in R[k]:
            if k == 0:
                Vk[e] = block(0, s, e)[0]
                continue
            best = None
            for e0, c0 in prev:                     # 按前面的代价从小到大：各项都不为负，前面的代价已经比最好的总代价
                if best is not None and c0 > best[0][0]:   # 大，后面的都不用看了
                    break
                if e > e0:
                    key = (tuple(x + y for x, y in zip(c0, block(k, e0, e)[0])), e0 != orig[k - 1], e0)
                    if best is None or key < best[0]:
                        best = (key, e0)
            if best is not None:
                Vk[e], bk[e] = best[0][0], best[1]
        V.append(Vk)
        back.append(bk)

    for k in range(len(V), f + 1):
        forward(k)
    if memo is not None and f >= 0:
        memo['vit'] = ((u0, s), fp[:f + 1], V[:f + 1], back[:f + 1])
    # 后面还没定的几块：第 f 块最好的终点在前五项上比别的终点都好，从它起照原本的分界点走又处处没有倒挂、缺组、连接、
    # 拆开的趋势，这就是最好的走法（别的走法前五项不会更小：挪了多出挪动，换终点前面就更差），不用再挑；否则这几块也
    # 一起挑。
    e = min(V[f], key=lambda x: (V[f][x], x != orig[f], x)) if f >= 0 and V[f] else s
    path = [None] * K
    clean, a = f < 0 or all(c[:5] > V[f][e][:5] for x, c in V[f].items() if x != e), e
    for k in range(f + 1, K):
        if orig[k] <= a or block(k, a, orig[k])[0][:4] != (0, 0, 0, 0):
            clean = False
            break
        a = orig[k]
    if clean:
        for k in range(f + 1, K):
            path[k] = orig[k]
    else:
        for k in range(f + 1, K):
            forward(k)
        e = min(V[K - 1], key=lambda x: (V[K - 1][x], x != orig[K - 1], x)) if V[K - 1] else orig[K - 1]
        for k in range(K - 1, f, -1):
            path[k] = e
            e = back[k].get(e, orig[k - 1] if k else s)
    for k in range(f, -1, -1):                      # 第 f 块及以前：从第 f 块那个终点往回追
        path[k] = e
        e = back[k].get(e, orig[k - 1] if k else s)
    # 哪几块已经定了：从第 f 块各个可能的终点往回追，都经过同一个分界点的，那个分界点就定了——以后不管怎么走，前面都是
    # 这样分（同 Viterbi 的回溯合并）。两头都定了的块，各段才确认（Piece.cu 记第 f 块的最后一段走势类型）。
    fixed = -1
    if f >= 0:
        S = set(V[f])
        for k in range(f, -1, -1):
            if len(S) == 1 and fixed < 0:
                fixed = k                           # 第 0..k 块的终点都定了
            S = {back[k][x] for x in S if x in back[k]} if k else S
    out = []
    for k in range(K):
        a = path[k - 1] if k else s
        pcs = block(k, max(s, a), path[k])[1]
        cu = B[f][1] if k <= fixed else None
        out += [Piece(x, y, kind, unit, grp, cu) for x, y, kind, unit, grp in pcs]
        if k == 0 and start is None:                # 数据开头的第一块（数据从半截开始，起点不一定是它方向上的极值）
            i = max((i for i, p in enumerate(out) if _inverted(lower, p.a, p.b)), default=-1)
            del out[:i + 1]                         # 拆不出不倒挂的段时，上一级从它之后开始
        s = max(s, pcs[-1][1] if pcs else path[k])
    if n > s:                                       # 最后一段走势类型之后：到与 s 反向的极值为止（进行中）
        top = _is_top(lower, s)
        pa = _point(lower, s).price
        best, bp = None, None
        for k in range(s + 1, n + 1, 2):
            p = _point(lower, k).price
            if bp is None or (p < bp if top else p > bp):
                best, bp = k, p
        if best is not None and (bp < pa if top else bp > pa):
            out.append(Piece(s, best, 'move' if _has_pivot(lower, s, best, e0) else 'link', len(T) - 1, False))
    return out


class MoveSpec(NamedTuple):
    """算出来的一段上一级走势：端点序号 start_at → end_at，状态，是不是中枢组按中枢分出的一组（split），所属的走势类型，
    是不是次级别以下的连接（sub：没有本级别中枢，不算一段走势，不参与构成中枢）。"""
    start_at: int
    end_at: int
    status: str
    split: bool
    units: Tuple[int, ...]
    sub: bool = False


def move_specs(lower: Sequence, trend_types: Sequence, memo: Optional[dict] = None,
               start: Optional[Tuple[int, int]] = None, prefix: Sequence[MoveSpec] = (),
               e0: bool = False) -> List[MoveSpec]:
    """纯函数：本级别的走势（lower）与走势类型 → 上一级的次级别走势（模块说明第一、二节）。
    start / prefix：从第 start[0] 段走势类型、端点 start[1] 接着算，前面是已确认的 prefix（LevelMoveBuilder 用）。"""
    T = trend_types
    pcs = level_pieces(lower, T, memo, start, e0)
    out = list(prefix)
    for i, p in enumerate(pcs):
        if i == len(pcs) - 1:
            status = 'open'
        else:
            status = 'confirmed' if p.cu is not None and T[p.cu].is_confirmed else 'ended'
        out.append(MoveSpec(p.a, p.b, status, p.group and p.kind == 'move', (p.unit,), p.kind == 'link'))
    return out


def _extremes(lower: Sequence, sa: int, sb: int):
    """端点 sa..sb 之间的最高、最低点（线段的段内极值不在端点上时取段内实际极值，L78 第16段）。"""
    hp = lp = None
    for k in range(sa, sb + 1):
        p = _point(lower, k)
        if hp is None or p.price > hp.price:
            hp = p
        if lp is None or p.price < lp.price:
            lp = p
    for s in lower[sa:sb]:
        h, l_ = getattr(s, 'high_point', None), getattr(s, 'low_point', None)
        if h is not None and h.price > hp.price:
            hp = h
        if l_ is not None and l_.price < lp.price:
            lp = l_
    hi = max([hp.price] + [s.high for s in lower[sa:sb]])
    lo = min([lp.price] + [s.low for s in lower[sa:sb]])
    return hp, lp, hi, lo


# ============================================================================ 事件
class MoveView(NamedTuple):
    """一段上一级走势的快照。"""
    index: int
    start_at: int
    end_at: int
    start: float
    end: float
    high: float
    low: float
    status: str
    split: bool
    sub: bool = False


class MoveEvent(NamedTuple):
    """本级别的走势类型变了之后，上一级的次级别走势变了什么。formed 新出现的；removed 撤掉的；changed 终点、高低点或状态
    变了的；ended 由进行中变为已结束的；confirmed 这次确认的。"""
    formed: Tuple[MoveView, ...] = ()
    removed: Tuple[MoveView, ...] = ()
    changed: Tuple[MoveView, ...] = ()
    ended: Tuple[MoveView, ...] = ()
    confirmed: Tuple[MoveView, ...] = ()
    text: str = ''

    @property
    def changes(self) -> bool:
        return bool(self.formed or self.removed or self.changed or self.confirmed)

    def explain(self) -> str:
        return self.text


class MoveUpdate(NamedTuple):
    event: MoveEvent


def _view(m: LevelMove) -> MoveView:
    return MoveView(m.index, m.start_at, m.end_at, m.start.price, m.end.price, m.high, m.low, m.status, m.split, m.sub)


def _num(x: float) -> str:
    return ('%.4f' % x).rstrip('0').rstrip('.')


def _vtext(v: MoveView, level: str) -> str:
    return '%s%s #%d（%s → %s%s）' % ('%s的' % level if level else '', '连接' if v.sub else '次级别走势', v.index,
                                  _num(v.start), _num(v.end), '，中枢组按中枢分出的一组' if v.split else '')


def _event_text(ev: MoveEvent, level: str) -> str:
    parts = []
    for v in ev.formed:
        parts.append('出现%s。' % _vtext(v, level))
    for v in ev.removed:
        parts.append('撤掉%s（本级别的走势类型变了）。' % _vtext(v, level))
    for v in ev.ended:
        parts.append('%s结束（其后有了下一段）。' % _vtext(v, level))
    for v in ev.confirmed:
        parts.append('%s已确认。' % _vtext(v, level))
    return ''.join(parts)


# ============================================================================ 增量构造
class LevelMoveBuilder(Stage):
    """上一级的次级别走势的增量构造：update(lower, trend_types, at) 在本级别的走势或走势类型变了之后调用。
    level：上一级的名字（这些走势构成哪一级的中枢）。counts['violations']：已确认的走势被改动的次数（应当是 0）。
    已确认的各段不再重算：从它们之后的那段走势类型（中枢组）接着算（move_specs 的 start / prefix），结果与从头算相同；
    verify=True 时另外从头算一遍核对，不同就记 violations 和 resume_mismatch（测试用）。"""
    name = 'level_move'
    verify = False

    def __init__(self, config=None, level: str = ''):
        super().__init__(config)
        self.level = level
        self._views = {}
        self._k0 = 0
        self._specs = []           # type: List[MoveSpec]
        self._memo = {}
        self.counts = Counter()

    def reset(self) -> None:
        super().reset()
        self._views = {}
        self._k0 = 0
        self._specs = []
        self._memo = {}
        self.counts = Counter()

    @property
    def moves(self) -> List[LevelMove]:
        return self._items

    def _move_specs(self, lower: Sequence, T: Sequence, k0: int) -> List[MoveSpec]:
        """前 k0 段已确认：从它们所属的走势类型（中枢组）之后接着算。"""
        old = self._specs
        k = min(k0, len(old))
        while 0 < k < len(old) and old[k].units == old[k - 1].units:
            k -= 1                                  # 同一段走势类型（中枢组）的各段一起重算
        specs, e0 = None, enters_first(self.config)
        if k:
            u0 = old[k - 1].units[-1] + 1
            if u0 < len(T):
                specs = move_specs(lower, T, self._memo, (u0, old[k - 1].end_at), old[:k], e0)
                if len(specs) == k:                 # 接不上（不应发生）：从头算
                    specs = None
        if specs is None:
            specs = move_specs(lower, T, self._memo, e0=e0)
        if self.verify and specs != move_specs(lower, T, e0=e0):
            self.counts['violations'] += 1
            self.counts['resume_mismatch'] += 1
        self._specs = specs
        return specs

    def update(self, lower: Sequence, trend_types: Sequence, at: int = -1) -> MoveUpdate:
        M = self._items
        k0 = min(self._k0, len(M))
        specs = self._move_specs(lower, trend_types, k0)
        for m, sp in zip(M[:k0], specs):                       # 已确认的不会再变：只核对
            if (m.start_at, m.end_at) != (sp.start_at, sp.end_at) or sp.status != 'confirmed':
                self.counts['violations'] += 1
        if len(specs) < k0:
            self.counts['violations'] += k0 - len(specs)
        T = trend_types
        removed = []
        i = k0
        while i < len(M) and i < len(specs) and M[i].start_at == specs[i].start_at \
                and M[i].start is _point(lower, specs[i].start_at):
            i += 1                                             # 起点没变：同一个对象（下面原地更新）
        for m in M[i:]:
            if m.is_confirmed:
                self.counts['violations'] += 1
            removed.append(self._views.pop(m, _view(m)))
        del M[i:]
        for k in range(len(M), len(specs)):
            sp = specs[k]
            M.append(LevelMove(k, _point(lower, sp.start_at), _point(lower, sp.end_at), sp.start_at, sp.end_at,
                               None, None, 0.0, 0.0, sp.status, [], sp.split, self.level, at, sp.sub))
        formed, changed, ended, confirmed = [], [], [], []
        for k in range(k0, len(M)):
            m, sp = M[k], specs[k]
            m._end, m.end_at = _point(lower, sp.end_at), sp.end_at
            m.high_point, m.low_point, m._high, m._low = _extremes(lower, sp.start_at, sp.end_at)
            m.split = sp.split
            m.sub = sp.sub
            m.units = [T[u] for u in sp.units]
            old = m.status
            m.status = sp.status
            if m.status == 'open':
                m.ended_at = None
            elif m.ended_at is None:
                m.ended_at = at
            if m.status == 'confirmed' and m.confirmed_at is None:
                m.confirmed_at = at
            v = _view(m)
            o = self._views.get(m)
            self._views[m] = v
            if o is None:
                formed.append(v)
                continue
            if o != v:
                changed.append(v)
            if old == 'open' and m.status != 'open':
                ended.append(v)
            if m.status == 'confirmed' and old != 'confirmed':
                confirmed.append(v)
        while self._k0 < len(M) and M[self._k0].is_confirmed:
            self._k0 += 1
        ev = MoveEvent(tuple(formed), tuple(removed), tuple(changed), tuple(ended), tuple(confirmed))
        if ev.changes:
            ev = ev._replace(text=_event_text(ev, self.level))
        return MoveUpdate(ev)

    def process(self, lower: Sequence, trend_types: Sequence, at: int = -1) -> List[LevelMove]:
        self.reset()
        self.update(lower, trend_types, at)
        return self._items


def build_level_moves(lower: Sequence, trend_types: Sequence, level: str = '', config=None) -> List[LevelMove]:
    """便捷函数：一次算出上一级的次级别走势（与逐次 update 的结果相同）。"""
    return LevelMoveBuilder(config, level).process(lower, trend_types)
