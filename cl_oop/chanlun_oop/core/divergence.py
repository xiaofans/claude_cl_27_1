# -*- coding: utf-8 -*-
"""
Step 7：背驰——比较围绕同一个中枢的两段同向走势的力度（L15、L24、L25、L27、L29、L33、L37、L43、L44、L50、L56、L61、L69）。

一、比较哪两段（先定比较对象，再看 MACD）
    L50 第2段："先根据中枢与走势运动的分析，然后选出需要比较力度的走势段，最后才用MACD辅助判断"。
    L61 第5段："要比较力度，发现背驰，首先要搞清楚是哪两段比较，其实，只要是围绕一中枢的两段走势都可以比较力度。"
    L33 第7段从中枢的角度说："b可以看成是向下离开中枢B，而c可以看成是向上离开中枢B。所谓顶背驰，就是最后这个中枢，
    向上离开比向下离开要弱"。所以比较的单位是"中枢 B 的一次离开"（Step 5 的离开段，side = 离开方向 d）：
      · c（离开）：从 B 最后一段震荡的终点（离开段的起点）到其后 d 方向的极值——还在走时到目前为止的极值；
        B 之后出现新的中枢时，这次离开就结束了；
      · b（进入）：进入 B 的同向走势——前一个中枢的震荡之后（没有就从头）的 -d 方向极值到 B 的起点。
        L24 第5段："用MACD判断背驰，首先要有两段同向的趋势"。B 从下方进入、又向下离开（或反过来）的，没有可比的
        进入段，不比较这一层（那是转折的尝试，L33 第8段另有比法，这里不做），只看 c 里面的下一层。
        例外是 L23 答疑25（"如果是向上的走势，里面的中枢一定是下-上-下的"）：B 的第一段与 d 同向、往后挪一段的
        三段仍有重叠时（与 Step 6 的 oriented() 相同），把 B 看成从第二段开始，b 延长到 B 第一段的终点。

二、趋势背驰还是盘整背驰（L37 第3–5段、L24 第9段、L27 第1–2段、L33 答疑19）
    趋势背驰（DivKind.TREND）要同时满足：
      1. a+A+b+B+c 是趋势：当下的走势类型（Step 6）是 d 方向的趋势，B 是它的最后一个中枢——
         L37 第3段"没有趋势，没有背驰"；L27 第1段"肯定是至少第二个中枢之后"；
      2. c 包含 B 的第三类买卖点——L37 第4段"c必然是次级别的，也就是说，c至少包含对B的一个第三类买卖点，否则，
         就可以看成是B中枢的小级别波动，完全可以用盘整背驰来处理"；
      3. B 把黄白线拉回 0 轴附近——L24 第6段"这个中枢一般会把MACD的黄白线……回拉到0轴附近"；L33 答疑19：
         "背驰必须有MACD明显的回拉0轴"（数值是实现约定 zero_ratio，与专题 1 相同）。
    不满足的，按盘整背驰（DivKind.RANGE）比较：L24 第9段"利用类似背驰的判断方法……称为盘整背驰判断"。
    两种都要求 c 创新高（新低）。

三、状态（当下，DivState）
    · 还没创新高（watch）：L61 第6段"背驰如果没有创新高，是不存在的"；L37 第5段"c一定要创出新高"；
    · 背驰段（candidate）：创新高，且黄白线、柱子面积至少有一样弱于 b——L27 第3段"只要其中一个符合就可以是一个
      背弛的信号，两个都满足就更标准了"（grade = 弱的样数）。c 还在走时这是 L61 第5段的"先假设是进入背驰段"；
    · 背驰段不成立（denied）：创新高，黄白线和柱子面积都不弱于 b——L61 第5段"一旦力度大于前者，那么就可以断定
      背驰段不成立"。c 越走，面积越大、黄白线的极值越极端，所以一旦不成立就不会再成立（大周期K线没走完时的小幅
      变化除外）。
    三样度量（core/macd.py 的 Force）：黄白线取 DIF 的极值（L25 第7段"黄白线不能创新高"；L24 答疑13："黄白线创新高
    一般都不会是本级别的背驰"）、同色柱子面积之和（L24 第6段；L56 第7段、L60 第6段要把这段里所有同色柱子加起来）、
    最长的柱子（L25 第7段"伸长的高度"，只列出，不参与判断）。

四、结局（这次离开结束以后，DivOutcome）
    · 回到中枢（returned）：价格回到 B 的区间，B 继续延伸——L24 第13段"一旦出现背驰，其回跌，一定至少重新回到B段的
      中枢里"；L24 第10段"C段不破中枢……其后必定有回跌"；
    B 之后出现了新中枢 Q 时，只看 c 的终点之后的部分——这次离开之后的回头。c 里面的回试可能在 Q 里；Step 5 的旧做法
    （pivot_link=False）按 L61 第9段往前组合时，还会把 B 的离开段也组合进 Q（它的起点就在 B 里，不是离开之后的回头），
    这些都不算：
    · 延伸（extended）：Q 在 c 终点之后的部分整个在 B 的震荡区间 [DD, GG] 的 d 方向一侧，走势延续——L43 第6段"这个
      背驰段并不一定就演化成背驰，因为，小级别的延伸足以使得大级别最终摆脱背驰"；盘整背驰后不回中枢、构成第三类买卖点
      也是这样（L24 第10段）；
    · 反向（reversed）：Q（c 终点之后的部分）整个在 B 的另一侧——L29 第9段"该级别以上级别的反趋势"。回头一口气穿过 B、
      在另一侧才形成中枢（V 型反转，L88），很少见；
    · 扩张（expanded）：其余情况，Q 与 B 的震荡区间重叠。depth 记从 c 的终点到 Q 为止回头最远到了哪里：'gg' 只碰到 B 的
      震荡区间——L29 第5段"这种只触及最后一个中枢的DD=min(dn)的反弹，就是背弛后最弱的反弹，这种反弹，将把最后一个中枢
      变成一个级别上的扩展"；'zone' 回到了 B 的区间 [ZD, ZG]——L24 第13段；'through' 穿过了 B——L29 第9段的转折（更大
      级别的盘整或反趋势，要看其后的走势类型）；
    · 撤销（revised）：依据的中枢或线段变了。
    结局在新中枢确认（或回到中枢的那段线段确认）之前还会随之更新；final 表示以后不再变。

五、区间套（L27 第4–5段 精确大转折点寻找程序定理；L37 第5段；L61 第7段；L69 第7段）
    在 c 里面一层层往下比，每一层都是"围绕一段的两段同向走势"：
      · 第二层（线段）：c 不止一段线段时，c 的最后一段 d 方向线段 对 c 里的前一段 d 方向线段——L61 第6段"71点开始的
        走势力度明显比不上69-70段"；
      · 第三层（笔）：c 最后那段线段里，最后一笔 d 方向的笔 对 前一笔——L61 第7段的"第四重的背驰段"；L69 第7段
        "按照线段里笔的类背驰，1的结束那顶与2结束那底都是极为容易判断的"。线段以下严格说没有中枢，只有类中枢、
        类背驰（L64 第7段），所以这两层记作类背驰（DivKind.QUASI）。
    最里面一层的背驰段，就是转折点所在的范围（"72点这个背驰点的精确定位，是由65开始背驰段的背驰段的背驰段的
    背驰段构成的"，L61 第7段）。外层不成立、里层成立的，是小级别的背驰：L43 第8段"并不必然保证……就一定不跌回B里，
    但即使这个回跌出现……必然要先形成一个比1分钟级别要大的中枢"。

六、看哪个周期的 MACD（L50 第2段）
    中枢层和线段层用 period（默认 'auto'，与专题 1 相同：5 分钟图看 30 分钟……）；笔层用K线图本身的 MACD
    （一笔只有十几、几十根K线）。L56 第7段："1分钟以下级别的力度对比，只需要比较柱子面积"——笔层照样给出黄白线。

七、当下性
    DivergenceTracker 在笔、线段变化之后更新，只用当时已有的数据（MACD 当下那根大周期K线还没走完时用到目前为止的
    收盘价，与行情软件一样）。每次离开是一个 DivergenceRecord，记下各状态第一次出现的K线和结局；
    回测只能用这些时刻之后的价格。转折点本身要靠区间套一层层往下找（第五节），或者更低一级的图（Step 9）。
"""
from collections import Counter
from enum import Enum
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .macd import Force
from .stage import Stage


