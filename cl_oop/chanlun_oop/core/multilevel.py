# -*- coding: utf-8 -*-
"""
Step 9：多级别联立与区间套（L91 第12–20段、L27 第4–5段、L102 第11段、L81 第25段、L35、L17、L44、L86）。

级别系统用"多周期联立"（2026-10-24 确认，docs/00 第6节）：每个周期的K线图各自算到线段、中枢、走势类型、背驰、买卖点，
1 分钟图得 1 分钟级别，5 分钟图得 5 分钟级别（L63"以哪个周期为显微镜，线段构成的就是哪个级别的中枢"），
同一份 1 分钟数据按时间推进（MultiLevelAnalyzer，见 chanlun_oop/multilevel.py）。本模块是在各周期结果之上的联立：

一、L91 笔状态矩阵（L91 第17段"按1、5、30、日、周、月、季、年的级别分类，这矩阵有8行"；第20段"只关心三个连续的级别，
    例如，1、5、30分钟，然后这就对应着64种状态"）
    StateMatrix 记下每个周期的笔状态在哪根基础K线（最小周期的K线）上改变；diagnose(大, 小) 给出相邻两级的组合：
      · 第16段的四个等级（原文说的是下跌：周线 (-1,1)+日线 (-1,1) 最恶劣，(-1,1)+(-1,0) 次恶劣，(-1,0)+(-1,1) 第三恶劣，
        (-1,0)+(-1,0) 第四恶劣、"有可能出现转机"；上涨反过来，由对称推出）；
      · 第14–15段的"病"的阶段（以大一级 (1,1) 为例）：小一级出现 (1,0) 是小警告，"如果只出现在1个5分钟的K线里，那么不足以
        破坏5分钟的结构"；小一级的 (1,0) 被确认（程序里就是转为 (-1,1)，见 Step 3 第7节的状态定义）是重要警告，"向欲病发展"；
        小一级的 (-1,1) 导致大一级 (1,0) 在形成中，"欲病向已病发展"；大一级的 (1,0) 确认向 (-1,1) 发展，"确认已病"。
    检验（事后统计，turn_checks）：
      · 第13段："要5分钟改变（1，1）成为（1，0），至少要在1分钟上出现（1，0）或（-1，1），而在绝大多数的情况下，都是
        必然要出现（-1，1）的"——看大一级每次 (d,1)→(d,0) 的那根大周期K线里，小一级到过哪些状态；
      · L102 第11段："任何高级别的改变都必须先从低级别开始。例如，绝对不可能出现5分钟从下跌转折为上涨，而1分钟还在
        下跌段中"——看大一级每次转为反向笔 (-d,1) 时，小一级的笔是什么方向。
    多周期联立的两个图不保证严格嵌套（2007-09-26 答疑4"为什么要一致？"），所以这两条在数据上是检验，不是假定。

二、区间套（L27 第5段，缠中说禅精确大转折点寻找程序定理："某大级别的转折点，先找到其背驰段，然后在次级别图里，找出
    相应背驰段在次级别里的背驰段，将该过程反复进行下去，直到最低级别，相应的转折点就在该级别背驰段确定的范围内"；
    第4段："在月线上，可以找到针对月线最后中枢的背驰段，而这背驰段，一定在季度线的背驰段里，而且区间比之小"）
    落到程序：大一级的一次离开 c（Step 7 的背驰记录）→ 在小一级的图上，找终点就是同一个极值的那次离开 c′（针对小一级
    最后一个中枢的离开，Step 7 的记录）：同一方向，c′ 的终点落在 c 的终点所在的那根大周期K线里、价格相同；c′ 的起点
    在 c 的起点之后就是"在里面"。c′ 是背驰段，这一层就套上了；再从 c′ 往下一级找，直到最小周期，最后接上 Step 7 在最小
    周期图里的线段层、笔层（L61 第7段的第二到第四重）。live_chain 是当下的（每根K线都可以问），point_chain 是事后按
    买卖点把各级同一个极值上的点连起来（统计用），两者用同一个匹配规则。
    小一级的点通常早得多就成立（成立要等决定点位的那段线段结束，小一级的线段短）——这正是区间套在操作上的用处：
    大级别的转折点要在大级别成立之前抓住，"1分钟的背驰段，一般就是以分钟计算的事情"（L27 第5段）。
    L86 第11段："最精确的机会，一定是符合区间套的，而并不是任何的小级别买点,都必然在大级别买点对应的区间套中"。

三、买卖点的级别关系（link_points）
    L35 第13段（买卖点级别定理）："大级别的买卖点必然是次级别以下某一级别的买卖点"；
    L17 第15段（买卖点定律一）："任何级别的第二类买卖点都由次级别相应走势的第一类买点构成"。
    同一个极值（同一方向、同一价格、小一级的点位落在大一级点位那根K线里）上，各级有哪些点。

四、小背驰-大转折（L44 第4段，small_to_large）
    "小级别顶背驰引发大级别向下的必要条件是该级别走势的最后一个次级别中枢出现第三类卖点；小级别底背驰引发大级别向上的
    必要条件提是该级别走势的最后一个次级别中枢出现第三类买点。"第3段的设定：c 至少包含一个次级别中枢（c 含 B 的第三类
    买点），c 里最后一个次级别中枢记作 c′，背驰只能出现在 c′ 之后。程序：大一级的离开 c 含 B 的第三类买卖点、中枢这一层
    不是背驰段（转折不是本级别的背驰引起的），其后价格回到了 B 的区间——看小一级图上 c 里面最后一个中枢，在价格回到 B
    之前有没有出现反向的第三类买卖点。
"""
from bisect import bisect_left, bisect_right
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from .stroke_state import StrokeState

