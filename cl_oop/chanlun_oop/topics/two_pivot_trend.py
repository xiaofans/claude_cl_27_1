# -*- coding: utf-8 -*-
"""
专题：L25 第7段——标准的两个中枢的上涨在 MACD 上的形态；入场点（第二类、第三类买点）与背驰出场。

原文（L25 第7段）：
    "一般来说，一个标准的两个中枢的上涨，在MACD上会表现出这样的形态，就是第一段，MACD的黄白线从0轴下面上穿上来，
    在0轴上方停留的同时，形成相应的第一个中枢，同时形成第二类买点，其后突破该中枢，MACD的黄白线也快速拉起，
    这往往是最有力度的一段，……这段一般在一个次级别的背驰中结束，然后进入第二个中枢的形成过程中，同时MACD的
    黄白线会逐步回到0轴附近，最后开始继续突破第二个中枢，MACD的黄白线以及柱子都再次重复前面的过程，但这次，
    黄白线不能创新高，或者柱子的面积或者伸长的高度能不能突破新高，出现背驰，这就结束了这一个两个中枢的上涨过程。"

这就是 a+A+b+B+c（L37 第2段）。落到已经实现的结构上：

一、结构（形态学，用 Step 5 的线段中枢）
    · 趋势：连续两个同级别中枢，后一个与前一个是"上涨"关系——后 DD > 前 GG（L20 中心定理二）；
      连续三个、四个……也算，L27 第1段：第二个中枢后就背驰的"占了绝大多数"，"4、5个中枢以后才出现背驰的，都相当罕见"。
      Step 6（走势类型）还没做，这里直接用 Step 5 的中枢序列和它们的关系，这是本专题最大的简化。
    · 字母：A = 第一个中枢；B = 后一个中枢；b = 连接两个中枢的那段线段（A 的离开段，也就是 B 的进入段——
      B 从 A 的回试段开始，所以 b 一定是单独一段，符合"两个同级别中枢之间必须有次级别走势连接"）；
      c = B 的离开段；L = 上涨的起点（A 的进入段与 A 的各段里的最低点）。
    · 下跌完全反过来（后 GG < 前 DD）。

二、入场点（买点都在上涨里找；下跌里只找它结束时的第一类买点）
    1. 第二类买点（二买）：从 L 出发的第一段向上（u1）之后，第一段向下（d1）的终点。
       L21 第6段："第一买点出现后的第二段次级别走势低点就构成第二类买点"（中枢由线段构成时，次级别走势就是线段）。
       MACD 形态（L25 第7段）："黄白线从0轴下面上穿上来，在0轴上方停留的同时，形成相应的第一个中枢，同时形成第二类
       买点"——检查两件事：u1 里 DIF 从 0 轴下方上穿；d1 里 DIF 停在 0 轴上方。两样都有叫"标准"。
       u1 正好是 A 的离开段 b 时，d1 就是 A 的回试段：二买与 A 的三买重合（L21 第7段："一个次级别的走势凌厉地直接
       上破前面下跌的最后一个中枢，然后在其上产生一个次级别的回抽不触及该中枢"）。
       L 之前若刚好有一个下跌趋势的背驰（下面的第一类买点），二买就是 L17、L21 意义上紧跟一买的二买，当下就能认出；
       否则要等第二个中枢出现、确认是上涨之后才能指认，只能事后看（SignalRecord 里分开记）。
    2. 第三类买点（三买）：每个中枢向上离开后第一次回试不回 [ZD, ZG]（Step 5 的 ThirdPoint，L20 第9段）。
       order = 这个中枢在上涨里是第几个。第一个中枢的三买最有价值——L79 第14段："尽量只介入第一个中枢的第三类买点。
       因为第二个中枢以后，形成大级别中枢的概率将急促加大"；L86 第18段："第一个中枢的第三类买卖点，本质上就是最后
       一个合适的操作的机会"。第二个及以后中枢的三买也标出，但提示风险。
       三买不需要先知道后面的中枢：它一出现就记下（每个中枢都看），所以当下就能认出。
    3. 下跌结束时的第一类买点（一买）：两个中枢的下跌，c 创新低而力度弱于 b（下面的背驰，方向反过来）。
       L27 第8段："第一类买点肯定是趋势背驰构成的"。

三、出场：c 段的趋势背驰（第一类卖点）
    比较 B 前后的 b 与 c（L24 第5–6段的 A 段、C 段；L37 的 b、c）：
    · 前提：B 把黄白线拉回 0 轴附近——L24 第6段"这个中枢一般会把MACD的黄白线（也就是DIFF和DEA）回拉到0轴附近"，
      L25 第7段"MACD的黄白线会逐步回到0轴附近"。原文没给数值，实现约定见 TrendParams.zero_ratio；
      不满足时照样标出，但 ok=False（L33 答疑：背驰要有 MACD 明显回拉 0 轴）。
    · c 创新高（L37 第5段："c一定要创出新高"）：c 的最高点高于 b 和 B 的一切高点。
    · 力度：c 的三样中有一样比 b 小就是背驰（L25 第7段："黄白线不能创新高，或者柱子的面积或者伸长的高度"；
      L27 第3段："只要其中一个符合就可以是一个背弛的信号，两个都满足就更标准了"）。grade = 弱于 b 的项数。
    c 还在走的时候是"背驰段候选"：L61 的做法——先假设它是背驰段，一旦力度超过比较段就否定。c 结束后看回拉：
    · 回到 B 的 [ZD, ZG]：趋势背驰成立（L24 第13段："一旦出现背驰，其回跌，一定至少重新回到B段的中枢里"；
      L25 第5段："趋势中产生的背驰，一定至少回跌到B段中"）——outcome 'returned'；
    · 不回到 B：构成 B 的第三类买点，这次只是盘整背驰——L24 第10段："原则是先出来，其后……如果回跌不重新跌回，就在
      次级别的第一类买点回补，刚好这反而构成该级别的第三类买点"；L37 第4段：c 必须包含 B 的第三类买卖点才谈得上
      趋势背驰——outcome 'third'，这个三买就是回补点。
    这里的 c 是 B 的离开段这一段线段。L37 第4段要求 c"至少包含对B的一个第三类买卖点"，那要把 c 再分解到更低一级
    （Step 6、Step 9 的级别递归）；本专题用"之后回不回到 B"来事后检验，这是第二个简化。

四、当下性
    TrendTracker 订阅 ChanAnalyzer，每次线段变了就重新扫描一遍（scan_trends 是纯函数），和上一次比较，记下每个信号
    第一次出现、状态变化、消失（以及消失的原因）的K线。所以每个信号有两个时刻：点位所在的K线（at）和第一次能认出它的
    K线（known）。回测只能用 known 之后的价格；点位本身要靠低一级的区间套去抓（L27 第4–5段、L61）。
"""
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from ..core.macd import AUTO_PERIOD, MacdCalculator, period_for
from ..core.pivot import PivotRelation