def _num(x: float) -> str:
    return ('%.4f' % x).rstrip('0').rstrip('.')


def _m(x: float) -> str:
    """MACD 数值：保留 4 位有效数字。"""
    return '%.4g' % x


# ============================================================================ 枚举
class DivKind(Enum):
    TREND = 'trend'      # 趋势背驰（L37）
    RANGE = 'range'      # 盘整背驰（L24 第9段）
    QUASI = 'quasi'      # 类背驰：线段、笔这两层（L64 第7段、L69 第7段）

    @property
    def label(self) -> str:
        return {DivKind.TREND: '趋势背驰', DivKind.RANGE: '盘整背驰', DivKind.QUASI: '类背驰'}[self]


class DivState(Enum):
    WATCH = 'watch'            # 还没创新高（新低）
    CANDIDATE = 'candidate'    # 背驰段：创新高，力度弱于比较段
    DENIED = 'denied'          # 背驰段不成立：创新高，力度不弱于比较段

    @property
    def label(self) -> str:
        return {DivState.WATCH: '还没创新高', DivState.CANDIDATE: '背驰段', DivState.DENIED: '背驰段不成立'}[self]


class DivOutcome(Enum):
    RETURNED = 'returned'      # 回到中枢
    EXPANDED = 'expanded'      # 扩张
    REVERSED = 'reversed'      # 反向
    EXTENDED = 'extended'      # 延伸
    REVISED = 'revised'        # 撤销

    @property
    def label(self) -> str:
        return {DivOutcome.RETURNED: '回到中枢', DivOutcome.EXPANDED: '扩张', DivOutcome.REVERSED: '反向',
                DivOutcome.EXTENDED: '延伸', DivOutcome.REVISED: '撤销'}[self]


LAYER_LABEL = ('中枢', '线段', '笔')
_UNIT = {'Stroke': '笔', 'Segment': '线段', 'LevelMove': '走势', 'TrendType': '走势'}


def unit_name(moves: Sequence, default: str = '线段') -> str:
    """一串走势叫什么：笔、线段，单图递归往上是次级别走势（'走势'，Step 9）。层的名字跟着它走。"""
    return _UNIT.get(type(moves[0]).__name__, default) if moves else default

OUTCOME_TEXT = {
    DivOutcome.RETURNED: '价格回到中枢的区间，中枢继续延伸——L24 第13段"一旦出现背驰，其回跌，一定至少重新回到B段的中枢里"',
    DivOutcome.EXPANDED: '其后的中枢与它的震荡区间重叠：扩张——L29 第5段"将把最后一个中枢变成一个级别上的扩展"、第9段"该级别'
                         '更大级别的盘整"',
    DivOutcome.REVERSED: '其后的中枢整个在它的另一侧：反向——L29 第9段"该级别以上级别的反趋势"',
    DivOutcome.EXTENDED: '其后的中枢整个在离开的方向上：走势延伸——L43 第6段"这个背驰段并不一定就演化成背驰，因为，小级别的'
                         '延伸足以使得大级别最终摆脱背驰"',
    DivOutcome.REVISED: '依据的中枢或线段变了，这次离开撤销',
}


