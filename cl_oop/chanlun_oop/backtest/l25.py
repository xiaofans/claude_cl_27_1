# -*- coding: utf-8 -*-
"""
专题 2：L25 第7段的交易策略，操作级别是递归出的 30 分钟级别（只在 1 分钟K线上画线段，往上递归，Step 9）。

L25 第7段说的是一个标准的两个中枢的上涨：黄白线从 0 轴下方上穿、在 0 轴上方停留时形成第一个中枢 A，同时形成第二类买点；
突破 A 是最有力的一段 b；进入第二个中枢 B，黄白线回到 0 轴附近；再突破 B 的 c 段黄白线或柱子不能创新高——背驰，两个中枢
的上涨结束。专题 1 把这段话落到了结构上（topics/two_pivot_trend.py）；这里把它写成在 30 分钟级别上可以逐根执行的程式。

入场（30 分钟级别的买点"成立"——决定点位的那段次级别走势结束——那根 1 分钟K线收盘后下单，下一根开盘成交）：

    B2   第二类买点，依据是已成立的第一类买点（下跌趋势背驰之后第一次回试；不含跌破一买的）
                                        L25 第7段"同时形成第二类买点"、L17 第13段、L21 第6段、L86 第21段
    B3   第一个中枢的第三类买点（突破 A 之后第一次回试不回 A）
                                        L25 第7段"其后突破该中枢"、L79 第14段、L86 第18段
    B3R  背驰出场之后，后一个中枢 B 的第三类买点（回拉不回 B）：回补
                                        L24 第10段"如果回跌不重新跌回，就在次级别的第一类买点回补，刚好这反而构成该级别的
                                        第三类买点"
    离点位不远（near）：下单时的价格不高过回试之前那段向上的高点（B3、B3R）或转折后第一段向上的高点（B2）；点位之后的
    那段次级别向上也还没走完。越过了、或那段向上已经走完（买点成立得太晚——30 分钟级别的买点要等回试那段 5 分钟走势
    被确认才成立），都不再是"刚形成"，不买。                                       L49 第7段"如果离该买点的形成与位置
                                        不远，可以介入，但最好就是刚形成时介入，若一旦从该买点开始已出现次级别走势的完成
                                        并形成盘整顶背驰，后面就必须等待"
    同一个依据只做一次：在某个中枢的三买（或依据某个一买的二买）上买过、卖出之后，这个中枢 / 一买上后来另起的三买、二买
    不再买（B3R 除外）。     L79 第15段"走了以后……这是否要介入，关键看高一级别中枢的位置，如果该继续是在高一级别中枢上
                             有可能形成第三买卖点，那这介入就有必要，否则就算了"（同一级别、同一个中枢上的不算）

出场（持仓期间按下面的顺序检查）：

    X0   依据破坏：30 分钟K线收盘价跌回第一个中枢的 ZG 之下（B3、B3R），或跌破一买的点位（B2）   实现约定（L20 第9段、
         L86 第21段；原文没有止损，"依据没有了"就是买错，L80 第28段）
    E3   30 分钟级别的第二类、第三类卖点成立                                   L49 第9段、L53 第7段
    XN   区间套：30 分钟级别当下的向上离开是背驰段，往下 5 分钟、1 分钟同一个极值上都是背驰段，1 分钟的一卖或盘卖成立
                                                                           L27 第5段、L61 第5–7段、L25 第7段
    XS   30 分钟级别的第一类卖点或盘整背驰卖点成立（c 段背驰，等 30 分钟那段走完）   L25 第7段、L24 第10段"先出来"
    E1   入场后第一段向上结束时没越过前一段向上的高点，或对它盘整背驰——三买之后没有新生、是扩展
                                                                           L79 第12段、L86 第21段、L21 第4段
    E1 只看入场后的第一段向上：越过了就进入中枢上移，持有到背驰（L79 第13段"一定要持有到该上移的走势出现背驰"、
    L49 第10段），中间不做短差（L49：中枢上移中不存在理论上的短差机会）。

开关（做对照）：nest_exit=False 不用区间套、只等 30 分钟的背驰卖点；near=False 不看离点位远近；reenter=False 背驰出场后
不回补；stop=False 不用 X0（改用依据的买点失效、撤销就走）；entries 选入场的种类。
"""
from typing import Optional, Sequence

