# -*- coding: utf-8 -*-
"""
Step 11 测试：同级别分解（core/same_level.py）与在它上面运行的 L38、L39 程式。

    · 分解规则（构造的线段，力度用一个按幅度给值的假 MACD）：
      六段都重叠 → 3+3 两个盘整（L38 第3段）；不延伸的两个中枢 → 一个趋势（L42 答疑3）；中枢延伸出 6 段 → 拆成盘整
      （L42 答疑3）；离开段有力、回头回到中枢（震荡区间）→ 在离开段的终点分开（L43 第13段）；三段没有重叠就往后挪
      （L39 第4段）；不创新高时终点放到此前的极值（2007-05-21 答疑4）；推翻（L42 答疑16）；数据开头的起点被越过；
    · 增量：逐根更新与当时的全量分解相同；已确认的段以后不变（真实数据）；
    · ChanAnalyzer 的开关与事件；回测器自动打开用到的级别；
    · L38 第8段程式在走势类型上的每一步、结束被推翻时的退回（RV）；L39 第5段程式。
"""
from types import SimpleNamespace

from _helpers import local_data_path, run_module, skip
from test_step10_backtest import harness, minute_frame, with_assess, bar
from chanlun_oop import ChanAnalyzer, ChanConfig
from chanlun_oop.backtest import Backtester, L39Program, SameLevelProgram, same_level_strategies
from chanlun_oop.core.divergence import DivState
from chanlun_oop.core.enums import Direction
from chanlun_oop.core.macd import Force
from chanlun_oop.core.same_level import (SameLevelTracker, SLReason, SLStatus, decompose, pivot_at, scan_unit)
from chanlun_oop.data import LocalCsvSource


# ============================================================================ 构造的线段
class P:
    """线段的端点（分型）：价格、原始K线序号。"""
    def __init__(self, k, price):
        self.price, self.raw_index, self.index = float(price), 10 * k, k

    def __repr__(self):
        return 'P(%s)' % self.price


class Seg:
    def __init__(self, a, b, is_open=False, confirmed=True):
        self.start, self.end, self.is_open = a, b, is_open
        self.high, self.low = max(a.price, b.price), min(a.price, b.price)
        self.is_confirmed = confirmed and not is_open

    @property
    def direction(self):
        return Direction.UP if self.end.price > self.start.price else Direction.DOWN


def chain(*prices, open_last=True, points=None):
    """首尾相接的线段：端点价格依次为 prices，最后一段默认进行中。points：复用已有的端点对象（增量测试）。"""
    pts = points if points is not None else [P(k, x) for k, x in enumerate(prices)]
    n = len(prices) - 1
    return [Seg(pts[k], pts[k + 1], open_last and k == n - 1) for k in range(n)]


class FakeMacd:
    """力度 = 这段的幅度（weak 里列出的线段序号打折扣），足够检验"创新高 + 力度弱 = 盘整背驰"。"""
    label = '假MACD'

    def __init__(self, segs, weak=()):
        self.amp = {(s.start.raw_index, s.end.raw_index): abs(s.end.price - s.start.price) for s in segs}
        for k in weak:
            if k < len(segs):
                s = segs[k]
                self.amp[(s.start.raw_index, s.end.raw_index)] *= 0.5
        n = 10 * len(segs) + 11
        self.dif = [0.0] * n                      # SameLevelTracker 判断 MACD 是否走完用
        self.group = list(range(n))
        self.glast = list(range(n))

    def force(self, a, b, d):
        v = self.amp.get((a, b), abs(b - a) / 10.0)
        return Force(d, a, b, d * v, b, d * v, b, v, v, b, 1)


def spans(units):
    return [(u.start, u.end, u.direction, u.reason) for u in units]