EPS = 1e-9

# ============================================================================ 一、L91 笔状态矩阵
GRADE_DOWN = {1: '下跌里最恶劣', 2: '下跌里次恶劣', 3: '下跌里第三恶劣', 4: '下跌里第四恶劣（有可能出现转机）'}
GRADE_UP = {1: '上涨里最强', 2: '上涨里次强', 3: '上涨里第三强', 4: '上涨里第四强（有可能出现转折）'}

STAGE_LABEL = {
    'calm': '两级同向延伸',
    'warn': '小警告：小一级出现分型构造',
    'alert': '重要警告：小一级的分型已确认、反向笔在延伸（向欲病发展）',
    'sick': '欲病向已病发展：小一级反向、大一级分型构造中',
    'hold': '大一级分型构造中、小一级仍在原方向延伸（分型可能被破坏）',
    'turning': '两级都在分型构造中（有可能出现转机）',
}
STAGE_QUOTE = {
    'calm': 'L91 第12段',
    'warn': 'L91 第14段',
    'alert': 'L91 第14段',
    'sick': 'L91 第15段',
    'hold': 'L91 第16段',
    'turning': 'L91 第16段',
}


class PairDiag(NamedTuple):
    """相邻两级的笔状态组合。d = 大一级笔的方向；grade = L91 第16段的等级（两级同向时才有，1–4）；stage 见 STAGE_LABEL。"""
    higher: str
    lower: str
    h: StrokeState
    l: StrokeState
    d: int
    grade: Optional[int]
    stage: str

    @property
    def grade_label(self) -> str:
        if self.grade is None:
            return ''
        return (GRADE_DOWN if self.d < 0 else GRADE_UP)[self.grade]

    @property
    def label(self) -> str:
        """阶段的说法；上涨里两级都在分型构造中说"有可能出现转折"（原文第16段说的是下跌里的"转机"，上涨由对称推出）。"""
        s = STAGE_LABEL[self.stage]
        return s.replace('转机', '转折') if self.d > 0 else s

    def text(self) -> str:
        head = '%s %s + %s %s：%s' % (self.higher, self.h.code, self.lower, self.l.code, self.label)
        q = STAGE_QUOTE[self.stage]
        if self.grade is None:
            return '%s（%s）' % (head, q)
        g = self.grade_label
        if self.stage == 'turning':                      # 阶段的说法里已经有"有可能出现转机 / 转折"
            g = g.replace('（有可能出现转机）', '').replace('（有可能出现转折）', '')
        if q == 'L91 第16段':
            return '%s，%s（L91 第16段）' % (head, g)
        return '%s（%s），%s（L91 第16段）' % (head, q, g)