KIND_LABEL = {'B1': '第一类买点', 'B2': '第二类买点', 'B3': '第三类买点',
              'S1': '第一类卖点', 'S2': '第二类卖点', 'S3': '第三类卖点'}
SHORT = {'B1': '一买', 'B2': '二买', 'B3': '三买', 'S1': '一卖', 'S2': '二卖', 'S3': '三卖'}
STATUS_LABEL = {'candidate': '候选', 'ended': '已成立', 'confirmed': '已确认'}
OUTCOME_LABEL = {
    'returned': '回到中枢 ✓（趋势背驰成立，L24 第13段）',
    'third': '没回到中枢，构成第三类买卖点 ×（只是盘整背驰，L24 第10段：在三买卖点回补）',
    'denied': '力度超过 b，背驰段被否定（L61）',
    'reopened': '回试又碰到了中枢，第三类买卖点不成立',
    'dissolved': '后一个中枢扩展到与前一个重叠，不再是趋势（L20 中心定理二）',
    'revised': '依据的线段变了，信号撤销',
}


def _num(x: float) -> str:
    return ('%.4f' % x).rstrip('0').rstrip('.')


def _m(x: float) -> str:
    """MACD 数值：保留 4 位有效数字。"""
    return '%.4g' % x


# ============================================================================ 参数
# 'auto' 的周期对照表与换算放在 core/macd.py（Step 7 背驰也用），这里沿用原来的名字。
AUTO_MACD = AUTO_PERIOD
macd_period_for = period_for


class TrendParams(NamedTuple):
    macd_period: Optional[str] = 'auto'
    """看哪个周期的 MACD：'auto' 按 AUTO_MACD（5 分钟图看 30 分钟的 MACD……）；None 与K线图相同；
    也可以直接给 '30min'、'60min'、'D' 等（只能比K线图大）。"""

    zero_ratio: float = 0.3
    """B 把黄白线拉回 0 轴附近（L24 第6段、L25 第7段）的数值标准——实现约定，原文没给：
    向上的趋势，B 期间（B 第一段起点到最后一段震荡的终点）DIF 的最低值 ≤ zero_ratio × b 段 DIF 的最高值
    （b 段 DIF 最高值不是正数时，要求 DIF 最低值 ≤ 0）；向下反过来。0.3 = 至少回撤了 b 段 DIF 高度的七成。"""


# ============================================================================ 值对象
class Point(NamedTuple):
    """一个转折点：原始K线序号、价格、时间。"""
    at: int
    price: float
    time: str


def _point(f) -> Point:
    return Point(f.raw_index, f.price, str(f.time)[:16])


class Leg(NamedTuple):
    """一段线段在扫描那一刻的样子。status：candidate 进行中 / ended 已结束 / confirmed 已确认。"""
    index: int
    direction: int
    start: Point
    end: Point
    high: float
    low: float
    status: str


def _status(s) -> str:
    return 'candidate' if getattr(s, 'is_open', False) else ('confirmed' if s.is_confirmed else 'ended')


def _leg(s, index: int) -> Leg:
    return Leg(index, int(s.direction), _point(s.start), _point(s.end), s.high, s.low, _status(s))


class Signal(NamedTuple):
    """一个买卖点在扫描那一刻的样子（值对象）。

    key     身份：(种类, 相关中枢或起点的原始K线, 相关线段起点的原始K线)，点位移动、状态变化时不变
    kind    'B1' 'B2' 'B3' 'S1' 'S2' 'S3'
    price   点位价格；at / time：点位所在的原始K线
    status  'candidate' 候选（依据的那段还在走）/ 'ended' 已成立 / 'confirmed' 已确认（依据的线段都已确认）
    pivot   相关中枢的序号：二买二卖 = 第一个中枢 A，三买三卖 = 那个中枢，一买一卖 = 最后一个中枢 B
    order   那个中枢在趋势里是第几个（1 = 第一个）
    grade   一买一卖：c 弱于 b 的项数（1–3）；二买二卖：MACD 形态符合几项（0–2）；三买三卖：0
    ok      一买一卖：B 把黄白线拉回了 0 轴附近；二买二卖：标准的 MACD 形态；三买三卖：第一个中枢的
    info    详细数值（给图表和说明用）
    text    一句话说明"""
    key: tuple
    kind: str
    price: float
    at: int
    time: str
    status: str
    pivot: int
    order: int
    grade: int
    ok: bool
    info: dict
    text: str

    @property
    def side(self) -> int:
        return 1 if self.kind[0] == 'B' else -1

    @property
    def label(self) -> str:
        return KIND_LABEL[self.kind]

    @property
    def short(self) -> str:
        return SHORT[self.kind]