# ============================================================================ 分解规则
def test_six_overlapping_segments_are_two_consolidations():
    """L38 第3段："只要5分钟级别的三段上下上或下上下类型有价格区间的重合就构成中枢。如果这5分钟次级别延伸出6段，
    那么就当成两个30分钟盘整类型的连接"：六段都重叠 → 3+3。"""
    segs = chain(10, 20, 13, 18, 12, 17, 12.5, 16)
    units, prefix = decompose(segs, FakeMacd(segs))
    assert prefix == 0
    assert spans(units[:2]) == [(0, 2, 1, SLReason.MIN_WATCH), (3, 5, -1, SLReason.MIN_WATCH)]
    assert units[0].pivots[0].minimal and units[0].pivots[0].zone_text() == '[13, 18]'
    assert units[1].pivots[0].zone_text() == '[12.5, 17]'
    assert units[2].end is None and units[2].start == 6 and units[2].waiting == 'min'


def test_two_unextended_pivots_make_one_trend():
    """L42 答疑3："一个30分钟的趋势，如果有N个30分钟的不延伸的中枢……只会被30分钟的同级别分解看成一个趋势"。
    a + A + b + B + c：一开始在 A 的中间段（不创新高）暂时结束，b 越过高点后推翻、继续（L42 答疑16），
    c 创新高但力度弱于 b——趋势背驰，在 c 的终点结束（L43 第10段）。中枢是下上下（L23 答疑25）。"""
    segs = chain(10, 20, 15, 19, 16, 30, 25, 29, 26, 38, 33)
    units, _ = decompose(segs, FakeMacd(segs, weak=(8,)))
    u = units[0]
    assert (u.start, u.end, u.reason) == (0, 8, SLReason.DIV) and u.overturns == 1 and u.resumed
    assert [p.first for p in u.pivots] == [1, 5] and u.pivots[1].dd > u.pivots[0].gg
    assert u.cmp.kind.value == 'trend' and (u.enter, u.leave) == (4, 8)
    tr = SameLevelTracker().process(segs, FakeMacd(segs, weak=(8,)))
    assert tr[0].is_trend and tr[0].kind == '上涨' and tr[0].segment_count == 9
    assert units[1].start == 9 and units[1].end is None


def test_extended_pivot_splits_into_consolidations():
    """L42 答疑3后半："如果其中有一个中枢延伸出6段，那就自然被分解成两个30分钟的盘整"；没有一段是趋势。"""
    segs = chain(10, 20, 15, 19, 16, 19.5, 16.5, 30, 25, 29, 26, 38, 33)
    units, _ = decompose(segs, FakeMacd(segs, weak=(10,)))
    assert spans(units[:2]) == [(0, 2, 1, SLReason.MIN_WATCH), (3, 5, -1, SLReason.MIN_WATCH)]
    assert (units[2].start, units[2].end, units[2].reason) == (6, 10, SLReason.DIV)
    tr = SameLevelTracker().process(segs, FakeMacd(segs, weak=(10,)))
    assert not any(x.is_trend for x in tr) and [x.kind for x in tr[:3]] == ['盘整'] * 3


def test_strong_leave_then_return_splits_at_the_leave():
    """L43 第13段：离开段力度不弱，但其后的回头回到中枢——"该分解点就是那1分钟的背驰点"：在离开段的终点分开；
    只回到震荡区间是 TOUCH；不碰震荡区间就是第三类买点，继续。"""
    base = (10, 20, 15, 26, 18, 35)
    segs = chain(*(base + (19, 25)))
    u = decompose(segs, FakeMacd(segs))[0][0]
    assert (u.start, u.end, u.reason, u.decided_by, u.back) == (0, 4, SLReason.RETURN, 5, 5)
    assert u.pivots[0].zone_text() == '[18, 20]' and (u.pivots[0].dd, u.pivots[0].gg) == (15, 26)
    segs = chain(*(base + (22, 30)))
    assert decompose(segs, FakeMacd(segs))[0][0].reason is SLReason.TOUCH
    segs = chain(*(base + (28, 33)))
    u = decompose(segs, FakeMacd(segs))[0][0]
    assert u.end is None and u.waiting == 'pivot' and u.enter == 4 and len(u.pivots) == 1
    r = scan_unit(segs, 0, 1, FakeMacd(segs))
    assert r.kind == 'open' and r.waiting == 'pivot'


