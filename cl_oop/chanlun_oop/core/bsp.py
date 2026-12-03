# -*- coding: utf-8 -*-
"""
Step 8：一、二、三类买卖点（L17、L20、L21、L24、L27、L53、L61、L79、L86、L101），每个点带确认时刻。

一、定义与落到结构上（中枢由线段构成，次级别走势就是线段，L63）
    第一类（B1 / S1）——"第一类买卖点，就是该级别的背驰点"（L53 第7段）；"第一类买点肯定是趋势背驰构成的"（L27 第8段）；
      "只有在下跌确立后的中枢下方才可能出现买点。这就是第一类买点"（L21 第5段）。落到 Step 7：中枢 B 的一次离开 c 在中枢
      这一层是趋势背驰的背驰段（DivKind.TREND、DivState.CANDIDATE），点位是 c 的终点（极值）。下跌里是买点，上涨里是卖点。
    第二类（B2 / S2）——"在第一类买点出现后第一次次级别回调制造的低点"（L17 第13段）；"第一类买点的次级别回抽结束后再次
      探底或回试的那个次级别走势的结束点"（L101 第5段）：转折之后第一段线段结束，下一段线段（回试）的终点。依据有两种：
        · 'b1'    前面是已成立的第一类买卖点；
        · 'small' 小级别转大级别（L53 第7段）：趋势已经离开了最后一个中枢 B（出现了 B 的第三类买卖点），却在没有本级别
                  第一类买卖点的情况下转折——"在这种情况下，没有该级别的第一类买卖点"，"高点一次级别向下后一次级别向上，
                  如果不创新高或盘整背驰，都构成第二类卖点"，这时"第二类买卖点就是最佳的"。
      回试不破转折点是一般情况（L101 第12段"第一、二、三买点，是依次向上"）。"第二类买点跌破第一类买点……这是完全可以的，
      这里一般都构成盘整背驰"（L101 第10段）：这次离开已经结束（其后出现了新的中枢）时，回试创新低要对 c 的最后一段线段
      构成盘整背驰（线段层的 assess_pair；L27 第2段"第三段往往都破点第一段的极限位置，从而形成盘整背驰"）。离开还没结束时
      创新低就是 c 在延伸，原来的点被跌破（第三节）。
      前面只是盘整背驰点、又不是趋势的，不记第二类：L21 第5段"一个上涨趋势确定后，不可能再有第一类与第二类买点"、"盘整的
      情况下，中枢下也不必然产生买点"；L101 第14段"只有在这回升的中阴状态下才有第一、二类买点"。
    第三类（B3 / S3）——"一个次级别走势类型向上离开缠中说禅走势中枢，然后以一个次级别走势类型回试，其低点不跌破ZG，则构成
      第三类买点"（L20 第9段）。就是 Step 5 的 ThirdPoint：离开后的第一次回试（L20 第10段"必须是第一次"），至少 5 段（L61 第9段）。
    盘整背驰点（PB / PS，不是三类买卖点之一）——中枢这一层按盘整背驰比较的背驰段（DivKind.RANGE、CANDIDATE）。L24 第10段给了
      它的操作（"先出来……如果回跌不重新跌回，就在次级别的第一类买点回补，刚好这反而构成该级别的第三类买点"），但"小级别的
      盘整背驰，意义都不太大"（L27 第2段），至少周线以上才"构成一种类似第一类买点的买点"（L27 第8段）；"在第二、三买卖点之间，
      都是中枢震荡，这时候，是不会有该级别的买卖点的"（L53 第8段）。所以单列、标明不是三类买卖点。

二、位置（L21 第3–7段）
    "所有买卖点都必然对应着与该级别最靠近的一个中枢的关系"（L21 第4段）。每个点记下它对应的中枢 pivot：第一类、盘整背驰点是
    被离开的中枢 B；第二类是转折之前的最后一个中枢 B；第三类是被离开的那个中枢。
    · 第二类相对 B 的位置（L21 第6段）：中枢之下（买点）"其后的力度就值得怀疑了，出现扩张性中枢的可能性极大"；中枢之中"出现
      中枢扩张与新生的机会对半"；中枢之上"中枢新生的机会就很大了"——回试不触及 B（低点 > ZG）就是二、三类买点合一（L21 第7段
      "一个次级别的走势凌厉地直接上破前面下跌的最后一个中枢，然后在其上产生一个次级别的回抽不触及该中枢"；L101 第8段"最强的
      情况……一般都对应V型反转"；L61 第9段"一旦出现二、三类买卖点同时出现的情况，往往后面的力度值得关注"）。
    · 第三类的序号 order：这个中枢在同向的中枢序列里是第几个（与前一个中枢是同向关系就接着数，L20 中心定理二）。L79 第14段
      "尽量只介入第一个中枢的第三类买点。因为第二个中枢以后，形成大级别中枢的概率将急促加大"；L86 第18段"第一个中枢的第三类
      买卖点，本质上就是最后一个合适的操作的机会"。
    · "第一类买点与第二类买点是前后出现的，不可能产生重合，而第一类与第三类买点，一个在中枢之下、一个在中枢之上，也不可能产生
      重合。只有第二类买点与第三类买点是可能产生重合的"（L21 第7段）——这里的点位天然如此。

三、当下：状态与确认时刻（BSStatus）
    每个点有四个时刻：点位所在的K线 point.raw_index、第一次出现 first_at、成立 ended_at、确认 confirmed_at（失效、撤销为
    closed_at）。回测只能用成立（或确认）之后的价格；点位本身要靠区间套（L61）或更低一级的图（Step 9）去抓。
    · 候选（candidate）：决定点位的那段线段还在走，点位随新的极值移动（moved 计数）——第一类：c 的最后一段（转折那一段）；
      第二类：回试那一段；第三类：回试（回抽）那一段（Step 5 的 candidate）。
    · 已成立（ended）：那段线段已结束（其后已有下一段），点位不再移动，但线段还可能被改动。
    · 已确认（confirmed）：那段线段已确认，点位以后不会因为划分的修改而变。
    · 失效（failed，reason 说明原因）：
        'denied'   第一类、盘整背驰点：力度超过比较段，背驰段不成立（L61 第5段）；第二类跌破转折点却没有盘整背驰（L101 第10段）；
        'broken'   成立以后被跌破（升破）：这次离开还没结束，c 继续延伸、创出新的极值——L43 第6段"小级别的延伸足以使得大级别
                   最终摆脱背驰"；以它为依据的第二类随之失效。盘整背驰点这样失效，正是"把盘整背驰转化为第三类买卖点"
                   （L27 答疑2、答疑11：下跌刚开始破位时的盘整背驰"转化为第三类卖点的几率就99%了"）；
        'returned' 第三类：回试（回抽）碰到了中枢区间，中枢继续延伸（L20 第9段的条件不满足）；
        'basis'    第二类：依据的一类点不再成立（例如背驰段的力度变了）。
      一个点成立过以后又变了位置，一律按失效（或撤销）处理、另起一个新点——成立时就可能已经按它操作了。
    · 撤销（revoked）：依据的中枢、背驰记录或线段被改动了（尾部暂定，L65 当下性）。

四、结局（outcome：点成立之后发生了什么；final 表示以后不会再变）
    · 第一类、盘整背驰点：Step 7 这次离开的结局——回到中枢 'returned'（L24 第13段"一旦出现背驰，其回跌，一定至少重新回到B段的
      中枢里"）；扩张 'expanded_gg' / 'expanded_zone' / 'expanded_through'（只碰到震荡区间是最弱的，L29 第5段）；延伸 'extended'
      （L43 第6段）；反向 'reversed'（L29 第9段）。
    · 第二类：L86 第21段"稳妥的第二类买点法"——其后下一段次级别上去，越过第一段上去的高点 H1 为 'beyond'（"如果破，就拿着，
      等待是否出现第三类买点"），没越过就结束为 'within'（"只要后面的走势，在下一个次级别不破第一个次级别上去的高点，就坚决卖掉"）。
    · 第三类：L21 第4段"中枢扩张导致一个更大级别的中枢，而中枢新生，就形成一个上涨的趋势，这就是第三类买点后必然出现的两种
      情况"；L20 第10段"第三类买卖点后，并不必然是趋势，也有进入更大级别盘整的可能"。看其后的中枢与它的关系（L20 中心定理二）：
      同向为新生 'new'，扩张 'expand'，反向 'reverse'。其后的中枢一般从回试那一段开始，它的 DD 就是回试的低点，所以回试跌进了
      震荡区间 [DD, GG]（只是没破 ZG）的三买，其后的中枢多半是扩张——L30 答疑7 问的正是这种情况，答"关键是中枢，而不是围绕中枢
      的瞬间波动"，三买照样成立。info['follow'] 另记 L79 第12段的出场判断（"买入后，一旦新的次级别向上不能新高或出现盘整背驰，
      坚决卖掉"）：回试之后下一段线段有没有越过离开段的极值。

五、增量
    BSPTracker 在 Step 7 更新之后调用（ChanAnalyzer 自动调用），只看当下的离开、还没定局的点所依据的离开、以及从第一个没有
    定局的中枢起的中枢；每次返回 BSPEvent（新出现、移动、状态变化、改类、结局）。逐根喂与批量喂结果相同，前缀一致（测试检查）。
"""
from collections import Counter
from enum import Enum
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .divergence import DivKind, DivOutcome, DivState, LAYER_LABEL, assess_pair, records_of, unit_name
from .pivot import PivotRelation
from .stage import Stage