def diagnose(higher: str, lower: str, h: Optional[StrokeState], l: Optional[StrokeState]) -> Optional[PairDiag]:
    """大一级状态 h、小一级状态 l 的组合（L91 第12–16段）；任一级还没有笔时为 None。"""
    if h is None or l is None:
        return None
    d = int(h.direction)
    same = int(l.direction) == d
    if h.phase == 1:
        if same:
            return PairDiag(higher, lower, h, l, d, 1 if l.phase == 1 else 2, 'calm' if l.phase == 1 else 'warn')
        return PairDiag(higher, lower, h, l, d, None, 'alert')
    if same:
        return PairDiag(higher, lower, h, l, d, 3 if l.phase == 1 else 4, 'hold' if l.phase == 1 else 'turning')
    return PairDiag(higher, lower, h, l, d, None, 'sick')


class MatrixChange(NamedTuple):
    """某一级的笔状态在第 at 根基础K线处理完之后改变：frm → to，passed 是这根K线里经过、没有停留的状态；
    bar 是该级自己的K线序号（那根走完的大周期K线）；ref = 这时该级最后一笔的起点、终点各在哪根基础K线
    （转为反向笔时，起点就是刚才的极值）。"""
    at: int
    level: str
    frm: Optional[StrokeState]
    to: Optional[StrokeState]
    passed: Tuple[StrokeState, ...]
    bar: int
    ref: Optional[Tuple[int, int]] = None

    def path(self) -> List[StrokeState]:
        """这次变化经过的全部状态：frm、passed、to（frm 为 None 时从 passed 开始）。"""
        out = [self.frm] if self.frm is not None else []
        out.extend(self.passed)
        if self.to is not None:
            out.append(self.to)
        return out


class StateMatrix:
    """L91 笔状态矩阵：各级的当下状态（states）与变化的记录（log、按级别的 by_level）。"""

    def __init__(self, freqs: Sequence[str]):
        self.freqs = tuple(freqs)
        self.states = {f: None for f in self.freqs}          # type: Dict[str, Optional[StrokeState]]
        self.log = []                                         # type: List[MatrixChange]
        self.by_level = {f: [] for f in self.freqs}           # type: Dict[str, List[MatrixChange]]
        self._at = {f: [] for f in self.freqs}                # 每级变化的基础K线序号（二分查找用）

    def record(self, at: int, level: str, frm, to, passed=(), bar: int = -1, ref=None) -> MatrixChange:
        ch = MatrixChange(at, level, frm, to, tuple(passed), bar, ref)
        self.states[level] = to
        self.log.append(ch)
        self.by_level[level].append(ch)
        self._at[level].append(at)
        return ch

    @property
    def row(self) -> Tuple[Optional[StrokeState], ...]:
        """当下的矩阵（按级别从小到大）。"""
        return tuple(self.states[f] for f in self.freqs)

    def code(self) -> str:
        return ' '.join('%s%s' % (f, self.states[f].code if self.states[f] is not None else '—') for f in self.freqs)

    def state_at(self, level: str, i: int) -> Optional[StrokeState]:
        """第 i 根基础K线处理完之后，该级的状态。"""
        k = bisect_right(self._at[level], i) - 1
        return self.by_level[level][k].to if k >= 0 else None

    def visited(self, level: str, i0: int, i1: int) -> List[StrokeState]:
        """基础K线 (i0, i1] 之间该级到过的状态（含 i0 处理完时的状态，含一根K线内经过的），按先后。"""
        out = []
        s0 = self.state_at(level, i0)
        if s0 is not None:
            out.append(s0)
        A = self._at[level]
        for k in range(bisect_right(A, i0), bisect_right(A, i1)):
            ch = self.by_level[level][k]
            for s in list(ch.passed) + ([ch.to] if ch.to is not None else []):
                if not out or out[-1] != s:
                    out.append(s)
        return out

    def pairs(self) -> List[PairDiag]:
        """当下相邻两级的组合（大一级在前）。"""
        out = []
        for lo, hi in zip(self.freqs, self.freqs[1:]):
            p = diagnose(hi, lo, self.states[hi], self.states[lo])
            if p is not None:
                out.append(p)
        return out

    def counts(self) -> Dict[str, int]:
        return {f: len(v) for f, v in self.by_level.items()}