from ..core.bsp import BSKind, BSStatus
from ..core.divergence import DivState, assess_pair, unit_name
from .library import _num, find_down_end, fresh_points, level_name
from .strategy import Strategy

B1, B2, B3, PB = BSKind.B1, BSKind.B2, BSKind.B3, BSKind.PB
S1, S2, S3, PS = BSKind.S1, BSKind.S2, BSKind.S3, BSKind.PS
_DEAD = (BSStatus.FAILED, BSStatus.REVOKED)

L25_EXITS = {
    'X0': ('依据破坏：30 分钟收盘跌回 ZG 之下 / 跌破一买', '实现约定；L20 第9段、L86 第21段、L80 第28段'),
    'E3': ('二卖、三卖成立', 'L49 第9段、L53 第7段'),
    'XN': ('区间套：30 分钟 → 5 分钟 → 1 分钟都是背驰段，1 分钟卖点成立', 'L27 第5段、L61 第5–7段'),
    'XS': ('30 分钟一卖 / 盘卖成立', 'L25 第7段、L24 第10段'),
    'E1': ('入场后第一段向上不创新高或盘整背驰', 'L79 第12段、L86 第21段'),
    'E4': ('依据的买点失效或撤销（stop=False 时）', '实现约定'),
}


def half_hour_close(t) -> bool:
    """这根 1 分钟K线是不是一根 30 分钟K线的最后一根（10:00、10:30、11:00、11:30、13:30、14:00、14:30、15:00）。"""
    if t is None:
        return False
    m, h = t.minute, t.hour
    return m % 30 == 0 and not (h == 9 and m == 30) and not (h == 13 and m == 0)


class _L25Hold:
    """进行中的一笔：point 依据的买点；kind 'B2' / 'B3' / 'B3R'；anchor 决定点位的那段向下走势的终点（1 分钟K线序号）；
    floor 依据破坏的价位（ZG 或一买的点位）；pivot 第一个中枢的序号（B3 被改动后在同一个中枢上换点）；phase 'first' 还在等
    入场后第一段向上、'trend' 已越过（中枢上移，持有到背驰）。"""
    __slots__ = ('point', 'kind', 'anchor', 'floor', 'pivot', 'order', 'filled', 'exiting', 'phase', 'done', 'at')

    def __init__(self, point, kind: str, anchor: int, floor: float, pivot: Optional[int], order, at: int):
        self.point, self.kind, self.anchor, self.floor, self.pivot = point, kind, anchor, floor, pivot
        self.order = order
        self.filled = False
        self.exiting = False
        self.phase = 'first'
        self.done = set()
        self.at = at


