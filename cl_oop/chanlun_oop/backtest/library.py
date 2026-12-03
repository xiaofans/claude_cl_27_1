# -*- coding: utf-8 -*-
"""
原文的操作程式（Step 10 回测用）。

    ChanProgram(level, entry)   在操作级别 level 上按某一类买点入场，出场用同一套规则（E1–E4）
    SameLevelProgram(level)     L38 第8段的同级别分解程式（只做多）。unit='segment'（SL@级别，Step 10）：分解的单位
                                取操作级别图上的线段；unit='type'（L38@级别，Step 11）：单位是正式的同级别分解出的
                                走势类型（core/same_level.py）
    L39Program(level)           L39 第5段的精确版：每段结束时比较 Ai+2 与 Ai，盘整背驰（或不创新高）在向上段卖、向下段买，
                                否则维持（L39@级别；unit='segment' 为线段近似 L39s@级别）
    BuyAndHold()                买入持有，基准

走势类型上的程式在暂定的结束上动作；处理过的一段被推翻（或作废），程式退回到处理它之前的状态：当时空仓、现在持有就
卖出（RV，L80 第28段"一旦确认买错了，一定要手起刀落"），当时持有、现在空仓就不追高买回（RV-，L39 第1段"只要卖了
能低价位回补，就无所谓错误"）。

入场（entry）：操作级别的买点"成立"（Step 8：决定点位的那段线段结束）的那根K线收盘后下单，下一根K线开盘成交。

    B1    第一类买点                                    L17 第13段、L53 第7段
    B2    第二类买点，不含"跌破一买"的                   L17 第13段、L86 第21段（次级别回跌不破第一类买点就介入）
    B3    第三类买点，只要第一个中枢的                   L79 第10–14段（尽量只介入第一个中枢的第三类买点）、L49 第7段
    B3A   第三类买点，不论第几个中枢（对照 B3）           L79 第11段
    B3N   第三类买点在次级别介入：操作级别第一个中枢的第三类买点还是候选（回试还在走、没回到 ZG）时，小一级在回试的
          低点上成立一买或盘买，就买（不等操作级别的回试段结束）
                                                        L24 第10段"在次级别的第一类买点回补，刚好这反而构成该级别的
                                                        第三类买点"、L79 第10–14段
    PB    盘整背驰买点                                  L49 第5段（中枢之下、未出现第三类卖点：向下离开段当背驰段）
    NEST  区间套：最小周期的一买或盘买成立，且从操作级别往下，各级同一个极值上都是背驰段
                                                        L27 第5段、L61 第5–7段

出场（持仓期间每次操作级别更新时，按 E4、E3、E2、E1 的顺序检查）：

    E4  入场依据的买点失效或撤销；一买、盘买、区间套、B3N 的点位被操作级别的K线跌破 → 全部卖出
                                                        实现约定（依据没有了；L80"只有买错没有卖错"）
    E3  操作级别的第二类、第三类卖点成立（点位在入场点之后）→ 全部卖出   L49 第9段、L53 第7段
    E2  操作级别的第一类卖点、盘整背驰卖点成立 → 第一次卖一半，再有就全部卖出
                                                        L79 第13段（on_s1='all' 一次全卖：L49 第10段、L79 第13段"最狠的作法"）
    E1  入场之后操作级别的每一段向上线段都要越过前一段向上线段的高点、且不对它盘整背驰，否则全部卖出。
        B2、B3 从回试之后的第一段起（比的是离开段 / 转折后第一段向上）；B1、PB、NEST 从转折后的第二段向上起
        （比的是转折后第一段向上，L86 第21段）              L79 第12段、L49 第17段、L86 第21段、L38 第8段
    E1N （nested_exit=True 时另加）要比较的那段向上线段还在走、高点没越过前一段向上的高点，小一级就成立了卖点
        （一卖、二卖、三卖、盘卖，点位在这段线段里、低于前一段向上的高点）→ 全部卖出：用小一级的结构提前看到
        "新的次级别向上不能新高"，不等操作级别的线段结束                     L79 第12段、L27 第5段

E1 比较的是线段：在操作级别的图上，线段就是"次级别"的走势（中枢由三段线段构成，L63）。"越过、盘整背驰"用 Step 7 的
同一个比较（assess_pair：创新高 + 黄白线、柱子面积有一样弱于前一段 = 盘整背驰；没创新高 = 不能新高）。
"""
from collections import OrderedDict
from typing import List, Optional, Tuple

from ..core.bsp import POSITION_LABEL, BSKind, BSStatus
from ..core.divergence import DivState, assess_pair, unit_name
from ..core.recursion import ALIASES
from .strategy import Strategy

B1, B2, B3, PB = BSKind.B1, BSKind.B2, BSKind.B3, BSKind.PB
S1, S2, S3, PS = BSKind.S1, BSKind.S2, BSKind.S3, BSKind.PS
_EST = (BSStatus.ENDED, BSStatus.CONFIRMED)
_DEAD = (BSStatus.FAILED, BSStatus.REVOKED)

