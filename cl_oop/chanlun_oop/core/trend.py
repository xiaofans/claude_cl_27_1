# -*- coding: utf-8 -*-
"""
Step 6：走势类型（L16、L17、L18、L20、L23 答疑、L29、L33、L35、L38、L43、L99、2007-05-21 答疑4、2007-07-11 答疑）。

定义（L17 第7–8段、L18 第6–7段）：
    · 盘整：完成的走势类型只包含一个中枢；
    · 趋势：至少两个依次同向的中枢，"趋势中的缠中说禅走势中枢之间必须绝对不存在重叠"（L18 第7段），
      向上为上涨，向下为下跌。前后两个中枢的关系用 L20 中心定理二：后 DD > 前 GG 上涨，后 GG < 前 DD 下跌，
      否则震荡区间重叠，"形成高级别的走势中枢"（扩张）。
    · 走势分解定理一（L17 第11段）：任何走势都能分解成同级别盘整、下跌、上涨三种走势类型的连接；
      定理二（第12段）：任何走势类型至少由三段次级别走势构成。

这里的"同级别"：以K线图为显微镜，线段构成的中枢就是这个图的级别（L63），走势类型由线段和线段中枢构成。
级别路线（2026-10-24 确认）：多周期联立为主——每个周期各自算到走势类型；单图递归作为可选（recursive_levels）。

标准分解（2026-10-24 确认，以上涨为例，下跌对称）：

    1. 趋势：连续两个以上中枢、相邻都是上涨关系。从左到右找，找到就尽量往后延伸——"对于趋势来说，其'延伸'
       就在于同级别的同向'缠中说禅走势中枢'不断产生"（L18 第15段）。
    2. 一个本级别的走势类型里不能有更大级别的中枢（L43 第11段 走势类型分解原则）：
       a. 已有 9 段的中枢（L33 第2段：一旦出现6段的延伸，加上形成中枢本身那三段，就构成更大级别的中枢）
          不能在趋势里；最后一个中枢只数趋势终点之前的段。
       b. 最后一个中枢 B 有向上的离开段（其后的回试没回到 B 的区间），其后的中枢 C 却与 B 扩张：回头的走势只碰到
          B 的震荡区间 [DD, GG]、没回到 [ZD, ZG]。L29 第5段："这种只触及最后一个中枢的DD=min(dn)的反弹……将把
          最后一个中枢变成一个级别上的扩展"；第12段："如果B+c发生中枢扩展……那么a+A+b就是一个5分钟的走势类型……
          整个走势就表示成a~+ A~"；L43 第13段同样写成 a+A+b+(B+c+C)。所以 B 不属于这段上涨，和 C 一起算扩张。
          反过来，回头的走势回到了 B 的区间（Step 5 里那是 B 的延伸，B 没有离开段）：那是 L29 第8–9段的第二、
          三种情况，趋势在极值处完成，其后是新的走势类型（"下跌+盘整……下跌和盘整都是完成的走势类型"，第12段）。
       c. 与 b 对称，在趋势开头（2026-11-25）：前一个中枢 A 向上离开（其后的回试没回到 A 的区间，第三类买点），
          其后的中枢 B 却与 A 扩张（回试只碰到 A 的震荡区间）：B 是 A 的扩张，不是新生，不能做上涨的第一个中枢。
          L21 第4段：第三类买点之后要么中枢扩张、形成更大级别的中枢，要么中枢新生、形成趋势，二者只有其一；
          L42 答疑8（2007-04-04）：新中枢的震荡与前一个中枢重叠，就要扩展成更大的中枢，趋势中的同级别中枢之间不会有
          任何重叠；L25 答疑5（2007-01-23）：次级别的回拉触及外围高点，就算构成更大级别的中枢。没有这一条时，B 一边
          与 A 扩张、一边做上涨的第一个中枢，A 被挤成首尾都是底的盘整，上一级在它中间多出一段连接。
          A 向下离开（B 在 A 的下方扩张，例如扩张中枢组之后的 V 型顶）不在此列，与 b 的条件相同。
       b、c 里的"离开"（_left_toward，2026-11-25）：有离开段、终点在区间那一边；或者没有离开段——形成中枢的第三段
       自己朝那个方向越出区间、下一段没回来（Step 5 把下一段算作两个中枢之间的连接，L54 第11段）。后一种与有离开段
       一样是离开之后的回试没回到区间（L20 第9段 第三类买卖点的形状）。002425.SZ 2025-04：中枢 [1.98, 2.02] 的第三段
       1.98↑2.10 冲出区间，2.10↓2.05 没回来，其后的中枢 [2.05, 2.09] 的震荡（DD 2.05）回到 2.10 之下、与它扩张——
       不算的话，后一个中枢去做上涨的第一个中枢，前一个盘整首尾都是底，上一级多出一段连接 2.10→2.05。第三段反向、
       只是终点不是段内极值才落在区间外的（例如向上的第三段冲高回落、收在 ZD 下方），不是朝那个方向离开。其后的中枢
       还要在那一边（_beyond）：在另一边说明离开之后走势又穿过了这个中枢，不是离开后回头扩张。
    3. 先保证中枢的确立，再让连接点在极值处（L99 第6段："划分的原则很明确，就是必须保证中枢的确立，在这前提下，
       可以根据结合律，使得连接中枢的走势保持最完美的形态"；2007-05-21 答疑4："通过结合律，都可以把归到你说的
       这种标准形式上，也就是连接点都是高、低点"）：
       a. 每个中枢的前三段都在同一段走势类型里：分界点只在"前一个中枢的第三段结束"到"后一个中枢开始"之间找；
          Step 5 按结合律改组以后（ChanConfig.pivot_assoc，L99 第5–6段的 a+b+c+d+e+(f+g+h)），"后一个中枢开始"
          可以就是进入它的走势的极值，分界点就落在极值上；
       b. 上涨的终点是这个范围里的最高点（顶），下跌是最低点（底）；
       c. 最后一个中枢开始时就已经是这段趋势的最高点（之后再没有更高的点）：它不属于这段趋势，属于其后的走势
          （例如 V 型顶上的那个中枢，属于其后的下跌）。
       d. 分解用的中枢（2026-11-30，_plan；TrendType.dpivots、turns）：Step 5 从左到右找到的中枢 Y，第一段或第二段的
          终点是转折点——从前一个中枢的第一段以来顺着那一段方向的严格新极值，其后三段都已完成、有重叠、都没越过它
          （_turn_starts）——按 L99 第5段（"整个的划分就可以变成a+b+c+d+e+（f+g+h）"）也可以从转折点起换一种组合，
          Y 之前的分界点就可以放在转折点上。改组的三段撞上后一个中枢 Z（Z 从这三段里开始）时：Z 与 Y 扩张、Z 的各段
          都碰到改组后的区间、Z 的回试不碰（_absorbs），Z 只是改组后这个中枢的延伸（L20 中心定理一），两者本来就合成
          高一级的中枢（走势级别延续定理二）——分解时当成一个中枢（_Merged：区间是改组后三段的，与前后中枢的关系按合起来
          的震荡区间重算）；不满足就不改组。Step 5 的中枢、第三类买卖点都不变，只是分解多了这些选择。
          688248.SH 5 分钟级别（页面线段）：从左到右找到的中枢是 51.63↓47.87↑60.85↓50.14（[50.14, 52.62]），最高点
          60.85 是它第二段的终点，被前三段夹住，分界点放不上去；Step 5 也不能改组（从 60.85 起的三段把它的离开段、
          回试都包了进去，会动到 52.65 的第三类买点）。分解时从 60.85 起的三段 [52.65, 57.94] 与后一个扩张的中枢
          [52.65, 56.54] 合成一个，它开始时就是最高点，按 c 属于其后的下跌：34.23↑60.85↓41.89，60.85 不再藏在
          一段走势里。
    4. 同向的两段趋势不能直接相连（L43 第3段："由于不允许'上涨+上涨'、'下跌+下跌'的情况"）：中间那个中枢
       算盘整，即 L16 的中继式"上涨+盘整+上涨"。
    5. 不在趋势里的中枢各自是一个盘整（L17 第7段）。相邻、彼此扩张的盘整合起来是一个中枢组（PivotGroup）——
       高一级的中枢（L20 走势级别延续定理二："更大级别缠中说禅走势中枢产生，当且仅当围绕连续两个同级别
       缠中说禅走势中枢产生的波动区间产生重叠"），已有 9 段的中枢单独也是。标准分解（非同级别分解）里
       "不允许盘整+盘整"（L38 第3段），所以 decomposition() 把同一个中枢组里的盘整合成一段"扩张"；
       trend_types 保留其中每一个盘整（L43 第13段："如果一定要按30分钟级别来进行同级别分解，那么该分解点
       就是那1分钟的背驰点"），单图递归用的就是它们。
    6. 边界都是线段的端点：趋势的起止点是它方向上的极值；两段盘整之间，默认与前一段的起点高低相反
       （前一段从底开始，就在顶处分开），这样相邻的走势类型首尾相接、一上一下。
       走势不能倒挂（2026-11-25）：连接点是高、低点（2007-05-21 答疑4），相邻的次级别走势在高、低点处相接
       （L20 第6段 a1=b1、b2=c2），从顶出发的一段要终于更低的底，从底出发的要终于更高的顶。默认的取法有两种情况
       不行：一是前一段会倒挂（例如中枢逐级抬高、震荡区间却重叠的一串盘整，从顶出发，可分界的底都比起点高）；二是
       后一段从这一点出发，到再下一个中枢开始之前（它自己中枢的前三段内部除外），没有更低的底（更高的顶）可走。
       这时改取另一类极值：前一段首尾同为顶（或同为底），和"上涨+盘整+下跌"中间那段盘整一样，Step 9 在中间与起点
       反向的极值处把它拆开。两类都不行就按默认。最后一段盘整的终点同样不倒挂。

中枢的方向（L23 答疑25："如果是向上的走势，里面的中枢一定是下-上-下的，向下的相反"）：Step 5 的中枢从左到右找，
趋势里可能出现上下上的中枢（第一段与趋势同向）。TrendType.oriented() 给出按方向重新组合的区间（往后挪一段），
只做标注，不改变分解——分解依据的中枢关系（L20 中心定理二）用的仍是 Step 5 的中枢（Step 5 的按结合律改组
只在结论都不变时才改，改了就按改组后的分解）。

同级别分解（L38、L39）是另一套规则：操作级别上不定义延伸、允许盘整+盘整，按 L39 的程式逐段比较。这一步没有做
（原因见 docs/step06 第6节）；TrendTypeBuilder 的 decomposer 参数是留给它的接口：签名与 decompose 相同。

当下性：分解只依赖线段和中枢（纯函数 decompose）。一段走势类型的组成和边界最多要看到它最后一个中枢之后的第三个中枢，
所以这几个中枢都已确认时，它就不会再变（TrendStatus.CONFIRMED；测试逐根检查）。这里数的是分解用的中枢（3.d）：
一个中枢能不能与后一个合并，要等后一个也确认了才定（_may_merge：回试在第五段以内才可能合并）。
"""
from collections import Counter
from enum import Enum
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