def outcome_text(oc: DivOutcome, depth: Optional[str], d: int, B, Q=None) -> str:
    """结局的说明（带出处）。d：离开方向；B：被离开的中枢；Q：其后的中枢。"""
    q = ('中枢 #%d' % Q.index) if Q is not None else '其后的中枢'
    if oc is DivOutcome.RETURNED:
        return '回到中枢——价格回到中枢 #%d 的区间，它继续延伸（L24 第10段"如果C段不破中枢……其后必定有回跌"；L24 第13段）' % B.index
    if oc is DivOutcome.EXTENDED:
        return '延伸——%s 整个在中枢 #%d 的%s方，走势延续（%s）' % (q, B.index, '上' if d > 0 else '下',
                                                     OUTCOME_TEXT[oc].split('——', 1)[1])
    if oc is DivOutcome.REVERSED:
        return '反向——%s 整个在中枢 #%d 的另一侧（L29 第9段"该级别以上级别的反趋势"）' % (q, B.index)
    if oc is DivOutcome.EXPANDED:
        if depth == 'gg':
            return ('扩张——%s 只碰到中枢 #%d 的震荡区间（到 %s），没回到 [ZD, ZG]：最弱的回%s，最后一个中枢扩展'
                    '（L29 第5段"这种只触及最后一个中枢的DD=min(dn)的反弹，就是背弛后最弱的反弹"）') % (
                q, B.index, 'GG' if d > 0 else 'DD', '跌' if d > 0 else '升')
        if depth == 'zone':
            return '扩张——%s 回到了中枢 #%d 的区间 [ZD, ZG]（L24 第13段"一定至少重新回到B段的中枢里"）' % (q, B.index)
        return '扩张——%s 穿过了中枢 #%d 的区间：转折（L29 第9段：更大级别的盘整或反趋势，看其后的走势类型）' % (q, B.index)
    return OUTCOME_TEXT[oc]


# ============================================================================ 值对象
class Leg(NamedTuple):
    """被比较的一段走势：端点 start → end（分型，带 price / raw_index / time），direction 1 向上、-1 向下；
    [first, stop) 是它在线段（unit='线段'）或笔（unit='笔'）序列里的序号范围。"""
    start: object
    end: object
    direction: int
    first: int
    stop: int
    unit: str

    @property
    def count(self) -> int:
        return self.stop - self.first

    @property
    def raw(self) -> Tuple[int, int]:
        return self.start.raw_index, self.end.raw_index

    def ids(self) -> str:
        return '%s #%d' % (self.unit, self.first) if self.count == 1 else '%s #%d–#%d' % (
            self.unit, self.first, self.stop - 1)

    def text(self) -> str:
        return '%s（%s → %s）' % (self.ids(), _num(self.start.price), _num(self.end.price))

    def to_dict(self) -> dict:
        return {'first': self.first, 'stop': self.stop, 'start': self.start.raw_index, 'end': self.end.raw_index,
                'start_price': self.start.price, 'end_price': self.end.price, 'direction': self.direction,
                'unit': self.unit}


class Comparison(NamedTuple):
    """一次力度比较：同向的 c 对 b。layer：0 中枢（围绕中枢 B），1 线段，2 笔（区间套的下面两层）。

    weaker       (黄白线, 柱子面积, 柱子高度)：c 是否弱于 b；grade = 黄白线、面积里弱的样数（L27 第3段）
    new_extreme  c 是否创新高（新低）；before = c 要超过的价位（此前的最高 / 最低）
    第 0 层另有：pivot = B；trend = 当下是以 B 结尾、向 d 的趋势；third = c 包含 B 的第三类买卖点；
    zero / zero_ok = B 期间 DIF 往 0 轴方向的极值、是否回到 0 轴附近；upgraded = B 已有 9 段（L33 第2段）"""
    layer: int
    kind: DivKind
    state: DivState
    b: Leg
    c: Leg
    fb: Force
    fc: Force
    weaker: Tuple[bool, bool, bool]
    new_extreme: bool
    before: float
    macd: str = ''
    pivot: object = None
    trend: bool = False
    third: bool = False
    zero: Optional[float] = None
    zero_ok: bool = True
    upgraded: bool = False
    zero_at: Optional[int] = None

    @property
    def direction(self) -> int:
        return self.c.direction

    @property
    def grade(self) -> int:
        return int(self.weaker[0]) + int(self.weaker[1])

    @property
    def is_candidate(self) -> bool:
        return self.state is DivState.CANDIDATE

    @property
    def name(self) -> str:
        return '%s层%s' % (self.layer_name, self.kind.label)

    @property
    def layer_name(self) -> str:
        """这一层叫什么：中枢；c 里面的下一层是 c 由什么构成（线段、笔；递归往上的级别是'走势'）。"""
        return '中枢' if self.layer == 0 else (self.c.unit or LAYER_LABEL[self.layer])

    def force_text(self) -> str:
        up = self.direction > 0
        rows = []
        for nm, vc, vb, w in (('黄白线', self.fc.dif, self.fb.dif, self.weaker[0]),
                              ('柱子面积', self.fc.area, self.fb.area, self.weaker[1]),
                              ('柱子高度', self.fc.height, self.fb.height, self.weaker[2])):
            if nm == '黄白线':
                op = ('<' if up else '>') if w else ('≥' if up else '≤')
            else:
                op = '<' if w else '≥'
            rows.append('%s c %s %s b %s %s' % (nm, _m(vc), op, _m(vb), '✓' if w else '×'))
        return '，'.join(rows)

    def verdict_text(self) -> str:
        up = self.direction > 0
        if self.state is DivState.WATCH:
            return 'c 还没创%s（此前%s %s）：背驰如果没有创新高，是不存在的（L61 第6段）' % (
                '新高' if up else '新低', '最高' if up else '最低', _num(self.before))
        head = 'c 创%s %s（此前%s %s）' % ('新高' if up else '新低', _num(self.c.end.price), '最高' if up else '最低',
                                         _num(self.before))
        if self.state is DivState.DENIED:
            return head + '，黄白线和柱子面积都不弱于 b：背驰段不成立（L61 第5段"一旦力度大于前者，那么就可以断定背驰段不成立"）'
        if self.grade == 2:
            s = '，黄白线和柱子面积都弱于 b：两个都满足就更标准了（L27 第3段）'
        elif self.weaker[0]:
            s = '，黄白线弱于 b、柱子面积没有：只要其中一个符合就可以是一个背驰的信号（L27 第3段）'
        else:
            s = '，柱子面积弱于 b、黄白线没有：是背驰的信号（L27 第3段），但"黄白线创新高一般都不会是本级别的背驰"（L24 答疑13）'
        return head + s

    def kind_text(self) -> str:
        if self.layer > 0:
            if self.layer_name == '走势':
                return '走势层：c 里面最后一段次级别走势对前一段同向的（区间套的下一层，L27 第5段）'
            return '%s层类背驰（线段以下严格说没有中枢，L64 第7段）' % self.layer_name
        up = self.direction > 0
        if self.kind is DivKind.TREND:
            return '趋势背驰：当下是%s趋势，B 是它的最后一个中枢，c 包含 B 的第三类%s点，B 期间黄白线回到 0 轴附近（L37 第3–5段、L24 第6段）' % (
                '上涨' if up else '下跌', '买' if up else '卖')
        why = []
        if self.upgraded:
            why.append('B 已有 9 段，是高一级的中枢（L33 第2段）')
        if not self.trend:
            why.append('当下的走势类型不是以 B 结尾的%s——没有趋势，没有背驰（L37 第3段）' % ('上涨' if up else '下跌'))
        elif not self.third:
            why.append('c 还没包含 B 的第三类%s点，是 B 的小级别波动（L37 第4段）' % ('买' if up else '卖'))
        elif not self.zero_ok:
            why.append('B 期间黄白线没有回到 0 轴附近（L33 答疑19："背驰必须有MACD明显的回拉0轴"）')
        return '盘整背驰的比法：' + '；'.join(why)

    def explain(self) -> str:
        if self.layer == 0:
            B = self.pivot
            head = '中枢 #%d [%s, %s] 向%s离开：c = %s，b = %s' % (
                B.index, _num(B.zd), _num(B.zg), '上' if self.direction > 0 else '下', self.c.text(), self.b.text())
        else:
            head = '第%s层（%s）：c = %s 对 b = %s' % ('二三'[self.layer - 1], self.layer_name, self.c.text(),
                                                   self.b.text())
        s = '%s；%s；%s（%s，L25 第7段）' % (head, self.kind_text(), self.verdict_text(), self.force_text())
        if self.layer == 0 and self.zero is not None:
            s += '；B 期间 DIF %s %s%s' % ('最低' if self.direction > 0 else '最高', _m(self.zero),
                                        '，回到了 0 轴附近' if self.zero_ok else '，没有回到 0 轴附近')
        return s

    def to_dict(self) -> dict:
        d = {'layer': self.layer, 'kind': self.kind.value, 'state': self.state.value, 'b': self.b.to_dict(),
             'c': self.c.to_dict(), 'fb': self.fb.to_dict(), 'fc': self.fc.to_dict(), 'weaker': list(self.weaker),
             'new_extreme': self.new_extreme, 'before': self.before, 'grade': self.grade, 'macd': self.macd}
        if self.layer == 0:
            d.update(pivot=self.pivot.index, trend=self.trend, third=self.third, zero=self.zero, zero_ok=self.zero_ok,
                     upgraded=self.upgraded, zero_at=self.zero_at)
        return d