ENTRIES = OrderedDict([
    ('B1', ('第一类买点', 'L17 第13段、L53 第7段')),
    ('B2', ('第二类买点（不跌破一买）', 'L17 第13段、L86 第21段')),
    ('B3', ('第一个中枢的第三类买点', 'L79 第10–14段、L49 第7段')),
    ('B3A', ('第三类买点（不论第几个中枢）', 'L79 第11段')),
    ('B3N', ('第三类买点（次级别买点介入）', 'L24 第10段、L79 第10–14段')),
    ('PB', ('盘整背驰买点', 'L49 第5段')),
    ('NEST', ('区间套买点', 'L27 第5段、L61 第5–7段')),
])

EXITS = OrderedDict([
    ('E1', ('新的次级别向上不创新高或盘整背驰', 'L79 第12段、L49 第17段、L86 第21段、L38 第8段')),
    ('E1N', ('小一级提前看到不能新高（区间套）', 'L79 第12段、L27 第5段')),
    ('E2', ('上移出现背驰（一卖、盘卖）', 'L79 第13段、L49 第10段')),
    ('E3', ('出现第二类、第三类卖点', 'L49 第9段、L53 第7段')),
    ('E4', ('入场依据的买点失效、撤销或被跌破', '实现约定')),
    ('END', ('数据结束，按收盘价计价', '')),
    # 同级别分解程式（SameLevelProgram）的卖出
    ('U1', ('向上第一段结束，先卖', 'L38 第8段')),
    ('UP', ('向上不创新高或盘整背驰，向上段运作结束', 'L38 第8段')),
    ('U2', ('向下段里向上第二段不升破或盘整背驰', 'L38 第8段')),
    ('OUT', ('持有到新的上涨背驰（或二卖、三卖）', 'L38 第8段')),
    # L39 程式的卖出、同级别分解的结束被推翻
    ('P2', ('向上的 Ai+2 对 Ai 不创新高或盘整背驰', 'L39 第5段')),
    ('RV', ('买入所依据的那段结束被推翻', 'L42 答疑16、实现约定')),
])


def fresh_points(r) -> list:
    """这次更新里刚成立的点（候选 → 已成立 / 已确认）。r 是某一级的 UpdateResult（可以是 None）。"""
    ev = r.bsp if r is not None else None
    if ev is None or not ev.changed:
        return []
    out = []
    for p, old, new in ev.changed:
        if old is BSStatus.CANDIDATE and new in _EST and p.is_live and all(p is not q for q in out):
            out.append(p)
    return out


def _seg_end(segs, k: int) -> Optional[int]:
    return segs[k].end.raw_index if 0 <= k < len(segs) else None


def find_down_end(segs, raw: int) -> Optional[int]:
    """终点在操作级别第 raw 根K线上的向下线段的序号（没有为 None）。"""
    for k in range(len(segs) - 1, -1, -1):
        s = segs[k]
        e = s.end.raw_index
        if e < raw:
            return None
        if e == raw and int(s.direction) < 0:
            return k
    return None


def _num(x) -> str:
    return ('%.2f' % x).rstrip('0').rstrip('.') if isinstance(x, float) else str(x)


def level_name(ml, level: str) -> str:
    """递归路线（RecursiveAnalyzer）里 '5min' 指 5 分钟级别：换成级别名 '5分钟'；多周期联立原样。"""
    f = getattr(ml, 'name_of', None)
    return f(level) if f is not None else level


def bar_word(ml, level: str) -> str:
    """价格跌破时说的是哪根K线：多周期联立是操作级别的K线；递归路线只有最基本的图（1 分钟K线）。"""
    return '%s K线' % (ml.base if hasattr(ml, 'name_of') else level)


def entry_text(p, entry: str) -> str:
    """入场理由：哪个点、什么情形、原文出处。"""
    lab, src = ENTRIES[entry]
    info = p.info
    if p.kind is B3:
        extra = '中枢 #%d 的第 %s 个同向中枢，回试低点 %s 高于 ZG %s' % (
            p.pivot.index, info.get('order', '?'), _num(p.price), _num(info.get('zg', 0.0)))
    elif p.kind is B2:
        pos = POSITION_LABEL[1].get(info.get('position'), info.get('position'))
        extra = '%s，依据%s' % (pos, '一买' if info.get('basis') == 'b1' else '小转大')
    elif p.kind is B1:
        extra = '中枢 #%d 之后向下的趋势背驰' % p.pivot.index
    else:
        extra = '中枢 #%d 向下离开的盘整背驰' % p.pivot.index
    return '%s %s 成立（%s，%s）：%s（%s）' % (p.kind.short, '#%d' % p.index, _num(p.price), extra, lab, src)


# ============================================================================ 原文的操作程式
class _Hold:
    """进行中的一次入场：point 依据的买点；anchor 决定点位的那段向下线段的终点（操作级别K线序号）；
    offset：E1 从那段之后的第几段起（1 或 3）；order 买单；done 比较过的向上线段（起止）；passed 越过了的段数；
    extra：另一个要一起看的点（B3N：操作级别的第三类买点）；turn：点位被跌破就走（一买、盘买、区间套、B3N）。"""
    __slots__ = ('point', 'anchor', 'offset', 'order', 'filled', 'half', 'exiting', 'done', 'passed', 'at', 'why',
                 'extra', 'turn')

    def __init__(self, point, anchor: int, offset: int, order, at: int, why: str, extra=None, turn: bool = False):
        self.point = point
        self.anchor = anchor
        self.offset = offset
        self.extra = extra
        self.turn = turn
        self.order = order
        self.filled = False
        self.half = False
        self.exiting = False
        self.done = set()
        self.passed = 0
        self.at = at
        self.why = why