from .enums import Direction
from .move import Move
from .pivot import PivotRelation, _is_open, _new_extreme, relation_of
from .stage import Stage

UP, DOWN, EXPAND = PivotRelation.UP, PivotRelation.DOWN, PivotRelation.EXPAND


def _num(x: float) -> str:
    return ('%.4f' % x).rstrip('0').rstrip('.')


# ============================================================================ 枚举
class TrendKind(Enum):
    """走势类型（L17 第7–8段）。"""
    UP = 'up'          # 上涨
    DOWN = 'down'      # 下跌
    RANGE = 'range'    # 盘整

    @property
    def label(self) -> str:
        return {TrendKind.UP: '上涨', TrendKind.DOWN: '下跌', TrendKind.RANGE: '盘整'}[self]

    @property
    def sign(self) -> int:
        return 1 if self is TrendKind.UP else -1 if self is TrendKind.DOWN else 0

    @property
    def is_trend(self) -> bool:
        return self is not TrendKind.RANGE


class TrendStatus(Enum):
    """一段走势类型的确认程度。"""
    OPEN = 'open'              # 进行中：最后一段，终点随新的极值移动
    ENDED = 'ended'            # 已结束：其后已有下一段，但依据的中枢还可能变
    CONFIRMED = 'confirmed'    # 已确认：组成和边界依据的中枢都已确认，以后任何K线都改变不了它

    @property
    def label(self) -> str:
        return {TrendStatus.OPEN: '进行中', TrendStatus.ENDED: '已结束', TrendStatus.CONFIRMED: '已确认'}[self]


NOTE_LABEL = {
    'expand': '与下一个中枢扩张（震荡区间重叠，L20 中心定理二）',
    'reverse': '下一个中枢方向相反',
    'same_dir': '前一段是同向的趋势，不能直接再接一段同向趋势（L43 第3段），这个中枢算盘整（L16 中继式）',
    'upgraded': '已有 9 段，是高一级的中枢（L33 第2段），不能在本级别的趋势里',
    'case1': '它向趋势方向离开后，其后的中枢只回到它的震荡区间、与它扩张：它和后面的中枢一起算扩张'
             '（L29 第5段、第12段 a~+A~，L43 第13段）',
    'top_before': '中枢开始时就已经是这段趋势的极值，之后没有更极端的点：它属于其后的走势（L99 第6段：先保证中枢的'
                  '确立；2007-05-21 答疑4：连接点是高、低点）',
    'no_type': '分界范围里没有合适的顶（底）：它属于其后的走势',
    'shared': '与下一个中枢共用一段线段（Step 5 按 L61 第9段重新组合），两者之间没有分界范围：它属于其后的走势',
    'alone': '与它同向的下一个中枢不能留在趋势里（原因见下一个中枢），只剩它一个中枢，算盘整（L17 第7段）',
    'expanded': '前一个中枢朝这个方向离开后，它回头与前一个中枢扩张（震荡区间重叠，L20 中心定理二）：它是前一个中枢的'
                '扩张，不是新生，不能开始这个方向的趋势（L21 第4段，L42 答疑8；与 case1 对称）',
    'last': '后面还没有下一个中枢，暂时看不出是不是趋势',
    # 趋势为什么到此为止（记在其后的那个中枢上）
    'stop_expand': '与前一个中枢的震荡区间重叠（L20 中心定理二），不能接着这段趋势',
    'stop_reverse': '与前一个中枢反向，趋势到此为止',
    'stop_upgraded': '前一个中枢在趋势终点之后才延伸到 9 段（L33 第2段），这个中枢不能再接进这段趋势',
    # 分解时与前一个中枢合并（2026-11-30）
    'merged': '前一个中枢从转折点起换一种组合（L99 第5段）以后，这个中枢只是它的延伸（两者扩张，L20 走势级别延续定理二）：'
              '分解时当成同一个中枢；Step 5 的两个中枢与第三类买卖点不变',
}


# ============================================================================ 分解（纯函数）
class UnitSpec(NamedTuple):
    """分解出的一段走势类型：中枢 pivots[first..last]，线段 segments[start_at:end_at]（start_at / end_at 是端点序号：
    端点 k 是第 k 段线段的起点，最后一个端点是最后一段的终点）。notes：(中枢序号, 原因)（见 NOTE_LABEL）——
    趋势：其后那个中枢为什么没有接进来（趋势为什么到此为止）；盘整：这个中枢为什么不在趋势里。"""
    kind: TrendKind
    first: int
    last: int
    start_at: int
    end_at: int
    notes: Tuple[Tuple[int, str], ...]


class GroupSpec(NamedTuple):
    """中枢组：units[first..last]（相邻、彼此扩张的盘整；或者一个已有 9 段的盘整）。"""
    first: int
    last: int
    upgraded: bool


class _Points:
    """线段的端点序列：第 k 个端点是 segments[k].start，最后一个是 segments[-1].end。价格和顶底先取出来（从端点 lo 起），
    找极值时只查表。"""
    __slots__ = ('segs', 'n', 'lo', 'prices', 'tops')

    def __init__(self, segs: Sequence, cache: Optional[dict] = None, lo: int = 0):
        """cache：端点对象 → (价格, 是不是顶)。分型对象的价格和顶底不会变，增量构造时跨次复用，省掉重复的属性计算。
        lo：只取端点 lo 及以后（增量分解时前面的走势类型已确认，不再需要）。"""
        self.segs, self.n = segs, len(segs)
        self.lo = lo = max(0, min(lo, self.n))
        cache = {} if cache is None else cache
        prices, tops = [], []
        for k in range(lo, self.n + 1 if self.n else 0):
            p = segs[k].start if k < self.n else segs[-1].end
            v = cache.get(p)
            if v is None:
                t = getattr(p, 'is_top', None)
                if t is None:                              # 没有顶底标记的端点：看从它出发的那段的方向
                    t = segs[k].direction is Direction.DOWN if k < self.n else segs[-1].direction is Direction.UP
                    v = (p.price, bool(t))                 # 与方向有关，不缓存
                else:
                    v = cache[p] = (p.price, bool(t))
            prices.append(v[0])
            tops.append(v[1])
        self.prices, self.tops = prices, tops

    def point(self, k: int):
        return _point(self.segs, k)

    def price(self, k: int) -> float:
        return self.prices[k - self.lo]

    def is_top(self, k: int) -> bool:
        return self.tops[k - self.lo]

    def extreme(self, lo: int, hi: int, d: int, typed: bool = True) -> Optional[int]:
        """端点 lo..hi（含）里 d 方向最极端的点（d=1 最高、-1 最低，同价取先）；typed：只在顶（d=1）或底（d=-1）里找，
        没有就返回 None。"""
        prices, tops, want, off = self.prices, self.tops, d > 0, self.lo
        best, bp = None, 0.0
        for k in range(max(lo, off), min(hi, self.n) + 1):
            if typed and tops[k - off] is not want:
                continue
            p = prices[k - off]
            if best is None or (p - bp) * d > 0:
                best, bp = k, p
        return best


def _point(segs: Sequence, k: int):
    """第 k 个端点（k = len(segs) 时是最后一段的终点）。"""
    return segs[k].start if k < len(segs) else segs[-1].end


# ============================================================================ 分解用的中枢（2026-11-30）
def _turn_starts(segs: Sequence, p, ref: int) -> Tuple[int, ...]:
    """中枢 p 可以从哪几个转折点起换一种组合（L99 第5段："在a+b+c+d+e+f后又有g\\h，f\\g\\h构成1分钟中枢，那么整个的
    划分就可以变成a+b+c+d+e+（f+g+h），这样，原来的线段类上涨就可以保持了"）：p 的第一段或第二段的终点，是从 ref
    （前一个中枢的第一段）起顺着那一段方向的严格新极值（同价不算，也是那一段自己的极值），从它起的三段都已完成、都不是
    连接、有重叠、都没越过它（它是转折点）。返回这三段的第一段的序号，也就是转折点的端点序号。已有 9 段的中枢不这样换。
    分组时同样认这几处（core/recursion.py 的 _turn_regroups）。"""
    if getattr(p, 'upgraded', False):
        return ()
    out = []
    for k in (1, 2):
        j = p.first + k
        if j - 1 <= ref or j + 3 > len(segs):
            continue                                       # 数据最开头的第一段不知道从哪里来：它的终点不算
        three = segs[j:j + 3]
        if any(getattr(m, 'sub', False) or _is_open(m) for m in three):
            continue
        if max(m.low for m in three) > min(m.high for m in three):
            continue
        if not _new_extreme(segs, ref, j - 1):
            continue
        x = _point(segs, j).price
        if (min(m.low for m in three) < x) if segs[j - 1].direction is Direction.DOWN else \
                (max(m.high for m in three) > x):
            continue                                       # 其后三段越过了它：它不是转折点
        out.append(j)
    return tuple(out)