class Leave(NamedTuple):
    """中枢 B 当下的一次离开：方向 d、离开段 c；comparison 为第 0 层的比较（没有同向的进入段时为 None）；
    nested 为 c 里面的第二、三层；reason：不比较第 0 层的原因。"""
    pivot: object
    direction: int
    c: Leg
    comparison: Optional[Comparison]
    nested: Tuple[Comparison, ...]
    reason: str = ''

    @property
    def innermost(self) -> Optional[Comparison]:
        """最里面一层的背驰段（区间套定位到的范围）；哪一层都不是背驰段则 None。"""
        for cp in reversed(self.nested):
            if cp.is_candidate:
                return cp
        cp = self.comparison
        return cp if cp is not None and cp.is_candidate else None


# ============================================================================ 纯函数
def _pt(moves: Sequence, k: int):
    """第 k 个端点（k = len(moves) 时是最后一段的终点）。"""
    return moves[k].start if k < len(moves) else moves[-1].end


def _extreme_index(moves: Sequence, lo: int, hi: int, d: int) -> int:
    """端点 lo..hi（含）里 d 方向的极值（d=1 最高、-1 最低），同价取最先出现的。"""
    best, bp = lo, _pt(moves, lo).price
    for k in range(lo + 1, hi + 1):
        p = _pt(moves, k).price
        if (p - bp) * d > 0:
            best, bp = k, p
    return best


def _weaker(fb: Force, fc: Force) -> Tuple[bool, bool, bool]:
    return fc.strength('dif') < fb.strength('dif'), fc.area < fb.area, fc.height < fb.height


def _state(new_extreme: bool, weaker: Tuple[bool, bool, bool]) -> DivState:
    if not new_extreme:
        return DivState.WATCH
    return DivState.CANDIDATE if (weaker[0] or weaker[1]) else DivState.DENIED


def entering_leg(segments: Sequence, pivots: Sequence, j: int, d: int) -> Optional[Leg]:
    """中枢 pivots[j] 的进入段：与离开方向 d 同向（没有则 None）。起点是前一个中枢的震荡结束之后（没有前一个中枢就从头）
    -d 方向的极值；终点是 B 的起点，B 的第一段与 d 同向时是 B 第一段的终点（L23 答疑25）。"""
    B = pivots[j]
    lo = pivots[j - 1].first + pivots[j - 1].count if j > 0 else 0
    lo = min(lo, B.first)
    if lo >= B.first and B.first > 0:          # 紧挨着前一个中枢（或按 L61 从它的离开段组合）：至少看 B 的前一段
        lo = B.first - 1
    end_k = B.first
    if int(B.direction) == d:                  # L23 答疑25：往后挪一段重新组合，挪后的三段仍要有重叠（同 Step 6 oriented）
        sw = B.swings
        if len(sw) < 4:
            return None
        p = sw[1:4]
        if max(m.low for m in p) > min(m.high for m in p):
            return None
        end_k = B.first + 1
    if end_k > len(segments):
        return None
    k0 = _extreme_index(segments, lo, B.first, -d)
    if k0 >= end_k:
        return None
    s, e = _pt(segments, k0), _pt(segments, end_k)
    if (e.price - s.price) * d <= 0:
        return None
    return Leg(s, e, d, k0, end_k, unit_name(segments))