class ChanProgram(Strategy):
    """原文的操作程式：在操作级别 level 上按 entry 入场，E1–E4 出场（见模块说明）。
    on_s1：'half' 第一次一卖 / 盘卖卖一半（L79 第13段），'all' 一次全卖（L49 第10段）；
    nested_exit：另加 E1N（小一级提前看到不能新高）。名字默认 '入场@级别'，加 E1N 的是 '入场+x@级别'。"""

    def __init__(self, level: str = '30min', entry: str = 'B3', on_s1: str = 'half', name: Optional[str] = None,
                 nested_exit: bool = False):
        if entry not in ENTRIES:
            raise ValueError('入场方式 %r 不在 %s 里' % (entry, list(ENTRIES)))
        if on_s1 not in ('half', 'all'):
            raise ValueError("on_s1 只能是 'half' 或 'all'")
        self.level = level
        self.entry = entry
        self.on_s1 = on_s1
        self.nested_exit = nested_exit
        self.name = name or '%s%s@%s' % (entry, '+x' if nested_exit else '', level)
        self.hold = None               # type: Optional[_Hold]
        self.used = set()

    def on_start(self, ctx) -> None:
        self.level = level_name(ctx.ml, self.level)

    def describe(self) -> str:
        lab, src = ENTRIES[self.entry]
        return '%s：%s 入场（%s），E1–E4%s 出场' % (self.level, lab, src, '、E1N' if self.nested_exit else '')

    @staticmethod
    def sub_level(ml, level: str) -> Optional[str]:
        """小一级（联立的周期里排在 level 前面的那个），没有为 None。"""
        k = ml.freqs.index(level)
        return ml.freqs[k - 1] if k > 0 else None

    # ------------------------------------------------------------------ 主流程
    def on_bar(self, ctx) -> None:
        h = self.hold
        if h is not None:
            self._manage(ctx, h)
        elif ctx.flat and ctx.can_trade:
            self._enter(ctx)

    def on_fill(self, ctx, fill) -> None:
        h = self.hold
        if h is None:
            return
        if fill.side > 0:
            h.filled = True
        elif ctx.position == 0:
            self.hold = None

    # ------------------------------------------------------------------ 入场
    def accept(self, p) -> bool:
        e = self.entry
        if e == 'B1':
            return p.kind is B1
        if e == 'PB':
            return p.kind is PB
        if e == 'B2':
            return p.kind is B2 and p.info.get('position') != 'past'
        if e == 'B3':
            return p.kind is B3 and p.info.get('order') == 1
        if e == 'B3A':
            return p.kind is B3
        return False

    def _enter(self, ctx) -> None:
        up = ctx.up
        if self.entry == 'B3N':
            sub = self.sub_level(ctx.ml, self.level)
            r1 = up.results.get(sub) if sub is not None else None
            for p in fresh_points(r1):
                key = (sub, p.index)
                if p.side > 0 and p.kind in (B1, PB) and key not in self.used:
                    q = self._b3_at(ctx, p.price)
                    if q is not None:
                        self.used.add(key)
                        lab, src = ENTRIES['B3N']
                        why = '%s %s #%d 成立（%s），正是 %s 三买 #%d（%s，中枢 #%d 的第 1 个同向中枢）的回试低点、高于 ZG %s：' \
                              '在次级别的买点介入（%s，%s）' % (sub, p.kind.short, p.index, _num(p.price), self.level, q.index,
                                                     q.status.label, q.pivot.index, _num(q.info.get('zg', 0.0)), lab, src)
                        self._open(ctx, p, q.point_at, 1, why, level=sub, extra=q, turn=True)
                        return
            return
        if self.entry == 'NEST':
            r0 = up.results.get(ctx.base)
            for p in fresh_points(r0):
                key = (ctx.base, p.index)
                if p.side > 0 and p.kind in (B1, PB) and key not in self.used:
                    ok = self._nest(ctx, p)
                    if ok is not None:
                        self.used.add(key)
                        anchor, why = ok
                        self._open(ctx, p, anchor, 3, why)
                        return
            return
        r = up.results.get(self.level)
        if r is None:
            return
        segs = ctx.ml[self.level].segments
        for p in fresh_points(r):
            key = (self.level, p.index)
            if p.side > 0 and key not in self.used and self.accept(p):
                self.used.add(key)
                anchor = _seg_end(segs, p.seg)
                self._open(ctx, p, anchor if anchor is not None else p.point_at, 1 if p.kind.cls in (2, 3) else 3,
                           entry_text(p, self.entry))
                return

    def _nest(self, ctx, p) -> Optional[Tuple[int, str]]:
        """区间套：从操作级别往下各级同一个极值上都是背驰段，最下面一级就是 p 的那次离开。返回 (锚点, 理由)。"""
        ml = ctx.ml
        ch = ml.nest(self.level)
        want = ml.freqs.index(self.level) + 1
        if len(ch.nodes) != want or not all(nd.is_candidate for nd in ch.nodes):
            return None
        if ch.nodes[-1].record is not p.record:
            return None
        rec = ch.nodes[0].record
        if rec.direction > 0:
            return None
        lab, src = ENTRIES['NEST']
        why = '%s %s #%d 成立（%s），区间套 %s：%s（%s）' % (
            ml.base, p.kind.short, p.index, _num(p.price), ' → '.join('%s 背驰段' % nd.level for nd in ch.nodes), lab, src)
        return rec.c.end.raw_index, why

    def _b3_at(self, ctx, price: float):
        """操作级别还有效的、第一个中枢的第三类买点，点位价格是 price（同一个回试低点）。"""
        P = ctx.ml[self.level].bsps
        for q in reversed(P[-40:]):
            if q.kind is B3 and q.is_live and q.info.get('order') == 1 and abs(q.price - price) < 1e-9:
                return q
        return None

    def _open(self, ctx, p, anchor: int, offset: int, why: str, level: Optional[str] = None, extra=None,
              turn: Optional[bool] = None) -> None:
        lv = level or (ctx.base if self.entry == 'NEST' else self.level)
        meta = {'kind': p.kind.value, 'index': p.index, 'level': lv, 'price': p.price,
                'point_base': ctx.ml.extreme_base(lv, p.point_at, 1, p.price), 'signal_base': ctx.i}
        o = ctx.buy(1.0, why, 'IN', meta)
        if o is None:
            return
        self.hold = _Hold(p, anchor, offset, o, ctx.i, why, extra, offset == 3 if turn is None else turn)
        ctx.note('IN', why)

    # ------------------------------------------------------------------ 持仓
    def _manage(self, ctx, h: _Hold) -> None:
        if not h.filled and not h.order.is_pending:          # 买单作废（过期、现金不足）：放弃这次入场
            ctx.note('IN-', '买单没有成交（%s），放弃这次入场' % (h.order.note or h.order.status))
            self.hold = None
            return
        if h.exiting:
            return
        p = h.point
        for x in (p, h.extra):
            if x is not None and x.status in _DEAD:
                self._exit(ctx, h, 1.0, 'E4', '入场依据 %s %s：依据没有了，全部卖出（实现约定）' % (x.name(), x.status_text()))
                return
        r = ctx.up.results.get(self.level)
        if self.nested_exit and h.filled and self._e1_nested(ctx, h):
            return
        if r is None:
            return
        if h.turn and r.raw.low < p.price:                   # 一买、盘买、区间套、B3N：转折点被跌破
            self._exit(ctx, h, 1.0, 'E4', '%s最低 %s 跌破入场依据 %s 的点位 %s：转折没有成立，全部卖出（实现约定）' % (
                bar_word(ctx.ml, self.level), _num(r.raw.low), p.name(), _num(p.price)))
            return
        for q in fresh_points(r):
            if q.side > 0 or q.point_at <= h.anchor:
                continue
            if q.kind.cls in (2, 3):
                self._exit(ctx, h, 1.0, 'E3', '%s %s 成立（%s）：操作级别出现%s，全部卖出（L49 第9段、L53 第7段）' % (
                    q.kind.short, '#%d' % q.index, _num(q.price), q.kind.label))
                return
            if self.on_s1 == 'half' and not h.half:
                self._exit(ctx, h, 0.5, 'E2', '%s %s 成立（%s）：上移出现背驰，先卖一半（L79 第13段）' % (
                    q.kind.short, '#%d' % q.index, _num(q.price)))
                if self.hold is not h or h.exiting:
                    return
            else:
                self._exit(ctx, h, 1.0, 'E2', '%s %s 成立（%s）：%s，全部卖出（L49 第10段、L79 第13段）' % (
                    q.kind.short, '#%d' % q.index, _num(q.price), '再次出现背驰' if h.half else '上移出现背驰'))
                return
        if r.segment is not None and r.segment.changes:
            self._e1(ctx, h)

    def _e1(self, ctx, h: _Hold) -> None:
        an = ctx.ml[self.level]
        segs = an.segments
        j = find_down_end(segs, h.anchor)
        if j is None:
            return
        k = j + h.offset
        while k < len(segs):
            s = segs[k]
            if s.is_open or int(s.direction) < 0:
                break
            sig = (s.start.raw_index, s.end.raw_index)
            if sig not in h.done:
                h.done.add(sig)
                nm = unit_name(segs)
                cp = assess_pair(segs, k, 1, an.div_macd, 1, nm, k - 2)
                if cp is not None:
                    n = (k - j - h.offset) // 2 + 1
                    if cp.state is DivState.DENIED:
                        h.passed += 1
                        ctx.note('E1+', '%s #%d（入场后第 %d 段向上）越过 #%d 的高点 %s、力度不弱：继续持有' % (
                            nm, k, n, k - 2, _num(segs[k - 2].high)))
                    else:
                        if cp.state is DivState.WATCH:
                            why = '%s #%d（入场后第 %d 段向上）高点 %s 没越过 #%d 起的最高 %s：新的次级别向上不能新高' % (
                                nm, k, n, _num(s.high), k - 2, _num(getattr(cp, 'before', segs[k - 2].high)))
                        else:
                            why = '%s #%d（入场后第 %d 段向上）创新高 %s，但对 #%d 盘整背驰（%s）' % (
                                nm, k, n, _num(s.high), k - 2, cp.force_text())
                        self._exit(ctx, h, 1.0, 'E1', why + '，全部卖出（L79 第12段、L49 第17段、L86 第21段）')
                        return
            k += 2

    def _e1_nested(self, ctx, h: _Hold) -> bool:
        """E1N：要比较的那段向上线段还在走、高点没越过前一段向上的高点，小一级就在这段里成立了卖点 → 全部卖出。"""
        ml = ctx.ml
        sub = self.sub_level(ml, self.level)
        if sub is None:
            return False
        pts = [q for q in fresh_points(ctx.up.results.get(sub)) if q.side < 0]
        if not pts:
            return False
        segs = ml[self.level].segments
        if not segs:
            return False
        k = len(segs) - 1
        s = segs[k]
        if not s.is_open or int(s.direction) < 0:
            return False
        j = find_down_end(segs, h.anchor)
        if j is None or k < j + h.offset or (k - j - h.offset) % 2 or k < 2:
            return False
        prev = segs[k - 2].high
        if s.high >= prev:
            return False
        start = ml.bar_span(self.level, s.start.raw_index)[0]
        for q in pts:
            if q.price < prev and ml.extreme_base(sub, q.point_at, -1, q.price) >= start:
                self._exit(ctx, h, 1.0, 'E1N', ('%s %s #%d 成立（%s）：%s #%d 还在走、高点 %s 没越过 #%d 的 %s，小一级看到这段向上'
                           '已经结束——新的次级别向上不能新高，全部卖出（区间套提前，L79 第12段、L27 第5段）') % (
                               sub, q.kind.short, q.index, _num(q.price), unit_name(segs), k, _num(s.high), k - 2,
                               _num(prev)))
                return True
        return False

    def _exit(self, ctx, h: _Hold, frac: float, code: str, why: str) -> None:
        if not h.filled:
            ctx.cancel(side=1, note=why)
            ctx.note(code, '买单还没成交就出现出场信号，撤单：' + why)
            self.hold = None
            return
        if frac < 1:
            o = ctx.sell(frac, why, code)
            if o is not None and o.status != 'rejected':
                h.half = True
                ctx.note(code, why)
                return
            why += '（不足两手，改为全部卖出）'
        ctx.cancel(side=-1, note='改为全部卖出')
        ctx.sell(1.0, why, code)
        h.exiting = True
        ctx.note(code, why)