def _touch(m, zd: float, zg: float) -> bool:
    return m.low <= zg and m.high >= zd


def _absorbs(segs: Sequence, j: int, Z) -> bool:
    """从转折点 j 起改组的三段撞上了后一个中枢 Z 的前三段时，Z 是不是改组后这个中枢的延伸：Z 与前一个中枢扩张（L20 中心
    定理二）、不是 9 段中枢，j 之后到 Z 为止的各段都碰到改组后的区间（L20 中心定理一），Z 之后的那段不碰。"""
    if Z.relation is not EXPAND or getattr(Z, 'upgraded', False) or Z.first >= j + 3 or not hasattr(Z, 'stop'):
        return False
    three = segs[j:j + 3]
    zg, zd = min(m.high for m in three), max(m.low for m in three)
    if not all(_touch(m, zd, zg) for m in segs[j + 3:Z.stop]):
        return False
    return Z.back is None or Z.back >= len(segs) or not _touch(segs[Z.back], zd, zg)


class _Merged:
    """分解用的中枢（2026-11-30）：中枢 Y 从转折点起改组（_turn_starts，L99 第5段）以后，改组的三段撞上了后一个中枢 Z 的
    前三段，而 Z 只是改组后这个中枢的延伸（_absorbs）——两者扩张，本来就合成高一级的中枢（L20 走势级别延续定理二）。
    分解时把 Y、Z 当成同一个中枢：区间是改组后三段的，震荡、离开、回试到 Z 为止，与前后中枢的关系按合起来的震荡区间重算。
    Step 5 的两个中枢、它们的第三类买卖点都不变（L21 第4段：第三类买卖点之后扩张是结果，不回头抹掉信号）。
    只有分解用到的属性（与 Pivot 同名）。"""
    __slots__ = ('base', 'absorbed', 'index', 'first', 'shift', 'parts', 'zg', 'zd', 'left', 'stop', 'back',
                 'relation')

    def __init__(self, segs: Sequence, Y, Z, j: int):
        self.base, self.absorbed = Y, Z
        self.index = Y.index
        self.first, self.shift = j, 0
        self.parts = list(segs[j:Z.stop])
        three = self.parts[:3]
        self.zg, self.zd = min(m.high for m in three), max(m.low for m in three)
        self.left = not (self.zd <= self.parts[-1].end.price <= self.zg)
        self.stop, self.back = Z.stop, Z.back
        self.relation = None              # type: Optional[PivotRelation]

    @property
    def has_leave(self) -> bool:
        return self.left and len(self.parts) >= 4

    @property
    def swings(self) -> list:
        return self.parts[:-1] if self.has_leave else self.parts

    @property
    def side(self) -> Optional[int]:
        if not self.left:
            return None
        return 1 if self.parts[-1].end.price > self.zg else -1

    @property
    def direction(self) -> Direction:
        return self.parts[0].direction

    @property
    def gg(self) -> float:
        return max(m.high for m in self.swings[0::2])

    @property
    def dd(self) -> float:
        return min(m.low for m in self.swings[0::2])

    @property
    def done(self) -> int:
        return sum(1 for m in self.swings if not _is_open(m))

    @property
    def count(self) -> int:
        return len(self.swings)

    @property
    def upgraded(self) -> bool:
        return self.done >= 9

    @property
    def is_confirmed(self) -> bool:
        return self.base.is_confirmed and self.absorbed.is_confirmed

    def __repr__(self) -> str:
        return '中枢#%d+#%d[%s, %s 从 %d]' % (self.base.index, self.absorbed.index, _num(self.zd), _num(self.zg), self.first)


class _Rel:
    """分解用的中枢：Step 5 的中枢本身，只是前一个分解用的中枢是 _Merged，与它的关系按合起来的震荡区间重算。"""
    __slots__ = ('_p', 'relation')

    def __init__(self, p, relation):
        self._p, self.relation = p, relation

    def __getattr__(self, name):
        return getattr(self._p, name)

    def __repr__(self) -> str:
        return repr(self._p)


def _confirmed(p) -> bool:
    return bool(getattr(p, 'is_confirmed', False))


def _may_merge(Y) -> bool:
    """Y 与后一个中枢能不能合成 _Merged（与后一个中枢有关）：从转折点改组的三段最远到 Y 的第五段，后一个中枢最早从 Y 的
    回试那一段开始（Step 5 的 next_start），回试在第五段以内才可能撞上。"""
    back = getattr(Y, 'back', None)
    return not getattr(Y, 'upgraded', False) and back is not None and back <= Y.first + 4


def _plan(segs: Sequence, P: Sequence, k0: int = 0, prev=None, regroup: bool = True):
    """分解用的中枢（2026-11-30），从 P[k0] 起；prev：P[k0] 之前的那个分解用的中枢。返回 (D, cover, turns, final)：
    D[i] 覆盖 P[cover[i][0]..cover[i][1]]（_Merged 覆盖两个，其余就是 Step 5 的中枢本身，前一个是 _Merged 时包一层 _Rel）；
    turns[i]：D[i] 是 Step 5 的中枢本身时，它从转折点起换组合的几处（不撞上后一个中枢的，_turn_starts）——它之前的分界点
    也可以放在那里；final[i]：D[i] 以后不会再变（覆盖的中枢都已确认，与后一个能不能合并也定了）。
    新极值从前一个分解用的中枢的第一段算起（Step 9 分组时同样，core/recursion.py 的 _pivot_refs）。
    regroup=False（ChanConfig.trend_turns=False）：不换，D 就是 Step 5 的中枢。"""
    if not regroup:
        D = list(P[k0:])
        return D, [(k, k) for k in range(k0, len(P))], [()] * len(D), [_confirmed(p) for p in D]
    D, cover, turns, final = [], [], [], []
    m, k = len(P), k0
    while k < m:
        Y = P[k]
        Z = P[k + 1] if k + 1 < m else None
        ref = prev.first - getattr(prev, 'shift', 0) if prev is not None else 0
        ok, mj = [], None
        for j in _turn_starts(segs, Y, ref):
            if Z is None or Z.first >= j + 3:
                ok.append(j)
            elif mj is None and _absorbs(segs, j, Z):
                mj = j
        if mj is not None:
            d = _Merged(segs, Y, Z, mj)
            d.relation = relation_of(prev, d) if prev is not None else None
            cover.append((k, k + 1))
            turns.append(())
            final.append(_confirmed(Y) and _confirmed(Z))
            k += 2
        else:
            d = _Rel(Y, relation_of(prev, Y)) if isinstance(prev, _Merged) else Y
            cover.append((k, k))
            turns.append(tuple(ok))
            final.append(_confirmed(Y) and (not _may_merge(Y) or (Z is not None and _confirmed(Z))))
            k += 1
        D.append(d)
        prev = d
    return D, cover, turns, final


def _pick(pts: '_Points', lo: int, hi: int, extra: Sequence[int], d: int, typed: bool = True) -> Optional[int]:
    """端点 lo..hi，再加上 extra 里比 hi 晚的几处（后一个中枢从转折点起换组合的起点，_plan 的 turns）里 d 方向最极端的点
    （同 _Points.extreme：只在顶或底里找，同价取先）。"""
    b = pts.extreme(lo, hi, d, typed)
    for k in extra:
        if k <= hi or k < lo or k > pts.n:
            continue
        if typed and pts.is_top(k) is not (d > 0):
            continue
        if b is None or (pts.price(k) - pts.price(b)) * d > 0:
            b = k
    return b


def _swings_done_before(p, point: int) -> int:
    """中枢 p 在端点 point 之前（含）结束的已完成震荡段数。"""
    n = 0
    for i, s in enumerate(p.swings):
        if p.first + i + 1 > point:
            break
        if not getattr(s, 'is_open', False):
            n += 1
    return n


def _rel(pivots: Sequence, k: int) -> Optional[PivotRelation]:
    return pivots[k].relation if 0 < k < len(pivots) else None


def _must_leave(pts: _Points, P: Sequence, j: int, d: int, J: Optional[Sequence] = None) -> Optional[str]:
    """趋势（方向 d）的最后一个中枢 P[j] 要不要离开这段趋势，返回原因（见 NOTE_LABEL）或 None。
    J：各中枢从转折点起换组合的几处（_plan 的 turns），下一个中枢的这几处也在分界范围里。"""
    X = P[j]
    hi = P[j + 1].first if j + 1 < len(P) else pts.n
    if hi < X.first + 3:
        return 'shared'                                    # 与下一个中枢共用线段：没有分界范围
    e = _pick(pts, X.first + 3, hi, J[j + 1] if J and j + 1 < len(P) else (), d)
    if e is None:
        return 'no_type'
    f = X.first
    if (pts.is_top(f) == (d > 0) and f + 2 <= pts.n and (pts.price(f) - pts.price(e)) * d > 0
            and (pts.price(f) - pts.price(f + 2)) * d >= 0):
        return 'top_before'                                # 3c：极值在这个中枢开始处，之后再没有更极端的点
    if j + 1 < len(P) and P[j + 1].relation is EXPAND and _left_toward(X, d) and _beyond(X, P[j + 1], d):
        return 'case1'                                     # 2b：L29 第5段、第12段
    if _swings_done_before(X, e) >= 9:
        return 'upgraded'                                  # 2a：终点之前已有 9 段（L33）
    return None


_LEAVE = ('case1', 'top_before', 'no_type', 'shared', 'upgraded')   # 趋势的最后一个中枢离开的原因（_must_leave）