class Comparison(NamedTuple):
    """趋势里后一个中枢 B 前后的力度比较（L24 第5–6段、L25 第7段）。

    b / fb         进入 B 的那段（= 前一个中枢的离开段）与它的力度
    zero / zero_at B 期间 DIF 最靠近 0 轴的值（向上的趋势取最低值）及其位置；zero_ratio = zero / fb.dif
    near_zero      B 把黄白线拉回了 0 轴附近（TrendParams.zero_ratio）
    c / fc         B 的离开段（与趋势同向；没有则 None）与它的力度
    new_extreme    c 创新高（向下：新低），高过 b 与 B 的一切高点（L37 第5段）
    weaker         c 比 b 弱的三样：(黄白线, 柱子面积, 柱子高度)
    divergent      new_extreme 且至少一样弱：背驰（段候选）"""
    pivot: int
    b: Leg
    fb: object
    zero: float
    zero_at: int
    zero_ratio: Optional[float]
    near_zero: bool
    c: Optional[Leg]
    fc: Optional[object]
    new_extreme: bool
    weaker: Tuple[bool, bool, bool]
    divergent: bool


class TrendRun(NamedTuple):
    """连续的同向中枢（两个及以上）构成的趋势。

    direction  1 上涨、-1 下跌；first / last：第一个、最后一个中枢的序号
    start      起点：上涨的最低点 L / 下跌的最高点 H（第一个中枢的进入段与各段里的极值）
    u1 / d1    从起点出发的第一段，与接着的反向段（d1 的终点是第二类买卖点；u1 是 A 的离开段时与三买卖点重合）
    comps      每个后续中枢的力度比较（Comparison），按顺序
    key        (方向, 第一个中枢起点的原始K线)"""
    direction: int
    first: int
    last: int
    start: Point
    u1: Optional[Leg]
    d1: Optional[Leg]
    comps: Tuple[Comparison, ...]
    key: tuple

    @property
    def size(self) -> int:
        """中枢个数。"""
        return self.last - self.first + 1

    @property
    def label(self) -> str:
        return '%d 个中枢的%s' % (self.size, '上涨' if self.direction > 0 else '下跌')


class TrendSnapshot(NamedTuple):
    """一次扫描的结果。"""
    at: int
    runs: Tuple[TrendRun, ...]
    signals: Tuple[Signal, ...]


# ============================================================================ 扫描（纯函数）
def find_runs(pivots: Sequence) -> List[Tuple[int, int, int]]:
    """连续同向的中枢：[(方向, 第一个中枢序号, 最后一个中枢序号)]。相邻两段趋势可以共用一个中枢（顶部或底部那个）。"""
    out, i, n = [], 0, len(pivots)
    while i < n - 1:
        rel = pivots[i + 1].relation
        if rel is PivotRelation.UP or rel is PivotRelation.DOWN:
            j = i + 1
            while j + 1 < n and pivots[j + 1].relation is rel:
                j += 1
            out.append((1 if rel is PivotRelation.UP else -1, i, j))
            i = j
        else:
            i += 1
    return out


def _order(pivots: Sequence, k: int, rel) -> int:
    """中枢 k 在同向的趋势里是第几个。"""
    n = 1
    while k > 0 and pivots[k].relation is rel:
        n += 1
        k -= 1
    return n


def _extreme_point(s, d: int):
    """一段线段在 d 方向的极值点（d=1 最高点，-1 最低点）。"""
    p = getattr(s, 'high_point' if d > 0 else 'low_point', None)
    if p is not None:
        return p
    a, b = s.start, s.end
    return (a if a.price >= b.price else b) if d > 0 else (a if a.price <= b.price else b)


def _third_signals(pivots: Sequence, out: list) -> None:
    for p in pivots:
        t = p.third
        if t is None or p.back_move is None:
            continue
        buy = t.kind > 0
        kind = 'B3' if buy else 'S3'
        order = _order(pivots, p.index, PivotRelation.UP if buy else PivotRelation.DOWN)
        word = '第一个中枢' if order == 1 else '第 %d 个中枢' % order
        text = '%s的%s：中枢 #%d 向%s离开后，第一次回%s的%s点 %s %s %s %s（L20 第9段）' % (
            word, KIND_LABEL[kind], p.index, '上' if buy else '下', '试' if buy else '抽', '低' if buy else '高',
            _num(t.price), '>' if buy else '<', 'ZG' if buy else 'ZD', _num(t.bound))
        if order == 1:
            text += '；第一个中枢的三类买卖点最有价值（L79 第14段、L86 第18段）'
        else:
            text += '；第二个中枢以后"形成大级别中枢的概率将急促加大"（L79 第14段），趋势已在后段（L27 第1段）'
        info = dict(zg=p.zg, zd=p.zd, bound=t.bound, back=p.back_move.index if hasattr(p.back_move, 'index') else p.back)
        out.append(Signal((kind, p.start.raw_index, p.back_move.start.raw_index), kind, t.price, t.point.raw_index,
                          str(t.point.time)[:16], t.status, p.index, order, 0, order == 1, info, text))