# ============================================================================ L38 同级别分解程式
class SameLevelProgram(Strategy):
    """L38 第8段 同级别分解的机械程式（只做多）。分解的单位取操作级别图上的线段（近似：原文的单位是同级别的走势类型）；
    "向上段""向下段"的比较都是一段对前一段同向的线段（Step 7 的 assess_pair）。

    向上段的运作（先买后卖），从一个下跌背驰（操作级别的一买或盘买成立）开始：
        买入 → 向上第一段结束，先卖出 →
        向下第二段：不跌破第一段低点，买回；跌破但与第一段之前的向下段盘整背驰，也买回；否则观望，等新的下跌背驰 →
        之后每一段向上：超过前一段向上的高点且不盘整背驰，继续持有；否则卖出，向上段的运作结束
    向下段的运作（先卖后买，规则反过来，只做多就是"抢反弹"）：
        向下第一段结束，买回 →
        向上第二段：不升破第一段高点，卖出；升破但与第一段之前的向上段盘整背驰，也卖出；否则持有到新的上涨背驰 →
        之后每一段向下：跌破前一段向下的低点且不盘整背驰，继续空仓；否则买回，向下段的运作结束，转入向上段"""

    def __init__(self, level: str = '30min', name: Optional[str] = None, unit: str = 'segment'):
        if unit not in ('segment', 'type'):
            raise ValueError("unit 只能是 'segment'（线段近似）或 'type'（同级别分解的走势类型）")
        self.level = level
        self.unit = unit
        self.name = name or ('SL@%s' if unit == 'segment' else 'L38@%s') % level
        self.phase = 'wait'            # wait 等下跌背驰 / up 向上段 / down 向下段 / hold 持有到新的上涨背驰
        self.stage = None              # type: Optional[str]
        self.last = -1                 # 处理过的最后一段线段的终点（操作级别K线序号）
        self.used = set()
        self.want = False              # 程式此刻要不要持有
        self.stream = _UnitStream(self) if unit == 'type' else None
        self.same_level_levels = (level,) if unit == 'type' else ()

    def on_start(self, ctx) -> None:
        self.level = level_name(ctx.ml, self.level)

    def describe(self) -> str:
        if self.unit == 'type':
            return '%s：L38 第8段同级别分解程式（同级别分解的走势类型为单位）' % self.level
        return '%s：L38 第8段同级别分解程式（线段为单位）' % self.level

    # ------------------------------------------------------------------ 同级别分解的走势类型（Step 11）
    def state(self) -> tuple:
        return self.phase, self.stage, self.want

    def restore(self, st: tuple) -> None:
        self.phase, self.stage, self.want = st

    def decide(self, ctx, an, units, k: int) -> None:
        """一段同级别走势类型（units[k]）刚结束。"""
        u = units[k]
        d = int(u.direction)
        if self.phase == 'wait':
            if d < 0 and ctx.can_trade:
                self._target(ctx, True, 'IN', '向下的走势类型 %s 结束（%s）：同级别分解里每一段都以背驰或盘整背驰结束'
                             '（L38 答疑11），这就是一个下跌背驰，程式从这里开始，买入（L38 第8段）' % (
                                 u.label(), u.reason.label if u.reason else ''))
                self.phase, self.stage = 'up', 'u1'
            return
        if self.phase == 'hold':
            if d > 0:
                self._target(ctx, False, 'OUT', '向上的走势类型 %s 结束（%s）：新的上涨背驰，卖出，转入向下段（L38 第8段）' % (
                    u.label(), u.reason.label if u.reason else ''))
                self.phase, self.stage = 'down', 'd1'
            return
        self._step(ctx, an, units, k)

    def on_bar(self, ctx) -> None:
        r = ctx.up.results.get(self.level)
        if r is None:
            return
        if self.stream is not None:
            self.stream.on_bar(ctx, r)
            return
        an = ctx.ml[self.level]
        segs = an.segments
        if self.phase in ('wait', 'hold'):
            for p in fresh_points(r):
                if p.index in self.used:
                    continue
                if self.phase == 'wait' and p.side > 0 and p.kind in (B1, PB) and ctx.can_trade:
                    self.used.add(p.index)
                    self._target(ctx, True, 'IN', '下跌背驰 %s #%d 成立（%s）：程式从这里开始，买入（L38 第8段）' % (
                        p.kind.short, p.index, _num(p.price)))
                    self.phase, self.stage = 'up', 'u1'
                    e = _seg_end(segs, p.seg)
                    self.last = e if e is not None else p.point_at
                    break
                if self.phase == 'hold' and p.side < 0 and p.point_at > self.last:
                    self.used.add(p.index)
                    if p.kind.cls in (2, 3):
                        self._target(ctx, False, 'OUT', '%s #%d 成立：卖出，等新的下跌背驰' % (p.kind.short, p.index))
                        self.phase, self.stage = 'wait', None
                    else:
                        self._target(ctx, False, 'OUT', '上涨背驰 %s #%d 成立（%s）：卖出，转入向下段（L38 第8段）' % (
                            p.kind.short, p.index, _num(p.price)))
                        self.phase, self.stage = 'down', 'd1'
                        e = _seg_end(segs, p.seg)
                        self.last = e if e is not None else p.point_at
                    break
            if self.phase in ('wait', 'hold'):
                return
        if r.segment is None or not r.segment.changes:
            return
        start = None
        for k in range(len(segs) - 1, -1, -1):
            if segs[k].end.raw_index <= self.last:
                break
            start = k
        if start is None:
            return
        for k in range(start, len(segs)):
            s = segs[k]
            if s.is_open:
                break
            self.last = s.end.raw_index
            self._step(ctx, an, segs, k)
            if self.phase in ('wait', 'hold'):
                break

    def _step(self, ctx, an, segs, k: int) -> None:
        s = segs[k]
        d = int(s.direction)
        st = self.stage
        macd = an.div_macd
        nm = '线段' if self.unit == 'segment' else '走势类型'
        if st == 'u1' and d > 0:
            self._target(ctx, False, 'U1', '向上第一段 #%d 结束（高 %s），先卖出（L38 第8段）' % (k, _num(s.high)))
            self.stage = 'd2'
        elif st == 'd2' and d < 0:
            u1 = segs[k - 1]
            if s.low > u1.low:
                self._target(ctx, True, 'D2', '向下第二段 #%d 低点 %s 没跌破第一段 #%d 的低点 %s，买回（L38 第8段）' % (
                    k, _num(s.low), k - 1, _num(u1.low)))
                self.stage = 'u'
                return
            cp = assess_pair(segs, k, -1, macd, 1, nm, k - 2)
            if cp is not None and cp.state is DivState.CANDIDATE:
                self._target(ctx, True, 'D2', '向下第二段 #%d 跌破第一段低点，但与第一段之前的向下段 #%d 盘整背驰（%s），买回' % (
                    k, k - 2, cp.force_text()))
                self.stage = 'u'
            else:
                ctx.note('WAIT', '向下第二段 #%d 跌破第一段低点、不盘整背驰：观望，等新的下跌背驰（L38 第8段）' % k)
                self.phase, self.stage = 'wait', None
        elif st == 'u' and d > 0:
            cp = assess_pair(segs, k, 1, macd, 1, nm, k - 2)
            if cp is None:
                return
            if cp.state is DivState.DENIED:
                ctx.note('HOLD', '向上 #%d 超过前一段向上 #%d 的高点 %s、不盘整背驰：继续持有' % (k, k - 2, _num(segs[k - 2].high)))
                return
            why = '没超过前一段向上 #%d 的高点 %s' % (k - 2, _num(segs[k - 2].high)) if cp.state is DivState.WATCH else \
                '对前一段向上 #%d 盘整背驰（%s）' % (k - 2, cp.force_text())
            self._target(ctx, False, 'UP', '向上 #%d %s：卖出，向上段的运作结束，转入向下段（L38 第8段）' % (k, why))
            self.phase, self.stage = 'down', 'd1'
        elif st == 'd1' and d < 0:
            self._target(ctx, True, 'D1', '向下段的运作（先卖后买）：向下第一段 #%d 结束（低 %s），买回' % (k, _num(s.low)))
            self.stage = 'u2'
        elif st == 'u2' and d > 0:
            d1 = segs[k - 1]
            if s.high < d1.high:
                self._target(ctx, False, 'U2', '向上第二段 #%d 高点 %s 没升破第一段 #%d 的高点 %s，卖出' % (
                    k, _num(s.high), k - 1, _num(d1.high)))
                self.stage = 'd'
                return
            cp = assess_pair(segs, k, 1, macd, 1, nm, k - 2)
            if cp is not None and cp.state is DivState.CANDIDATE:
                self._target(ctx, False, 'U2', '向上第二段 #%d 升破第一段高点，但与第一段之前的向上段 #%d 盘整背驰（%s），卖出' % (
                    k, k - 2, cp.force_text()))
                self.stage = 'd'
            else:
                ctx.note('HOLD', '向上第二段 #%d 升破第一段高点、不盘整背驰：向下段的运作失败，持有到新的上涨背驰' % k)
                self.phase, self.stage = 'hold', None
        elif st == 'd' and d < 0:
            cp = assess_pair(segs, k, -1, macd, 1, nm, k - 2)
            if cp is None:
                return
            if cp.state is DivState.DENIED:
                ctx.note('WAIT', '向下 #%d 跌破前一段向下 #%d 的低点、不盘整背驰：继续空仓' % (k, k - 2))
                return
            why = '没跌破前一段向下 #%d 的低点 %s' % (k - 2, _num(segs[k - 2].low)) if cp.state is DivState.WATCH else \
                '对前一段向下 #%d 盘整背驰（%s）' % (k - 2, cp.force_text())
            self._target(ctx, True, 'DN', '向下 #%d %s：买回，向下段的运作结束，转入向上段（L38 第8段）' % (k, why))
            self.phase, self.stage = 'up', 'u1'

    def _target(self, ctx, long: bool, code: str, why: str) -> None:
        _target(self, ctx, long, code, why)