def _left_toward(X, d: int) -> bool:
    """中枢 X 朝 d 方向离开了（规则 2b、2c 的"离开"，模块说明）：有离开段、终点在区间 d 那一边；或者没有离开段，形成
    中枢的第三段自己朝 d 方向越出区间（Step 5 里下一段没回来，是两个中枢之间的连接，L54 第11段）。第三段反向、只是
    终点不是段内极值才落在区间外的，不算。"""
    if X.side != d:
        return False
    if X.has_leave:
        return True
    last = X.parts[-1]
    return (last.end.price - last.start.price) * d > 0


def _beyond(X, Y, d: int) -> bool:
    """Y 在 X 的 d 方向那边：区间整个在 X 之上（d = 1）或之下（d = -1）。扩张关系（L20 中心定理二）里两个中枢的区间不重叠，
    Y 不在这边就在那边；在那边说明 X 离开之后走势又穿回 X、到了另一边，回试回到了区间，不是"离开后回头扩张"。"""
    return Y.zd > X.zg if d > 0 else Y.zg < X.zd


def _expanded(P: Sequence, k: int, d: int) -> bool:
    """规则 2c：P[k] 是前一个中枢朝 d 方向离开后、在 d 那边回头与它扩张出来的（与 case1 对称），不能做 d 方向趋势的
    第一个中枢。"""
    if k <= 0 or P[k].relation is not EXPAND:
        return False
    return _left_toward(P[k - 1], d) and _beyond(P[k - 1], P[k], d)


def _has_path(pts: _Points, c: int, Y, zf: int, first: Optional[int] = None) -> bool:
    """从端点 c 出发，到端点 zf 为止（中枢 Y 的前三段内部的端点除外；first：Y 从转折点起换了组合时，那三段的第一段），
    有没有比 c 更远的反向点：c 是顶，后面要有更低的底；c 是底，后面要有更高的顶（规则 6：后一段从分界点出发要有路可走）。"""
    top, pc = pts.is_top(c), pts.price(c)
    f = Y.first if first is None else first
    for k in range(c + 1, min(zf, pts.n) + 1, 2):
        if f < k < f + 3:
            continue
        p = pts.price(k)
        if (p < pc) if top else (p > pc):
            return True
    return False


def _range_turn(pts: _Points, s: int, lo: int, hi: int, Y, zf: int, extra: Sequence[int] = ()) -> int:
    """两段盘整之间的分界点取顶（1）还是取底（-1），规则 6。默认与前一段的起点 s 高低相反；这样前一段会倒挂（终点
    不比起点更低/更高），或后一段从分界点出发到 zf（再下一个中枢开始）之前无路可走，就改取另一类极值（前一段首尾
    同为顶或同为底）。两类都不行就按默认。extra：Y 从转折点起换组合的几处（也可以是分界点，_pick）。"""
    want = -1 if pts.is_top(s) else 1
    for w in (want, -want):
        c = _pick(pts, lo, hi, extra, w)
        if c is None:
            continue
        if w == want and (pts.price(c) - pts.price(s)) * want <= 0:
            continue                                       # 前一段会倒挂
        if not _has_path(pts, c, Y, zf, c if c > hi else None):
            continue                                       # 后一段从 c 出发无路可走
        return w
    return want


def decompose(segments: Sequence, pivots: Sequence, cache: Optional[dict] = None, turns: bool = True
              ) -> Tuple[List[UnitSpec], List[GroupSpec]]:
    """标准分解（规则见模块说明）：线段、线段中枢 → 走势类型与中枢组。只读传进来的数据（cache 见 _Points）。
    先把 Step 5 的中枢换成分解用的中枢（_plan：从转折点起换组合、与后一个扩张的中枢合并，2026-11-30；turns=False 不换，
    ChanConfig.trend_turns）。"""
    if not pivots or not segments:
        return [], []
    D, cover, J, _ = _plan(segments, pivots, regroup=turns)
    units = _units(_Points(segments, cache), D, J=J)
    return _to_p(units, cover), _groups(units, D)


def _to_p(units: Sequence[UnitSpec], cover: Sequence[Tuple[int, int]], off: int = 0) -> List[UnitSpec]:
    """分解用中枢的序号 → Step 5 的中枢序号（cover，D 的第 off 个起）。合并的中枢记一条 (Z 的序号, 'merged')。"""
    out = []
    for t in units:
        c0, c1 = cover[t.first - off], cover[t.last - off]
        notes = tuple((cover[p - off][0], w) for p, w in t.notes)
        notes += tuple((cover[i - off][1], 'merged') for i in range(t.first, t.last + 1)
                       if cover[i - off][0] != cover[i - off][1])
        out.append(UnitSpec(t.kind, c0[0], c1[1], t.start_at, t.end_at, notes))
    return out


def _units(pts: _Points, P: Sequence, k0: int = 0, prev: Optional[int] = None, s0: Optional[int] = None,
           seed: Optional[str] = None, J: Optional[Sequence] = None) -> List[UnitSpec]:
    """从中枢 k0 起分解出走势类型（规则 1–4、6）。k0 > 0 用于增量：前面的走势类型已确认、不会再变，
    prev 是紧挨着的前一段若是趋势的方向，s0 是第一段的起点（前一段的终点），seed 是中枢 k0 被前一段截掉的原因
    （_LEAVE 之一，没有为 None）。从头分解与从 k0 接着分解，结果相同（测试逐根核对）。
    P 是分解用的中枢（_plan 的 D），J 是它们从转折点起换组合的几处（_plan 的 turns）：一段走势类型的分界点可以放到
    后一段第一个中枢的这几处（L99 第5段），那个中枢就由从转折点起的三段成立。"""
    m = len(P)
    # ---------------------------------------------------------------- 第一遍：趋势（规则 1–4）
    runs = {}                                              # 第一个中枢序号 → (方向, 最后一个中枢序号, 截断)
    notes = {k0: seed} if seed else {}                     # 中枢序号 → 它为什么不在趋势里
    partner = {}                                           # 'alone' 的中枢 → 同向的下一个中枢为什么离开
    k = k0                                                 # prev：紧挨着的前一段若是趋势，它的方向
    while k < m:
        r = _rel(P, k + 1)
        if r is None:
            notes.setdefault(k, 'last')
            prev, k = None, k + 1
            continue
        if r is EXPAND:
            notes.setdefault(k, 'expand')
            prev, k = None, k + 1
            continue
        if P[k].upgraded:
            notes.setdefault(k, 'upgraded')
            prev, k = None, k + 1
            continue
        d = 1 if r is UP else -1
        if _expanded(P, k, d):
            notes.setdefault(k, 'expanded')               # 2c：前一个中枢的扩张，不能开始这段趋势
            prev, k = None, k + 1
            continue
        if prev == d:
            notes.setdefault(k, 'same_dir')
            prev, k = None, k + 1
            continue
        j = k + 1
        while j + 1 < m and P[j + 1].relation is r and not P[j].upgraded:
            j += 1
        cut = None                                         # (中枢序号, 原因)：趋势为什么到此为止
        while j > k:
            why = _must_leave(pts, P, j, d, J)
            if why is None:
                break
            notes[j] = why
            cut = (j, why)
            j -= 1
        if j == k:
            notes.setdefault(k, 'alone')
            partner[k] = cut
            prev, k = None, k + 1
            continue
        if cut is None and j + 1 < m:
            rr = P[j + 1].relation
            cut = (j + 1, 'stop_expand' if rr is EXPAND else 'stop_reverse' if rr is not r else 'stop_upgraded')
        runs[k] = (d, j, cut)
        prev, k = d, j + 1
    # ---------------------------------------------------------------- 第二遍：单元
    kinds, spans = [], []                                  # spans：(first, last)
    q = k0
    while q < m:
        if q in runs:
            d, j, _ = runs[q]
            kinds.append(TrendKind.UP if d > 0 else TrendKind.DOWN)
            spans.append((q, j))
            q = j + 1
        else:
            kinds.append(TrendKind.RANGE)
            spans.append((q, q))
            q += 1
    u = len(kinds)
    if u == 0:
        return []
    # ---------------------------------------------------------------- 第三遍：边界（规则 3、6）
    trend = [x is not TrendKind.RANGE for x in kinds]
    starts, ends = [0] * u, [0] * u
    p0 = P[spans[0][0]]
    if s0 is not None:
        starts[0] = s0
    else:
        if trend[0]:
            d0 = -kinds[0].sign
        else:                                              # 下上下：进入段向上，起点是低点；上下上反之
            d0 = -1 if p0.direction is Direction.DOWN else 1
        b0 = pts.extreme(0, p0.first, d0)
        starts[0] = b0 if b0 is not None else p0.first
    for i in range(u - 1):
        X, Y = P[spans[i][1]], P[spans[i + 1][0]]
        lo, hi = X.first + 3, Y.first
        if lo > hi:                                        # 共用线段（Step 5 的重新组合）：在两者之间找
            lo, hi = hi, lo
        lo = max(lo, starts[i] + 1)                        # 每段至少一段线段
        if starts[i] > P[spans[i][0]].first:               # 这段从转折点开始：第一个中枢由从它起的三段成立
            lo = max(lo, starts[i] + 3)
        extra = J[spans[i + 1][0]] if J else ()            # Y 从转折点起换组合的几处（L99 第5段）
        if trend[i]:
            want = kinds[i].sign
        elif trend[i + 1]:
            want = -kinds[i + 1].sign
        else:                                              # 两段盘整之间：默认与前一段的起点高低相反，不倒挂
            zf = P[spans[i + 2][0]].first if i + 2 < u else pts.n
            want = _range_turn(pts, starts[i], lo, hi, Y, zf, extra)
        b = _pick(pts, lo, hi, extra, want)
        if b is None:
            b = pts.extreme(lo, max(hi, lo), want, typed=False)
        ends[i] = starts[i + 1] = b
    X = P[spans[-1][1]]
    want = kinds[-1].sign if trend[-1] else (-1 if pts.is_top(starts[-1]) else 1)
    lo = max(X.first + 3, starts[-1] + (3 if starts[-1] > P[spans[-1][0]].first else 1))
    e = pts.extreme(lo, pts.n, want)
    if not trend[-1] and e is not None and (pts.price(e) - pts.price(starts[-1])) * want <= 0:
        e2 = pts.extreme(lo, pts.n, -want)                 # 最后一段盘整也不倒挂：首尾同为顶（底）
        if e2 is not None:
            e = e2
    ends[-1] = e if e is not None else pts.n
    units = []
    for i in range(u):
        a, b = spans[i]
        if trend[i]:
            cut = runs[a][2]
            ns = (cut,) if cut is not None else ()
        else:
            ns = ((a, notes[a]),) if a in notes else ()
            if partner.get(a) is not None:
                ns += (partner[a],)
        units.append(UnitSpec(kinds[i], a, b, starts[i], ends[i], ns))
    return units


