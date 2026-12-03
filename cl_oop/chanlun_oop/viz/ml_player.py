# -*- coding: utf-8 -*-
"""
Step 9 回放页的数据（DATA.ml）：多级别联立按最小周期的K线逐根重放。

    rep = MultiLevelReplay(df_1min, ('1min', '5min', '30min'), symbol='300308.SZ')
    data = rep.build()        # 放进回放页（AlgorithmPlayer 的 ml_data）

一步 = 窗口里的一根最小周期K线，在它上面某一级的 L91 笔状态变了，或者当下的跨周期区间套变了（第一步是窗口的起点）。
各级的K线、笔、线段、中枢都换算到最小周期K线的序号上，画在同一根横轴上；笔、线段的端点放在极值实际出现的那根最小周期
K线上（MultiLevelAnalyzer.extreme_base）。大一级的K线走完才喂进去（没有未来函数），页面上还没走完的那根画成虚影。

区间套从哪一级开始（top）：默认先把全部数据跑一遍，看从哪一级开始的区间套最深——层数按"每一级算两层、最小周期图里的
线段层和笔层各算一层"比较（同样深取大的那一级）；窗口取那一次最深的区间套：从最大一级的 c 的起点往前一点，到它出现
之后 after 根。也可以用 window=(起, 止) 直接给最小周期K线的序号、用 top 指定起点级别。
"""
from math import ceil
from typing import Dict, List, Optional, Sequence, Tuple

from ..core.enums import Direction
from ..core.multilevel import GRADE_DOWN, GRADE_UP, STAGE_LABEL, STAGE_QUOTE, STATE_WORD, diagnose, live_chain
from ..core.pivot import PivotStatus
from ..core.segment import SegmentStatus
from ..core.stroke import StrokeStatus
from ..data.base import normalize_frame
from ..multilevel import MultiLevelAnalyzer

_ST = {StrokeStatus.CONFIRMED: 'c', StrokeStatus.ENDED: 'e', StrokeStatus.OPEN: 'o'}
_SG = {SegmentStatus.CONFIRMED: 'c', SegmentStatus.ENDED: 'e', SegmentStatus.OPEN: 'o'}
_PV = {PivotStatus.CONFIRMED: 'c', PivotStatus.ENDED: 'e', PivotStatus.EXTENDING: 'x'}
_THIRD = {'candidate': 0, 'ended': 1, 'confirmed': 2}
STAGE_QUOTES = {'calm': ['L91-12'], 'warn': ['L91-14'], 'alert': ['L91-14'], 'sick': ['L91-15'],
                'hold': ['L91-16'], 'turning': ['L91-16']}
ACTION_LABEL = {'start': '回放起点', 'nest': '区间套变了', 'turn': '大一级转向', 'top': '大一级出现分型构造',
                'resume': '大一级分型构造失败', 'stage': '相邻两级的组合变了', 'st': '笔状态变了'}


def _short_time(t) -> str:
    s = str(t)
    return s[5:16] if len(s) >= 16 else s


def _code(s) -> Optional[list]:
    return [int(s.direction), s.phase] if s is not None else None


def _sc(s) -> str:
    return s.code if s is not None else '—'


def _dirword(d: int) -> str:
    return '向上' if d > 0 else '向下'


def _st(d: int, ph: int) -> str:
    return '(%d,%d)' % (d, ph)


def chain_score(ch) -> Tuple[int, int]:
    """区间套的深浅：(从最大一级起连续是背驰段的级别数 × 2 + 最小周期图里连续是背驰段的线段层、笔层数, 级别数)。"""
    n = 0
    for nd in ch.nodes:
        if not nd.is_candidate:
            return n * 2, n
        n += 1
    k = 0
    for cp in ch.inner:
        if not cp.is_candidate:
            break
        k += 1
    return n * 2 + k, n