def _target(prog, ctx, long: bool, code: str, why: str) -> None:
    """让持仓变成满仓（long）或空仓。"""
    prog.want = long
    if long:
        ctx.cancel(side=-1, note='改为持有')
        if ctx.position == 0 and not ctx.has_pending(1):
            ctx.buy(1.0, why, code)
    else:
        ctx.cancel(side=1, note='改为空仓')
        if ctx.position > 0 and not ctx.has_pending(-1):
            ctx.sell(1.0, why, code)
    ctx.note(code, why)


class _UnitStream:
    """把同级别分解的变化交给程式：每段结束调用 prog.decide(ctx, an, units, k)；已经处理过的一段的结束被推翻
    （或作废）时，程式退回到处理它之前的状态——当时是空仓、现在持有就卖出（买入的依据没有了，代码 RV）；
    当时持有、现在空仓就不追（L39 第1段："只要卖了能低价位回补，就无所谓错误"）；不交易的退回记作 RV-。"""

    def __init__(self, prog):
        self.prog = prog
        self.done = []                 # type: List[Tuple[int, int, int, tuple]]   (段序号, 第一段线段, 最后一段线段, 处理前的状态)

    def on_bar(self, ctx, r) -> None:
        ev = getattr(r, 'same_level', None)
        if ev is None or not ev.changes:
            return
        an = ctx.ml[self.prog.level]
        units = an.same_level_units
        m = None
        for i, (k, a, e, st) in enumerate(self.done):
            if k >= len(units) or units[k].first != a or units[k].spec.end != e:
                m = i
                break
        if m is not None:
            k, a, e, st = self.done[m]
            del self.done[m:]
            was = self.prog.want
            self.prog.restore(st)
            u = units[k] if k < len(units) and units[k].first == a else None
            nm = unit_name(an.segments)
            what = '%s 原来在%s #%d 结束，现在%s' % (
                u.label() if u is not None else '#%d' % k, nm, e,
                '继续延伸（价格越过了它的极值）' if u is not None and u.spec.end is None else
                ('改在%s #%d 结束' % (nm, u.spec.end) if u is not None else '作废'))
            if was and not self.prog.want:
                _target(self.prog, ctx, False, 'RV', '%s：买入所依据的结束被推翻，卖出（L42 答疑16："盘整背驰一定跌破"，'
                                                       '没有跌破反而越过；买错了就走，L80 第28段）' % what)
            elif not was and self.prog.want:
                ctx.note('RV-', '%s：程式退回到持有的状态，但不追高买回（L39 第1段）' % what)
                self.prog.want = False
            else:
                ctx.note('RV-', '%s：程式退回到处理它之前的状态' % what)
        for k in range(len(self.done), len(units)):
            u = units[k]
            if u.spec.end is None:
                break
            self.done.append((k, u.first, u.spec.end, self.prog.state()))
            self.prog.decide(ctx, an, units, k)