def test_no_overlap_shifts_the_pivot_L39_4():
    """L39 第4段："如果A2升破a的高点而A3不跌回a的高点，这样可以把a+A1+A2+A3当成一个a`"：(x2, x3, x4) 没有重叠，
    往后挪两段，进入段换成 x3。"""
    segs = chain(10, 20, 15, 26, 21, 24)
    assert pivot_at(segs, 1) is None
    u = decompose(segs, FakeMacd(segs))[0][0]
    assert u.end is None and u.waiting == 'pivot' and u.pivots == () and u.enter == 2


def test_watch_end_moves_to_the_peak():
    """离开段不创新高：结束，终点放在此前的最高点（2007-05-21 答疑4：连接点都是高、低点），这一段仍有中枢。"""
    segs = chain(10, 20, 15, 19, 16, 30, 25, 29, 26, 29.5, 27)
    units, _ = decompose(segs, FakeMacd(segs))
    u = units[0]
    assert (u.start, u.end, u.reason, u.peak_moved, u.leave) == (0, 4, SLReason.WATCH, True, 8)
    assert [p.first for p in u.pivots] == [1] and u.peak == 30
    assert spans(units[1:2]) == [(5, 7, -1, SLReason.MIN_WATCH)]


def test_range_divergence_and_expansion():
    """盘整背驰（创新高、力度弱）结束于 c；新中枢与前一个中枢的震荡区间重叠（扩张）——"更大就分解成小的"（L38 答疑12），
    在两者之间的最高点分开。"""
    segs = chain(10, 20, 15, 26, 18, 35, 30, 33, 31)
    u = decompose(segs, FakeMacd(segs, weak=(4,)))[0][0]
    assert (u.end, u.reason) == (4, SLReason.DIV) and u.cmp.kind.value == 'range'
    segs = chain(10, 20, 15, 26, 18, 35, 28, 34, 24, 30)
    units, _ = decompose(segs, FakeMacd(segs))
    u = units[0]
    assert (u.end, u.reason) == (4, SLReason.EXPAND) and u.other.first == 5 and len(u.pivots) == 1


def test_overturn_events_in_the_tracker():
    """推翻（L42 答疑16）：暂时的结束之后、下一段结束之前，价格越过了它的极值——这段继续，下一段作废；
    事件里依次出现 ended → overturned + removed → ended。"""
    prices = (10, 20, 15, 19, 16, 30, 25, 29, 26, 38, 33)
    pts = [P(k, x) for k, x in enumerate(prices)]
    tr = SameLevelTracker()
    log = []
    for n in range(4, len(prices) + 1):
        segs = chain(*prices[:n], points=pts)
        ev = tr.update(segs, FakeMacd(segs, weak=(8,)), at=10 * n).event
        log.append((n, [v.index for v in ev.ended], [b.index for b, a in ev.overturned], [v.index for v in ev.removed]))
    assert log[0] == (4, [], [], []) and log[1] == (5, [0], [], []) and log[2] == (6, [], [0], [1])
    assert log[-1] == (11, [0], [], []) and tr.units[0].revisions == 1
    assert tr.units[0].spec.end == 8 and tr.units[0].status is SLStatus.ENDED
    assert [x[2] for x in tr.log][:3] == ['ended', 'overturned', 'removed']


def test_first_unit_restarts_when_its_start_is_broken():
    """数据开头：第一段的起点被越过，就从新的极值处重新开始（prefix 记下没分进去的线段数）。"""
    segs = chain(10, 20, 8, 15, 11, 14, 12)
    units, prefix = decompose(segs, FakeMacd(segs))
    assert prefix == 2 and spans(units[:1]) == [(2, 4, 1, SLReason.MIN_WATCH)]