def _warm(macd, raw: int) -> str:
    """这一段在 MACD 的预热期里（数据开头约 3×慢线周期根 MACD 周期的K线）：提醒数值不可靠。"""
    return '（MACD 还在数据开头的预热期，数值仅供参考）' if macd.group[raw] < macd.warmup else ''


def _second_signal(run_dir: int, start: Point, u1, d1, iu: int, A, macd, out: list, after=None) -> None:
    """第二类买卖点：起点之后第一段（u1）、接着的反向段（d1）的终点。after：d1 之后的那段（它出现时 d1 才结束）。"""
    d = run_dir
    kind = 'B2' if d > 0 else 'S2'
    coincide = A.has_leave and iu == A.stop - 1                  # u1 是 A 的离开段：与三买卖点重合（L21 第7段）
    a0, a1 = start.at, u1.end.raw_index
    cross = macd.cross_up(a0, a1) if d > 0 else macd.cross_down(a0, a1)
    h0, h1 = d1.start.raw_index, d1.end.raw_index
    hold_v, hold_at = macd.extreme(h0, h1, 'dif', -d)          # d1 里 DIF 最靠近 0 轴的一侧
    hold = hold_v >= 0 if d > 0 else hold_v <= 0
    dif0 = macd.gdif[macd.group[a0]]                         # L 所在那根（MACD 周期的）K线的 DIF
    peak_v, peak_at = macd.extreme(a0, a1, 'dif', d)
    grade = (cross is not None) + hold
    pt = d1.end
    price = pt.price
    up = d > 0
    n1, n2 = ('u1', 'd1') if up else ('d1', 'u1')             # 上涨：先上后下；下跌：先下后上
    parts = []
    parts.append(('%s 里黄白线从0轴下方上穿 ✓（DIF 在 L 处 %s，上穿于 #%d）' % (n1, _m(dif0), cross)) if cross is not None and up
                 else ('%s 里黄白线从0轴上方下穿 ✓（DIF 在 H 处 %s，下穿于 #%d）' % (n1, _m(dif0), cross)) if cross is not None
                 else ('%s 里黄白线没有上穿0轴 ×（DIF 在 L 处 %s，%s 里最高 %s）' % (n1, _m(dif0), n1, _m(peak_v))) if up
                 else ('%s 里黄白线没有下穿0轴 ×（DIF 在 H 处 %s，%s 里最低 %s）' % (n1, _m(dif0), n1, _m(peak_v))))
    parts.append(('%s 里 DIF 停在0轴上方 ✓（最低 %s）' % (n2, _m(hold_v))) if hold and up
                 else ('%s 里 DIF 停在0轴下方 ✓（最高 %s）' % (n2, _m(hold_v))) if hold
                 else ('%s 里 DIF 回到0轴下方 ×（最低 %s）' % (n2, _m(hold_v))) if up
                 else ('%s 里 DIF 回到0轴上方 ×（最高 %s）' % (n2, _m(hold_v))))
    text = '%s：%s %s 之后，第一段%s（%s）、接着的%s（%s）的终点 %s（L21 第6段）。L25 第7段的 MACD 形态：%s%s%s' % (
        KIND_LABEL[kind], '起点 L' if up else '起点 H', _num(start.price), '向上' if up else '向下', n1,
        '回调' if up else '反弹', n2, _num(price), '；'.join(parts), '——标准' if grade == 2 else '——不是标准形态',
        _warm(macd, a0))
    if coincide:
        text += '。%s 就是第一个中枢的离开段，%s 就是它的回%s：二%s与三%s重合（L21 第7段）' % (
            n1, n2, '试' if up else '抽', '买' if up else '卖', '买' if up else '卖')
    info = dict(start=start, u1=u1.index, d1=d1.index, cross_at=cross, dif_start=dif0, dif_peak=peak_v,
                dif_peak_at=peak_at, hold=hold_v, hold_at=hold_at, coincide=coincide,
                d1_ended_at=getattr(after, 'created_at', None))
    out.append(Signal((kind, start.at, d1.start.raw_index), kind, price, pt.raw_index, str(pt.time)[:16],
                      _status(d1), A.index, 1, grade, grade == 2, info, text))


def _compare(segments: Sequence, pivots: Sequence, k: int, d: int, macd, params: TrendParams) -> Optional[Comparison]:
    B = pivots[k]
    if B.first == 0:
        return None
    b = segments[B.first - 1]
    fb = macd.force(b.start.raw_index, b.end.raw_index, d)
    z0, z1 = B.start.raw_index, B.end.raw_index
    zv, za = macd.extreme(z0, z1, 'dif', -d)
    if d > 0:
        near = zv <= max(params.zero_ratio * fb.dif, 0.0)
        ratio = zv / fb.dif if fb.dif > 0 else None
    else:
        near = zv >= min(params.zero_ratio * fb.dif, 0.0)
        ratio = zv / fb.dif if fb.dif < 0 else None
    c = B.leave if (B.has_leave and B.side == d) else None
    fc, new_ext, weaker = None, False, (False, False, False)
    if c is not None:
        fc = macd.force(c.start.raw_index, c.end.raw_index, d)
        new_ext = c.high > max(b.high, B.high) if d > 0 else c.low < min(b.low, B.low)
        weaker = (fc.strength('dif') < fb.strength('dif'), fc.area < fb.area, fc.height < fb.height)
    return Comparison(B.index, _leg(b, B.first - 1), fb, zv, za, ratio, near,
                      _leg(c, B.stop - 1) if c is not None else None, fc, new_ext, weaker,
                      new_ext and any(weaker))