class L25Program(Strategy):
    """L25 第7段的策略（见模块说明）。名字默认 'L25@30分钟'；对照版本的后缀：-n 不用区间套、-f 不看远近、-r 不回补、
    -s 不用 X0；只用一种入场的写成 'L25B3@…'、'L25B2@…'。"""

    def __init__(self, level: str = '30分钟', entries: Sequence[str] = ('B2', 'B3'), near: bool = True,
                 nest_exit: bool = True, reenter: bool = True, stop: bool = True, name: Optional[str] = None):
        self.level = level
        self.entries = tuple(entries)
        self.near = near
        self.nest_exit = nest_exit
        self.reenter = reenter
        self.stop = stop
        if name is None:
            tag = '' if set(self.entries) == {'B2', 'B3'} else ''.join(self.entries)
            suf = ''.join(c for c, on in (('n', nest_exit), ('f', near), ('r', reenter), ('s', stop)) if not on)
            name = 'L25%s%s@%s' % (tag, '-' + suf if suf else '', level)
        self.name = name
        self.hold = None               # type: Optional[_L25Hold]
        self.used = set()
        self.traded = set()            # 买过的依据：('P', 中枢序号) / ('B1', 一买序号)
        self.watch = None              # 背驰出场后等回补的中枢序号（B3R）

    def on_start(self, ctx) -> None:
        self.level = level_name(ctx.ml, self.level)

    def describe(self) -> str:
        parts = ['%s：L25 第7段——%s 入场' % (self.level, '、'.join(self.entries)),
                 'X0、E3、%sXS、E1 出场' % ('XN、' if self.nest_exit else '')]
        if self.reenter:
            parts.append('背驰出场后在 B 的三买回补')
        if self.near:
            parts.append('离点位不远才买（L49 第7段）')
        return '，'.join(parts)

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
            if h.kind != 'B3R':
                self.traded.add(self._basis(h.point))
        elif ctx.position == 0:
            self.hold = None

    # ------------------------------------------------------------------ 入场
    @staticmethod
    def _basis(p):
        return ('P', p.pivot.index) if p.kind is B3 else ('B1', p.info.get('basis_index'))

    def _kind(self, p) -> Optional[str]:
        if p.kind is B3:
            if self.watch is not None and p.pivot.index == self.watch:
                return 'B3R' if self.reenter else None
            kind = 'B3' if 'B3' in self.entries and p.info.get('order') == 1 else None
        elif p.kind is B2 and 'B2' in self.entries:
            ok = p.info.get('basis') == 'b1' and p.info.get('position') != 'past'
            kind = 'B2' if ok else None
        else:
            return None
        if kind is not None and self._basis(p) in self.traded:
            return 'AGAIN'
        return kind

    def _bound(self, ctx, p, kind: str) -> Optional[float]:
        """离点位不远的上限：B3 / B3R 是离开段（回试之前那段向上）的高点，B2 是转折后第一段向上的高点。"""
        if kind in ('B3', 'B3R'):
            return p.info.get('leave_ext')
        segs = ctx.ml[self.level].segments
        k = p.info.get('rebound')
        if k is not None and 0 <= k < len(segs):
            return segs[k].high
        return None

    def _enter(self, ctx) -> None:
        r = ctx.up.results.get(self.level)
        if r is None:
            return
        for p in fresh_points(r):
            key = p.index
            if p.side < 0 or key in self.used:
                continue
            kind = self._kind(p)
            if kind is None:
                continue
            self.used.add(key)
            if kind == 'AGAIN':
                ctx.note('AGAIN', '%s %s #%d 成立（%s），但%s上已经买过、卖出：同一个依据不再介入（L79 第15段）' % (
                    self.level, p.kind.short, p.index, _num(p.price),
                    '中枢 #%d' % p.pivot.index if p.kind is B3 else '一买 #%s' % p.info.get('basis_index')))
                continue
            close = ctx.bar.close
            bound = self._bound(ctx, p, kind)
            segs = ctx.ml[self.level].segments
            if self.near and bound is not None and close > bound:
                ctx.note('FAR', '%s %s #%d 成立（%s），但现价 %s 已高过%s %s：离该买点已远，不买（L49 第7段）' % (
                    self.level, p.kind.short, p.index, _num(p.price), _num(close),
                    '回试之前那段向上的高点' if kind != 'B2' else '转折后第一段向上的高点', _num(bound)))
                continue
            k = p.seg + 1
            if self.near and 0 <= p.seg and k < len(segs) and not segs[k].is_open:
                ctx.note('FAR', '%s %s #%d 成立（%s），但点位之后的向上（%s #%d）已经走完：不是刚形成，不买' \
                                '（L49 第7段"最好就是刚形成时介入"）' % (
                                    self.level, p.kind.short, p.index, _num(p.price), unit_name(segs), k))
                continue
            anchor = segs[p.seg].end.raw_index if 0 <= p.seg < len(segs) else p.point_at
            if kind == 'B2':
                floor = p.info.get('basis_price', p.price)
                why = '%s 二买 #%d 成立（%s，依据一买 #%s %s）：一买之后第一次回试，不跌破一买（L25 第7段"同时形成第二类买点"、' \
                      'L17 第13段、L86 第21段）' % (self.level, p.index, _num(p.price), p.info.get('basis_index'), _num(floor))
                piv = None
            else:
                floor = p.info.get('zg', p.pivot.zg)
                piv = p.pivot.index
                if kind == 'B3':
                    why = '%s 三买 #%d 成立（%s，第一个中枢 #%d，回试低点高于 ZG %s）：突破第一个中枢后的第一次回试' \
                          '（L25 第7段"其后突破该中枢"、L79 第14段）' % (self.level, p.index, _num(p.price), piv, _num(floor))
                else:
                    why = '%s 三买 #%d 成立（%s，中枢 #%d 的回试没回到中枢，ZG %s）：背驰卖出后回拉不回 B，回补' \
                          '（L24 第10段"刚好这反而构成该级别的第三类买点"）' % (self.level, p.index, _num(p.price), piv,
                                                               _num(floor))
            meta = {'kind': p.kind.value, 'index': p.index, 'level': self.level, 'price': p.price,
                    'point_base': ctx.ml.extreme_base(self.level, p.point_at, 1, p.price), 'signal_base': ctx.i,
                    'entry': kind}
            o = ctx.buy(1.0, why, kind, meta)
            if o is None:
                return
            self.hold = _L25Hold(p, kind, anchor, floor, piv, o, ctx.i)
            self.watch = None
            ctx.note(kind, why)
            return

    # ------------------------------------------------------------------ 持仓
    def _manage(self, ctx, h: _L25Hold) -> None:
        if not h.filled and not h.order.is_pending:
            ctx.note('IN-', '买单没有成交（%s），放弃这次入场' % (h.order.note or h.order.status))
            self.hold = None
            return
        if h.exiting:
            return
        r = ctx.up.results.get(self.level)
        if r is not None:
            self._follow(ctx, h, r)
        p = h.point
        if self.stop:
            if half_hour_close(ctx.time) and ctx.bar.close < h.floor:
                what = '一买的点位' if h.kind == 'B2' else '第一个中枢的 ZG' if h.kind == 'B3' else '中枢 #%s 的 ZG' % h.pivot
                self._exit(ctx, h, 'X0', '30 分钟K线收盘 %s 跌破%s %s：依据破坏，全部卖出（实现约定；L20 第9段、L86 第21段）' % (
                    _num(ctx.bar.close), what, _num(h.floor)))
                return
        elif p.status in _DEAD:
            self._exit(ctx, h, 'E4', '入场依据 %s %s：依据没有了，全部卖出（实现约定）' % (p.name(), p.status_text()))
            return
        if r is not None:
            for q in fresh_points(r):
                if q.side > 0 or q.point_at <= h.anchor:
                    continue
                if q.kind.cls in (2, 3):
                    self._exit(ctx, h, 'E3', '%s %s #%d 成立（%s）：出现%s，全部卖出（L49 第9段、L53 第7段）' % (
                        self.level, q.kind.short, q.index, _num(q.price), q.kind.label))
                    return
        if self.nest_exit and h.filled and self._nest(ctx, h):
            return
        if r is None:
            return
        for q in fresh_points(r):
            if q.side > 0 or q.point_at <= h.anchor or q.kind not in (S1, PS):
                continue
            self.watch = q.pivot.index
            self._exit(ctx, h, 'XS', '%s %s #%d 成立（%s，中枢 #%d 的离开段背驰）：两个中枢的上涨结束 / 上移出现背驰，先出来' \
                                     '（L25 第7段"出现背驰，这就结束了"、L24 第10段）' % (
                                         self.level, q.kind.short, q.index, _num(q.price), q.pivot.index))
            return
        if h.phase == 'first' and r.segment is not None and r.segment.changes:
            self._e1(ctx, h)

    def _follow(self, ctx, h: _L25Hold, r) -> None:
        """同一个中枢上另起的三买（决定点位的那段回试被改动：回试继续往下，或走势重新划分后换了一段），仍不碰中枢：
        持仓跟到新的点，不买不卖。"""
        if h.pivot is None:
            return
        for q in fresh_points(r):
            if q.kind is B3 and q.pivot.index == h.pivot and q is not h.point and q.point_at > h.point.point_at:
                segs = ctx.ml[self.level].segments
                h.point = q
                h.anchor = segs[q.seg].end.raw_index if 0 <= q.seg < len(segs) else q.point_at
                h.phase = 'first'
                ctx.note('MV', '%s 三买改为 #%d（%s）：中枢 #%d 上的三买被改动（决定点位的回试变了），仍不碰中枢，依据还在，继续持有' % (
                    self.level, q.index, _num(q.price), h.pivot))

    def _e1(self, ctx, h: _L25Hold) -> None:
        an = ctx.ml[self.level]
        segs = an.segments
        j = find_down_end(segs, h.anchor)
        if j is None or j + 1 >= len(segs) or j < 1:
            return
        k = j + 1
        s = segs[k]
        if s.is_open or int(s.direction) < 0:
            return
        sig = (s.start.raw_index, s.end.raw_index)
        if sig in h.done:
            return
        h.done.add(sig)
        nm = unit_name(segs)
        cp = assess_pair(segs, k, 1, an.div_macd, 1, nm, k - 2)
        if cp is None:
            return
        if cp.state is DivState.DENIED:
            h.phase = 'trend'
            ctx.note('E1+', '%s #%d（入场后第一段向上）越过 #%d 的高点 %s、力度不弱：中枢上移，持有到背驰（L79 第13段）' % (
                nm, k, k - 2, _num(segs[k - 2].high)))
            return
        if cp.state is DivState.WATCH:
            why = '%s #%d（入场后第一段向上）高点 %s 没越过 #%d 起的最高 %s：新的次级别向上不能新高' % (
                nm, k, _num(s.high), k - 2, _num(getattr(cp, 'before', segs[k - 2].high)))
        else:
            why = '%s #%d（入场后第一段向上）创新高 %s，但对 #%d 盘整背驰（%s）' % (nm, k, _num(s.high), k - 2, cp.force_text())
        self._exit(ctx, h, 'E1', why + '，全部卖出（L79 第12段、L86 第21段）')

    def _nest(self, ctx, h: _L25Hold) -> bool:
        """区间套出场：1 分钟级别刚成立一卖或盘卖，从 30 分钟级别往下各级同一个极值上都是向上的背驰段。"""
        ml = ctx.ml
        base = ml.base
        pts = [q for q in fresh_points(ctx.up.results.get(base)) if q.side < 0 and q.kind in (S1, PS)]
        if not pts:
            return False
        ch = ml.nest(self.level)
        want = ml.freqs.index(self.level) + 1
        if len(ch.nodes) != want or not all(nd.is_candidate for nd in ch.nodes):
            return False
        rec = ch.nodes[0].record
        if rec is None or rec.direction < 0 or rec.c.end.raw_index <= h.anchor:
            return False
        last = ch.nodes[-1].record
        for q in pts:
            if q.record is last:
                kind = getattr(getattr(ch.nodes[0], 'cmp', None), 'kind', None)
                self.watch = rec.pivot.index
                self._exit(ctx, h, 'XN', '%s %s #%d 成立（%s），区间套 %s：%s 中枢 #%d 的离开段%s，背驰点用小级别定位，先出来' \
                                         '（L27 第5段、L61 第5–7段、L25 第7段）' % (
                                             base, q.kind.short, q.index, _num(q.price),
                                             ' → '.join('%s 背驰段' % nd.level for nd in ch.nodes), self.level,
                                             rec.pivot.index, '趋势背驰' if getattr(kind, 'value', '') == 'trend' else '背驰'))
                return True
        return False

    def _exit(self, ctx, h: _L25Hold, code: str, why: str) -> None:
        if not h.filled:
            ctx.cancel(side=1, note=why)
            ctx.note(code, '买单还没成交就出现出场信号，撤单：' + why)
            self.hold = None
            return
        ctx.cancel(side=-1, note='改为全部卖出')
        ctx.sell(1.0, why, code)
        h.exiting = True
        ctx.note(code, why)


def l25_strategies(level: str = '30分钟', baseline: bool = True) -> list:
    """专题 2 统计用：完整的 L25 程式与各项对照，加 Step 10 的 B3、B3+x 与买入持有。"""
    from .library import BuyAndHold, ChanProgram
    out = [L25Program(level), L25Program(level, nest_exit=False), L25Program(level, near=False),
           L25Program(level, reenter=False), L25Program(level, stop=False),
           L25Program(level, entries=('B3',)), L25Program(level, entries=('B2',))]
    if baseline:
        out += [ChanProgram(level, 'B3'), ChanProgram(level, 'B3', nested_exit=True), BuyAndHold()]
    return out