def _groups(units: Sequence[UnitSpec], P: Sequence) -> List[GroupSpec]:
    """中枢组（规则 5）：相邻、彼此扩张的盘整；已有 9 段的盘整单独也是。"""
    groups, u, i = [], len(units), 0
    while i < u:
        if units[i].kind is not TrendKind.RANGE:
            i += 1
            continue
        j = i
        while j + 1 < u and units[j + 1].kind is TrendKind.RANGE and P[units[j + 1].first].relation is EXPAND:
            j += 1
        up = any(P[units[t].first].upgraded for t in range(i, j + 1))
        if j > i or up:
            groups.append(GroupSpec(i, j, up))
        i = j + 1
    return groups


# ============================================================================ 走势类型（实体）
class _Extreme:
    """段内极值不在端点上、线段又没给出那个点时的替身：价格是极值，位置借用最近的端点。"""
    __slots__ = ('price', 'index', 'raw_index', 'time', 'is_top')

    def __init__(self, price: float, near):
        self.price = price
        self.index, self.raw_index = getattr(near, 'index', 0), getattr(near, 'raw_index', 0)
        self.time, self.is_top = getattr(near, 'time', None), getattr(near, 'is_top', None)


class OrientedPivot(NamedTuple):
    """趋势里按方向重新组合的中枢（L23 答疑25：向上的走势里中枢一定是下-上-下的，向下的相反）。

    pivot     Step 5 的中枢；first：重新组合后的第一段（线段序号）；zg / zd / gg / dd：重新组合后的区间与震荡区间
    shifted   往后挪了一段（Step 5 的中枢第一段与趋势同向）
    ok        挪后的三段仍有重叠（False：挪不了，保持原样）"""
    pivot: object
    first: int
    zg: float
    zd: float
    gg: float
    dd: float
    shifted: bool
    ok: bool


class TrendType(Move):
    """一段走势类型（L17）。是 Move：单图递归时它就是上一级的次级别走势（level_moves）。

    kind          上涨 / 下跌 / 盘整（TrendKind）
    pivots        其中的中枢（Step 5 的线段中枢，按时间顺序）；first / last 是它们在中枢序列里的序号
    start_at / end_at  起止端点在线段端点序列里的序号；segments 是其中的线段
    start / end   起止端点（分型）；high / low 段内实际的最高、最低价，high_point / low_point 是它们所在的点
                  （起点、终点不是段内极值时，画图用来标出真正的极值，L99 第6段：中枢的确立优先）
    status        进行中 / 已结束 / 已确认（TrendStatus）；created_at / ended_at / confirmed_at：处理到第几根原始K线
    notes         (中枢序号, 原因)：趋势在哪里截断、中枢为什么不是趋势（NOTE_LABEL）
    group         所在的中枢组（盘整的中枢与相邻的盘整扩张时），没有为 None
    dpivots       分解用的中枢（_plan，2026-11-30）：多数就是 pivots；从转折点起换组合后与后一个扩张的中枢合并的，是一个
                  _Merged。dfirst 是第一个在全部分解用中枢里的序号；turns：第一个分解用中枢从转折点起换组合的几处（这段
                  走势类型的起点可以是其中之一，那个中枢就由从转折点起的三段成立）。Step 9 分组按这些"""
    __slots__ = ('index', 'level', 'kind', 'first', 'last', 'pivots', 'start_at', 'end_at', '_start', '_end',
                 '_segments', '_high', '_low', 'high_at', 'low_at', 'high_point', 'low_point', 'status', 'notes',
                 'group', 'created_at', 'ended_at', 'confirmed_at', 'dpivots', 'dfirst', 'turns')

    def __init__(self, index: int, level: str, spec: UnitSpec, segments: Sequence, pivots: Sequence, at: int):
        self.index = index
        self.level = level
        self.status = TrendStatus.OPEN
        self.group = None             # type: Optional[PivotGroup]
        self.created_at = at
        self.ended_at = None          # type: Optional[int]
        self.confirmed_at = None      # type: Optional[int]
        self.set_spec(spec, segments, pivots)

    def set_spec(self, spec: UnitSpec, segments: Sequence, pivots: Sequence) -> None:
        self.kind, self.first, self.last, self.start_at, self.end_at, self.notes = spec
        self.pivots = list(pivots[spec.first:spec.last + 1])
        self.dpivots, self.dfirst, self.turns = self.pivots, spec.first, ()   # TrendTypeBuilder 再按 _plan 设
        self._start, self._end = _point(segments, spec.start_at), _point(segments, spec.end_at)
        self._segments = list(segments[spec.start_at:spec.end_at])
        hi = lo = spec.start_at
        hpt = lpt = self._start
        for k in range(spec.start_at + 1, spec.end_at + 1):
            pt = _point(segments, k)
            if pt.price > hpt.price:
                hi, hpt = k, pt
            if pt.price < lpt.price:
                lo, lpt = k, pt
        for sg in self._segments:                          # 线段起点不是段内极值时（L78 第16段）
            if sg.high > hpt.price:
                hpt = getattr(sg, 'high_point', None) or _Extreme(sg.high, hpt)
            if sg.low < lpt.price:
                lpt = getattr(sg, 'low_point', None) or _Extreme(sg.low, lpt)
        self._high, self._low = hpt.price, lpt.price
        self.high_at, self.low_at = hi, lo
        self.high_point, self.low_point = hpt, lpt

    def spec(self) -> UnitSpec:
        return UnitSpec(self.kind, self.first, self.last, self.start_at, self.end_at, self.notes)

    # ------------------------------------------------------------------ Move 接口
    @property
    def start(self):
        return self._start

    @property
    def end(self):
        return self._end

    @property
    def is_confirmed(self) -> bool:
        return self.status is TrendStatus.CONFIRMED

    @property
    def is_open(self) -> bool:
        return self.status is TrendStatus.OPEN

    @property
    def direction(self) -> Direction:
        if self.kind is TrendKind.UP:
            return Direction.UP
        if self.kind is TrendKind.DOWN:
            return Direction.DOWN
        return Direction.UP if self._end.price > self._start.price else Direction.DOWN

    @property
    def high(self) -> float:
        return self._high

    @property
    def low(self) -> float:
        return self._low

    # ------------------------------------------------------------------ 走势类型自己的
    @property
    def segments(self) -> list:
        return self._segments

    @property
    def segment_count(self) -> int:
        return self.end_at - self.start_at

    @property
    def is_trend(self) -> bool:
        return self.kind.is_trend

    @property
    def name(self) -> str:
        return '%s%s' % (self.level, self.kind.label) if self.level else self.kind.label

    @property
    def start_is_extreme(self) -> bool:
        """起点是不是段内极值（上涨的起点应是最低点；盘整看起点是顶还是底）。"""
        p = self._start.price
        if self.kind is TrendKind.UP:
            return p <= self._low
        if self.kind is TrendKind.DOWN:
            return p >= self._high
        return p >= self._high if getattr(self._start, 'is_top', False) else p <= self._low

    @property
    def end_is_extreme(self) -> bool:
        p = self._end.price
        if self.kind is TrendKind.UP:
            return p >= self._high
        if self.kind is TrendKind.DOWN:
            return p <= self._low
        return p >= self._high if getattr(self._end, 'is_top', False) else p <= self._low

    @property
    def zones(self) -> List[Tuple[float, float]]:
        return [(p.zd, p.zg) for p in self.pivots]

    def oriented(self) -> List[OrientedPivot]:
        """按 L23 答疑25 重新组合方向后的中枢（只对趋势；盘整没有方向，L31 答疑，原样给出）。
        第一段与趋势同向的中枢往后挪一段：用它的第 2–4 段（都在这个中枢里、也都在这段走势类型里）组成下上下
        （下跌里是上下上）；三段没有重叠就挪不了，保持原样（ok=False）。"""
        out = []
        want = Direction.DOWN if self.kind is TrendKind.UP else Direction.UP
        for p in self.pivots:
            if not self.is_trend or p.direction is want:
                out.append(OrientedPivot(p, p.first, p.zg, p.zd, p.gg, p.dd, False, True))
                continue
            i = p.first + 1
            parts = p.parts[1:4]
            if len(parts) == 3 and i + 3 <= self.end_at and i >= self.start_at:
                zg, zd = min(s.high for s in parts), max(s.low for s in parts)
                if zd <= zg:
                    z = p.swings[1::2] or parts[0::2]
                    out.append(OrientedPivot(p, i, zg, zd, max(s.high for s in z), min(s.low for s in z), True, True))
                    continue
            out.append(OrientedPivot(p, p.first, p.zg, p.zd, p.gg, p.dd, False, False))
        return out

    def note_text(self) -> List[str]:
        return ['中枢 #%d：%s' % (p, NOTE_LABEL.get(w, w)) for p, w in self.notes]

    def explain(self) -> str:
        ids = '、'.join('#%d' % p.index for p in self.pivots)
        s = '%s #%d：%s → %s（线段 #%d–#%d，%d 段），中枢 %s，%s' % (
            self.name, self.index, _num(self._start.price), _num(self._end.price), self.start_at, self.end_at - 1,
            self.segment_count, ids, self.status.label)
        if self.is_trend and len(self.pivots) >= 2:
            pairs = []
            for a, b in zip(self.pivots, self.pivots[1:]):
                if self.kind is TrendKind.UP:
                    pairs.append('#%d 的 DD %s > #%d 的 GG %s' % (b.index, _num(b.dd), a.index, _num(a.gg)))
                else:
                    pairs.append('#%d 的 GG %s < #%d 的 DD %s' % (b.index, _num(b.gg), a.index, _num(a.dd)))
            s += '；%s（L20 中心定理二）' % '，'.join(pairs)
        if self.group is not None:
            s += '；属于中枢组 #%d（%s）' % (self.group.index, self.group.label)
        if not self.start_is_extreme or not self.end_is_extreme:
            s += '；%s不是段内极值' % ('起点' if not self.start_is_extreme else '终点')
        for t in self.note_text():
            s += '；' + t
        return s

    def view(self) -> 'TrendView':
        return TrendView(self, self.index, self.kind, self.first, self.last, self.start_at, self.end_at,
                         self._start.price, self._end.price, self.status,
                         self.group.index if self.group is not None else None)

    def to_dict(self) -> dict:
        return {
            'index': self.index, 'kind': self.kind.value, 'first': self.first, 'last': self.last,
            'pivots': [p.index for p in self.pivots], 'start_at': self.start_at, 'end_at': self.end_at,
            'start': self._start.raw_index, 'end': self._end.raw_index,
            'start_price': self._start.price, 'end_price': self._end.price, 'high': self._high, 'low': self._low,
            'status': self.status.value, 'group': self.group.index if self.group is not None else None,
            'notes': [list(x) for x in self.notes], 'created_at': self.created_at, 'ended_at': self.ended_at,
            'confirmed_at': self.confirmed_at,
        }

    def __repr__(self) -> str:
        return '%s#%d[%s→%s 中枢%s %s]' % (self.kind.label, self.index, _num(self._start.price), _num(self._end.price),
                                         ','.join(str(p.index) for p in self.pivots), self.status.value)