# ============================================================================ L39 的精确程式
class L39Program(Strategy):
    """L39 第5段（同级别分解 a+A1+A2+…，把 a 记作 A0）："Ai与Ai+2之间就可以不断地比较力度，用盘整背驰的方法决定买卖点
    ……只要盘整背驰，就在i+2为偶数时卖出，为奇数时买入。如果没有，当i为偶，若Ai+3不跌破Ai高点，则继续持有到Ai+k+3
    跌破Ai+k高点后在不创新高或盘整顶背驰的Ai+k+4卖出……当i为奇数……在不创新低或盘整底背驰的Ai+k+4回补。"

    做法：每段结束时，它对同向的前一段（Ai+2 对 Ai）——
        · 不创新高（新低）或盘整背驰：向上的一段卖出（P2）、向下的一段买入（P1）；
        · 创新高（新低）且力度不弱：维持原来的持仓（向上：继续持有；向下：继续空仓）。
    "不跌破 Ai 高点就继续持有"在这里自动成立：持有期间只在向上的一段结束时可能卖出。L45 答疑2："只要是盘整背驰或
    不创新高的，都可以先卖出。当然，是在操作的级别上。"
    unit='type'（默认）用同级别分解的走势类型，unit='segment' 用操作级别图上的线段（对照）。"""

    def __init__(self, level: str = '5min', name: Optional[str] = None, unit: str = 'type'):
        if unit not in ('segment', 'type'):
            raise ValueError("unit 只能是 'segment' 或 'type'")
        self.level = level
        self.unit = unit
        self.name = name or ('L39@%s' if unit == 'type' else 'L39s@%s') % level
        self.want = False
        self.last = -1
        self.stream = _UnitStream(self) if unit == 'type' else None
        self.same_level_levels = (level,) if unit == 'type' else ()

    def on_start(self, ctx) -> None:
        self.level = level_name(ctx.ml, self.level)

    def describe(self) -> str:
        return '%s：L39 第5段 Ai 与 Ai+2 比较（%s）' % (self.level, '同级别分解的走势类型' if self.unit == 'type' else '次级别走势')

    def state(self) -> tuple:
        return (self.want,)

    def restore(self, st: tuple) -> None:
        self.want = st[0]

    def decide(self, ctx, an, moves, k: int) -> None:
        if k < 2 or not ctx.can_trade:
            return
        u = moves[k]
        d = int(u.direction)
        nm = unit_name(moves) if self.unit == 'segment' else '走势类型'
        cp = assess_pair(moves, k, d, an.div_macd, 1, nm, k - 2)
        if cp is None:
            return
        hi = '高' if d > 0 else '低'
        tag = '%s #%d' % (nm, k)
        if cp.state is DivState.DENIED:
            ctx.note('HOLD' if d > 0 else 'WAIT', '%s 创新%s、力度不弱于 #%d：%s（L39 第5段"如果没有……继续持有"）' % (
                tag, hi, k - 2, '继续持有' if self.want else '继续空仓'))
            return
        why = ('没超过 #%d 的%s点 %s（不创新%s）' % (k - 2, hi, _num(moves[k - 2].high if d > 0 else moves[k - 2].low), hi)
               if cp.state is DivState.WATCH else '对 #%d 盘整背驰（%s）' % (k - 2, cp.force_text()))
        if d > 0:
            _target(self, ctx, False, 'P2', '向上的 %s %s：卖出（L39 第5段"只要盘整背驰，就在i+2为偶数时卖出"）' % (tag, why))
        else:
            _target(self, ctx, True, 'P1', '向下的 %s %s：买入（L39 第5段"为奇数时买入"）' % (tag, why))

    def on_bar(self, ctx) -> None:
        r = ctx.up.results.get(self.level)
        if r is None:
            return
        if self.stream is not None:
            self.stream.on_bar(ctx, r)
            return
        if r.segment is None or not r.segment.changes:
            return
        an = ctx.ml[self.level]
        segs = an.segments
        start = None
        for k in range(len(segs) - 1, -1, -1):
            if segs[k].end.raw_index <= self.last:
                break
            start = k
        if start is None:
            return
        for k in range(start, len(segs)):
            if segs[k].is_open:
                break
            self.last = segs[k].end.raw_index
            self.decide(ctx, an, segs, k)