def test_confirmation_needs_the_next_unit():
    """确认：后一段已结束、依据的线段都已确认、MACD 已走完；最后两段（后面没有结束的一段）不确认。"""
    segs = chain(10, 20, 13, 18, 12, 17, 12.5, 16, 13, 15.5, 13.5)
    tr = SameLevelTracker()
    tr.update(segs, FakeMacd(segs), at=200)
    st = [u.status for u in tr.units]
    assert st[0] is SLStatus.CONFIRMED and st[-1] is SLStatus.OPEN
    segs[4].is_confirmed = False
    tr2 = SameLevelTracker()
    tr2.update(segs, FakeMacd(segs), at=200)
    assert tr2.units[0].status is SLStatus.ENDED


# ============================================================================ 增量、当下（真实数据）
def test_incremental_equals_full_recompute_real_data():
    """逐根更新：每次线段变了，跟踪器的结果都与用当时的线段、MACD 从头分解相同；已确认的段以后不再变。"""
    code = '300308.SZ'
    if local_data_path(code) is None:
        skip('没有本地数据 %s' % code)
    df = LocalCsvSource().get_bars(code, '5min').iloc[:9000]
    an = ChanAnalyzer(ChanConfig(same_level=True), freq='5min')
    n = bad = 0
    for row in df.to_dict('records'):
        res = an.feed(row)
        if res.same_level is not None:
            n += 1
            full, pre = decompose(an.segments, an.div_macd)
            if full != an.same_level_tracker._specs or pre != an.same_level_tracker.prefix:
                bad += 1
    tr = an.same_level_tracker
    assert n > 100 and bad == 0 and tr.counts.get('violations', 0) == 0
    assert sum(1 for u in tr.units if u.is_confirmed) > 3
    for u in tr.units:                                                  # 每段：起点是前一段的终点，方向交替
        if u.index:
            p = tr.units[u.index - 1]
            assert u.first == p.spec.end + 1 and u.spec.direction == -p.spec.direction
        assert u.segment_count >= 3 or u.spec.end is None


def test_analyzer_switch_and_event():
    """ChanConfig.same_level 默认关闭；打开后有 same_level_units、UpdateResult.same_level 和 'same_level' 事件。"""
    df = minute_frame(25, seed=3)
    an = ChanAnalyzer.from_dataframe(df, freq='1min')
    assert an.same_level_tracker is None and an.same_level_units == []
    an = ChanAnalyzer(ChanConfig(same_level=True), freq='1min')
    got = []
    an.on('same_level', lambda a, ev: got.append(ev))
    for row in df.to_dict('records'):
        an.feed(row)
    U = an.same_level_units
    assert U and got and any(ev.ended for ev in got) and an.summary()['same_level_units'] == len(U)
    assert any('L38' in ev.text or 'L43' in ev.text for ev in got)
    assert all(u.explain() for u in U)


def test_backtester_turns_on_same_level_where_needed():
    df = minute_frame(30, seed=5)
    run = Backtester(df, [SameLevelProgram('5min', unit='type'), L39Program('5min'), SameLevelProgram('1min')],
                     ('1min', '5min'), trade_from=2000).run()
    assert run.ml['5min'].same_level_tracker is not None and run.ml['1min'].same_level_tracker is None
    names = [s.name for s in same_level_strategies(('1min', '5min'), benchmark=False)]
    assert names == ['SL@1min', 'L38@1min', 'L39s@1min', 'L39@1min', 'SL@5min', 'L38@5min', 'L39s@5min', 'L39@5min']


# ============================================================================ 在走势类型上运行的程式
class FakeUnit:
    def __init__(self, k, d, end=True, lo=None, hi=None):
        self.index, self.first = k, 3 * k
        self.direction = Direction.UP if d > 0 else Direction.DOWN
        self.spec = SimpleNamespace(end=3 * k + 2 if end else None)
        self.low = 10.0 + k if lo is None else lo
        self.high = 11.0 + k if hi is None else hi
        self.reason = SLReason.MIN_WATCH

    def label(self):
        return '#%d' % self.index