class PivotGroup:
    """中枢组：相邻、彼此扩张的盘整（或者一个已有 9 段的盘整）——高一级的中枢（L20 走势级别延续定理二、L33）。
    标准分解在本级别把它记作一段"扩张"（decomposition()）。

    units / pivots   其中的盘整及其中枢
    gg / dd          震荡区间（各中枢 GG 的最大、DD 的最小）；zone：各中枢区间的共同重叠 (ZD, ZG)，没有为 None
    drift            区间的走向：'上移'（后一个中枢的区间整个在前一个之上，逐个都是）/ '下移' / '震荡'
    status           与最后一段盘整相同（中枢组还会不会继续变大，要看其后的一段）"""
    __slots__ = ('index', 'level', 'units', 'upgraded', 'status')

    def __init__(self, index: int, level: str, units: list, upgraded: bool):
        self.index, self.level, self.units, self.upgraded = index, level, units, upgraded
        self.status = units[-1].status

    @property
    def pivots(self) -> list:
        return [p for t in self.units for p in t.pivots]

    @property
    def gg(self) -> float:
        return max(p.gg for p in self.pivots)

    @property
    def dd(self) -> float:
        return min(p.dd for p in self.pivots)

    @property
    def zone(self) -> Optional[Tuple[float, float]]:
        zd = max(p.zd for p in self.pivots)
        zg = min(p.zg for p in self.pivots)
        return (zd, zg) if zd <= zg else None

    @property
    def drift(self) -> str:
        ps = self.pivots
        if len(ps) < 2:
            return '震荡'
        if all(b.zd > a.zg for a, b in zip(ps, ps[1:])):
            return '上移'
        if all(b.zg < a.zd for a, b in zip(ps, ps[1:])):
            return '下移'
        return '震荡'

    @property
    def start(self):
        return self.units[0].start

    @property
    def end(self):
        return self.units[-1].end

    @property
    def start_at(self) -> int:
        return self.units[0].start_at

    @property
    def end_at(self) -> int:
        return self.units[-1].end_at

    @property
    def high(self) -> float:
        return max(t.high for t in self.units)

    @property
    def low(self) -> float:
        return min(t.low for t in self.units)

    @property
    def is_trend(self) -> bool:
        return False

    @property
    def kind_label(self) -> str:
        return '扩张'

    @property
    def name(self) -> str:
        return '%s扩张' % self.level if self.level else '扩张'

    @property
    def label(self) -> str:
        if self.upgraded and len(self.pivots) == 1:
            return '9 段升级'
        return '%d 个中枢扩张%s' % (len(self.pivots), '' if self.drift == '震荡' else '，区间' + self.drift)

    def explain(self) -> str:
        ids = '、'.join('#%d' % p.index for p in self.pivots)
        z = self.zone
        s = '中枢组 #%d（%s）：中枢 %s，震荡区间 [%s, %s]%s，%s → %s，%s' % (
            self.index, self.label, ids, _num(self.dd), _num(self.gg),
            '，共同区间 [%s, %s]' % (_num(z[0]), _num(z[1])) if z else '', _num(self.start.price),
            _num(self.end.price), self.status.label)
        if self.upgraded:
            s += '；含已有 9 段的中枢（L33 第2段）'
        if len(self.pivots) >= 2:
            s += '；相邻中枢的震荡区间重叠，构成高一级的中枢（L20 走势级别延续定理二）'
        return s

    def to_dict(self) -> dict:
        return {'index': self.index, 'units': [t.index for t in self.units], 'pivots': [p.index for p in self.pivots],
                'gg': self.gg, 'dd': self.dd, 'zone': list(self.zone) if self.zone else None,
                'drift': self.drift, 'upgraded': self.upgraded, 'start_at': self.start_at, 'end_at': self.end_at,
                'status': self.status.value}

    def __repr__(self) -> str:
        return '中枢组#%d[%s %s]' % (self.index, ','.join(str(p.index) for p in self.pivots), self.label)


class TrendView(NamedTuple):
    """事件发生那一刻一段走势类型的样子（不随以后的变化而变）；trend 是那个活的对象。"""
    trend: TrendType
    index: int
    kind: TrendKind
    first: int
    last: int
    start_at: int
    end_at: int
    start_price: float
    end_price: float
    status: TrendStatus
    group: Optional[int]


class TrendEvent(NamedTuple):
    """一次线段或中枢的变化之后，走势类型变了什么（各段都是当时的快照 TrendView）。

    formed       新出现的走势类型
    removed      不再成立的（依据的中枢变了）
    changed      (旧, 新)：种类、中枢、起止点变了（例如盘整 → 上涨、终点移到新的极值）
    ended        有了下一段，结束了
    reopened     又变回进行中（后面那段不成立了）
    confirmed    已确认
    grouped      并入了中枢组（与相邻的盘整扩张，或已有 9 段）"""
    formed: Tuple[TrendView, ...] = ()
    removed: Tuple[TrendView, ...] = ()
    changed: Tuple[Tuple[TrendView, TrendView], ...] = ()
    ended: Tuple[TrendView, ...] = ()
    reopened: Tuple[TrendView, ...] = ()
    confirmed: Tuple[TrendView, ...] = ()
    grouped: Tuple[TrendView, ...] = ()
    text: str = ''

    @property
    def changes(self) -> bool:
        return bool(self.formed or self.removed or self.changed or self.ended or self.reopened or self.confirmed
                    or self.grouped)

    def explain(self) -> str:
        return self.text


class TrendUpdate(NamedTuple):
    event: TrendEvent


def _vname(v: TrendView, level: str = '') -> str:
    return '%s%s #%d' % (level, v.kind.label, v.index)


def _pids(v: TrendView) -> str:
    return '、'.join('#%d' % p for p in range(v.first, v.last + 1))