class TurnCheck(NamedTuple):
    """大一级的一次状态变化与小一级的检验。kind：'top' = (d,1)→(d,0)（L91 第13段），'turn' = 转为 (-d,1)（L102 第11段）。
    at：大一级那根K线走完时的基础K线序号；bar：大一级K线序号；d：变化前大一级笔的方向；
    seen：top 是那根大一级K线期间小一级到过的状态，turn 是从大一级刚才的极值（新一笔的起点）到转向时小一级到过的状态；
    now：变化时小一级的状态；
    top 的 verdict：'reversed' 小一级到过反向（L91 第13段说的"绝大多数"情形）/ 'topping' 只到过同向的分型构造 / 'none' 都没有；
    turn 的 verdict：'led' 大一级的极值之后、转向之前，小一级已经转为反向（"任何高级别的改变都必须先从低级别开始"）/
    'lagged' 小一级一直没有反向（L102 说"绝对不可能"的情形）。"""
    higher: str
    lower: str
    kind: str
    at: int
    bar: int
    d: int
    seen: Tuple[StrokeState, ...]
    now: Optional[StrokeState]
    verdict: str


def turn_checks(matrix: StateMatrix, clock, higher: str, lower: str) -> List[TurnCheck]:
    """逐个检查大一级的 (d,1)→(d,0) 与转向（clock 提供 bar_span(level, k)）。"""
    out = []
    for ch in matrix.by_level[higher]:
        path = ch.path()
        if len(path) < 2:
            continue
        span = clock.bar_span(higher, ch.bar) if ch.bar >= 0 else (ch.at, ch.at)
        seen = tuple(matrix.visited(lower, span[0] - 1, ch.at))
        now = matrix.state_at(lower, ch.at)
        for a, b in zip(path, path[1:]):
            d = int(a.direction)
            if a.phase == 1 and b.phase == 0 and int(b.direction) == d:          # (d,1) → (d,0)
                if any(int(s.direction) != d for s in seen):
                    v = 'reversed'
                elif any(s.phase == 0 for s in seen):
                    v = 'topping'
                else:
                    v = 'none'
                out.append(TurnCheck(higher, lower, 'top', ch.at, ch.bar, d, seen, now, v))
            elif int(b.direction) != d:                                         # 转为反向笔
                e0 = ch.ref[0] if ch.ref is not None else span[0]
                seen2 = tuple(matrix.visited(lower, e0, ch.at))
                v = 'led' if any(int(s.direction) != d for s in seen2) else 'lagged'
                out.append(TurnCheck(higher, lower, 'turn', ch.at, ch.bar, d, seen2, now, v))
    return out


class Episode(NamedTuple):
    """大一级 (d,1) 期间，小一级的一次 (d,0)（L91 第14段的"小警告"）。outcome：'failed' 小一级又回到 (d,1)（分型构造失败）、
    'confirmed' 小一级转为 (-d,1)（分型确认，重要警告）、'higher' 大一级先变了、'open' 到数据结束还在。
    one_bar：开始、结束在同一根大一级K线里（"如果只出现在1个5分钟的K线里，那么不足以破坏5分钟的结构"）。"""
    higher: str
    lower: str
    d: int
    start: int
    end: Optional[int]
    outcome: str
    one_bar: bool