def _divergence_signal(cp: Comparison, B, d: int, order: int, out: list, warm: str = '') -> None:
    """c 段的背驰：上涨里是第一类卖点（出场），下跌里是第一类买点（入场）。"""
    kind = 'S1' if d > 0 else 'B1'
    c, b, fb, fc = cp.c, cp.b, cp.fb, cp.fc
    up = d > 0
    names = ('黄白线', '柱子面积', '柱子高度')
    vals = ((fc.dif, fb.dif), (fc.area, fb.area), (fc.height, fb.height))
    rows = []
    for name, (vc, vb), w in zip(names, vals, cp.weaker):
        if name == '黄白线':
            rows.append('%s %s %s %s %s' % (name, _m(vc), ('<' if up else '>') if w else ('≥' if up else '≤'), _m(vb),
                                            '✓' if w else '×'))
        else:
            rows.append('%s %s %s %s %s' % (name, _m(vc), '<' if w else '≥', _m(vb), '✓' if w else '×'))
    t = B.third
    third = t.status if (t is not None and t.kind == d) else None
    zero = ('B 期间黄白线回到0轴附近 ✓（DIF %s %s）' % ('最低' if up else '最高', _m(cp.zero)) if cp.near_zero
            else 'B 期间黄白线没有回到0轴附近 ×（DIF %s %s，b 段%s %s）：背驰的前提不足（L24 第6段、L33 答疑）' % (
                '最低' if up else '最高', _m(cp.zero), '最高' if up else '最低', _m(fb.dif)))
    text = '%s（趋势背驰）%s：c 段（线段 #%d）创%s %s，力度与 b 段（线段 #%d）比：%s（L25 第7段）；%s%s' % (
        KIND_LABEL[kind], '候选——c 还在走（L61：力度一旦超过 b 就否定）' if c.status == 'candidate' else '',
        c.index, '新高' if up else '新低', _num(c.end.price), b.index, '，'.join(rows), zero, warm)
    if third in ('ended', 'confirmed'):
        text += '；之后的回%s没有回到 B，构成 B 的第三类%s点：只是盘整背驰（L24 第10段）' % ('试' if up else '抽', '买' if up else '卖')
    info = dict(b=b, c=c, fb=fb.to_dict(), fc=fc.to_dict(), weaker=cp.weaker, zero=cp.zero, zero_at=cp.zero_at,
                zero_ratio=cp.zero_ratio, near_zero=cp.near_zero, zg=B.zg, zd=B.zd, third=third)
    pt = c.end
    out.append(Signal((kind, B.start.raw_index, c.start.at), kind, pt.price, pt.at, pt.time, c.status, B.index,
                      order, sum(cp.weaker), cp.near_zero, info, text))


def _run(segments: Sequence, pivots: Sequence, macd, params: TrendParams, d: int, i: int, j: int,
         out: list) -> TrendRun:
    A = pivots[i]
    k0 = A.first - 1 if A.first > 0 else A.first
    k1 = A.first + len(A.swings)
    best = None                                              # 起点：A 的进入段与各段里 -d 方向的极值（同价取先）
    for k in range(k0, k1):
        s = segments[k]
        v = s.low if d > 0 else s.high
        if best is None or (v - best[1]) * -d > 0:
            best = (k, v)
    ks = best[0]
    s0 = segments[ks]
    if int(s0.direction) == d:                                # 极值在这段的起点一侧：u1 就是它
        iu, start = ks, _point(_extreme_point(s0, -d))
    else:                                                     # 极值是这段的终点：u1 是下一段
        iu, start = ks + 1, _point(s0.end)
    u1 = segments[iu] if iu < len(segments) else None
    d1 = segments[iu + 1] if iu + 1 < len(segments) else None
    if u1 is not None and d1 is not None and int(d1.direction) == -d:
        _second_signal(d, start, u1, d1, iu, A, macd, out, segments[iu + 2] if iu + 2 < len(segments) else None)
    comps = []
    for k in range(i + 1, j + 1):
        cp = _compare(segments, pivots, k, d, macd, params)
        if cp is None:
            continue
        comps.append(cp)
        if cp.divergent:
            _divergence_signal(cp, pivots[k], d, k - i + 1, out, _warm(macd, cp.b.start.at))
    return TrendRun(d, i, j, start, _leg(u1, iu) if u1 is not None else None,
                    _leg(d1, iu + 1) if d1 is not None else None, tuple(comps), (d, A.start.raw_index))


def scan_trends(segments: Sequence, pivots: Sequence, macd, params: TrendParams = TrendParams(),
                at: int = -1) -> TrendSnapshot:
    """在当下的线段、中枢、MACD 上找出全部趋势和买卖点（纯函数，只用传进来的数据）。"""
    sigs = []
    _third_signals(pivots, sigs)
    runs = [_run(segments, pivots, macd, params, d, i, j, sigs) for d, i, j in find_runs(pivots)]
    sigs.sort(key=lambda s: (s.at, s.kind))
    return TrendSnapshot(at, tuple(runs), tuple(sigs))