def _num(x: float) -> str:
    return ('%.4f' % x).rstrip('0').rstrip('.')


def _m(x: float) -> str:
    return '%.4g' % x


# ============================================================================ 枚举
_SIDE = {'B1': 1, 'B2': 1, 'B3': 1, 'PB': 1, 'S1': -1, 'S2': -1, 'S3': -1, 'PS': -1}
_CLS = {'B1': 1, 'S1': 1, 'B2': 2, 'S2': 2, 'B3': 3, 'S3': 3, 'PB': 0, 'PS': 0}
_LABEL = {'B1': '第一类买点', 'S1': '第一类卖点', 'B2': '第二类买点', 'S2': '第二类卖点', 'B3': '第三类买点',
          'S3': '第三类卖点', 'PB': '盘整背驰买点', 'PS': '盘整背驰卖点'}
_SHORT = {'B1': '一买', 'S1': '一卖', 'B2': '二买', 'S2': '二卖', 'B3': '三买', 'S3': '三卖', 'PB': '盘买', 'PS': '盘卖'}


class BSKind(Enum):
    """买卖点的种类。cls：1、2、3 是三类买卖点（L21 第10段 完备性定理："市场必然产生赢利的买卖点，只有第一、二、三类"），
    0 是盘整背驰点（辅助，见模块说明第一节）。side：1 买点，-1 卖点。"""
    B1 = 'B1'
    S1 = 'S1'
    B2 = 'B2'
    S2 = 'S2'
    B3 = 'B3'
    S3 = 'S3'
    PB = 'PB'
    PS = 'PS'

    @property
    def side(self) -> int:
        return _SIDE[self.value]

    @property
    def cls(self) -> int:
        return _CLS[self.value]

    @property
    def label(self) -> str:
        return _LABEL[self.value]

    @property
    def short(self) -> str:
        return _SHORT[self.value]

    @staticmethod
    def of(cls: int, side: int) -> 'BSKind':
        name = {1: '%s1', 2: '%s2', 3: '%s3'}.get(cls)
        if name is None:
            return BSKind.PB if side > 0 else BSKind.PS
        return BSKind(name % ('B' if side > 0 else 'S'))


class BSStatus(Enum):
    CANDIDATE = 'candidate'    # 候选：决定点位的那段线段还在走
    ENDED = 'ended'            # 已成立：那段线段已结束
    CONFIRMED = 'confirmed'    # 已确认：那段线段已确认
    FAILED = 'failed'          # 失效
    REVOKED = 'revoked'        # 撤销

    @property
    def label(self) -> str:
        return {BSStatus.CANDIDATE: '候选', BSStatus.ENDED: '已成立', BSStatus.CONFIRMED: '已确认',
                BSStatus.FAILED: '失效', BSStatus.REVOKED: '撤销'}[self]

    @property
    def live(self) -> bool:
        return self in (BSStatus.CANDIDATE, BSStatus.ENDED, BSStatus.CONFIRMED)


CANDIDATE, ENDED, CONFIRMED, FAILED, REVOKED = (BSStatus.CANDIDATE, BSStatus.ENDED, BSStatus.CONFIRMED,
                                                BSStatus.FAILED, BSStatus.REVOKED)

OUTCOME_LABEL = {
    'returned': '回到中枢', 'expanded_gg': '扩张·只碰到震荡区间', 'expanded_zone': '扩张·回到中枢区间',
    'expanded_through': '扩张·穿过中枢', 'extended': '延伸', 'reversed': '反向',
    'beyond': '越过 H1', 'within': '没越过 H1',
    'new': '新生', 'expand': '扩张', 'reverse': '反向',
}

REASON_LABEL = {'denied': '力度超过比较段', 'broken': '被越过', 'returned': '回到中枢', 'basis': '依据失效',
                'revised': '结构改动'}

POSITION_LABEL = {
    1: {'third': '中枢之上（二三合一）', 'inside': '中枢之中', 'outside': '中枢之下', 'past': '跌破转折点'},
    -1: {'third': '中枢之下（二三合一）', 'inside': '中枢之中', 'outside': '中枢之上', 'past': '升破转折点'},
}


def _status_of(m) -> BSStatus:
    if getattr(m, 'is_open', False):
        return CANDIDATE
    return CONFIRMED if m.is_confirmed else ENDED


def _ext_point(m, side: int):
    """一段线段在买卖点方向上的极值点：买点取最低点，卖点取最高点（起点不是段内极值时以段内实际极值为准，L78 第16段）。"""
    p = getattr(m, 'low_point' if side > 0 else 'high_point', None)
    if p is not None:
        return p
    a, b = m.start, m.end
    return (a if a.price <= b.price else b) if side > 0 else (a if a.price >= b.price else b)


def _ext(m, side: int) -> float:
    return m.low if side > 0 else m.high