class LevelSnapshot:
    """把各级的笔、线段、中枢和当下的区间套换算成回放页的行，横轴是最小周期K线的序号。
    k0：各级从哪根K线起算（窗口起点所在的那根），更早结束的笔、线段、中枢不要。

        笔、线段  [起点, 起点价, 终点, 终点价, 状态 c/e/o]（端点放在极值实际出现的那根最小周期K线上）
        中枢      [序号, 起点, 震荡终点, ZD, ZG, DD, GG, 状态 c/e/x, 第三类买卖点 [方向, 点位, 价格, 0/1/2] 或 None]
        区间套    {'n': [[级别, 状态, 在里面, 记录序号, b, c, B（中枢的前 7 项）, 种类, 弱于 b, 方向, c 起止时刻], ...],
                   'in': [[层, 状态, b, c, 弱于 b], ...]（最小周期图里的线段层、笔层）, 'd': 深度}"""

    def __init__(self, ml, freqs: Sequence[str], k0: Sequence[int]):
        self.ml = ml
        self.freqs = tuple(freqs)
        self.k0 = list(k0)
        self._xc = {}

    def x(self, li: int, k: int, side: int, price: float) -> int:
        """第 li 级第 k 根K线上的极值（side > 0 低点、< 0 高点）在哪根最小周期K线（带缓存）。"""
        if li == 0:
            return k
        key = (li, k, side, price)
        x = self._xc.get(key)
        if x is None:
            x = self._xc[key] = self.ml.extreme_base(self.freqs[li], k, side, price)
        return x

    def leg(self, li: int, leg) -> list:
        up = leg.direction > 0
        return [self.x(li, leg.start.raw_index, 1 if up else -1, leg.start.price), leg.start.price,
                self.x(li, leg.end.raw_index, -1 if up else 1, leg.end.price), leg.end.price]

    def line(self, li: int, s) -> list:
        up = s.end.price > s.start.price
        return [self.x(li, s.start.raw_index, 1 if up else -1, s.start.price), s.start.price,
                self.x(li, s.end.raw_index, -1 if up else 1, s.end.price), s.end.price]

    def pivot(self, li: int, p) -> list:
        up0 = p.parts[0].direction is Direction.UP
        up1 = p.swings[-1].direction is Direction.UP
        x0 = self.x(li, p.start.raw_index, 1 if up0 else -1, p.start.price)
        x1 = self.x(li, p.end.raw_index, -1 if up1 else 1, p.end.price)
        t = p.third
        th = None
        if t is not None:
            th = [t.kind, self.x(li, t.point.raw_index, 1 if t.kind > 0 else -1, t.price), t.price, _THIRD[t.status]]
        return [p.index, x0, x1, p.zd, p.zg, p.dd, p.gg, _PV[p.status], th]

    def rows(self, li: int) -> Tuple[list, list, list]:
        """第 li 级当下的 (笔, 线段, 中枢)。"""
        an = self.ml[self.freqs[li]]
        k0 = self.k0[li]
        sk = []
        for s in reversed(an.strokes):
            if s.end.raw_index < k0:
                break
            sk.append(self.line(li, s) + [_ST[s.status]])
        sk.reverse()
        sg = []
        for g in reversed(an.segments):
            if g.end.raw_index < k0:
                break
            sg.append(self.line(li, g) + [_SG[g.status]])
        sg.reverse()
        pv = []
        for p in reversed(an.pivots):                 # 中枢按时间先后，震荡的终点不会倒退
            if p.end.raw_index < k0:
                break
            pv.append(self.pivot(li, p))
        pv.reverse()
        return sk, sg, pv

    def nest(self, ch) -> dict:
        """当下的区间套（CrossNest）。"""
        nodes = []
        for nd in ch.nodes:
            li = self.freqs.index(nd.level)
            r = nd.record
            if r is None:
                nodes.append([li, nd.state, 0, -1, None, None, None, '', None, 0, None])
                continue
            cp = nd.cmp
            c = self.leg(li, cp.c if cp is not None else r.c)
            bars = self.ml.raw_bars
            nodes.append([li, nd.state, int(nd.inside), r.index, self.leg(li, cp.b) if cp is not None else None,
                          c, self.pivot(li, r.pivot)[:7], cp.kind.value[0] if cp is not None else '',
                          [int(x) for x in cp.weaker] if cp is not None else None, r.direction,
                          [str(bars[c[0]].time)[5:16], str(bars[c[2]].time)[5:16]]])
        inner = [[cp.layer, cp.state.value, self.leg(0, cp.b), self.leg(0, cp.c), [int(x) for x in cp.weaker]]
                 for cp in ch.inner]
        return {'n': nodes, 'in': inner, 'd': ch.depth}