# ============================================================================ 跟踪（当下性）
class SignalRecord:
    """一个买卖点从出现到结局的记录。

    first / last     第一次出现、最后一次看到时的 Signal
    known            第一次出现的K线（第一次能认出它）
    status_at        各状态第一次达到的K线：{'candidate': …, 'ended': …, 'confirmed': …}
    moved            点位移动的次数（依据的那段还在走时，点位跟着新极值走）
    active           当下还在（False：已经消失，见 outcome）
    outcome / outcome_at   结局及其K线：returned / third / denied / reopened / dissolved / revised（见 OUTCOME_LABEL）
    seen / gone_at   最后一次看到它（还在）的K线；消失的K线（还在为 None）
    realtime         二买二卖：起点处有没有更早认出的一买一卖（有 = 紧跟一买的二买，当下就能认出）"""
    __slots__ = ('key', 'kind', 'first', 'last', 'known', 'status_at', 'moved', 'active', 'outcome', 'outcome_at',
                 'realtime', 'seen', 'gone_at')

    def __init__(self, sig: Signal, at: int):
        self.key, self.kind = sig.key, sig.kind
        self.first = self.last = sig
        self.known = at
        self.status_at = {sig.status: at}
        self.moved = 0
        self.active = True
        self.outcome = None          # type: Optional[str]
        self.outcome_at = None       # type: Optional[int]
        self.realtime = None         # type: Optional[bool]
        self.seen = at
        self.gone_at = None          # type: Optional[int]

    def update(self, sig: Signal, at: int) -> None:
        if sig.at != self.last.at or sig.price != self.last.price:
            self.moved += 1
        self.last = sig
        self.status_at.setdefault(sig.status, at)
        if sig.status == 'confirmed':
            self.status_at.setdefault('ended', at)
        self.active = True
        self.gone_at = None

    def end(self, outcome: str, at: int) -> None:
        self.active = False
        self.gone_at = at
        if self.outcome is None or self.outcome in ('denied', 'reopened', 'dissolved', 'revised'):
            self.outcome, self.outcome_at = outcome, at

    def settle(self, outcome: str, at: int) -> None:
        """信号还在，但结局已定（例如一卖之后出现了 B 的三买）。"""
        if self.outcome is None:
            self.outcome, self.outcome_at = outcome, at

    @property
    def established_at(self) -> Optional[int]:
        """成立（不再是候选）的K线。"""
        return self.status_at.get('ended', self.status_at.get('confirmed'))

    @property
    def label(self) -> str:
        return KIND_LABEL[self.kind]

    def __repr__(self) -> str:
        s = self.last
        return '%s[%s @#%d known#%d %s%s]' % (SHORT[self.kind], _num(s.price), s.at, self.known, s.status,
                                              (' ' + self.outcome) if self.outcome else '')


class TrendEvent(NamedTuple):
    """一次重新扫描后买卖点的变化。"""
    at: int
    added: Tuple[Signal, ...]
    changed: Tuple[Signal, ...]
    removed: Tuple[Tuple[Signal, str], ...]
    settled: Tuple[Tuple[Signal, str], ...]
    text: str


def _event_text(ev: TrendEvent) -> str:
    out = []
    for s in ev.added:
        out.append('新：%s' % s.text)
    for s in ev.changed:
        out.append('%s %s → %s %s' % (s.short, STATUS_LABEL[s.status], _num(s.price), s.time))
    for s, why in ev.removed:
        out.append('%s %s 消失：%s' % (s.short, _num(s.price), OUTCOME_LABEL[why]))
    for s, why in ev.settled:
        out.append('%s %s 结局：%s' % (s.short, _num(s.price), OUTCOME_LABEL[why]))
    return '；'.join(out)


def _pivot_by_start(pivots: Sequence, raw: int):
    for p in reversed(pivots):
        if p.start.raw_index == raw:
            return p
        if p.start.raw_index < raw:
            break
    return None


def _why_gone(sig: Signal, pivots: Sequence) -> str:
    kind = sig.kind
    if kind in ('S1', 'B1'):
        q = _pivot_by_start(pivots, sig.key[1])
        if q is None:
            return 'revised'
        if any(m.start.raw_index == sig.key[2] for m in q.swings):
            return 'returned'                                  # c 成了 B 的震荡段：后面那段回到了 [ZD, ZG]
        if q.has_leave and q.leave.start.raw_index == sig.key[2]:
            return 'denied'
        return 'revised'
    if kind in ('B3', 'S3'):
        q = _pivot_by_start(pivots, sig.key[1])
        if q is not None and q.third is None:
            return 'reopened'
        return 'revised'
    return 'dissolved'