def leaving_leg(segments: Sequence, B, d: int, stop: Optional[int] = None) -> Optional[Leg]:
    """中枢 B 的离开 c：从 B 最后一段震荡的终点到其后 d 方向的极值（端点序号不超过 stop，默认到最后一个端点）。"""
    e0 = B.first + B.count
    last = len(segments) if stop is None else min(stop, len(segments))
    if last <= e0:
        return None
    ek = _extreme_index(segments, e0, last, d)
    if ek <= e0:
        return None
    return Leg(_pt(segments, e0), _pt(segments, ek), d, e0, ek, unit_name(segments))


def _unit_ending_with(units: Sequence, B):
    for u in reversed(units[-4:] if len(units) > 4 else units):
        if u.pivots and u.pivots[-1] is B:
            return u
    return None


def compare_legs(layer: int, kind: DivKind, b: Leg, c: Leg, before: float, macd, **extra) -> Comparison:
    """用 macd 量 b、c 两段的力度（Force），给出状态。before：c 要超过的价位。"""
    d = c.direction
    fb = macd.force(b.start.raw_index, b.end.raw_index, d)
    fc = macd.force(c.start.raw_index, c.end.raw_index, d)
    w = _weaker(fb, fc)
    new_ext = (c.end.price - before) * d > 0
    return Comparison(layer, kind, _state(new_ext, w), b, c, fb, fc, w, new_ext, before, macd.label, **extra)


def assess_pivot(segments: Sequence, pivots: Sequence, j: int, macd, units: Sequence = (), zero_ratio: float = 0.3,
                 c: Optional[Leg] = None) -> Optional[Comparison]:
    """第 0 层：中枢 pivots[j] 的离开 c 对进入段 b。没有离开段、没有同向的进入段时返回 None。
    c 不给时用 leaving_leg（到目前为止）。units：当下的走势类型（Step 6），用来判断是不是趋势。"""
    B = pivots[j]
    if not B.has_leave:
        return None
    d = B.side
    if c is None:
        c = leaving_leg(segments, B, d)
    b = entering_leg(segments, pivots, j, d)
    if b is None or c is None:
        return None
    seg = segments[b.first:c.first]
    before = max(s.high for s in seg) if d > 0 else min(s.low for s in seg)
    t = B.third
    third = t is not None and t.kind == d and t.status != 'candidate' and c.stop > t.back + 1
    U = _unit_ending_with(units, B)
    trend = U is not None and U.is_trend and U.kind.sign == d
    z0 = b.end.raw_index if b.stop > B.first else B.start.raw_index     # 按 L23 重新组合时，B 从它的第二段算起
    zv, za = macd.extreme(z0, B.end.raw_index, 'dif', -d)
    fb_dif = macd.extreme(b.start.raw_index, b.end.raw_index, 'dif', d)[0]
    zero_ok = zv <= max(zero_ratio * fb_dif, 0.0) if d > 0 else zv >= min(zero_ratio * fb_dif, 0.0)
    kind = DivKind.TREND if (trend and third and zero_ok) else DivKind.RANGE
    return compare_legs(0, kind, b, c, before, macd, pivot=B, trend=trend, third=third, zero=zv, zero_ok=zero_ok,
                        upgraded=B.upgraded, zero_at=za)


def assess_pair(moves: Sequence, i: int, d: int, macd, layer: int, unit: str, lo: int) -> Optional[Comparison]:
    """moves[i] 对 moves[i-2]：同向 d、围绕 moves[i-1] 的两段（区间套的下面几层）。
    lo：这一层的第一段——c 要超过 moves[lo..i-1] 的一切价位才算创新高（新低）。"""
    if i - 2 < lo or i >= len(moves):
        return None
    m0, m1 = moves[i - 2], moves[i]
    if int(m0.direction) != d or int(m1.direction) != d:
        return None
    rng = moves[lo:i]
    before = max(m.high for m in rng) if d > 0 else min(m.low for m in rng)
    b = Leg(m0.start, m0.end, d, i - 2, i - 1, unit)
    c = Leg(m1.start, m1.end, d, i, i + 1, unit)
    cp = compare_legs(layer, DivKind.QUASI, b, c, before, macd)
    if (m1.high if d > 0 else m1.low) != c.end.price:      # 线段的段内极值不在终点上（L78 第16段）：按实际极值判断
        ext = m1.high if d > 0 else m1.low
        cp = cp._replace(new_extreme=(ext - before) * d > 0,
                         state=_state((ext - before) * d > 0, cp.weaker))
    return cp


def nest(c: Leg, segments: Sequence, strokes: Sequence, macd, inner_macd) -> Tuple[Comparison, ...]:
    """区间套：c 里面的第二层（线段）和第三层（笔）。"""
    out = []
    d = c.direction
    last = c.stop - 1
    if last < c.first or last >= len(segments):
        return ()
    if c.count >= 3:
        cp = assess_pair(segments, last, d, macd, 1, unit_name(segments), c.first)
        if cp is not None:
            out.append(cp)
    sg = segments[last]
    a, z = getattr(sg, 'start_at', None), getattr(sg, 'end_at', None)
    if a is not None and strokes and z - a >= 3:
        cp = assess_pair(strokes, z - 1, d, inner_macd, 2, unit_name(strokes, '笔'), a)
        if cp is not None:
            out.append(cp)
    return tuple(out)