class StrokeLife(NamedTuple):
    """大一级的一笔（从转为 (d,1) 到转为反向）期间，相邻两级组合依次到过的阶段（STAGE_LABEL 的键，按第一次到达的先后）；
    last：转向前最后的阶段（还没转向为 None）。"""
    higher: str
    lower: str
    d: int
    start: int
    end: Optional[int]
    stages: Tuple[str, ...]
    last: Optional[str] = None


def sweep_pair(matrix: StateMatrix, clock, higher: str, lower: str) -> Tuple[List[Episode], List[StrokeLife]]:
    """按时间扫一遍两级的状态变化：小警告的经过（Episode）、大一级每一笔里组合到过的阶段（StrokeLife）。"""
    ev = []                                                    # (基础K线, 顺序, 级别, 状态)
    for lv, rank in ((higher, 1), (lower, 0)):
        for ch in matrix.by_level[lv]:
            for s in list(ch.passed) + ([ch.to] if ch.to is not None else []):
                ev.append((ch.at, rank, lv, s))
    ev.sort(key=lambda x: (x[0], x[1]))                        # 同一根基础K线：大一级的变化后处理（小一级先变）
    h = l = None
    eps, lives = [], []
    ep = None                                                  # (d, start, start_bar)
    life = None                                                # [d, start, stages]

    def close_ep(at, outcome):
        nonlocal ep
        d, s0, b0 = ep
        one = clock.level_index(higher, s0) == clock.level_index(higher, at) if at is not None else False
        eps.append(Episode(higher, lower, d, s0, at, outcome, one and outcome == 'failed'))
        ep = None

    for at, rank, lv, s in ev:
        if lv == higher:
            if ep is not None and not (s.phase == 1 and int(s.direction) == ep[0]):
                close_ep(at, 'higher')
            if h is not None and int(s.direction) != int(h.direction):          # 大一级转向：一笔结束
                if life is not None:
                    lives.append(StrokeLife(higher, lower, life[0], life[1], at, tuple(life[2]), life[3]))
                life = None
            h = s
            if life is None and s.phase == 1:
                life = [int(s.direction), at, [], None]
        else:
            l = s
            if ep is None and h is not None and h.phase == 1 and int(s.direction) == int(h.direction) and \
                    s.phase == 0:
                ep = (int(h.direction), at, clock.level_index(higher, at))
            elif ep is not None and not (s.phase == 0 and int(s.direction) == ep[0]):
                close_ep(at, 'failed' if int(s.direction) == ep[0] else 'confirmed')
        if life is not None and h is not None and l is not None and int(h.direction) == life[0]:
            p = diagnose(higher, lower, h, l)
            if p is not None:
                if p.stage not in life[2]:
                    life[2].append(p.stage)
                life[3] = p.stage
    if ep is not None:
        eps.append(Episode(higher, lower, ep[0], ep[1], None, 'open', False))
    if life is not None:
        lives.append(StrokeLife(higher, lower, life[0], life[1], None, tuple(life[2]), None))
    return eps, lives


# ============================================================================ 二、区间套
class NestNode(NamedTuple):
    """区间套的一层。level 周期；record 该级的背驰记录（Step 7），没有对应的离开为 None；
    state：'candidate' 背驰段 / 'denied' 不成立 / 'watch' 还没创新高 / 'nocmp' 没有同向的进入段 / 'none' 小一级在这个极值上
    没有离开（极值在小一级的中枢震荡里，或结构不同）/ 'ahead' 小一级已经创出新的极值、大一级那根K线还没走完；
    inside：c′ 的起点在大一级 c 的起点之后（L27 第4段"一定在季度线的背驰段里，而且区间比之小"）；
    span：c 在基础K线上的范围 (起, 止)；price：c 的终点价格；cmp：那一刻第 0 层的比较（记录会原地更新，这两项是快照）。"""
    level: str
    record: object
    state: str
    inside: bool
    span: Tuple[int, int]
    price: Optional[float] = None
    cmp: object = None

    @property
    def is_candidate(self) -> bool:
        return self.state == 'candidate'