class TrendTracker:
    """逐根K线跟踪趋势和买卖点（订阅 ChanAnalyzer 的 'bar' 事件；线段变了才重新扫描）。

        an = ChanAnalyzer(symbol=..., freq=...)
        tr = TrendTracker(an)
        an.feed_dataframe(df)
        tr.records          # 每个买卖点的记录（SignalRecord），按第一次出现的顺序
        tr.snapshot         # 当下的趋势与买卖点（TrendSnapshot）
        tr.events           # 每次变化（TrendEvent），回放页面用
        describe_now(an, tr)   # 当下处在 L25 第7段的哪一步，接下来看什么"""

    def __init__(self, analyzer=None, params: TrendParams = TrendParams(), macd: Optional[MacdCalculator] = None):
        self.params = params
        self.records = {}            # type: Dict[tuple, SignalRecord]
        self.active = {}             # type: Dict[tuple, Signal]
        self.events = []             # type: List[TrendEvent]
        self.snapshot = TrendSnapshot(-1, (), ())
        self.analyzer = analyzer
        self.scans = 0
        self.macd = macd
        if analyzer is not None:
            if self.macd is None:
                period = macd_period_for(analyzer.freq, params.macd_period)
                if period is not None and analyzer.raw_bars and not hasattr(analyzer.raw_bars[0].time, 'hour'):
                    period = None                              # 时间不是日期时间（例如测试数据），只能看同周期
                self.macd = MacdCalculator(analyzer.config, period=period, base=analyzer.freq or None)
                for raw in analyzer.raw_bars:                  # 订阅之前已经喂进去的K线
                    self.macd.update(raw)
            analyzer.on('bar', self._on_bar)

    def _on_bar(self, an, res) -> None:
        if len(self.macd.dif) < len(an.raw_bars):
            if not self.macd.dif and self.macd.period is not None and not hasattr(res.raw.time, 'hour'):
                self.macd = MacdCalculator(an.config, base=an.freq or None)   # 时间不是日期时间：改看同周期
            self.macd.update(res.raw)
        if res.segment is not None and res.segment.changes:
            self.refresh(an)

    def refresh(self, an=None) -> Optional[TrendEvent]:
        """重新扫描并与上一次比较；有变化时返回 TrendEvent。"""
        an = an if an is not None else self.analyzer
        at = len(an.raw_bars) - 1
        snap = scan_trends(an.segments, an.pivots, self.macd, self.params, at)
        self.snapshot = snap
        self.scans += 1
        new = {s.key: s for s in snap.signals}
        added, changed, removed, settled = [], [], [], []
        for key, s in new.items():
            r = self.records.get(key)
            if r is None:
                r = self.records[key] = SignalRecord(s, at)
                if s.kind in ('B2', 'S2'):
                    r.realtime = self._anchored(s)
                added.append(s)
            elif key not in self.active:
                r.update(s, at)
                added.append(s)
            elif self.active[key] != s:
                r.update(s, at)
                changed.append(s)
            r.seen = at
            if s.kind in ('S1', 'B1') and s.info.get('third') in ('ended', 'confirmed') and r.outcome is None:
                r.settle('third', at)
                settled.append((s, 'third'))
        for key, old in self.active.items():
            if key not in new:
                why = _why_gone(old, an.pivots)
                self.records[key].end(why, at)
                removed.append((old, why))
        self.active = new
        if not (added or changed or removed or settled):
            return None
        ev = TrendEvent(at, tuple(added), tuple(changed), tuple(removed), tuple(settled), '')
        ev = ev._replace(text=_event_text(ev))
        self.events.append(ev)
        return ev

    def _anchored(self, s: Signal) -> bool:
        """二买（二卖）的起点处，之前有没有认出过一买（一卖）。"""
        want = 'B1' if s.kind == 'B2' else 'S1'
        start = s.info['start']
        return any(r.kind == want and r.last.at == start.at for r in self.records.values())

    # ------------------------------------------------------------------ 查询
    def signals(self, kinds: Sequence[str] = None, active: Optional[bool] = None) -> List[SignalRecord]:
        """全部买卖点记录（按点位时间排序）；kinds 过滤种类，active=True 只要当下还在的。"""
        rs = [r for r in self.records.values() if (kinds is None or r.kind in kinds)
              and (active is None or r.active == active)]
        return sorted(rs, key=lambda r: (r.last.at, r.kind))

    def record_of(self, sig: Signal) -> Optional[SignalRecord]:
        return self.records.get(sig.key)


def analyze(df, symbol: str = '', freq: str = '', config=None, params: TrendParams = TrendParams()):
    """便捷函数：逐根喂一张K线表，返回 (ChanAnalyzer, TrendTracker)。
    只在线段变了的K线上扫描（与逐根喂完全相同），所以喂到第 t 根的结果，就是完整数据跑到第 t 根时的状态。"""
    from ..analyzer import ChanAnalyzer
    an = ChanAnalyzer(config, symbol=symbol, freq=freq)
    tr = TrendTracker(an, params)
    an.feed_dataframe(df)
    return an, tr