def current_leave(segments: Sequence, strokes: Sequence, pivots: Sequence, units: Sequence, macd, inner_macd,
                  zero_ratio: float = 0.3) -> Optional[Leave]:
    """当下：最后一个中枢的离开（没有离开段则 None）。"""
    if not pivots or not segments:
        return None
    j = len(pivots) - 1
    B = pivots[j]
    if not B.has_leave:
        return None
    d = B.side
    c = leaving_leg(segments, B, d)
    if c is None:
        return None
    cp = assess_pivot(segments, pivots, j, macd, units, zero_ratio, c)
    reason = '' if cp is not None else (
        '中枢 #%d 是从%s方进入的，向%s离开没有同向的进入段可比（L24 第5段"首先要有两段同向的趋势"），只看 c 里面的下一层' % (
            B.index, '下' if d < 0 else '上', '下' if d < 0 else '上'))
    return Leave(B, d, c, cp, nest(c, segments, strokes, macd, inner_macd), reason)


# ============================================================================ 当下：一次离开的记录
class DivergenceRecord:
    """中枢 B 的一次离开，从出现到结局（实体：c 还在走时原地更新）。

    pivot / direction / start   中枢 B、离开方向 d、c 的起点（B 最后一段震荡的终点）；first_seg：离开段的线段序号
    c / last / nested           最近一次的离开 c（Leg）、比较（第 0 层 Comparison，不可比时 None）和 c 里面的第二、三层
    states_at                   各状态第一次出现时处理到的原始K线：'watch' / 'candidate' / 'denied'
    kinds                       出现过的 (种类, 状态)；history：[(K线, 状态值, 种类值, 最里层)]，状态变化时记一行
    first_at / closed_at        出现、结束（B 之后出现新中枢，或价格回到 B 的区间）时处理到的原始K线
    outcome / outcome_at        结局（DivOutcome）及其第一次得出时的原始K线；final：以后不会再变
    depth / successor           扩张时回头回到了哪里（'gg' / 'zone' / 'through'，见模块说明第四节）；其后的中枢"""
    __slots__ = ('index', 'pivot', 'direction', 'start', 'first_seg', 'c', 'last', 'nested', 'reason', 'states_at', 'kinds',
                 'history', 'first_at', 'closed_at', 'outcome', 'outcome_at', 'final', 'reopened', 'depth', 'successor')

    def __init__(self, index: int, lv: Leave, at: int):
        self.index = index
        self.pivot = lv.pivot
        self.direction = lv.direction
        self.start = lv.c.start
        self.first_seg = lv.c.first
        self.c = lv.c
        self.first_at = at
        self.states_at = {}                # type: Dict[str, int]
        self.kinds = set()
        self.history = []
        self.closed_at = None              # type: Optional[int]
        self.outcome = None                # type: Optional[DivOutcome]
        self.outcome_at = None             # type: Optional[int]
        self.final = False
        self.reopened = 0
        self.depth = None                  # type: Optional[str]
        self.successor = None
        self.last = None                   # type: Optional[Comparison]
        self.nested = ()
        self.reason = ''

    @property
    def key(self) -> tuple:
        return self.pivot, self.start.raw_index, self.direction

    @property
    def comparable(self) -> bool:
        return self.last is not None

    @property
    def state(self) -> Optional[DivState]:
        return self.last.state if self.last is not None else None

    @property
    def kind(self) -> Optional[DivKind]:
        return self.last.kind if self.last is not None else None

    @property
    def is_open(self) -> bool:
        return self.closed_at is None

    @property
    def was_candidate(self) -> bool:
        return 'candidate' in self.states_at

    def innermost(self) -> Optional[Comparison]:
        for cp in reversed(self.nested):
            if cp.is_candidate:
                return cp
        return self.last if self.last is not None and self.last.is_candidate else None

    def label(self) -> str:
        return '中枢 #%d 向%s离开（%s 起）' % (self.pivot.index, '上' if self.direction > 0 else '下', _num(self.start.price))

    def to_dict(self) -> dict:
        return {
            'index': self.index, 'pivot': self.pivot.index, 'direction': self.direction,
            'start': self.start.raw_index, 'start_price': self.start.price, 'first_seg': self.first_seg,
            'c': self.c.to_dict(), 'last': self.last.to_dict() if self.last is not None else None,
            'nested': [cp.to_dict() for cp in self.nested], 'states_at': dict(self.states_at),
            'first_at': self.first_at, 'closed_at': self.closed_at,
            'outcome': self.outcome.value if self.outcome is not None else None, 'outcome_at': self.outcome_at,
            'final': self.final, 'reason': self.reason, 'depth': self.depth,
            'successor': self.successor.index if self.successor is not None else None,
        }

    def outcome_text(self) -> str:
        return outcome_text(self.outcome, self.depth, self.direction, self.pivot,
                            self.successor) if self.outcome is not None else '结局待定'

    def __repr__(self) -> str:
        return 'Div#%d[%s %s %s]' % (self.index, self.label(), self.state.value if self.state else '不可比',
                                     self.outcome.value if self.outcome else '…')


class DivergenceEvent(NamedTuple):
    """一次更新之后背驰记录的变化。opened 新出现的离开；changed (记录, 旧状态, 新状态)；
    rekinded (记录, 旧种类, 新种类)：例如 c 包含了 B 的第三类买卖点，由盘整背驰的比法改为趋势背驰；
    nested (记录, 旧层, 新层)：区间套最里面的背驰段换了一层（None = 哪一层都不是）；closed 结束了的；
    settled (记录, 旧结局, 新结局)：结局第一次得出（旧结局为 None）或变了。"""
    opened: Tuple[DivergenceRecord, ...] = ()
    changed: Tuple[Tuple[DivergenceRecord, Optional[DivState], Optional[DivState]], ...] = ()
    rekinded: Tuple[Tuple[DivergenceRecord, Optional[DivKind], Optional[DivKind]], ...] = ()
    nested: Tuple[Tuple[DivergenceRecord, Optional[int], Optional[int]], ...] = ()
    closed: Tuple[DivergenceRecord, ...] = ()
    settled: Tuple[Tuple[DivergenceRecord, Optional[DivOutcome], DivOutcome], ...] = ()
    text: str = ''

    @property
    def changes(self) -> bool:
        return bool(self.opened or self.changed or self.rekinded or self.nested or self.closed or self.settled)

    def explain(self) -> str:
        return self.text