STATE_WORD = {'candidate': '背驰段', 'denied': '不成立', 'watch': '还没创新高', 'nocmp': '没有同向的进入段',
              'none': '没有对应的离开', 'ahead': '小一级已创新极值（大一级K线未走完）'}


class CrossNest(NamedTuple):
    """当下（或某一时刻）的跨周期区间套：nodes 从大到小；inner：最小周期那条记录里 Step 7 的线段层、笔层。"""
    nodes: Tuple[NestNode, ...]
    inner: Tuple[object, ...]

    @property
    def depth(self) -> int:
        """从最大一级起连续是背驰段的层数（含最小周期图里的线段层、笔层）。"""
        n = 0
        for nd in self.nodes:
            if not nd.is_candidate:
                return n
            n += 1
        for cp in self.inner:
            if not cp.is_candidate:
                break
            n += 1
        return n

    @property
    def signature(self) -> tuple:
        return tuple((nd.level, getattr(nd.record, 'index', None), nd.state) for nd in self.nodes) + tuple(
            (cp.layer, cp.state.value) for cp in self.inner)

    def text(self) -> str:
        if not self.nodes:
            return '没有离开'
        parts = []
        for nd in self.nodes:
            r = nd.record
            if r is None:
                parts.append('%s：%s' % (nd.level, STATE_WORD[nd.state]))
                continue
            parts.append('%s：中枢 #%d 向%s离开，%s%s' % (nd.level, r.pivot.index, '上' if r.direction > 0 else '下',
                                                  STATE_WORD[nd.state], '' if nd.inside or nd is self.nodes[0]
                                                  else '（c′ 起点在大一级 c 之前）'))
        for cp in self.inner:
            parts.append('%s %s层：%s' % (self.nodes[-1].level, {1: '线段', 2: '笔'}.get(cp.layer, str(cp.layer)),
                                         STATE_WORD[cp.state.value]))
        return '；'.join(parts)


def _rec_state(rec) -> str:
    cp = rec.last
    if cp is None:
        return 'nocmp'
    return cp.state.value


def _c_span(clock, level: str, rec) -> Tuple[int, int]:
    """c 在基础K线上的范围：起点那根K线的第一根基础K线 → 终点那根K线走完时。"""
    a = clock.bar_span(level, rec.c.start.raw_index)[0]
    b = clock.base_index(level, rec.c.end.raw_index)
    return a, b


def match_record(clock, lower: str, records: Sequence, d: int, price: float, span: Tuple[int, int],
                 start: int) -> Tuple[object, bool]:
    """小一级里终点是同一个极值的那次离开：同方向，c′ 的终点落在 span（大一级 c 的终点那根K线）里、价格相同。
    返回 (记录, 是否在里面)；没有为 (None, False)。有几条时取还在走的、再取最近的。"""
    best = None
    for r in reversed(records):
        if r.direction != d:
            continue
        e = clock.base_index(lower, r.c.end.raw_index)
        if e < span[0]:
            if r.closed_at is not None and clock.base_index(lower, min(r.closed_at, len(clock.closed_at[lower]) - 1)) \
                    < span[0]:
                break
            continue
        if e > span[1] or abs(r.c.end.price - price) > EPS:
            continue
        if best is None or (r.is_open and not best.is_open):
            best = r
    if best is None:
        return None, False
    return best, clock.bar_span(lower, best.c.start.raw_index)[0] >= start