def _order(pivots: Sequence, k: int, rel: PivotRelation) -> int:
    """中枢 k 在同向（rel）的中枢序列里是第几个。"""
    n = 1
    while k > 0 and pivots[k].relation is rel:
        n += 1
        k -= 1
    return n


def _cmp_info(cp) -> Optional[dict]:
    if cp is None:
        return None
    return {'state': cp.state.value, 'weaker': list(cp.weaker), 'grade': cp.grade, 'b': [cp.b.first, cp.b.stop],
            'c': [cp.c.first, cp.c.stop], 'force': cp.force_text(), 'before': cp.before}


# ============================================================================ 买卖点
class BSPoint:
    """一个买卖点（实体：点位还在移动、状态变化时原地更新；成立过以后又变了位置，就失效并另起一个新点）。

    kind / pivot      种类（BSKind）、对应的中枢（L21 第4段：与该级别最靠近的一个中枢的关系）
    point / price     点位所在的转折点（分型：price / raw_index / time）
    status / reason   BSStatus；失效、撤销的原因（'denied' / 'broken' / 'returned' / 'basis' / 'revised'）
    seg               决定点位的那段线段的序号：第一类是 c 的最后一段，第二类是回试那一段，第三类是回试（回抽）那一段
    first_at / ended_at / confirmed_at / closed_at
                      第一次出现、成立、确认、失效（撤销）时处理到的原始K线（回测只能用这之后的价格）
    moved             候选时点位移动的次数；history：[(K线, 状态, 种类, 价格)]，有变化时记一行
    info              细节（给说明、图表用）：第一类的力度比较与区间套；第二类的依据、H1、位置；第三类的区间、序号、follow
    record / basis / third
                      依据：Step 7 的背驰记录（第一、二类）；第二类所依据的第一类买卖点（'b1'）；第三类的 ThirdPoint
    outcome / outcome_at / final
                      结局（见模块说明第四节）、第一次得出的K线、以后是否不再变"""
    __slots__ = ('index', 'kind', 'pivot', 'point', 'status', 'reason', 'seg', 'first_at', 'ended_at', 'confirmed_at',
                 'closed_at', 'moved', 'history', 'info', 'record', 'basis', 'third', 'outcome', 'outcome_at', 'final')

    def __init__(self, index: int, kind: BSKind, pivot, point, seg: int, at: int, record=None, basis=None, third=None):
        self.index = index
        self.kind = kind
        self.pivot = pivot
        self.point = point
        self.status = CANDIDATE
        self.reason = None             # type: Optional[str]
        self.seg = seg
        self.first_at = at
        self.ended_at = None           # type: Optional[int]
        self.confirmed_at = None       # type: Optional[int]
        self.closed_at = None          # type: Optional[int]
        self.moved = 0
        self.history = []              # type: List[tuple]
        self.info = {}                 # type: dict
        self.record = record
        self.basis = basis
        self.third = third
        self.outcome = None            # type: Optional[str]
        self.outcome_at = None         # type: Optional[int]
        self.final = False

    # ------------------------------------------------------------------ 便捷属性
    @property
    def price(self) -> float:
        return self.point.price

    @property
    def point_at(self) -> int:
        return self.point.raw_index

    @property
    def time(self):
        return self.point.time

    @property
    def side(self) -> int:
        return self.kind.side

    @property
    def is_live(self) -> bool:
        return self.status.live

    @property
    def was_ended(self) -> bool:
        """成立过（含已确认；之后失效的也算）。"""
        return self.ended_at is not None

    @property
    def lag(self) -> Optional[int]:
        """从点位到成立隔了多少根原始K线。"""
        return self.ended_at - self.point_at if self.ended_at is not None else None

    def name(self) -> str:
        return '%s #%d' % (self.kind.short, self.index)

    def label(self) -> str:
        return '%s #%d（%s）' % (self.kind.label, self.index, _num(self.price))

    # ------------------------------------------------------------------ 说明
    def explain(self) -> str:
        return _explain(self)

    def status_text(self) -> str:
        s = self.status.label
        if self.status in (FAILED, REVOKED):
            s += '：' + _reason_text(self)
        return s

    def outcome_text(self) -> str:
        return _outcome_text(self) if self.outcome is not None else '结局待定'

    def to_dict(self) -> dict:
        return {
            'index': self.index, 'kind': self.kind.value, 'side': self.side, 'cls': self.kind.cls,
            'pivot': self.pivot.index if self.pivot is not None else None,
            'raw_index': self.point_at, 'price': self.price, 'time': str(self.time),
            'status': self.status.value, 'reason': self.reason, 'seg': self.seg,
            'first_at': self.first_at, 'ended_at': self.ended_at, 'confirmed_at': self.confirmed_at,
            'closed_at': self.closed_at, 'moved': self.moved,
            'record': self.record.index if self.record is not None else None,
            'basis': self.basis.index if self.basis is not None else None,
            'outcome': self.outcome, 'outcome_at': self.outcome_at, 'final': self.final,
            'info': dict(self.info),
        }

    def __repr__(self) -> str:
        return 'BSP#%d[%s %s @%d %s%s]' % (self.index, self.kind.value, _num(self.price), self.point_at,
                                         self.status.value, (' ' + self.outcome) if self.outcome else '')


# ============================================================================ 说明文字
def _reason_text0(p: BSPoint) -> str:
    buy = p.side > 0
    r = p.reason
    if r == 'denied':
        if p.kind.cls == 2:
            return '回试%s了转折点，力度却不弱于前一段，不构成盘整背驰（L101 第10段"一般都构成盘整背驰"）' % (
                '跌破' if buy else '升破')
        return '力度超过了比较段，背驰段不成立（L61 第5段"一旦力度大于前者，那么就可以断定背驰段不成立"）'
    if r == 'broken':
        if p.kind.cls in (2, 3) and p.info.get('broken') == 'self':
            s = '回%s那一段成立以后又被改动（{U}的结束被推翻）、继续%s，原来的点被%s' % (
                '试' if buy else '抽', '向下' if buy else '向上', '跌破' if buy else '升破')
            if p.kind.cls == 3:
                s += '；只要仍不碰中枢，新的%s点另起一个第三类%s点' % ('低' if buy else '高', '买' if buy else '卖')
            return s
        if p.kind.cls == 2:
            return '依据的转折点被%s（这次离开还没结束，c 继续延伸），第二类%s点随之失效' % (
                '跌破' if buy else '升破', '买' if buy else '卖')
        s = '成立以后被%s：这次离开还没结束，c 继续%s（L43 第6段"小级别的延伸足以使得大级别最终摆脱背驰"）' % (
            '跌破' if buy else '升破', '创新低' if buy else '创新高')
        if p.kind.cls == 0:
            s += '；盘整背驰转化成了第三类%s点（L27 答疑11："盘整背驰一定要防止变成第三类买卖点"）' % ('卖' if buy else '买')
        return s
    if r == 'returned':
        return '回%s碰到了中枢区间 [ZD, ZG]，中枢继续延伸，第三类%s点不成立（L20 第9段）' % (
            '试' if buy else '抽', '买' if buy else '卖')
    if r == 'basis':
        return '依据的%s不再成立' % ('第一类买点' if buy else '第一类卖点')
    return '依据的中枢、背驰记录或{U}变了（尾部暂定，L65 当下性）'