def _event_text(ev: TrendEvent, groups: Sequence = (), level: str = '') -> str:
    parts = []
    for v in ev.removed:
        parts.append('%s 不再成立（依据的中枢变了）。' % _vname(v, level))
    for v in ev.formed:
        t = v.trend
        if v.kind.is_trend:
            parts.append('%s 成立：中枢 %s 依次%s，相邻两个的震荡区间不重叠（L18 第7段、L20 中心定理二）。' % (
                _vname(v, level), _pids(v), '向上' if v.kind is TrendKind.UP else '向下'))
        else:
            parts.append('%s：中枢 #%d 单独构成盘整（L17 第7段）%s。' % (
                _vname(v, level), v.first, ('；' + '；'.join(t.note_text())) if t.notes else ''))
    for o, v in ev.changed:
        if o.kind is not v.kind and v.kind.is_trend:
            parts.append('%s 变为%s：中枢 %s 依次%s，相邻两个的震荡区间不重叠（L18 第7段、L20 中心定理二）——'
                         '趋势与盘整的判别，关键看是否产生新的同向中枢（L18 第15段）。' % (
                             _vname(o, level), v.kind.label, _pids(v), '向上' if v.kind is TrendKind.UP else '向下'))
        elif o.kind is not v.kind:
            parts.append('%s 变为盘整：只剩中枢 #%d%s。' % (
                _vname(o, level), v.first, ('；' + '；'.join(v.trend.note_text())) if v.trend.notes else ''))
        elif o.last != v.last:
            parts.append('%s 的中枢变为 %s%s。' % (_vname(v, level), _pids(v),
                                               '（同向的中枢不断产生，L18 第15段）' if v.last > o.last else ''))
        elif o.end_at != v.end_at:
            parts.append('%s 的终点移到 %s。' % (_vname(v, level), _num(v.end_price)))
        elif o.start_at != v.start_at:
            parts.append('%s 的起点移到 %s。' % (_vname(v, level), _num(v.start_price)))
    for v in ev.ended:
        parts.append('%s 结束于 %s：%s。' % (_vname(v, level), _num(v.end_price), _end_reason(v.trend)))
    for v in ev.reopened:
        parts.append('%s 回到进行中：其后的一段不成立了。' % _vname(v, level))
    tail = '，构成高一级的中枢（L20 走势级别延续定理二）；标准分解里不允许盘整+盘整（L38 第3段），合起来记为一段扩张。'
    whole = set()
    for v in ev.grouped:
        g = groups[v.group] if v.group is not None and v.group < len(groups) else None
        if g is None or v.group in whole:
            continue
        if len(g.units) == 1:
            parts.append('%s 的中枢 #%d 已有 9 段（L33 第2段）：单独构成中枢组 #%d，是高一级的中枢。' % (
                _vname(v, level), v.first, g.index))
            continue
        new = sorted((w for w in ev.grouped if w.group == v.group), key=lambda w: w.index)
        if len(new) >= len(g.units):                      # 整个中枢组是新合成的：一句话说完
            whole.add(v.group)
            parts.append('%s盘整 %s 的中枢 %s 相邻两个的震荡区间重叠：合成中枢组 #%d（%s）%s' % (
                level, '、'.join('#%d' % w.index for w in new),
                '、'.join('#%d' % p for w in new for p in range(w.first, w.last + 1)), g.index, g.label, tail))
        else:                                             # 并入已有的中枢组：与它相邻的那个中枢扩张
            near = ('后一个中枢 #%d' % (v.last + 1)) if v.trend is g.units[0] else ('前一个中枢 #%d' % (v.first - 1))
            parts.append('%s 的中枢 #%d 与%s 的震荡区间重叠：并入中枢组 #%d（%s）%s' % (
                _vname(v, level), v.first, near, g.index, g.label, tail))
    for v in ev.confirmed:
        parts.append('%s 已确认：依据的中枢都已确认，以后不会再变。' % _vname(v, level))
    return ''.join(parts)


def _end_reason(t: TrendType) -> str:
    if t.kind.is_trend:
        why = dict(t.notes).get(t.last + 1)
        if why == 'case1':
            return '其后的中枢 #%d 向趋势方向离开后，再后的中枢只回到它的震荡区间、与它扩张，#%d 不属于这段趋势' \
                   '（L29 第5段、第12段）' % (t.last + 1, t.last + 1)
        if why == 'top_before':
            return '中枢 #%d 开始时就已是极值，属于其后的走势（L99 第6段）' % (t.last + 1)
        if why == 'upgraded':
            return '中枢 #%d 在终点之前已有 9 段（L33）' % (t.last + 1)
        if why in ('shared', 'no_type'):
            return '中枢 #%d 与这段趋势之间没有分界点，属于其后的走势' % (t.last + 1)
        if why == 'stop_expand':
            return '其后的中枢 #%d 与 #%d 的震荡区间重叠，不能接着这段趋势，趋势在%s处结束（L20 中心定理二）' % (
                t.last + 1, t.last, '最高点' if t.kind is TrendKind.UP else '最低点')
        if why == 'stop_upgraded':
            return '中枢 #%d 在趋势终点之后才延伸到 9 段（L33），其后的中枢不能再接进来' % t.last
        return '其后的中枢没有接着%s，趋势在%s处结束（L43 第13段：分解点在极值处）' % (
            '向上' if t.kind is TrendKind.UP else '向下', '最高点' if t.kind is TrendKind.UP else '最低点')
    return '其后出现了新的中枢（L18 第15段）'


# ============================================================================ 构造器
Decomposer = Callable[..., Tuple[List[UnitSpec], List[GroupSpec]]]


class TrendTypeBuilder(Stage):
    """走势类型的增量构造（线段或中枢变了之后调用）。输出 trend_types（= items）和 groups（中枢组）。

    update(segments, pivots, at) → TrendUpdate(event)。分解是纯函数（默认 decompose，可换成别的分解规则），
    每次从头算、与上次比较：第一个中枢没变的走势类型还是原来那个对象（原地更新）。
    counts['violations']：已确认的走势类型被改动的次数（应当永远是 0）。"""
    name = 'trend_type'
    HORIZON = 3            # 一段走势类型最多要看到它最后一个中枢之后的第几个中枢
    verify = False         # True：每次另外从头分解一遍，核对增量分解（测试用）

    def __init__(self, config=None, level: str = '', decomposer: Optional[Decomposer] = None):
        super().__init__(config)
        self.level = level
        self.decomposer = decomposer if decomposer is not None else decompose
        self.turns = bool(getattr(self.config, 'trend_turns', True))   # 分解时从转折点起换组合（_plan）
        self._cache = {}           # 端点对象 → (价格, 是不是顶)，给默认的 decompose 用
        self.groups = []           # type: List[PivotGroup]
        self._views = {}           # type: Dict[TrendType, TrendView]
        self._k0 = 0               # 序号小于它的走势类型已确认
        self._at = -1
        self._fin = None           # 各分解用中枢是不是不会再变（_plan 的 final）；换了分解规则时为 None
        self.counts = Counter()

    def reset(self) -> None:
        super().reset()
        self.groups = []
        self._views = {}
        self._cache = {}
        self._k0 = 0
        self._at = -1
        self._fin = None
        self.counts = Counter()

    @property
    def trend_types(self) -> List[TrendType]:
        return self._items

    @property
    def last(self) -> Optional[TrendType]:
        return self._items[-1] if self._items else None

    def update(self, segments: Sequence, pivots: Sequence, at: int = -1) -> TrendUpdate:
        self._at = at
        T = self._items
        k0 = min(self._k0, len(T))
        specs, gspecs, plan = self._decompose(segments, pivots, k0)
        for t, spec in zip(T[:k0], specs):                    # 已确认的不会再变：只核对
            if (t.kind, t.first, t.last, t.start_at, t.end_at, t.notes) != spec:
                self.counts['violations'] += 1
        if len(specs) < k0:                                   # 不应发生：已确认的走势类型没有了
            self.counts['violations'] += k0 - len(specs)
        i = k0
        while (i < len(T) and i < len(specs) and T[i].first == specs[i].first and T[i].pivots
               and T[i].pivots[0] is pivots[specs[i].first]):
            i += 1                                            # 第一个中枢没变：同一个对象
        removed = T[i:]
        for t in removed:
            if t.is_confirmed:
                self.counts['violations'] += 1
        del T[i:]
        for spec in specs[len(T):]:
            T.append(TrendType(len(T), self.level, spec, segments, pivots, at))
        for t, spec in zip(T[k0:], specs[k0:]):
            t.set_spec(spec, segments, pivots)
        self._fin = None
        if plan is not None:                                  # 分解用的中枢（_plan）挂到各段走势类型上，Step 9 分组用
            D, J, fin, ud = plan                              # （已确认的各段不会再变，照旧）
            for t, u in zip(T[k0:], ud[k0:]):
                t.dpivots, t.dfirst, t.turns = D[u.first:u.last + 1], u.first, J[u.first]
            self._fin = fin
        self._refresh(pivots)
        self.groups = []
        for t in T:
            t.group = None
        for g in gspecs:
            grp = PivotGroup(len(self.groups), self.level, T[g.first:g.last + 1], g.upgraded)
            self.groups.append(grp)
            for t in grp.units:
                t.group = grp
        ev = self._event([self._views.pop(t, t.view()) for t in removed], min(k0, len(T)))
        while self._k0 < len(T) and T[self._k0].is_confirmed:
            self._k0 += 1
        self._k0 = min(self._k0, len(T))
        return TrendUpdate(ev)

    def process(self, segments: Sequence, pivots: Sequence, at: int = -1) -> List[TrendType]:
        self.reset()
        self.update(segments, pivots, at)
        return self._items

    def _decompose(self, segments: Sequence, pivots: Sequence, k0: int):
        """分解。默认规则下从第一个没确认的走势类型接着分解（前 k0 段已确认、不会再变），结果与从头分解相同；
        verify=True 时另外从头分解一遍核对，不同就记 violations。返回 (specs, gspecs, plan)：plan = (分解用的中枢 D、
        它们从转折点起换组合的几处 J、是不是不会再变 final、按 D 的序号的各段走势类型)，换了分解规则时为 None。"""
        if self.decomposer is not decompose:
            specs, gspecs = self.decomposer(segments, pivots)
            return specs, gspecs, None
        if len(self._cache) > 4 * len(segments) + 64:         # 不再用到的端点（被推翻的线段）清掉
            self._cache = {}
        T = self._items
        kp = T[k0 - 1].last + 1 if k0 else 0
        if not pivots or not segments:
            specs, gspecs, plan = [], [], ([], [], [], [])
        elif not k0 or kp >= len(pivots):
            D, cover, J, fin = _plan(segments, pivots, regroup=self.turns)
            ud = _units(_Points(segments, self._cache), D, J=J)
            specs, gspecs, plan = _to_p(ud, cover), _groups(ud, D), (D, J, fin, ud)
        else:
            pt = T[k0 - 1]
            D0 = [d for t in T[:k0] for d in t.dpivots]       # 已确认的各段的分解用中枢不会再变
            off = len(D0)
            D2, cover2, J2, fin2 = _plan(segments, pivots, kp, D0[-1] if D0 else None, self.turns)
            D, J, fin = D0 + D2, [()] * off + J2, [True] * off + fin2
            seed = next((w for p, w in pt.notes if p == kp and w in _LEAVE), None)
            s0 = pt.end_at
            pts = _Points(segments, self._cache, min(s0, pivots[kp].first))
            ud2 = _units(pts, D, off, pt.kind.sign or None, s0, seed, J)
            ud0 = [UnitSpec(t.kind, t.dfirst, t.dfirst + len(t.dpivots) - 1, t.start_at, t.end_at, ()) for t in T[:k0]]
            specs = [t.spec() for t in T[:k0]] + _to_p(ud2, cover2, off)
            gspecs = _groups(ud0 + ud2, D)
            plan = (D, J, fin, ud0 + ud2)
        if self.verify:
            full = decompose(segments, pivots, turns=self.turns)
            if full != (specs, gspecs):
                self.counts['violations'] += 1
                self.counts['resume_mismatch'] += 1
        return specs, gspecs, plan

    def _refresh(self, pivots: Sequence) -> None:
        T, at, m = self._items, self._at, len(pivots)
        fin = self._fin
        c = 0                                                 # 前 c 个中枢都已确认（中枢的确认是前缀式的）
        if fin is None:
            while c < m and pivots[c].is_confirmed:
                c += 1
        else:                                                 # 按分解用的中枢数：前 c 个都不会再变（_plan 的 final）
            while c < len(fin) and fin[c]:
                c += 1
        for k in range(min(self._k0, len(T)), len(T)):
            t = T[k]
            last = t.last if fin is None else t.dfirst + len(t.dpivots) - 1
            if k == len(T) - 1:
                status = TrendStatus.OPEN
            else:
                status = TrendStatus.CONFIRMED if last + self.HORIZON < c else TrendStatus.ENDED
            if t.status is TrendStatus.CONFIRMED and status is not TrendStatus.CONFIRMED:
                self.counts['violations'] += 1
                status = TrendStatus.CONFIRMED
            if status is TrendStatus.OPEN:
                t.ended_at = None
            elif t.ended_at is None:
                t.ended_at = at
            if status is TrendStatus.CONFIRMED and t.confirmed_at is None:
                t.confirmed_at = at
            t.status = status

    def _event(self, removed: list, k0: int = 0) -> TrendEvent:
        formed, changed, ended, reopened, conf, grouped = [], [], [], [], [], []
        for t in self._items[k0:]:
            v = t.view()
            o = self._views.get(t)
            if o is not None and o == v:
                continue
            self._views[t] = v
            if v.group is not None and (o is None or o.group != v.group):
                grouped.append(v)
            if o is None:
                formed.append(v)
                if v.status is not TrendStatus.OPEN:
                    ended.append(v)
                if v.status is TrendStatus.CONFIRMED:
                    conf.append(v)
                continue
            if (o.kind, o.last, o.end_at, o.start_at) != (v.kind, v.last, v.end_at, v.start_at):
                changed.append((o, v))
            if o.status is TrendStatus.OPEN and v.status is not TrendStatus.OPEN:
                ended.append(v)
            if o.status is not TrendStatus.OPEN and v.status is TrendStatus.OPEN:
                reopened.append(v)
            if v.status is TrendStatus.CONFIRMED and o.status is not TrendStatus.CONFIRMED:
                conf.append(v)
        ev = TrendEvent(tuple(formed), tuple(removed), tuple(changed), tuple(ended), tuple(reopened), tuple(conf),
                        tuple(grouped))
        return ev._replace(text=_event_text(ev, self.groups, self.level))

    # ------------------------------------------------------------------ 查询
    def decomposition(self) -> list:
        """标准分解（规则 5）：同一个中枢组里的盘整合成一段"扩张"（PivotGroup），其余原样。"""
        out, seen = [], set()
        for t in self._items:
            g = t.group
            if g is None:
                out.append(t)
            elif g.index not in seen:
                seen.add(g.index)
                out.append(g)
        return out