class DivergenceUpdate(NamedTuple):
    event: DivergenceEvent
    leave: Optional[Leave]


def _state_text(rec: DivergenceRecord, new: Optional[DivState]) -> str:
    cp = rec.last
    if new is DivState.CANDIDATE:
        return '%s：c 创%s、力度弱于 b，进入背驰段（L61 第5段：先假设是进入背驰段，力度一旦大于前者就否定）——%s。' % (
            rec.label(), '新高' if rec.direction > 0 else '新低', cp.force_text())
    if new is DivState.DENIED:
        return '%s：c 的力度不弱于 b，背驰段不成立（L61 第5段）——%s。' % (rec.label(), cp.force_text())
    if new is DivState.WATCH:
        return '%s：c 还没创%s（L61 第6段）。' % (rec.label(), '新高' if rec.direction > 0 else '新低')
    return ''


def _event_text(ev: DivergenceEvent) -> str:
    parts = []
    for rec in ev.opened:
        if rec.last is not None:
            s = '%s：开始比较 c 与进入段 b 的力度（L61 第5段"只要是围绕一中枢的两段走势都可以比较力度"）——%s' % (
                rec.label(), rec.last.kind_text())
            if rec.last.state is not DivState.WATCH:
                s += '；' + rec.last.verdict_text()
            parts.append(s + '。')
        else:
            parts.append('%s：%s。' % (rec.label(), rec.reason))
    for rec, old, new in ev.changed:
        if new is not None and (old is not None or new is not DivState.WATCH):
            parts.append(_state_text(rec, new))
    for rec, old, new in ev.rekinded:
        if new is DivKind.TREND:
            parts.append('%s：c 包含了中枢 #%d 的第三类%s点，按趋势背驰比较（L37 第4段）。' % (
                rec.label(), rec.pivot.index, '买' if rec.direction > 0 else '卖'))
        elif new is DivKind.RANGE and rec.last is not None:
            parts.append('%s：%s。' % (rec.label(), rec.last.kind_text()))
        elif new is None:
            parts.append('%s：%s。' % (rec.label(), rec.reason or '没有可比的进入段了'))
    for rec, old, new in ev.nested:
        if new is not None and new > 0:
            cp = rec.nested[[x.layer for x in rec.nested].index(new)]
            parts.append('%s：区间套到了第%s层（%s），%s 对 %s 也是背驰段（L61 第7段：背驰段的背驰段）。' % (
                rec.label(), '一二三'[new], cp.layer_name, cp.c.ids(), cp.b.ids()))
        elif new == 0:
            parts.append('%s：c 里面的下一层不是背驰段了，背驰段只在中枢这一层。' % rec.label())
        else:
            parts.append('%s：哪一层都不是背驰段了。' % rec.label())
    done = {id(rec): new for rec, old, new in ev.settled if old is None}
    for rec in ev.closed:
        oc = done.pop(id(rec), None)
        if oc is not None:
            parts.append('%s 结束，结局：%s。' % (rec.label(), rec.outcome_text()))
        else:
            parts.append('%s 结束（中枢 #%d 之后出现了新的中枢，或价格回到了它的区间），结局待定。' % (
                rec.label(), rec.pivot.index))
    for rec, old, new in ev.settled:
        if old is not None and old is not new:
            parts.append('%s 的结局由「%s」变为：%s。' % (rec.label(), old.label, rec.outcome_text()))
        elif old is not None:
            parts.append('%s 的结局更新：%s。' % (rec.label(), rec.outcome_text()))
        elif id(rec) in done:
            parts.append('%s 的结局：%s。' % (rec.label(), rec.outcome_text()))
    return ''.join(p for p in parts if p)


def records_of(ev: DivergenceEvent) -> List[DivergenceRecord]:
    """这次更新涉及的记录：先是结束了、有了结局的，再是当下的。"""
    out = []
    for r in (list(ev.closed) + [x[0] for x in ev.settled] + list(ev.opened) + [x[0] for x in ev.changed] +
              [x[0] for x in ev.rekinded] + [x[0] for x in ev.nested]):
        if all(r is not o for o in out):
            out.append(r)
    return out


def event_for(ev: DivergenceEvent, rec: DivergenceRecord) -> DivergenceEvent:
    """只留下与某一条记录有关的变化（回放页面把一次更新拆成几步时用），说明重新生成。"""
    sub = DivergenceEvent(tuple(r for r in ev.opened if r is rec), tuple(x for x in ev.changed if x[0] is rec),
                          tuple(x for x in ev.rekinded if x[0] is rec), tuple(x for x in ev.nested if x[0] is rec),
                          tuple(r for r in ev.closed if r is rec), tuple(x for x in ev.settled if x[0] is rec))
    return sub._replace(text=_event_text(sub)) if sub.changes else sub