def _outcome_text(p: BSPoint) -> str:
    oc, buy, B = p.outcome, p.side > 0, p.pivot
    if p.kind.cls in (0, 1):
        if oc == 'returned':
            return '回到中枢 #%d 的区间，中枢继续延伸（L24 第13段"一旦出现背驰，其回跌，一定至少重新回到B段的中枢里"）' % B.index
        if oc == 'extended':
            return '其后的中枢整个在中枢 #%d 的%s方：走势延伸，这次背驰被摆脱了（L43 第6段）' % (B.index, '下' if buy else '上')
        if oc == 'reversed':
            return '其后的中枢整个在中枢 #%d 的另一侧：反向（L29 第9段"该级别以上级别的反趋势"）' % B.index
        if oc == 'expanded_gg':
            return '扩张——回%s只碰到中枢 #%d 的震荡区间：最弱的回%s，最后一个中枢扩展（L29 第5段）' % (
                '升' if buy else '跌', B.index, '升' if buy else '跌')
        if oc == 'expanded_zone':
            return '扩张——回到了中枢 #%d 的区间 [ZD, ZG]（L24 第13段）' % B.index
        if oc == 'expanded_through':
            return '扩张——穿过了中枢 #%d：转折（L29 第9段：更大级别的盘整或反趋势）' % B.index
    if p.kind.cls == 2:
        h1 = p.info.get('h1')
        if oc == 'beyond':
            return '下一段次级别%s越过了第一段的%s H1 = %s：拿着，等待是否出现第三类%s点（L86 第21段）' % (
                '上去' if buy else '下来', '高点' if buy else '低点', _num(h1), '买' if buy else '卖')
        return '下一段次级别%s没越过第一段的%s H1 = %s：坚决%s（L86 第21段"在下一个次级别不破第一个次级别上去的高点，就坚决卖掉"）' % (
            '上去' if buy else '下来', '高点' if buy else '低点', _num(h1), '卖掉' if buy else '买回')
    if p.kind.cls == 3:
        if oc == 'new':
            return '其后的中枢整个在中枢 #%d 的震荡区间%s：中枢新生，%s趋势（L21 第4段、L20 中心定理二）' % (
                B.index, '之上' if buy else '之下', '上涨' if buy else '下跌')
        if oc == 'expand':
            return '其后的中枢与中枢 #%d 的震荡区间重叠：扩张，形成更大级别的中枢（L21 第4段、L20 中心定理二）' % B.index
        return '其后的中枢整个在中枢 #%d 的%s方：反向' % (B.index, '下' if buy else '上')
    return OUTCOME_LABEL.get(oc, oc)


def _explain0(p: BSPoint) -> str:
    k, info, B = p.kind, p.info, p.pivot
    buy = p.side > 0
    parts = []
    if k.cls in (0, 1):
        cf, cs = info.get('c', [0, 1])
        head = '%s：中枢 #%d [%s, %s] 向%s离开的 c（{U} #%d–#%d，%s → %s）创%s、力度弱于进入段 b（%s）' % (
            p.label(), B.index, _num(info.get('zd', B.zd)), _num(info.get('zg', B.zg)), '下' if buy else '上',
            cf, cs - 1, _num(info.get('c_start', 0.0)), _num(p.price), '新低' if buy else '新高', info.get('force', ''))
        parts.append(head)
        if k.cls == 1:
            parts.append('当下是%s趋势、c 包含中枢 #%d 的第三类%s点、B 期间黄白线回到 0 轴附近：趋势背驰（L37 第3–5段）。'
                         '第一类%s点就是该级别的背驰点（L53 第7段），"第一类买点肯定是趋势背驰构成的"（L27 第8段%s）；%s' % (
                             '下跌' if buy else '上涨', B.index, '卖' if buy else '买', '买' if buy else '卖',
                             '' if buy else '，卖点反之',
                             '"只有在下跌确立后的中枢下方才可能出现买点"（L21 第5段）' if buy else
                             '只有在上涨确立后的中枢上方才可能出现第一类卖点（L21 第5段的对称，"卖点的情况反之亦然"）'))
        else:
            parts.append('%s：按盘整背驰比较（L24 第9段）。不是三类买卖点之一——"小级别的盘整背驰，意义都不太大"'
                         '（L27 第2段），周线以上才是类第一类买点（L27 第8段）；其后回%s不回中枢就构成第三类%s点'
                         '（L24 第10段）' % (info.get('why', '不满足趋势背驰的条件'), '升' if buy else '跌',
                                          '卖' if buy else '买'))
        lays = info.get('layers') or []
        inner = [x for x in lays if x > 0]
        if inner:
            parts.append('区间套：%s也是背驰段（L61 第7段"背驰段的背驰段"）' % '、'.join(LAYER_LABEL[x] + '层' for x in inner))
    elif k.cls == 2:
        basis = info.get('basis')
        bp = info.get('basis_price')
        if basis == 'b1':
            parts.append('%s：%s #%d（%s）之后第一段次级别%s（{U} #%d，到 %s）结束，再次回%s的那段次级别走势（{U} #%d）'
                         '的终点（L17 第13段、L101 第5段）；"任何级别的第二类买卖点都由次级别相应走势的第一类买点构成"'
                         '（L17 第15段）' % (
                             p.label(), '第一类买点' if buy else '第一类卖点', info.get('basis_index', -1), _num(bp),
                             '上涨' if buy else '下跌', info.get('rebound', -1), _num(info.get('h1', 0.0)),
                             '试' if buy else '抽', info.get('pullback', -1)))
        else:
            parts.append('%s：%s趋势在 %s 转折，但没有本级别的第一类%s点（%s）——小级别转大级别；其后一段次级别%s、'
                         '一段次级别回%s，不创%s，构成第二类%s点，这时它就是最佳的%s点（L53 第7段）' % (
                             p.label(), '下跌' if buy else '上涨', _num(bp), '买' if buy else '卖',
                             info.get('why', '力度没有弱于进入段'), '上涨' if buy else '下跌', '试' if buy else '抽',
                             '新低' if buy else '新高', '买' if buy else '卖', '买' if buy else '卖'))
        if info.get('third_rebound'):
            parts.append('转折后第一段次级别%s的终点恰好是中枢 #%d 的第三类%s点——L86 第19段："这个%s点，几乎没有任何的操作意义，'
                         '反而是要考虑下来的那个第二类买点"' % ('上去' if buy else '下来', B.index, '卖' if buy else '买',
                                                      '卖' if buy else '买'))
        pos = info.get('position')
        if pos == 'third':
            parts.append('回%s不触及中枢 #%d（%s %s %s %s）：二、三类%s点合一，最强，一般对应 V 型反转（L21 第7段、L101 第8段）' % (
                '试' if buy else '抽', B.index, '低点' if buy else '高点', _num(p.price), '>' if buy else '<',
                ('ZG ' if buy else 'ZD ') + _num(info.get('zg') if buy else info.get('zd')), '买' if buy else '卖'))
        elif pos == 'inside':
            parts.append('在中枢 #%d 的区间里：中枢扩张与新生的机会对半（L21 第6段）' % B.index)
        elif pos == 'outside':
            parts.append('在中枢 #%d %s：其后的力度值得怀疑，出现扩张性中枢的可能性极大（L21 第6段）' % (
                B.index, '之下' if buy else '之上'))
        elif pos == 'past':
            cm = info.get('cmp') or {}
            parts.append('%s了转折点 %s：最弱的情况，构成盘整背驰（L101 第10段；{U} #%d 对{U} #%d：%s）' % (
                '跌破' if buy else '升破', _num(bp), info.get('pullback', -1), info.get('pullback', -1) - 2,
                cm.get('force', '')))
    else:
        order = info.get('order', 1)
        parts.append('%s：中枢 #%d [%s, %s] 向%s离开后，第一次次级别回%s的%s点 %s %s %s %s（L20 第9段；L20 第10段"必须是第一次"）' % (
            p.label(), B.index, _num(info.get('zd', B.zd)), _num(info.get('zg', B.zg)), '上' if buy else '下',
            '试' if buy else '抽', '低' if buy else '高', _num(p.price), '>' if buy else '<', 'ZG' if buy else 'ZD',
            _num(info.get('bound', 0.0))))
        if order == 1:
            parts.append('第一个中枢的第三类%s点：最有价值（L79 第14段、L86 第18段）' % ('买' if buy else '卖'))
        else:
            parts.append('同向的第 %d 个中枢：第二个中枢以后，形成大级别中枢的概率将急促加大（L79 第14段）' % order)
        if not info.get('beyond', True):
            parts.append('回%s进了震荡区间 [DD, GG]，只是没破 %s：其后多半扩张，但"关键是中枢，而不是围绕中枢的瞬间波动"'
                         '（L30 答疑7）' % ('试' if buy else '抽', 'ZG' if buy else 'ZD'))
        fo = info.get('follow')
        if fo is not None:
            parts.append('回%s之后下一段{U}%s离开段的%s %s（L79 第12段"一旦新的次级别向上不能新高……坚决卖掉"）' % (
                '试' if buy else '抽', '越过了' if fo == 'beyond' else '没越过', '高点' if buy else '低点',
                _num(info.get('leave_ext', 0.0))))
    s = '；'.join(parts) + '。'
    s += '状态：%s' % p.status_text()
    times = ['点位在K线 #%d' % p.point_at, '出现于 #%d' % p.first_at]
    if p.ended_at is not None:
        times.append('成立于 #%d' % p.ended_at)
    if p.confirmed_at is not None:
        times.append('确认于 #%d' % p.confirmed_at)
    if p.closed_at is not None:
        times.append('%s于 #%d' % (p.status.label, p.closed_at))
    s += '（%s）' % '，'.join(times)
    if p.outcome is not None:
        s += '。结局%s：%s' % ('' if p.final else '（暂定）', p.outcome_text())
    return s + '。'