def find_trend_types(segments: Sequence, pivots: Sequence, config=None, level: str = '') -> List[TrendType]:
    """便捷函数：在线段和中枢上一次分解出走势类型。"""
    return TrendTypeBuilder(config, level).process(segments, pivots)


# ============================================================================ 单图递归
class LevelMove(Move):
    """单图递归里上一级的一段次级别走势（L35 第5段：要形成一个30分钟的中枢，只能是3个以上5分钟走势类型的连接）。
    按中枢划分（core/recursion.py 模块说明第一节）：每一段是一个本级别走势类型（至少含一个本级别中枢），或者是次级别以下
    的连接（sub）；每段都是奇数段下一级走势，首尾一底一顶，上一级一上一下交替，与线段一样。units：它所属的本级别走势类型。"""
    __slots__ = ('index', '_start', '_end', 'start_at', 'end_at', '_high', '_low', 'high_point', 'low_point',
                 'status', 'units', 'split', 'sub', 'level', 'created_at', 'ended_at', 'confirmed_at')

    def __init__(self, index: int, start, end, start_at: int, end_at: int, high_point, low_point, high: float,
                 low: float, status: str, units: list, split: bool = False, level: str = '', at: int = -1,
                 sub: bool = False):
        self.index, self._start, self._end = index, start, end
        self.start_at, self.end_at = start_at, end_at
        self.high_point, self.low_point = high_point, low_point
        self._high, self._low, self.status, self.units = high, low, status, units
        self.split = split             # 中枢组按中枢分出的一组（L33 第2段、L54 第18–19段，core/recursion.py）
        self.sub = sub                 # 次级别以下的连接：没有本级别中枢，不算一段走势，不参与构成中枢（L54 第18–19段）
        self.level = level             # 它是哪一级的次级别走势（构成哪一级的中枢）
        self.created_at = at           # 处理到第几根原始K线时出现、结束（其后有下一段）、确认
        self.ended_at = None           # type: Optional[int]
        self.confirmed_at = None       # type: Optional[int]

    @property
    def start(self):
        return self._start

    @property
    def end(self):
        return self._end

    @property
    def is_confirmed(self) -> bool:
        return self.status == 'confirmed'

    @property
    def is_open(self) -> bool:
        return self.status == 'open'

    @property
    def direction(self) -> Direction:
        """按首尾的顶底：从底出发向上，从顶出发向下（每段都是奇数段下一级走势，首尾一底一顶）。2026-11-25 起每段都不倒挂
        （Step 6 规则 6、core/recursion.py），与按首尾价格比较的方向一致。端点没有顶底标记时才按价格。"""
        t = getattr(self._start, 'is_top', None)
        if t is None:
            return Direction.UP if self._end.price > self._start.price else Direction.DOWN
        return Direction.DOWN if t else Direction.UP

    @property
    def high(self) -> float:
        return self._high

    @property
    def low(self) -> float:
        return self._low

    def __repr__(self) -> str:
        return 'L%d[%s→%s %s]' % (self.index, _num(self._start.price), _num(self._end.price), self.status)


def level_moves(segments: Sequence, trend_types: Sequence) -> List[LevelMove]:
    """本级别的走势类型 → 上一级的次级别走势。与 Step 9 相同（core/recursion.py：按中枢划分，每段至少含一个本级别中枢，
    凑不成的零头是连接；一上一下交替；最后一段是进行中的，已确认的总是前面一截）。"""
    from .recursion import build_level_moves
    return build_level_moves(segments, trend_types)


LADDER = ('1分钟', '5分钟', '30分钟', '日线', '周线', '月线', '季线', '年线')


def next_level(label: str) -> str:
    """级别的名字往上一级（L33：1分钟、5分钟、30分钟、日、周、月、季、年；名字只是递归层次的简称）。"""
    if label in LADDER and LADDER.index(label) + 1 < len(LADDER):
        return LADDER[LADDER.index(label) + 1]
    return '%s的高一级' % label if label else '高一级'


class Level(NamedTuple):
    """单图递归的一层。depth=1 是本图（线段构成中枢）；往上每层的次级别走势是下一层走势类型的连接（LevelMove）。

    moves         构成本层中枢的次级别走势
    pivots        本层的中枢（三段连续次级别走势的重叠，L17、L35）
    trend_types   本层的走势类型（每个盘整单独一段）；groups 中枢组；decomposition 标准分解（盘整+盘整合成扩张）"""
    depth: int
    label: str
    moves: list
    pivots: list
    trend_types: list
    groups: list
    decomposition: list


def recursive_levels(segments: Sequence, pivots: Sequence, label: str = '', depth: int = 3, config=None,
                     builder: Optional[TrendTypeBuilder] = None) -> List[Level]:
    """单图递归（可选路线，2026-10-24 确认）：本图的走势类型当作上一级的次级别走势，再找中枢、再分解，最多 depth 层。
    L35 第5段："要形成一个30分钟的中枢，显然只能是3个以上5分钟走势类型的连接才可能"；2007-07-11 答疑7："有了最低级别，
    按中枢和走势类型的递归定义，后面的级别就可以严格推出来了"；答疑2：30 分钟图上找到的 30 分钟中枢与 1 分钟图上
    找到的"当然不一定一样，就像两个不同倍数的显微镜……一般情况下，没有太实质的差别，只是精确度的问题"；
    2007-09-26 答疑4："低级图上用中枢、走势类型。高级图上用分型，线段，等于有两套有用的工具去分析同一走势"。
    builder：本图已经算好的 TrendTypeBuilder（例如 ChanAnalyzer 的），没有就现算。"""
    from .pivot import find_pivots
    if builder is None:
        builder = TrendTypeBuilder(config, label)
        builder.process(segments, pivots)
    levels = [Level(1, label, list(segments), list(pivots), list(builder.trend_types), list(builder.groups),
                    builder.decomposition())]
    moves, lab = list(segments), label
    for d in range(2, depth + 1):
        moves = level_moves(moves, levels[-1].trend_types)
        if len(moves) < 3:
            break
        lab = next_level(lab)
        P = find_pivots(moves, config, 'move', lab)
        b = TrendTypeBuilder(config, lab)
        b.process(moves, P)
        levels.append(Level(d, lab, moves, P, list(b.trend_types), list(b.groups), b.decomposition()))
        if not P:
            break
    return levels