# ============================================================================ 当下：处在哪一步
def describe_now(an, tracker: TrendTracker) -> List[str]:
    """当下处在 L25 第7段的哪一步、接下来看什么（几句话，给盯盘看）。按 L68：不预测，只列出接下来的分支和边界。"""
    P = an.pivots
    lines = []
    if not P:
        return ['还没有中枢（线段 %d 段）：要三段连续、已完成的线段有重叠。' % len(an.segments)]
    X = P[-1]
    snap = tracker.snapshot
    run = next((r for r in snap.runs if r.last == X.index), None)
    d = run.direction if run is not None else 0
    order = X.index - run.first + 1 if run is not None else 1
    up = d >= 0
    zone = '[%s, %s]' % (_num(X.zd), _num(X.zg))
    if run is not None:
        lines.append('当下在「%s」里：第 %d 个中枢（#%d，区间 %s）。' % (run.label, order, X.index, zone))
    else:
        rel = X.relation.label if X.relation is not None else '无（第一个中枢）'
        lines.append('当下的最后一个中枢 #%d，区间 %s，与前一个中枢的关系：%s——还不是趋势（L37 第3段：没有趋势，没有背驰）。' % (
            X.index, zone, rel))
    cp = run.comps[-1] if run is not None and run.comps and run.comps[-1].pivot == X.index else None
    last = X.parts[-1]
    t = X.third
    done = [r for r in tracker.records.values() if r.kind in ('S1', 'B1') and r.outcome == 'returned'
            and r.last.key[1] == X.start.raw_index]
    if done:                                                   # 最后一个中枢之后的 c 段已经背驰并回到了中枢里
        r = done[-1]
        up1 = r.kind == 'S1'
        lines.append('%s %s（#%d）之后已回到中枢 #%d（#%d）：趋势背驰成立，这一段两个中枢的%s到此结束（L25 第7段）。'
                     '背驰之后只有三种可能：最后一个中枢扩展成更大级别的中枢、更大级别的盘整、或者反向的趋势'
                     '（L29 第2段 背驰-转折定理）。' % (SHORT[r.kind], _num(r.last.price), r.last.at, X.index,
                                               r.outcome_at, '上涨' if up1 else '下跌'))
        return lines
    if cp is not None:
        z = '黄白线已回到0轴附近 ✓' if cp.near_zero else '黄白线还没回到0轴附近'
        lines.append('B 期间 DIF %s %s（b 段%s %s）：%s（L25 第7段"MACD的黄白线会逐步回到0轴附近"）。' % (
            '最低' if up else '最高', _m(cp.zero), '最高' if up else '最低', _m(cp.fb.dif), z))
    if t is not None and not t.is_candidate:
        word = '买' if t.kind > 0 else '卖'
        lines.append('中枢 #%d 已出现第三类%s点 %s（%s）。接下来：新的中枢若与它是%s关系，趋势延续（L20 中心定理二）；'
                     '若重叠，就扩展成更大的中枢。' % (X.index, word, _num(t.price), STATUS_LABEL[t.status],
                                         '上涨' if t.kind > 0 else '下跌'))
        if order == 1 and t.kind > 0:
            lines.append('这是第一个中枢的三买：L79 第14段"尽量只介入第一个中枢的第三类买点"。')
        return lines
    if t is not None and t.is_candidate:
        lines.append('回%s进行中：目前%s %s，%s %s，是第三类%s点候选；这一段结束、仍不回中枢才成立（L20 第9段）。' % (
            '试' if t.kind > 0 else '抽', '低点' if t.kind > 0 else '高点', _num(t.price), 'ZG' if t.kind > 0 else 'ZD',
            ('> ' if t.kind > 0 else '< ') + _num(t.bound), '买' if t.kind > 0 else '卖'))
        return lines
    if cp is not None and cp.c is not None:
        c, fb, fc = cp.c, cp.fb, cp.fc
        rows = '，'.join('%s %s %s' % (n, '弱于 b ✓' if w else '不弱于 b', v) for n, w, v in zip(
            ('黄白线', '柱子面积', '柱子高度'), cp.weaker,
            ('(%s vs %s)' % (_m(fc.dif), _m(fb.dif)), '(%s vs %s)' % (_m(fc.area), _m(fb.area)),
             '(%s vs %s)' % (_m(fc.height), _m(fb.height)))))
        if c.status == 'candidate':
            if not cp.new_extreme:
                lines.append('c 段（线段 #%d）正在离开 B，还没创%s：创%s之前谈不上背驰（L37 第5段）。%s' % (
                    c.index, '新高' if up else '新低', '新高' if up else '新低', rows))
            elif cp.divergent:
                lines.append('c 段（线段 #%d）已创%s %s，力度：%s——进入背驰段候选（L61：先当背驰段看，力度一旦超过 b 就否定）；'
                             '用低一级的图找 c 内部的背驰去定位（L27 第5段 区间套）。' % (
                                 c.index, '新高' if up else '新低', _num(c.end.price), rows))
            else:
                lines.append('c 段（线段 #%d）已创%s %s，力度三样都不弱于 b：%s——没有背驰，趋势延续。' % (
                    c.index, '新高' if up else '新低', _num(c.end.price), rows))
        else:
            lines.append('c 段（线段 #%d）已结束于 %s，回%s进行中：回到 B 的 %s 就是趋势背驰成立（L24 第13段）；'
                         '不回到 B 就构成第三类%s点，趋势延续（L24 第10段：在那里回补）。' % (
                             c.index, _num(c.end.price), '拉' if up else '升', zone, '买' if up else '卖'))
        return lines
    if X.left:
        side = X.side
        lines.append('线段 #%d %s离开中枢 #%d（终点在区间之%s）：它结束后，下一段回%s不碰 %s 就是第三类%s点（L20 第9段）。' % (
            getattr(last, 'index', X.stop - 1), '正在' if getattr(last, 'is_open', False) else '', X.index,
            '上' if side > 0 else '下', '试' if side > 0 else '抽', zone, '买' if side > 0 else '卖'))
        return lines
    lines.append('中枢 #%d 延伸中（已震荡 %d 段）：向上离开、回试不回 %s 是第三类买点；向下离开、回抽不回是第三类卖点。' % (
        X.index, X.count, zone))
    if run is not None and up:
        lines.append('它是上涨里的第 %d 个中枢：离开它的一段 c 若创新高而力度（黄白线 / 柱子面积 / 柱子高度）弱于 b，'
                     '就是趋势背驰（L25 第7段）。' % order)
    return lines