# ============================================================================ 事件
class BSPEvent(NamedTuple):
    """一次更新之后买卖点的变化。added 新出现的点；moved (点, 原价格)：候选的点位随新的极值移动；
    changed (点, 旧状态, 新状态)：成立、确认、失效、撤销；rekinded (点, 旧种类, 新种类)：例如盘整背驰点因为 c 包含了第三类
    买卖点而改为第一类；settled (点, 旧结局, 新结局)：结局第一次得出（旧结局为 None）或变了。"""
    added: Tuple[BSPoint, ...] = ()
    moved: Tuple[Tuple[BSPoint, float], ...] = ()
    changed: Tuple[Tuple[BSPoint, BSStatus, BSStatus], ...] = ()
    rekinded: Tuple[Tuple[BSPoint, BSKind, BSKind], ...] = ()
    settled: Tuple[Tuple[BSPoint, Optional[str], str], ...] = ()
    text: str = ''

    @property
    def changes(self) -> bool:
        return bool(self.added or self.moved or self.changed or self.rekinded or self.settled)

    def explain(self) -> str:
        return self.text

    def points(self) -> List[BSPoint]:
        """这次更新涉及的点（按出现的先后，不重复）。"""
        out = []
        for p in (list(self.added) + [x[0] for x in self.changed] + [x[0] for x in self.rekinded] +
                  [x[0] for x in self.moved] + [x[0] for x in self.settled]):
            if all(p is not o for o in out):
                out.append(p)
        return out


class BSPUpdate(NamedTuple):
    event: BSPEvent


def _status_line0(p: BSPoint, old: BSStatus, new: BSStatus) -> str:
    buy = p.side > 0
    if new is ENDED:
        what = {1: 'c 的最后一段', 0: 'c 的最后一段', 2: '回%s那一段' % ('试' if buy else '抽'),
                3: '回%s那一段' % ('试' if buy else '抽')}[p.kind.cls]
        return '%s成立：%s（{U} #%d）已结束，点位 %s 不再移动。' % (p.label(), what, p.seg, _num(p.price))
    if new is CONFIRMED:
        return '%s已确认：{U} #%d 已确认，点位以后不会再变。' % (p.label(), p.seg)
    if new is CANDIDATE:
        return '%s又回到候选：{U} #%d 被改动，还在走。' % (p.label(), p.seg)
    if new is FAILED:
        return '%s失效：%s。' % (p.label(), _reason_text(p))
    return '%s撤销：%s。' % (p.label(), _reason_text(p))


def _added_line0(p: BSPoint) -> str:
    k, buy, info = p.kind, p.side > 0, p.info
    st = p.status.label
    if k.cls in (0, 1):
        cf, cs = info.get('c', [0, 1])
        s = '出现%s（%s）：中枢 #%d 向%s离开的 c（{U} #%d–#%d）创%s %s、力度弱于 b——%s' % (
            p.label(), st, p.pivot.index, '下' if buy else '上', cf, cs - 1, '新低' if buy else '新高',
            _num(p.price), '趋势背驰，该级别的背驰点（L53 第7段、L27 第8段）' if k.cls == 1 else
            '按盘整背驰比较：%s；不是三类买卖点之一（L27 第2段、L53 第8段）' % info.get('why', ''))
    elif k.cls == 2:
        if info.get('basis') == 'b1':
            s = '出现%s（%s）：%s #%d 之后第一段次级别%s结束，再次回%s的那段{U}（#%d）的终点（L17 第13段、L101 第5段）' % (
                p.label(), st, '一买' if buy else '一卖', info.get('basis_index', -1), '上涨' if buy else '下跌',
                '试' if buy else '抽', p.seg)
        else:
            s = '出现%s（%s）：%s趋势在 %s 转折、没有本级别的第一类%s点（小级别转大级别），一段次级别%s、一段次级别回%s'
            s = s % (p.label(), st, '下跌' if buy else '上涨', _num(info.get('basis_price', 0.0)), '买' if buy else '卖',
                     '上涨' if buy else '下跌', '试' if buy else '抽') + '（L53 第7段）'
        s += '，位置：%s' % POSITION_LABEL[p.side].get(info.get('position'), '')
    else:
        s = '出现%s（%s）：中枢 #%d 向%s离开后第一次回%s，%s %s %s %s %s（L20 第9段）；同向的第 %d 个中枢' % (
            p.label(), st, p.pivot.index, '上' if buy else '下', '试' if buy else '抽', '低点' if buy else '高点',
            _num(p.price), '>' if buy else '<', 'ZG' if buy else 'ZD', _num(info.get('bound', 0.0)), info.get('order', 1))
        if info.get('order', 1) == 1:
            s += '（L79 第14段：尽量只介入第一个中枢的第三类买点）'
    return s + '。'