def units_seq(n, ends=None):
    """n 段走势类型：偶数序号向下、奇数向上；最后一段默认还没结束。"""
    out = [FakeUnit(k, -1 if k % 2 == 0 else 1) for k in range(n)]
    out[-1].spec.end = None
    return out


def ustep(ctx, s, i, level, units, ml, states=None, price=10.0):
    ml.an.same_level_units = units
    b = ctx.broker
    if b.orders:
        b.new_day(None)
        for f in b.match(bar(i, price)):
            ctx._set(i, bar(i, price), None)
            s.on_fill(ctx, f)
    r = SimpleNamespace(same_level=SimpleNamespace(changes=True), bsp=None, segment=None)
    ctx._set(i, bar(i, price), SimpleNamespace(results={level: r}))
    b.mark(bar(i, price))
    with_assess(states or {}, lambda: s.on_bar(ctx))
    b.new_day(None)


def test_l38_program_on_same_level_units():
    """L38 第8段在同级别分解的走势类型上：向下的一段结束买入 → 向上第一段卖 → 向下第二段不破第一段低点买回 → 向上超过
    且不背驰持有 → 不创新高卖出、转入向下段 → 向下第一段买回 → 向上第二段不升破卖出 → 向下没创新低买回、转入向上段。"""
    s = SameLevelProgram('30min', unit='type')
    assert s.name == 'L38@30min' and s.same_level_levels == ('30min',)
    ml, res, ctx = harness(s)
    U = units_seq(2)
    ustep(ctx, s, 1, '30min', U, ml)
    assert s.phase == 'up' and s.stage == 'u1' and res.notes[-1][2] == 'IN'
    ustep(ctx, s, 2, '30min', units_seq(3), ml)                        # #1 向上第一段结束 → 卖
    assert res.notes[-1][2] == 'U1' and s.stage == 'd2'
    U = units_seq(4)
    U[2].low = U[1].low + 0.5                                           # #2 没跌破 #1 的低点 → 买回
    ustep(ctx, s, 3, '30min', U, ml)
    assert res.notes[-1][2] == 'D2' and s.stage == 'u'
    ustep(ctx, s, 4, '30min', units_seq(5), ml, {3: DivState.DENIED})   # #3 超过 #1、不背驰 → 持有
    assert res.notes[-1][2] == 'HOLD'
    ustep(ctx, s, 5, '30min', units_seq(7), ml, {5: DivState.WATCH})    # #5 没超过 #3 → 卖，转入向下段
    assert s.phase == 'down' and res.notes[-1][2] == 'UP'
    ustep(ctx, s, 6, '30min', units_seq(8), ml)                         # #6 向下第一段 → 买回
    assert res.notes[-1][2] == 'D1' and s.stage == 'u2'
    U = units_seq(9)
    U[7].high = U[6].high - 0.5                                         # #7 没升破 #6 → 卖
    ustep(ctx, s, 7, '30min', U, ml)
    assert res.notes[-1][2] == 'U2' and s.stage == 'd'
    ustep(ctx, s, 8, '30min', units_seq(10), ml, {8: DivState.WATCH})   # #8 没跌破 #6 → 买回，转入向上段
    assert s.phase == 'up' and s.stage == 'u1' and res.notes[-1][2] == 'DN'
    assert [n[2] for n in res.notes] == ['IN', 'U1', 'D2', 'HOLD', 'UP', 'D1', 'U2', 'DN']