def live_chain(clock, levels: Sequence[str], top: Optional[str] = None) -> CrossNest:
    """当下的跨周期区间套：从 top（默认最大一级）当下的离开开始，逐级往下找同一个极值上的离开（L27 第5段）。
    clock 是 MultiLevelAnalyzer（提供各级分析器与时间对照）。"""
    levels = list(levels)
    if top is None:
        top = levels[-1]
    order = levels[:levels.index(top) + 1][::-1]               # 从大到小
    an = clock[top]
    rec = an.divergence_tracker.current
    if rec is None:
        return CrossNest((), ())
    span = _c_span(clock, top, rec)
    nodes = [NestNode(top, rec, _rec_state(rec), True, span, rec.c.end.price, rec.last)]
    d, price = rec.direction, rec.c.end.price
    end_span = clock.bar_span(top, rec.c.end.raw_index)
    start = span[0]
    for lv in order[1:]:
        recs = clock[lv].divergence_tracker.records
        r, inside = match_record(clock, lv, recs, d, price, end_span, start)
        if r is None:
            cur = clock[lv].divergence_tracker.current
            if cur is not None and cur.direction == d and (cur.c.end.price - price) * d > EPS and \
                    clock.base_index(lv, cur.c.end.raw_index) > end_span[1]:
                nodes.append(NestNode(lv, cur, 'ahead', False, _c_span(clock, lv, cur), cur.c.end.price, cur.last))
            else:
                nodes.append(NestNode(lv, None, 'none', False, (0, 0)))
            return CrossNest(tuple(nodes), ())
        nodes.append(NestNode(lv, r, _rec_state(r), inside, _c_span(clock, lv, r), r.c.end.price, r.last))
        end_span = clock.bar_span(lv, r.c.end.raw_index)
        start = clock.bar_span(lv, r.c.start.raw_index)[0]
    last = nodes[-1].record
    return CrossNest(tuple(nodes), tuple(last.nested) if last is not None else ())


# ============================================================================ 三、各级同一个极值上的买卖点
class PointLink(NamedTuple):
    """大一级的点 hp 与小一级同一个极值上的点 lps（同一方向、同一价格、小一级的点位落在 hp 点位那根K线里）。"""
    higher: str
    lower: str
    hp: object
    lps: Tuple[object, ...]

    def classes(self) -> Tuple[int, ...]:
        return tuple(sorted({q.kind.cls for q in self.lps}))


def link_points(clock, higher: str, lower: str, points_h: Sequence = None, points_l: Sequence = None) -> List[PointLink]:
    hp_list = clock[higher].bsps if points_h is None else points_h
    lp_list = clock[lower].bsps if points_l is None else points_l
    index = {}
    for q in lp_list:
        index.setdefault((q.side, round(q.price, 6)), []).append(q)
    out = []
    for p in hp_list:
        a, b = clock.bar_span(higher, p.point_at)
        qs = [q for q in index.get((p.side, round(p.price, 6)), ())
              if a <= clock.base_index(lower, q.point_at) <= b]
        out.append(PointLink(higher, lower, p, tuple(qs)))
    return out


def _pick_divergence_point(qs: Sequence):
    """同一个极值上小一级的点里，挑背驰点（第一类、盘整背驰点）：先挑还有效的，再挑最早出现的。"""
    ds = [q for q in qs if q.kind.cls in (0, 1)]
    if not ds:
        return None
    live = [q for q in ds if q.is_live]
    return min(live or ds, key=lambda q: q.first_at)


class ChainNode(NamedTuple):
    """事后的区间套链上的一个点：level 周期、point 该级的买卖点；extreme 极值所在的基础K线；
    ended 成立时的基础K线（没成立为 None）；lag = ended − extreme（基础K线根数，1 分钟为基础时就是分钟数）。"""
    level: str
    point: object
    extreme: int
    ended: Optional[int]

    @property
    def lag(self) -> Optional[int]:
        return None if self.ended is None else self.ended - self.extreme