def _unit(p) -> str:
    """点位所在那一级的次级别走势叫什么：线段构成的中枢是'线段'，单图递归往上（Step 9）是'走势'。"""
    return '走势' if getattr(p.pivot, 'source', 'segment') == 'move' else '线段'


def _u(p, s: str) -> str:
    return s.replace('{U}', _unit(p))


def _reason_text(p) -> str:
    return _u(p, _reason_text0(p))


def _explain(p) -> str:
    return _u(p, _explain0(p))


def _status_line(p, old, new) -> str:
    return _u(p, _status_line0(p, old, new))


def _added_line(p) -> str:
    return _u(p, _added_line0(p))


def _event_text(ev: BSPEvent) -> str:
    parts = []
    added = set(id(p) for p in ev.added)
    for p in ev.added:
        parts.append(_added_line(p))
    for p, old, new in ev.changed:
        if id(p) in added and new.live:
            continue
        parts.append(_status_line(p, old, new))
    for p, old, new in ev.rekinded:
        why = ('c 包含了中枢 #%d 的第三类%s点、黄白线回到 0 轴附近，按趋势背驰比较（L37 第4段）' % (
            p.pivot.index, '卖' if p.side > 0 else '买')) if new.cls == 1 else (p.info.get('why') or '不再满足趋势背驰的条件')
        parts.append('%s 由%s改为%s：%s。' % (p.name(), old.label, new.label, why))
    for p, old in ev.moved:
        parts.append(_u(p, '%s 的点位由 %s 移到 %s（{U} #%d 还在走）。' % (p.name(), _num(old), _num(p.price), p.seg)))
    for p, old, new in ev.settled:
        if old is None:
            parts.append('%s的结局%s：%s。' % (p.label(), '' if p.final else '（暂定）', p.outcome_text()))
        else:
            parts.append('%s的结局由「%s」变为：%s。' % (p.label(), OUTCOME_LABEL.get(old, old), p.outcome_text()))
    return ''.join(parts)


def event_for(ev: BSPEvent, p: BSPoint) -> BSPEvent:
    """只留下与某一个点有关的变化（回放页面把一次更新拆成几步时用），说明重新生成。"""
    sub = BSPEvent(tuple(x for x in ev.added if x is p), tuple(x for x in ev.moved if x[0] is p),
                   tuple(x for x in ev.changed if x[0] is p), tuple(x for x in ev.rekinded if x[0] is p),
                   tuple(x for x in ev.settled if x[0] is p))
    return sub._replace(text=_event_text(sub)) if sub.changes else sub


# ============================================================================ 跟踪器
class _Changes:
    __slots__ = ('added', 'moved', 'changed', 'rekinded', 'settled')

    def __init__(self):
        self.added, self.moved, self.changed, self.rekinded, self.settled = [], [], [], [], []

    def event(self) -> BSPEvent:
        ev = BSPEvent(tuple(self.added), tuple(self.moved), tuple(self.changed), tuple(self.rekinded),
                      tuple(self.settled))
        return ev._replace(text=_event_text(ev)) if ev.changes else ev


def _why_range(cp) -> str:
    """第 0 层按盘整背驰比较的原因（简短）。"""
    if cp.upgraded:
        return '中枢已有 9 段，是高一级的中枢（L33 第2段）'
    if not cp.trend:
        return '当下不是以这个中枢结尾的趋势——没有趋势，没有背驰（L37 第3段）'
    if not cp.third:
        return 'c 还没包含这个中枢的第三类买卖点，是它的小级别波动（L37 第4段）'
    if not cp.zero_ok:
        return '中枢期间黄白线没有回到 0 轴附近（L33 答疑19）'
    return '不满足趋势背驰的条件'


def _why_small(cp) -> str:
    """小级别转大级别：中枢这一层为什么没有第一类买卖点。"""
    if cp is None:
        return '没有可比的进入段'
    if cp.state is DivState.DENIED:
        return 'c 的力度不弱于进入段 b，背驰段不成立'
    if cp.state is DivState.WATCH:
        return 'c 没有创出新的极值'
    if cp.kind is DivKind.RANGE:
        return '只是盘整背驰——' + _why_range(cp)
    return '没有本级别的背驰'