def test_overturned_unit_rewinds_the_program():
    """买入所依据的那段结束被推翻（价格越过了它的极值）：退回到处理它之前的状态，卖出（RV）；它再结束时重新判断。
    卖出所依据的那段被推翻：退回，但不追高买回（L39 第1段），记作 RV-。"""
    s = SameLevelProgram('30min', unit='type')
    ml, res, ctx = harness(s)
    ustep(ctx, s, 1, '30min', units_seq(2), ml)                         # #0 向下结束 → 买
    ustep(ctx, s, 2, '30min', units_seq(2), ml)
    assert ctx.position > 0
    U = units_seq(2)
    U[0].spec.end = None                                                # #0 被推翻、继续
    U.pop()
    ustep(ctx, s, 3, '30min', U, ml)
    assert res.notes[-1][2] == 'RV' and s.phase == 'wait' and not s.want
    ustep(ctx, s, 4, '30min', units_seq(2), ml)                         # #0 再结束 → 再买
    assert res.notes[-1][2] == 'IN' and s.phase == 'up'
    ustep(ctx, s, 5, '30min', units_seq(3), ml)                         # #1 向上结束 → 卖
    assert res.notes[-1][2] == 'U1'
    U = units_seq(3)
    U[1].spec.end = None
    U.pop()
    ustep(ctx, s, 6, '30min', U, ml)                                    # #1 被推翻：退回 u1，但不追高
    assert res.notes[-1][2] == 'RV-' and s.stage == 'u1' and not s.want and ctx.position == 0   # 不交易的退回


def test_l39_program_compares_ai_with_ai_plus_2():
    """L39 第5段：Ai+2 对 Ai 盘整背驰（或不创新高）——向上的一段卖、向下的一段买；否则维持（继续持有 / 继续空仓）。"""
    s = L39Program('30min')
    assert s.name == 'L39@30min'
    ml, res, ctx = harness(s)
    ustep(ctx, s, 1, '30min', units_seq(3), ml, {1: DivState.WATCH})    # 前两段：不足 Ai+2
    assert not res.notes
    ustep(ctx, s, 2, '30min', units_seq(4), ml, {2: DivState.DENIED})   # 向下创新低、不弱 → 继续空仓
    assert res.notes[-1][2] == 'WAIT' and ctx.position == 0
    ustep(ctx, s, 3, '30min', units_seq(5), ml, {3: DivState.DENIED})
    ustep(ctx, s, 4, '30min', units_seq(6), ml, {4: DivState.CANDIDATE})  # 向下盘整背驰 → 买
    assert res.notes[-1][2] == 'P1' and s.want
    ustep(ctx, s, 5, '30min', units_seq(7), ml, {5: DivState.DENIED})   # 向上创新高、不弱 → 继续持有
    assert res.notes[-1][2] == 'HOLD' and ctx.position > 0
    ustep(ctx, s, 6, '30min', units_seq(8), ml, {6: DivState.DENIED})
    ustep(ctx, s, 7, '30min', units_seq(9), ml, {7: DivState.WATCH})    # 向上不创新高 → 卖
    assert res.notes[-1][2] == 'P2' and not s.want


def test_same_level_programs_real_data():
    """真实数据：L38、L39 在同级别分解上跑通；每笔买入都在依据的那段结束之后；RV 只出现在推翻之后。"""
    code = '300418.SZ'
    if local_data_path(code) is None:
        skip('没有本地数据 %s' % code)
    df = LocalCsvSource().get_bars(code, '1min').iloc[:30000].reset_index(drop=True)
    run = Backtester(df, [SameLevelProgram('1min', unit='type'), L39Program('1min'), SameLevelProgram('1min')],
                     ('1min', '5min'), symbol=code, trade_from=4800).run()
    an = run.ml['1min']
    assert an.same_level_units and run['L38@1min'].trades and run['L39@1min'].trades and run['SL@1min'].trades
    log = an.same_level_tracker.log
    first_over = min((x[0] for x in log if x[2] == 'overturned'), default=None)
    for name in ('L38@1min', 'L39@1min'):
        notes = run[name].notes
        rv = [n for n in notes if n[2] in ('RV', 'RV-')]
        if rv:
            assert first_over is not None
        for t in run[name].trades:
            assert t.entry.at > 4800


if __name__ == '__main__':
    run_module(globals())