def point_chain(clock, level: str, p) -> List[ChainNode]:
    """从某一级的背驰点（第一类或盘整背驰点）往下，逐级找同一个极值上的背驰点（L27 第5段的事后版本）。"""
    levels = list(clock.freqs)
    out = []
    lv, pt = level, p
    while True:
        out.append(ChainNode(lv, pt, clock.extreme_base(lv, pt.point_at, pt.side, pt.price),
                             clock.base_index(lv, pt.ended_at) if pt.ended_at is not None else None))
        k = levels.index(lv)
        if k == 0:
            break
        lo = levels[k - 1]
        link = link_points(clock, lv, lo, [pt])[0]
        q = _pick_divergence_point(link.lps)
        if q is None:
            break
        lv, pt = lo, q
    return out


# ============================================================================ 四、小背驰-大转折（L44）
class SmallToLarge(NamedTuple):
    """L44 第4段的一个情形：大一级的离开 rec（c 含 B 的第三类买卖点、中枢这一层不是背驰段），c 的极值之后、没有再创新的
    极值就回到了 B 的区间（第2段"最终引发下跌拉回B里"）。extreme：c 的极值所在的基础K线；back：回到 B 的区间时；
    limit：其后第一次越过这个极值时（没有为数据末尾）——这一次转折的范围；
    pivot：小一级图上 c 里面（起点在 c 内、极值之前）最后一个中枢，即原文的 c′；
    third / third_at：c′ 自己的反向第三类买卖点、点位所在的基础K线；ok：它出现在这次转折里（极值之后、limit 之前）；
    around / around_at：c′ 或其后与 c′ 的震荡区间 [DD, GG] 重叠的小一级中枢（第3段"整个运动，都可以看成是围绕c′的一个
    震荡"）的反向第三类买卖点；ok_around：它出现在这次转折里。early：反向第三类买卖点的点位在回到 B 之前。"""
    higher: str
    lower: str
    record: object
    extreme: int
    back: int
    limit: int
    pivot: object
    third: object
    third_at: Optional[int]
    ok: bool
    around: object = None
    around_at: Optional[int] = None
    ok_around: bool = False
    early: bool = False


def small_to_large(clock, higher: str, lower: str) -> List[SmallToLarge]:
    an = clock[higher]
    lo = clock[lower]
    bars = clock.raw_bars
    n = len(bars)
    out = []
    for rec in an.divergence_tracker.records:
        cp = rec.last
        if cp is None or not cp.third or cp.is_candidate or rec.closed_at is None:
            continue
        B, d = rec.pivot, rec.direction
        X = rec.c.end.price
        c0 = clock.bar_span(higher, rec.c.start.raw_index)[0]
        ext = clock.extreme_base(higher, rec.c.end.raw_index, -d, X)
        back, limit = None, n
        for i in range(ext + 1, n):
            if (d > 0 and bars[i].high > X + EPS) or (d < 0 and bars[i].low < X - EPS):
                limit = i
                break
            if back is None and ((d > 0 and bars[i].low <= B.zg) or (d < 0 and bars[i].high >= B.zd)):
                back = i
        if back is None:                                      # 没有拉回 B 里就又创了新的极值：不是这里说的情形
            continue
        last = None
        for P in lo.pivots:
            s = clock.bar_span(lower, P.start.raw_index)[0]
            if c0 <= s < ext:
                last = P
        third = third_at = around = around_at = None
        ok = ok_around = False
        if last is not None:
            if last.third is not None and last.third.kind == -d:
                third = last.third
                third_at = clock.base_index(lower, third.point.raw_index)
                ok = ext < third_at < limit
            for Q in lo.pivots[last.index:]:
                if clock.bar_span(lower, Q.start.raw_index)[0] >= limit:
                    break
                if Q.third is None or Q.third.kind != -d or Q.zd > last.gg or Q.zg < last.dd:
                    continue
                at = clock.base_index(lower, Q.third.point.raw_index)
                if ext < at < limit:
                    around, around_at, ok_around = Q.third, at, True
                    break
        early = around_at is not None and around_at <= back
        out.append(SmallToLarge(higher, lower, rec, ext, back, limit, last, third, third_at, ok, around, around_at,
                                ok_around, early))
    return out