class MultiLevelReplay:
    """Step 9 回放数据。df 是最小周期（freqs[0]）的K线表；config 各级共用（与回放页其它标签页相同）。"""

    def __init__(self, df, freqs: Sequence[str] = ('1min', '5min', '30min'), config=None, symbol: str = '',
                 name: str = '', window: Optional[Tuple[int, int]] = None, top: Optional[str] = None,
                 before: int = 150, after: int = 700, min_len: int = 2400, max_len: int = 3600, columns: int = 1400):
        self.df = normalize_frame(df)
        self.freqs = tuple(freqs)
        if len(self.freqs) < 2:
            raise ValueError('多级别联立至少要两个周期')
        if top is not None and top not in self.freqs[1:]:
            raise ValueError('区间套的起点级别要是 %s 之一' % ' '.join(self.freqs[1:]))
        self.config = config
        self.symbol = symbol
        self.name = name
        self.columns = columns
        self.n = len(self.df)
        self.after = after
        self.picked = None                 # 自动选窗口时选中的那一次区间套：(最小周期K线, CrossNest)
        self.checks = []
        self.tops = {}
        self.top = top
        self.window = self._pick(window, top, before, after, min_len, max_len)

    # ------------------------------------------------------------------ 第一遍：选窗口
    def _pick(self, window, top, before, after, min_len, max_len) -> Tuple[int, int]:
        n = self.n
        if window is not None and top is not None:
            a, b = window
            return max(0, a), min(n - 1, b)
        ml = MultiLevelAnalyzer(self.freqs, self.config, self.symbol, track_nest=False)
        tops = [top] if top is not None else list(self.freqs[1:])
        best = {t: None for t in tops}
        sig = {t: None for t in tops}
        lo, hi = (window if window is not None else (0, n - 1))
        for up in ml.iter_feed(self.df):
            i = up.at
            if not ml._nest_may_change(up.results):
                continue
            for t in tops:
                ch = live_chain(ml, self.freqs, t)
                if ch.signature == sig[t]:
                    continue
                sig[t] = ch.signature
                if not ch.nodes or not (lo <= i <= hi):
                    continue
                score, levels = chain_score(ch)
                key = (score, int(i + after < n), sum(1 for nd in ch.nodes if nd.inside), i)
                if best[t] is None or key >= best[t][0]:
                    best[t] = (key, i, ch)
        self.checks = self._check_summary(ml)
        self.tops = {t: (v[0][0] if v is not None else 0) for t, v in best.items()}
        if self.top is None:                 # 最深的；同样深取大的那一级
            order = sorted(tops, key=lambda t: (best[t][0][0] if best[t] is not None else -1,
                                                self.freqs.index(t)), reverse=True)
            self.top = order[0]
        pick = best[self.top]
        if window is not None:
            a, b = window
            if pick is not None:
                self.picked = (pick[1], pick[2])
            return max(0, a), min(n - 1, b)
        if pick is None or pick[0][0] == 0:
            return max(0, n - min_len), n - 1
        i, ch = pick[1], pick[2]
        self.picked = (i, ch)
        c0 = ch.nodes[0].span[0]
        b = min(n - 1, i + after)
        a = max(0, min(c0 - before, b - min_len + 1))
        if b - a + 1 > max_len:
            a = b - max_len + 1
        return a, b

    def _check_summary(self, ml) -> List[list]:
        """全部数据上的 L91 第13段、L102 第11段检验（每对相邻两级）。"""
        out = []
        for hi, lo in reversed(ml.adjacent()):
            cs = ml.turn_checks(hi, lo)
            top = [c for c in cs if c.kind == 'top']
            turn = [c for c in cs if c.kind == 'turn']
            rv = sum(1 for c in top if c.verdict == 'reversed')
            tp = sum(1 for c in top if c.verdict == 'topping')
            led = sum(1 for c in turn if c.verdict == 'led')
            out.append([hi, lo, len(top), rv, tp, len(top) - rv - tp, len(turn), led])
        return out

    # ------------------------------------------------------------------ 第二遍：重放窗口
    def build(self) -> dict:
        w0, w1 = self.window
        F = self.freqs
        self.ml = ml = MultiLevelAnalyzer(F, self.config, self.symbol, track_nest=False)
        it = ml.iter_feed(self.df)
        for _ in range(w0):
            next(it)
        snap = None
        prev_rows = [([], [], []) for _ in F]
        dirty = [True] * len(F)
        pairs = ml.adjacent()
        ch = live_chain(ml, F, self.top)
        prev_sig = ch.signature
        prev_nest = None
        prev_pd = [self._pair(hi, lo) for hi, lo in pairs]
        mx0 = [_code(ml.matrix.states[f]) for f in F]
        pd0 = [[p.stage, p.grade or 0] if p is not None else None for p in prev_pd]
        steps = []
        start_step = None
        for k in range(w0, w1 + 1):
            up = next(it)
            if k == w0:
                self.k0 = [ml.level_index(f, w0) for f in F]
                self.snap = snap = LevelSnapshot(ml, F, self.k0)
            for f in up.results:
                dirty[F.index(f)] = True
            nest_changed = False
            if ml._nest_may_change(up.results):
                c2 = live_chain(ml, F, self.top)
                if c2.signature != prev_sig:
                    ch, prev_sig, nest_changed = c2, c2.signature, True
                else:
                    ch = c2                                    # 同一个区间套，c 可能又延伸了
            if k != w0 and not up.changes and not nest_changed:
                continue
            step = {'i': k, 't': _short_time(ml.raw_bars[k].time)}
            for key, j in (('sk', 0), ('sg', 1), ('pv', 2)):
                step[key] = [None] * len(F)
            for li in range(len(F)):
                if not dirty[li]:
                    continue
                dirty[li] = False
                rows = snap.rows(li)
                for key, j in (('sk', 0), ('sg', 1), ('pv', 2)):
                    old, new = prev_rows[li][j], rows[j]
                    keep = 0
                    m = min(len(old), len(new))
                    while keep < m and old[keep] == new[keep]:
                        keep += 1
                    if keep < len(old) or keep < len(new) or k == w0:
                        step[key][li] = [keep, new[keep:]]
                prev_rows[li] = rows
            ns = snap.nest(ch)
            if ns != prev_nest:
                step['ns'] = ns
                prev_nest = ns
            pd = [self._pair(hi, lo) for hi, lo in pairs]
            step['mx'] = [_code(ml.matrix.states[f]) for f in F]
            step['pd'] = [[p.stage, p.grade or 0] if p is not None else None for p in pd]
            self._explain(step, up, ch, nest_changed, prev_pd, pd, k == w0)
            if nest_changed and self.picked is not None and k == self.picked[0]:
                start_step = len(steps)
            steps.append(step)
            prev_pd = pd
        if start_step is None:
            best = None
            for j, st in enumerate(steps):
                if st['a10'] == 'nest':
                    key = (st['ns']['d'] if 'ns' in st else 0, j)
                    if best is None or key[0] > best[0]:
                        best = (key[0], j)
            start_step = best[1] if best is not None else 0
        return self._data(steps, start_step, mx0, pd0)

    def _pair(self, hi: str, lo: str):
        S = self.ml.matrix.states
        return diagnose(hi, lo, S[hi], S[lo])

    # ------------------------------------------------------------------ 说明
    def _explain(self, step: dict, up, ch, nest_changed: bool, prev_pd: list, pd: list, first: bool) -> None:
        ml, F = self.ml, self.freqs
        base = F[0]
        changes = sorted(up.changes, key=lambda c: -F.index(c.level))       # 大的级别先说
        parts, quotes = [], []
        action, pill = 'st', ''
        checks = []
        if first:
            action, pill = 'start', '回放起点'
            parts.append('回放从 %s 第 #%d 根K线开始（%s）。各级的笔状态：%s。' % (
                base, step['i'], step['t'], '，'.join('%s %s' % (f, _sc(ml.matrix.states[f])) for f in F)))
            quotes += ['L91-17', 'L91-20', 'L81-25']
        for c in changes:
            path = c.path()
            if not path:
                continue
            to = c.to
            li = F.index(c.level)
            if c.level == base:
                parts.append('%s 的笔状态 %s：%s。' % (c.level, ' → '.join(s.code for s in path), to.label))
            else:
                a, b = ml.bar_span(c.level, c.bar)
                parts.append('%s 第 %d 根K线走完（%s #%d–#%d），笔状态 %s：%s。' % (
                    c.level, c.bar, base, a, b, ' → '.join(s.code for s in path), to.label))
            if li == 0:
                continue
            lower = F[li - 1]
            for s0, s1 in zip(path, path[1:]):
                d = int(s0.direction)
                if s0.phase == 1 and s1.phase == 0 and int(s1.direction) == d:          # (d,1) → (d,0)
                    span = ml.bar_span(c.level, c.bar)
                    seen = ml.matrix.visited(lower, span[0] - 1, c.at)
                    codes = []
                    for s in seen:
                        if s.code not in codes:
                            codes.append(s.code)
                    if any(int(s.direction) != d for s in seen):
                        v, short = ('到过反向的 %s——就是原文说的“在绝大多数的情况下，都是必然要出现”的那种' % _st(-d, 1),
                                    '小一级到过反向')
                    elif any(s.phase == 0 for s in seen):
                        v, short = ('只到过同向的分型构造 %s，没有到过反向' % _st(d, 0), '小一级只到过同向的分型构造')
                    else:
                        v, short = ('%s 和 %s 都没有到过——原文说不会这样；两个周期的图本来就不保证严格嵌套（2007-09-26 答疑4）' % (
                            _st(d, 0), _st(-d, 1)), '小一级都没有到过')
                        quotes.append('0926-a4')
                    parts.append('要 %s 从 %s 变成 %s，%s 至少要出现 %s 或 %s（L91 第13段）：这根 %s K线里 %s 到过 %s，%s。' % (
                        c.level, _st(d, 1), _st(d, 0), lower, _st(d, 0), _st(-d, 1), c.level, lower,
                        '、'.join(codes) or '—', v))
                    checks.append(['L91 第13段', '%s %s→%s：%s' % (c.level, _st(d, 1), _st(d, 0), short)])
                    quotes.append('L91-13')
                    if action not in ('turn',):
                        action, pill = 'top', '%s %s → %s' % (c.level, _st(d, 1), _st(d, 0))
                elif int(s1.direction) != d:                                            # 转为反向笔
                    span = ml.bar_span(c.level, c.bar)
                    e0 = c.ref[0] if c.ref is not None else span[0]
                    seen = ml.matrix.visited(lower, e0, c.at)
                    led = any(int(s.direction) != d for s in seen)
                    if led:
                        v = '%s 已经先转为%s' % (lower, _dirword(-d))
                    else:
                        v = ('%s 一直没有转为%s——原文说“绝对不可能”，这里是两个周期的图没有严格嵌套'
                             '（2007-09-26 答疑4：“为什么要一致？”）' % (lower, _dirword(-d)))
                        quotes.append('0926-a4')
                    parts.append('%s 转为%s笔：这一笔的起点（%s 刚才的极值）在 %s #%d，从那里到现在，%s。L102 第11段：“任何高级别的'
                                 '改变都必须先从低级别开始”。' % (c.level, _dirword(-d), c.level, base, e0, v))
                    checks.append(['L102 第11段', '%s 转为%s：%s' % (c.level, _dirword(-d),
                                                                 '小一级先转向' if led else '小一级没有先转向')])
                    quotes.append('L102-11')
                    action, pill = 'turn', '%s 转为%s笔 %s' % (c.level, _dirword(-d), _st(-d, 1))
                elif s0.phase == 0 and s1.phase == 1 and int(s1.direction) == d and action == 'st':
                    action, pill = 'resume', '%s %s → %s' % (c.level, _st(d, 0), _st(d, 1))
                    parts.append('%s 的分型构造没有成功，原来的%s笔继续延伸（L91 第11段：%s 之后可以接 %s）。' % (
                        c.level, _dirword(d), _st(d, 0), _st(d, 1)))
                    quotes.append('L91-11')
        # 相邻两级的组合
        changed = []
        for j, ((hi, lo), p) in enumerate(zip(self.ml.adjacent(), pd)):
            q = prev_pd[j]
            if p is None:
                continue
            if first or q is None or (q.stage, q.grade) != (p.stage, p.grade):
                changed.append((hi, lo, p))
        for hi, lo, p in sorted(changed, key=lambda x: -F.index(x[0])):
            parts.append('%s / %s：%s。' % (hi, lo, p.text()))
            quotes += STAGE_QUOTES[p.stage]
        if changed and action == 'st':
            top_pair = changed[0]
            if F.index(top_pair[0]) >= 2 or len(F) == 2:
                action, pill = 'stage', '%s / %s：%s' % (top_pair[0], top_pair[1], top_pair[2].label.split('：')[0])
        if not changed and not first and changes and all(c.level == base for c in changes):
            hi = F[1]
            h = ml.matrix.states[hi]
            p = pd[0]                                                   # (F[1], F[0]) 这一对
            if h is not None and h.phase == 1:
                parts.append('%s 在 %s 延伸，%s 的这次变化还不足以改变它（L91 第12段：过滤作用）。' % (hi, h.code, base))
                quotes.append('L91-12')
            elif p is not None:
                parts.append('%s / %s 的组合没有变，还是“%s”（%s）。' % (hi, base, p.label, STAGE_QUOTE[p.stage]))
                quotes += STAGE_QUOTES[p.stage]
        if action == 'st' and changes:
            c = changes[0]
            pill = '%s %s' % (c.level, ' → '.join(s.code for s in c.path()[-2:]))
        # 区间套
        if nest_changed or first:
            parts.append(self._nest_text(ch, first))
            if nest_changed and not first:
                action, pill = 'nest', '区间套 · 深度 %d' % ch.depth
                quotes = ['L27-5', 'L27-4'] + (['L27-5n'] if ch.depth >= 2 * len(ch.nodes) else []) + ['L86-11'] + quotes
        if not quotes:
            quotes = ['L91-8', 'L91-11']
        seen_q = []
        for q in quotes:
            if q not in seen_q:
                seen_q.append(q)
        step.update(a10=action, pl=pill or ACTION_LABEL[action], s10=''.join(parts), q10=seen_q[:5])
        if checks:
            step['ck'] = checks

    def _nest_text(self, ch, first: bool) -> str:
        head = '当下的区间套（从 %s 开始）：' % self.top if first else '区间套变了（从 %s 开始）：' % self.top
        if not ch.nodes:
            return head + '%s 当下没有离开中枢的走势，谈不上背驰段。' % self.top
        txt = head + ch.text() + '。'
        n = 0
        for nd in ch.nodes:
            if not nd.is_candidate:
                break
            n += 1
        if n == 0:
            nd = ch.nodes[0]
            return txt + '%s 这一层%s，还谈不上往下套（L27 第5段：先找到大级别的背驰段）。' % (nd.level, STATE_WORD[nd.state])
        if n < len(ch.nodes):
            nd = ch.nodes[n]
            return txt + '从 %s 往下连续 %d 级是背驰段，到 %s 这一级%s。' % (ch.nodes[0].level, n, nd.level, STATE_WORD[nd.state])
        k = 0
        for cp in ch.inner:
            if not cp.is_candidate:
                break
            k += 1
        inner = '，再往里 %s 图上的%s也是背驰段' % (ch.nodes[-1].level, '线段层、笔层' if k == 2 else '线段层') if k else ''
        return txt + '各级的背驰段一层套一层%s——转折点就在最里面那一层的范围里（L27 第5段），这一层通常只有几分钟到几十分钟。' % inner

    # ------------------------------------------------------------------ 汇总
    def _data(self, steps: list, start: int, mx0: list, pd0: list) -> dict:
        ml, F = self.ml, self.freqs
        w0, w1 = self.window
        raws = ml.raw_bars[w0:w1 + 1]
        per = max(1, int(ceil(len(raws) / float(self.columns))))
        base = []
        for k in range(0, len(raws), per):
            g = raws[k:k + per]
            base.append([g[0].index, max(b.high for b in g), min(b.low for b in g), g[-1].index, _short_time(g[0].time)])
        lv = [None]
        for f in F[1:]:
            an = ml[f]
            rows = []
            for k, (a, b) in enumerate(ml.spans[f]):
                if b < w0 or a > w1:
                    continue
                r = an.raw_bars[k]
                rows.append([a, b, r.high, r.low])
            lv.append(rows)
        counts = {f: 0 for f in F}
        for c in ml.matrix.log:
            if w0 <= c.at <= w1:
                counts[c.level] += 1
        nests = [st for st in steps if st['a10'] == 'nest']
        return {
            'meta': {'symbol': self.symbol, 'name': self.name, 'freqs': list(F), 'top': self.top,
                     'start': w0, 'end': w1, 'from': str(raws[0].time)[:16], 'to': str(raws[-1].time)[:16],
                     'per': per, 'total': self.n, 'bars': {f: len(ml[f].raw_bars) for f in F},
                     'counts': counts, 'nests': len(nests),
                     'depth': max([st['ns']['d'] for st in steps if 'ns' in st] or [0]),
                     'tops': self.tops, 'checks': self.checks, 'start_step': start, 'mx0': mx0, 'pd0': pd0,
                     'pairs': [[hi, lo] for hi, lo in ml.adjacent()],
                     'stages': STAGE_LABEL, 'squote': STAGE_QUOTE, 'words': STATE_WORD,
                     'grades': {'up': GRADE_UP, 'down': GRADE_DOWN}},
            'base': base,                  # [首根序号, 高, 低, 末根序号, 首根时间]
            'lv': lv,                      # 各级：[第一根最小周期K线, 最后一根, 高, 低]
            'steps': steps,
        }


def build_ml_data(df, freqs=('1min', '5min', '30min'), config=None, symbol: str = '', name: str = '', window=None,
                  top: Optional[str] = None) -> dict:
    return MultiLevelReplay(df, freqs, config, symbol, name, window, top).build()