# ============================================================================ 基准
class BuyAndHold(Strategy):
    """买入持有：可以下单的第一根K线收盘后满仓买入，一直拿到数据结束。"""

    def __init__(self, name: str = 'BH'):
        self.name = name
        self.done = False

    def describe(self) -> str:
        return '买入持有（基准）'

    def on_bar(self, ctx) -> None:
        if not self.done and ctx.can_trade:
            if ctx.buy(1.0, '买入持有（基准）', 'IN') is not None:
                self.done = True


def same_level_strategies(levels=('1min', '5min', '30min'), benchmark: bool = True) -> List[Strategy]:
    """Step 11 统计用：每个级别 L38 程式、L39 程式各两份——线段近似（SL、L39s）与同级别分解的走势类型（L38、L39），
    加买入持有。"""
    out = []
    for lv in levels:
        out += [SameLevelProgram(lv), SameLevelProgram(lv, unit='type'), L39Program(lv, unit='segment'), L39Program(lv)]
    if benchmark:
        out.append(BuyAndHold())
    return out


def standard_strategies(levels=('1min', '5min', '30min'), entries=tuple(ENTRIES), same_level: bool = True,
                        benchmark: bool = True, on_s1: str = 'half', base: str = '1min',
                        nested=('B3', 'B3N', 'PB', 'NEST')) -> List[Strategy]:
    """统计用的一组策略：每个操作级别 × 每种入场（最小周期上没有区间套、没有 B3N），nested 里的入场另跑一份加 E1N 的
    （最小周期没有小一级，不跑），加上同级别分解程式与买入持有。"""
    out = []
    for lv in levels:
        for e in entries:
            if e in ('NEST', 'B3N') and ALIASES.get(lv, lv) == ALIASES.get(base, base):
                continue
            out.append(ChanProgram(lv, e, on_s1))
        if ALIASES.get(lv, lv) != ALIASES.get(base, base):
            for e in nested:
                if e in entries:
                    out.append(ChanProgram(lv, e, on_s1, nested_exit=True))
        if same_level:
            out.append(SameLevelProgram(lv))
    if benchmark:
        out.append(BuyAndHold())
    return out