class BSPTracker(Stage):
    """三类买卖点（以及盘整背驰点）的当下跟踪。在 Step 7 之后调用 update；items = 全部 BSPoint（按出现的先后）。

    macd：线段层的 MACD（第二类跌破转折点时比较盘整背驰用，与 Step 7 的线段层相同，默认取背驰跟踪器的 macd）。"""
    name = 'bsp'

    def __init__(self, config=None, macd=None):
        super().__init__(config)
        self.macd = macd
        self._own_macd = macd is not None
        self.reset()

    def reset(self) -> None:
        super().reset()
        self._t1 = {}          # type: Dict[object, BSPoint]   离开记录 → 还没定局的第一类（盘整背驰）点
        self._t2 = {}          # type: Dict[object, BSPoint]   离开记录 → 还没定局的第二类点
        self._t3 = {}          # type: Dict[object, BSPoint]   中枢 → 还没定局的第三类点
        self._watch = []       # 还要看的离开记录
        self._pk = 0           # 序号小于它的中枢都已确认、第三类买卖点都已定局
        self._at = -1
        self.counts = Counter()

    @property
    def points(self) -> List[BSPoint]:
        return self._items

    @property
    def live(self) -> List[BSPoint]:
        """当下有效的点（候选、已成立、已确认）。"""
        return [p for p in self._items if p.is_live]

    def of_kind(self, *kinds) -> List[BSPoint]:
        ks = set(BSKind(k) if isinstance(k, str) else k for k in kinds)
        return [p for p in self._items if p.kind in ks]

    # ------------------------------------------------------------------ 主流程
    def update(self, segments: Sequence, pivots: Sequence, divergence=None, event=None, at: int = -1) -> BSPUpdate:
        """segments / pivots：当下的线段与中枢；divergence：DivergenceTracker（取当下的离开记录）；
        event：这次 Step 7 的 DivergenceEvent（刚结束、刚有结局的记录也要看）。"""
        self._at = at
        if not self._own_macd and divergence is not None:
            self.macd = divergence.macd                     # 与 Step 7 的线段层同一个 MACD（分析器可能在第一根K线时换掉它）
        ch = _Changes()
        recs = []
        cur = divergence.current if divergence is not None else None
        cands = ([cur] if cur is not None else []) + list(self._watch) + (records_of(event) if event is not None else [])
        for r in cands:
            if all(r is not x for x in recs):
                recs.append(r)
        for r in recs:
            self._record(r, segments, pivots, ch)
        self._thirds(segments, pivots, ch)
        return BSPUpdate(ch.event())

    def process(self, *args, **kwargs):
        raise NotImplementedError('买卖点要逐根K线跟踪（当下性），请用 ChanAnalyzer 或逐次调用 update')

    # ------------------------------------------------------------------ 基本操作
    def _new(self, kind: BSKind, pivot, point, seg: int, ch: _Changes, **kw) -> BSPoint:
        p = BSPoint(len(self._items), kind, pivot, point, seg, self._at, **kw)
        self._items.append(p)
        ch.added.append(p)
        self.counts['added'] += 1
        return p

    def _hist(self, p: BSPoint) -> None:
        row = (self._at, p.status.value, p.kind.value, p.price)
        if not p.history or p.history[-1][1:] != row[1:]:
            p.history.append(row)

    def _set_status(self, p: BSPoint, st: BSStatus, ch: _Changes) -> None:
        old = p.status
        if st is not old:
            p.status = st
            if st in (ENDED, CONFIRMED) and p.ended_at is None:
                p.ended_at = self._at
            if st is CONFIRMED and p.confirmed_at is None:
                p.confirmed_at = self._at
            ch.changed.append((p, old, st))
        self._hist(p)

    def _close(self, p: BSPoint, st: BSStatus, reason: str, ch: _Changes) -> None:
        old = p.status
        if old.live:
            p.status, p.reason, p.closed_at = st, reason, self._at
            ch.changed.append((p, old, st))
            self.counts[reason] += 1
            self._hist(p)
        for d in (self._t1, self._t2, self._t3):
            for key in [k for k, v in d.items() if v is p]:
                del d[key]

    def _move(self, p: BSPoint, point, ch: _Changes) -> None:
        old = p.price
        p.point = point
        p.moved += 1
        ch.moved.append((p, old))
        self._hist(p)

    def _settle(self, p: BSPoint, oc: Optional[str], final: bool, ch: _Changes) -> None:
        if oc is None:
            return
        if oc != p.outcome:
            if p.outcome is None:
                p.outcome_at = self._at
            ch.settled.append((p, p.outcome, oc))
            p.outcome = oc
        p.final = bool(final)

    def _relocate(self, p: BSPoint, point, d: int, ch: _Changes) -> Optional[BSPoint]:
        """点位变了：候选时原地移动；成立过的，往 d 方向越过了原来的点就是被越过（失效），否则撤销。返回仍然有效的点。"""
        if p.point.raw_index == point.raw_index and p.point.price == point.price:
            p.point = point
            return p
        if p.ended_at is None:
            self._move(p, point, ch)
            return p
        broken = (point.price - p.price) * d > 0
        if broken and p.kind.cls in (2, 3):
            p.info['broken'] = 'self'                       # 回试那一段成立以后又被改动、继续延伸（不是依据被越过）
        self._close(p, FAILED if broken else REVOKED, 'broken' if broken else 'revised', ch)
        return None

    def _watch_add(self, r) -> None:
        if all(r is not x for x in self._watch):
            self._watch.append(r)

    def _watch_drop(self, r) -> None:
        self._watch = [x for x in self._watch if x is not r]

    @staticmethod
    def _settled(p: Optional[BSPoint], r) -> bool:
        """这个点以后不会再变：失效、撤销，或已确认且结局不再变（依据的离开也已定局）。"""
        if p is None or not p.is_live:
            return True
        return p.status is CONFIRMED and p.final and (r is None or r.final or r.outcome is DivOutcome.REVISED)

    # ------------------------------------------------------------------ 第一类、盘整背驰点、第二类
    def _record(self, r, segments: Sequence, pivots: Sequence, ch: _Changes) -> None:
        d = r.direction                 # c 的方向；买卖点的方向是 -d
        side = -d
        B = r.pivot
        p1, p2 = self._t1.get(r), self._t2.get(r)
        alive = B.index < len(pivots) and pivots[B.index] is B
        if r.outcome is DivOutcome.REVISED or not alive:
            for p in (p1, p2):
                if p is not None:
                    self._close(p, REVOKED, 'revised', ch)
            self._watch_drop(r)
            return
        c, cp = r.c, r.last
        ek = c.stop                                         # c 的终点是第 ek 个端点；转折那一段是线段 ek-1
        turn = segments[ek - 1] if 0 < ek <= len(segments) else None
        stale = turn is None or turn.end.raw_index != c.end.raw_index
        # ---------------------------------------------------------------- 第一类、盘整背驰点
        want = cp is not None and cp.state is DivState.CANDIDATE and not stale
        if p1 is not None:
            q = self._relocate(p1, c.end, d, ch)
            if q is not None and not want:
                if cp is not None and cp.state is DivState.DENIED:
                    self._close(q, FAILED, 'denied', ch)
                else:
                    self._close(q, REVOKED, 'revised', ch)
                q = None
            p1 = q
        if want:
            kind = BSKind.of(1 if cp.kind is DivKind.TREND else 0, side)
            if p1 is None:
                p1 = self._new(kind, B, c.end, ek - 1, ch, record=r)
                self._t1[r] = p1
            elif p1.kind is not kind:
                ch.rekinded.append((p1, p1.kind, kind))
                p1.kind = kind
            p1.seg = ek - 1
            p1.info = {
                'div_kind': cp.kind.value, 'grade': cp.grade, 'weaker': list(cp.weaker), 'force': cp.force_text(),
                'trend': cp.trend, 'third': cp.third, 'zero_ok': cp.zero_ok, 'upgraded': cp.upgraded,
                'layers': [0] + [x.layer for x in r.nested if x.is_candidate],
                'b': [cp.b.first, cp.b.stop], 'c': [c.first, c.stop], 'c_start': c.start.price, 'before': cp.before,
                'zg': B.zg, 'zd': B.zd, 'gg': B.gg, 'dd': B.dd,
                'why': _why_range(cp) if cp.kind is not DivKind.TREND else '',
            }
            self._set_status(p1, _status_of(turn), ch)
            self._watch_add(r)
        if p1 is not None and r.outcome is not None and p1.status is not CANDIDATE:
            oc = r.outcome.value
            if r.outcome is DivOutcome.EXPANDED:
                oc = 'expanded_%s' % (r.depth or 'zone')
            self._settle(p1, oc, r.final, ch)
        # ---------------------------------------------------------------- 第二类
        basis = None
        if not stale and ek < len(segments):              # c 已经转折：转折那一段之后已有下一段
            if p1 is not None and p1.kind.cls == 1 and p1.status is not CANDIDATE:
                basis = 'b1'
            else:
                t = B.third
                if cp is not None and cp.trend and t is not None and t.kind == d and not t.is_candidate:
                    basis = 'small'                         # 小级别转大级别（L53 第7段）
        bkey = c.end.raw_index if basis is not None else None
        if p2 is not None and p2.info.get('basis_at') != bkey:
            moved = not stale and c.end.raw_index != p2.info['basis_at']
            if moved and (c.end.price - p2.info['basis_price']) * d > 0:
                self._close(p2, FAILED, 'broken', ch)       # c 延伸：转折点被越过
            elif not stale and not moved and p2.basis is not None and p2.basis.status is FAILED:
                self._close(p2, FAILED, 'basis', ch)        # 转折点没变，但那个第一类买卖点失效了（例如力度变了）
            else:
                self._close(p2, REVOKED, 'revised', ch)     # 依据的结构变了（中枢、走势类型、线段被改动）
            p2 = None
        b2_open = False
        if basis is not None:
            b2_open = True
            self._watch_add(r)
            if ek + 1 < len(segments):
                m1, m2 = segments[ek], segments[ek + 1]     # 转折后第一段（离开转折点）、回试那一段
                ext = _ext(m2, side)
                past = (ext - c.end.price) * d > 0          # 越过了转折点（买点：跌破一买）
                cmp2, ok = None, True
                if past:
                    if r.is_open:
                        ok = False                          # 离开还没结束：其实是 c 在延伸（Step 7 已经延伸，这里只是保险）
                    else:
                        cmp2 = assess_pair(segments, ek + 1, d, self.macd, 1, unit_name(segments), ek - 1)
                        ok = cmp2 is not None and cmp2.state is DivState.CANDIDATE
                if not ok:
                    if p2 is not None:
                        self._close(p2, FAILED, 'denied', ch)
                        p2 = None
                else:
                    pt = _ext_point(m2, side)
                    if p2 is not None:
                        p2 = self._relocate(p2, pt, d, ch)
                    if p2 is None:
                        p2 = self._new(BSKind.of(2, side), B, pt, ek + 1, ch, record=r,
                                       basis=p1 if basis == 'b1' else None)
                        self._t2[r] = p2
                    p2.basis = p1 if basis == 'b1' else None
                    h1 = m1.high if side > 0 else m1.low
                    if past:
                        pos = 'past'
                    elif (ext - (B.zg if side > 0 else B.zd)) * side > 0:
                        pos = 'third'
                    elif B.zd <= ext <= B.zg:
                        pos = 'inside'
                    else:
                        pos = 'outside'
                    p2.info = {
                        'basis': basis, 'basis_at': c.end.raw_index, 'basis_price': c.end.price,
                        'basis_index': p1.index if basis == 'b1' else None, 'h1': h1, 'rebound': ek,
                        'pullback': ek + 1, 'position': pos, 'zg': B.zg, 'zd': B.zd, 'gg': B.gg, 'dd': B.dd,
                        'cmp': _cmp_info(cmp2),
                        'why': _why_small(cp) if basis == 'small' else '',
                        'third_rebound': B.third is not None and B.back == ek,   # 转折后第一段就是 B 的回抽（L86 第19段）
                    }
                    self._set_status(p2, _status_of(m2), ch)
                if p2 is not None and p2.status is not CANDIDATE and ek + 2 < len(segments):
                    m3 = segments[ek + 2]                   # L86 第21段：下一个次级别上去，破不破第一个次级别上去的高点
                    h1 = p2.info['h1']
                    e3 = m3.high if side > 0 else m3.low
                    oc = 'beyond' if (e3 - h1) * side > 0 else ('within' if not getattr(m3, 'is_open', False) else None)
                    self._settle(p2, oc, oc is not None and m3.is_confirmed, ch)
                b2_open = not (ek + 1 < len(segments) and segments[ek + 1].is_confirmed and p2 is None)
        # ---------------------------------------------------------------- 还要不要看这次离开
        if not r.is_open and (r.final or r.outcome is DivOutcome.REVISED) and self._settled(p1, r) and \
                self._settled(p2, r) and (basis is None or p2 is not None or not b2_open):
            self._t1.pop(r, None)
            self._t2.pop(r, None)
            self._watch_drop(r)

    # ------------------------------------------------------------------ 第三类
    def _thirds(self, segments: Sequence, pivots: Sequence, ch: _Changes) -> None:
        for P, bp in list(self._t3.items()):                 # 依据的中枢不在了：撤销
            if not (P.index < len(pivots) and pivots[P.index] is P):
                self._close(bp, REVOKED, 'revised', ch)
        k0 = min([self._pk] + [P.index for P in self._t3])
        k0 = min(k0, len(pivots))
        for k in range(k0, len(pivots)):
            P = pivots[k]
            t = P.third
            bp = self._t3.get(P)
            bk = P.back_move.start.raw_index if (t is not None and P.back_move is not None) else None
            if bp is not None and bk != bp.info.get('back_at'):
                ret = any(m.start.raw_index == bp.info.get('back_at') for m in P.parts)
                self._close(bp, FAILED if ret else REVOKED, 'returned' if ret else 'revised', ch)
                bp = None
            if bk is not None:
                kind = BSKind.of(3, t.kind)
                st = {'candidate': CANDIDATE, 'ended': ENDED, 'confirmed': CONFIRMED}[t.status]
                if bp is not None:
                    bp = self._relocate(bp, t.point, -t.kind, ch)
                if bp is None:
                    bp = self._new(kind, P, t.point, P.back, ch, third=t)
                    self._t3[P] = bp
                bp.third = t
                bp.seg = P.back
                buy = t.kind > 0
                lv = P.leave
                info = {
                    'back_at': bk, 'back': P.back, 'zg': P.zg, 'zd': P.zd, 'gg': P.gg, 'dd': P.dd, 'bound': t.bound,
                    'order': _order(pivots, k, PivotRelation.UP if buy else PivotRelation.DOWN),
                    'beyond': (t.price > P.gg) if buy else (t.price < P.dd), 'upgraded': P.upgraded,
                    'leave_ext': (lv.high if buy else lv.low) if lv is not None else None,
                    'follow': bp.info.get('follow'), 'follow_final': bp.info.get('follow_final', False),
                }
                bp.info = info
                self._set_status(bp, st, ch)
                if bp.status is not CANDIDATE:
                    j = P.back + 1                          # L79 第12段：回试之后的下一段次级别能不能越过离开段的极值
                    if j < len(segments) and info['leave_ext'] is not None:
                        m = segments[j]
                        e = m.high if buy else m.low
                        fo = 'beyond' if (e - info['leave_ext']) * t.kind > 0 else (
                            'within' if not getattr(m, 'is_open', False) else None)
                        info['follow'], info['follow_final'] = fo, fo is not None and m.is_confirmed
                    if k + 1 < len(pivots):                 # 结局：其后的中枢与它的关系（L20 中心定理二）
                        Q = pivots[k + 1]
                        rel = Q.relation
                        if rel is (PivotRelation.UP if buy else PivotRelation.DOWN):
                            oc = 'new'
                        elif rel is PivotRelation.EXPAND:
                            oc = 'expand'
                        else:
                            oc = 'reverse'
                        self._settle(bp, oc, Q.is_confirmed, ch)
            if bp is not None and self._settled(bp, None):
                del self._t3[P]
        k = min(self._pk, len(pivots))
        while k < len(pivots) and pivots[k].is_confirmed and pivots[k] not in self._t3:
            k += 1
        self._pk = k

    # ------------------------------------------------------------------ 统计
    def summary(self) -> dict:
        P = self._items
        ended = [p for p in P if p.was_ended]
        return {
            'points': len(P), 'live': sum(1 for p in P if p.is_live),
            'ended': dict(Counter(p.kind.value for p in ended)),
            'failed': dict(Counter(p.kind.value for p in P if p.status is FAILED)),
            'outcomes': dict(Counter('%s:%s' % (p.kind.value, p.outcome) for p in ended if p.outcome is not None)),
        }