class DivergenceTracker(Stage):
    """当下的背驰：在笔、线段（以及其上的中枢、走势类型）变化之后调用 update。items = 全部 DivergenceRecord。

    macd：中枢层、线段层用的 MACD（默认 'auto' 周期）；inner_macd：笔层用的 MACD（K线图本身的周期）。
    leave：当下最后一个中枢的离开（Leave，没有为 None）。"""
    name = 'divergence'

    def __init__(self, config=None, macd=None, inner_macd=None, zero_ratio: Optional[float] = None):
        super().__init__(config)
        self.macd = macd
        self.inner_macd = inner_macd if inner_macd is not None else macd
        self.zero_ratio = zero_ratio if zero_ratio is not None else getattr(self.config, 'divergence_zero_ratio', 0.3)
        self.reset()

    def reset(self) -> None:
        super().reset()
        self.leave = None              # type: Optional[Leave]
        self._cur = None               # type: Optional[DivergenceRecord]
        self._unsettled = []           # type: List[DivergenceRecord]
        self.counts = Counter()

    @property
    def records(self) -> List[DivergenceRecord]:
        return self._items

    @property
    def current(self) -> Optional[DivergenceRecord]:
        return self._cur

    def update(self, segments: Sequence, strokes: Sequence, pivots: Sequence, units: Sequence = (),
               at: int = -1) -> DivergenceUpdate:
        lv = current_leave(segments, strokes, pivots, units, self.macd, self.inner_macd, self.zero_ratio)
        key = (lv.pivot, lv.c.start.raw_index, lv.direction) if lv is not None else None
        opened, changed, rekinded, nested, closed, settled = [], [], [], [], [], []
        cur = self._cur
        if cur is not None and cur.key != key:                  # 上一次离开结束了
            cur.closed_at = at
            closed.append(cur)
            self._cur = None
        if key is not None:
            rec = self._cur
            if rec is None:
                rec = next((r for r in self._unsettled if r.key == key), None)
                if rec is not None:                             # 结束之后又回来了（例如其后的中枢不成立了）
                    rec.closed_at, rec.outcome, rec.outcome_at = None, None, None
                    rec.reopened += 1
                    self.counts['reopened'] += 1
                else:
                    rec = DivergenceRecord(len(self._items), lv, at)
                    self._items.append(rec)
                    self._unsettled.append(rec)
                    opened.append(rec)
                self._cur = rec
            old, okind = rec.state, rec.kind
            oin = rec.history[-1][3] if rec.history else None
            rec.c, rec.last, rec.nested, rec.reason = lv.c, lv.comparison, lv.nested, lv.reason
            new, nkind = rec.state, rec.kind
            inner = lv.innermost
            if new is not None:
                rec.states_at.setdefault(new.value, at)
                rec.kinds.add((rec.last.kind.value, new.value))
            mark = (new.value if new else None, rec.kind.value if rec.kind else None,
                    (inner.layer if inner is not None else None))
            if not rec.history or rec.history[-1][1:] != mark:
                rec.history.append((at,) + mark)
            if rec not in opened:
                if old is not new:
                    changed.append((rec, old, new))
                if okind is not nkind:
                    rekinded.append((rec, okind, nkind))
                nin = inner.layer if inner is not None else None
                if nin != oin:
                    nested.append((rec, oin, nin))
        self.leave = lv
        for rec in list(self._unsettled):                       # 结局：随其后的中枢更新，确认后不再变
            if rec is self._cur:
                continue
            oc, depth, succ, final = self._outcome(rec, segments, pivots)
            if oc is not None and (oc is not rec.outcome or depth != rec.depth):
                if rec.outcome is None:
                    rec.outcome_at = at
                settled.append((rec, rec.outcome, oc))
                rec.outcome, rec.depth, rec.successor = oc, depth, succ
            if final:
                rec.final = True
                self._unsettled.remove(rec)
        ev = DivergenceEvent(tuple(opened), tuple(changed), tuple(rekinded), tuple(nested), tuple(closed),
                             tuple(settled))
        if ev.changes:
            ev = ev._replace(text=_event_text(ev))
        return DivergenceUpdate(ev, lv)

    def process(self, *args, **kwargs):
        raise NotImplementedError('背驰要逐根K线跟踪（当下性），请用 ChanAnalyzer 或逐次调用 update')

    @staticmethod
    def _outcome(rec: DivergenceRecord, segments: Sequence, pivots: Sequence):
        """(结局, depth, 其后的中枢, 是否不再变)。"""
        B, d, s = rec.pivot, rec.direction, rec.start.raw_index
        k = B.index
        if not (k < len(pivots) and pivots[k] is B):
            return DivOutcome.REVISED, None, None, True
        if B.end.raw_index > s:                                 # B 的震荡越过了这次离开的起点：价格回到了 B 的区间
            done = all(sg.is_confirmed for sg in segments[rec.first_seg:rec.first_seg + 2]) and \
                rec.first_seg + 2 <= len(segments)
            return DivOutcome.RETURNED, 'zone', None, done
        if k + 1 < len(pivots):
            Q = pivots[k + 1]
            ce = rec.c.end.raw_index                                  # 只看 c 的终点之后：这次离开之后的回头
            q = [m for m in Q.parts if m.start.raw_index >= ce] or Q.parts
            path = [sg for sg in segments[rec.first_seg:Q.stop] if sg.start.raw_index >= ce] or q
            qh, ql = max(m.high for m in q), min(m.low for m in q)
            if d > 0:                                                 # 向上离开：Q 整个在 B 的 GG 之上是延伸
                if ql > B.gg:
                    return DivOutcome.EXTENDED, None, Q, Q.is_confirmed
                if qh < B.dd:
                    return DivOutcome.REVERSED, 'through', Q, Q.is_confirmed
                back = min(m.low for m in path)                       # 回头最远到了哪里
                depth = 'through' if back < B.zd else ('zone' if back <= B.zg else 'gg')
            else:
                if qh < B.dd:
                    return DivOutcome.EXTENDED, None, Q, Q.is_confirmed
                if ql > B.gg:
                    return DivOutcome.REVERSED, 'through', Q, Q.is_confirmed
                back = max(m.high for m in path)
                depth = 'through' if back > B.zg else ('zone' if back >= B.zd else 'gg')
            return DivOutcome.EXPANDED, depth, Q, Q.is_confirmed
        if B.end.raw_index < s or not B.has_leave:
            return DivOutcome.REVISED, None, None, False
        return None, None, None, False

    def summary(self) -> dict:
        R = self._items
        comp = [r for r in R if r.comparable]
        return {
            'leaves': len(R), 'comparable': len(comp),
            'candidates': sum(1 for r in comp if r.was_candidate),
            'trend_candidates': sum(1 for r in comp if ('trend', 'candidate') in r.kinds),
            'outcomes': dict(Counter(r.outcome.value for r in R if r.outcome is not None)),
        }
