# -*- coding: utf-8 -*-
"""
Step 6 测试：走势类型（L16、L17、L18、L20、L23 答疑、L29、L33、L35、L38、L43、L99、2007-05-21 答疑4）。

    · 定义（L17 第7–8段、L18 第7段）：一个中枢是盘整；两个依次同向、互不重叠的中枢是趋势（上涨、下跌）；
    · 前后两个中枢的关系（L20 中心定理二）：后 DD > 前 GG 上涨，相等算重叠（扩张）；
    · 扩张：相邻、彼此扩张的盘整构成中枢组（L20 走势级别延续定理二），标准分解里合成一段（L38 第3段）；
    · 最后一个中枢的扩张（L29 第5段、第12段，L43 第13段）与回到最后中枢（L29 第8–9段）；
    · V 型顶的中枢属于其后的下跌（L99 第6段：先保证中枢的确立，再让连接中枢的走势保持最完美的形态）；陷阱式（L16）；
    · 9 段升级的中枢不在趋势里（L33 第2段、L43 第11段）；中继式"上涨+盘整+上涨"（L43 第3段、L16）；
    · 连接点在连接段的极值处（2007-05-21 答疑4），极值落在中枢的前三段里时让位于中枢的确立（L99 第6段）；
    · 中枢的方向（L23 答疑25：向上的走势里中枢是下上下）；
    · 增量 = 批量、已确认的走势类型不再变、前缀一致、增量分解 = 从头分解；事件；
    · 单图递归（L35 第5段、2007-07-11 答疑7）；真实数据的性质与例子；回放页面的 Step 6 数据。

构造用例用 moves_of(...)：一串首尾相接的走势（端点价格依次给出，最后一段进行中、其余已确认），find_pivots 找出中枢，
TrendTypeBuilder 分解——它只认 Move 接口，喂线段和喂这里的测试走势一样。少数规则分支用手工指定的中枢（FakePivot）。
"""
import random

from _helpers import (Mv, moves_of, seg_points, random_raws, local_data_path, run_module, skip)
from chanlun_oop import ChanAnalyzer, ChanConfig, Direction
from chanlun_oop.core.pivot import PivotDetector, PivotRelation, find_pivots, relation_of
from chanlun_oop.core.trend import (NOTE_LABEL, PivotGroup, TrendKind, TrendStatus, TrendType, TrendTypeBuilder,
                                    _plan, decompose, find_trend_types, level_moves, next_level, recursive_levels)
from chanlun_oop.data import LocalCsvSource, Resampler

UP, DOWN, EXPAND = PivotRelation.UP, PivotRelation.DOWN, PivotRelation.EXPAND


def analyze(*prices, **kw):
    """一串走势 → (走势, 中枢, 构造器)。"""
    M = moves_of(*prices, **kw)
    P = find_pivots(M)
    b = TrendTypeBuilder()
    b.process(M, P)
    return M, P, b


def kinds(b):
    return [t.kind for t in b.trend_types]


def spans(b):
    """[(种类, 第一个中枢, 最后一个中枢, 起点价, 终点价)]"""
    return [(t.kind, t.first, t.last, t.start.price, t.end.price) for t in b.trend_types]


R, U, D = TrendKind.RANGE, TrendKind.UP, TrendKind.DOWN

# a+A+b+B+c：Step 5 从左到右找，A = 10→20→15→19（上下上，区间 [15, 19]，GG 20、DD 10，进入段也组合进来了，
#            见 test_oriented_pivots_L23），b = 16→30（离开段），B = 30→25→29→26（下上下，区间 [26, 29]，GG 30、DD 25），
#            c = 26→40，回试 40→35 不回 B
UPTREND = (10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 35)


# ============================================================================ 定义
def test_single_pivot_is_range_L17():
    """L17 第7段："盘整：在任何级别的任何走势中，某完成的走势类型只包含一个缠中说禅走势中枢"。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25)
    assert len(P) == 1 and kinds(b) == [R]
    t = b.trend_types[0]
    assert t.pivots == [P[0]] and t.status is TrendStatus.OPEN and not t.is_trend
    assert t.notes == ((0, 'last'),) and '盘整' in t.explain()
    assert b.groups == [] and b.decomposition() == [t]


def test_up_trend_L17_L18_L20():
    """L17 第8段：至少两个依次同向的中枢是趋势；L18 第7段：趋势中的中枢之间绝对不存在重叠；
    L20 中心定理二：后 DD > 前 GG 是上涨。a+A+b+B+c：10 → 40。"""
    M, P, b = analyze(*UPTREND)
    assert len(P) == 2 and P[1].relation is UP and P[1].dd == 25 > P[0].gg == 20
    assert spans(b) == [(U, 0, 1, 10, 40)]
    t = b.trend_types[0]
    assert (t.start_at, t.end_at) == (0, 9) and t.segment_count == 9 and t.segments == M[0:9]
    assert t.start_is_extreme and t.end_is_extreme and (t.high, t.low) == (40, 10)
    assert t.direction is Direction.UP and t.name == '上涨'
    assert '#1 的 DD 25 > #0 的 GG 20（L20 中心定理二）' in t.explain()


def test_down_trend_mirror():
    """下跌与上涨对称（L17 第8段）：把上涨的价格上下翻转。"""
    M, P, b = analyze(*[50 - p for p in UPTREND])
    assert P[1].relation is DOWN and spans(b) == [(D, 0, 1, 40, 10)]
    t = b.trend_types[0]
    assert t.direction is Direction.DOWN and t.start_is_extreme and t.end_is_extreme
    assert '#1 的 GG 25 < #0 的 DD 30' in t.explain()


def test_expansion_group_L20_L38():
    """L20 走势级别延续定理二：围绕连续两个同级别中枢的波动区间重叠，产生更大级别的中枢——中枢组；
    L38 第3段：非同级别分解里不允许"盘整+盘整"，所以标准分解把它们合成一段扩张。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 24, 20, 23, 18, 26, 24)
    assert len(P) == 2 and P[1].relation is EXPAND and P[1].dd == 18 <= P[0].gg == 20
    assert kinds(b) == [R, R] and b.trend_types[0].notes == ((0, 'expand'),)
    assert len(b.groups) == 1
    g = b.groups[0]
    assert isinstance(g, PivotGroup) and g.units == b.trend_types and g.pivots == P and not g.upgraded
    assert (g.dd, g.gg) == (10, 24) and g.label == '2 个中枢扩张，区间上移' and g.drift == '上移'
    assert all(t.group is g for t in b.trend_types)
    assert b.decomposition() == [g] and '走势级别延续定理二' in g.explain()


def test_equal_is_overlap_L20():
    """L20 中心定理二里上涨、下跌都是严格不等号：后 DD = 前 GG 算重叠（扩张），高出一分钱就是上涨。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25, 29, 20, 40, 35)          # B 的 DD = 20 = A 的 GG
    assert P[1].relation is EXPAND and kinds(b) == [R, R] and len(b.groups) == 1
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25, 29, 20.01, 40, 35)
    assert P[1].relation is UP and kinds(b) == [U]


# ============================================================================ 趋势在哪里结束
def test_last_pivot_expansion_L29_L43():
    """L29 第5段：背驰后"只触及最后一个中枢的DD=min(dn)的反弹……将把最后一个中枢变成一个级别上的扩展"；
    第12段："如果B+c发生中枢扩展……那么a+A+b就是一个5分钟的走势类型……整个走势就表示成a~+ A~"；
    L43 第13段：a+A+b+B+c+C = a+A+b+（B+c+C）。
    B 向上离开（回试 40→35 不回 B 的区间），其后的中枢 C 的回落 38→29.5 只碰到 B 的震荡区间（GG 30）、
    没回到 [26, 29]：B 不属于这段上涨，与 C 一起是中枢组；A 单独是盘整（a~）。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 35, 38, 29.5, 37, 36)
    assert len(P) == 3 and P[1].has_leave and P[1].side == 1 and P[2].relation is EXPAND
    assert P[2].dd == 29.5 <= P[1].gg == 30 and P[2].low > P[1].zg
    assert kinds(b) == [R, R, R]
    a, bb, c = b.trend_types
    assert a.notes == ((0, 'alone'), (1, 'case1')) and bb.notes == ((1, 'case1'),)
    assert a.group is None and bb.group is c.group is not None and b.groups[0].pivots == [P[1], P[2]]
    d = b.decomposition()
    assert d[0] is a and d[1] is b.groups[0] and len(d) == 2
    assert 'L29 第5段' in NOTE_LABEL['case1'] and 'a~+A~' in NOTE_LABEL['case1']


def test_rebound_into_last_pivot_L29():
    """L29 第8–9段：反弹（回落）回到最后一个中枢里，是"下跌+盘整""下跌+上涨"——"下跌和盘整都是完成的走势类型"
    （第12段）。上涨的版本：B 里冲到 40 后又回到 B 的区间（B 延伸，没有向上的离开段），之后向下离开，
    其后的中枢 C 与 B 扩张：上涨在 B 震荡里的最高点 40 结束，C 是其后的盘整。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 28, 33, 22, 25, 21, 24, 23)
    assert len(P) == 3 and P[1].side == -1 and P[2].relation is EXPAND
    assert spans(b) == [(U, 0, 1, 10, 40), (R, 2, 2, 40, 23)]
    up, rng = b.trend_types
    assert up.end_at == 9 and up.end_is_extreme and up.notes == ((2, 'stop_expand'),)
    assert rng.kind is R and rng.start.price == 40 and rng.group is None
    assert [type(x) for x in b.decomposition()] == [TrendType, TrendType]


def test_v_top_and_trap_L99_L16():
    """L99 第6段："必须保证中枢的确立，在这前提下，可以根据结合律，使得连接中枢的走势保持最完美的形态"。
    第三个中枢开始时（50）就是这段上涨的最高点，
    之后再没有更高的点：它属于其后的下跌（V 型顶）。结果是陷阱式"上涨+下跌"（L16），连接点 50 是最高点。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25, 29, 26, 50, 40, 45, 41, 44, 30, 35, 28, 33, 20, 25)
    assert [p.relation for p in P[1:]] == [UP, UP, DOWN]
    assert spans(b) == [(U, 0, 1, 10, 50), (D, 2, 3, 50, 20)]
    up, down = b.trend_types
    assert up.notes == ((2, 'top_before'),) and up.end_is_extreme and down.start_is_extreme
    from chanlun_oop.core.trend import _end_reason
    assert 'L99' in _end_reason(up)


def test_expanded_pivot_cannot_start_trend_2c():
    """规则 2c（2026-11-25，与 case1 对称）：#0 向下离开（回试没回到它的区间），#1 的震荡却碰到 #0 的震荡区间
    （#1 的 GG 21 ≥ #0 的 DD 20，区间在 #0 下方）：#1 是 #0 的扩张，不是新生（L21 第4段：第三类卖点之后要么扩张、
    要么新生），不能做下跌的第一个中枢，尽管 #2 与 #1 是下跌关系。三个都是盘整，#0、#1 是中枢组。"""
    M, P, b = analyze(20, 22.5, 22, 23, 20.5, 21, 20, 21, 18.5, 19.5, 18, 19, 16.5)
    assert P[0].has_leave and P[0].side == -1 and P[1].relation is EXPAND and P[2].relation is DOWN
    assert P[1].gg == 21 >= P[0].dd == 20 and P[1].zg < P[0].zd
    assert kinds(b) == [R, R, R] and b.trend_types[1].notes == ((1, 'expanded'),)
    assert b.trend_types[0].group is b.trend_types[1].group is not None
    assert 'L21 第4段' in NOTE_LABEL['expanded']


# 603228.SH 1 分钟图 2025-01-08 起的 34 段线段（用户的 tushare 数据，K线 89428 附近），段内极值不在端点上的给出区间
SEG_603228 = (25.59, 29.32, 27.75, 30.1, 28.36, 31.84, 30.76, 36.62, 35.15, 36.29, 34.57, 35.77, 29.41, 31.96, 30.68,
              31.72, 31.39, 32.91, 31.85, 33.95, 32.05, 33.04, 32.29, 38.98, 36.03, 38.54, 37.72, 38.57, 37.55, 39.43,
              36.32, 36.88, 35.35, 36.91, 34.19)
SEG_603228_RANGES = {9: (34.57, 36.98), 21: (32.08, 33.04), 25: (37.72, 38.82), 26: (37.72, 38.93), 28: (37.55, 39.68),
                     30: (36.32, 37.02)}


def test_real_example_603228_2c():
    """603228.SH 1 分钟（用户截图，2025-02-06 到 02-21）：三个中枢 A [30.68, 31.72]、B [32.05, 32.91]、C [37.72, 38.54]
    区间逐级抬高，看上去像三中枢上涨。但 B 的 DD 31.85（离开 A 之后的回抽，第三类买点）低于 A 的 GG 31.96，
    震荡区间重叠：L20 中心定理二是形成高级别中枢；L42 答疑8：趋势中的同级别中枢之间不会有任何重叠。
    原来 B 一边与 A 扩张、一边与 C 组成上涨 31.39 → 39.43，A 被挤成 29.41 → 31.39 两头都是底的盘整，上一级在它中间多出
    一段连接 31.72 → 31.39。按规则 2c，B 是 A 的扩张：A、B、C 都是盘整，上一级 29.41 → 32.91 → 32.05 → …… → 39.43
    一上一下，没有连接（C 与其后的中枢扩张，2026-11-25 起这个中枢组整个按中枢分组：32.05 → 38.98 → 37.72 → 39.43）。
    2026-11-30 起 Step 6 的分界点可以放在后一个中枢从转折点起换组合的地方（L99 第5段）：B 的第二段终点 33.95 是新高、
    其后三段重叠没越过它，A、B 两段盘整在 33.95 分界；上一级（Step 9 按中枢组分组）照旧。"""
    M = moves_of(*SEG_603228, ranges=SEG_603228_RANGES, last='confirmed')
    P = find_pivots(M)
    b = TrendTypeBuilder()
    b.process(M, P)
    A, B, C = P[2], P[3], P[4]
    assert (A.zd, A.zg, A.gg) == (30.68, 31.72, 31.96) and (B.zd, B.zg, B.dd) == (32.05, 32.91, 31.85)
    assert (C.zd, C.zg) == (37.72, 38.54) and B.zd > A.zg and B.dd <= A.gg
    assert B.relation is EXPAND and C.relation is UP and A.has_leave and A.side == 1
    got = [(t.kind, t.start.price, t.end.price) for t in b.trend_types[2:5]]
    assert got == [(R, 29.41, 33.95), (R, 33.95, 32.29), (R, 32.29, 39.43)]
    assert b.trend_types[3].turns == (19,) and M[19].start.price == 33.95
    assert b.trend_types[3].notes == ((3, 'expanded'),) and b.trend_types[2].group is b.trend_types[3].group
    L = level_moves(M, b.trend_types)
    k = next(i for i, m in enumerate(L) if m.start.price == 29.41)
    seg = L[k:k + 6]
    assert [m.start.price for m in seg] + [seg[-1].end.price] == [29.41, 32.91, 32.05, 38.98, 37.72, 39.43, 34.19]
    assert not any(m.sub for m in seg)


# 002425.SZ 1 分钟图上 2025-03-24 起的 36 段线段（用户截图，2025-04～06），段内极值不在端点上的给出区间
SEG_002425 = (2.34, 2.15, 2.22, 2.12, 2.17, 1.87, 2.02, 1.98, 2.1, 2.05, 2.1, 2.05, 2.09, 2.03, 2.36, 2.28, 2.47, 2.37,
              2.56, 2.42, 2.47, 2.38, 2.82, 2.74, 3.61, 2.93, 3.53, 3.21, 3.4, 3.15, 3.47, 3.13, 3.21, 3.05, 3.21, 2.97,
              3.32)
SEG_002425_RANGES = {4: (1.87, 2.19), 10: (2.04, 2.1), 19: (2.42, 2.48), 22: (2.72, 2.82), 31: (3.13, 3.24)}


def test_third_segment_exit_is_a_leave_2c_002425():
    """规则 2b、2c 的"离开"包括"形成中枢的第三段自己越出区间、下一段不回来"（2026-11-25，用户在 002425.SZ 上指出的
    连接）。A [1.98, 2.02] 的第三段 1.98↑2.10 冲出区间，2.10↓2.05 没回来——Step 5 记作没有离开段，这一段是两个中枢之间
    的连接（L54 第11段）；2.05↑2.10 顺着冲出的方向，是进入段，也算连接（2026-11-30），B 从 2.10↓2.05 起找（下上下）。
    其后 B [2.05, 2.09] 的震荡（DD 2.03）回到 A 的 GG 2.10 之下，与 A 扩张（L20 中心定理二，
    L25 答疑5）：B 是 A 的扩张，不能做上涨的第一个中枢（L21 第4段）。原来 2c 只认单独的离开段，B、C 组成上涨
    2.05 → 3.61，A 被挤成首尾都是底的盘整 1.87 → 2.05，上一级多出连接 2.10 → 2.05。现在 A、B 是中枢组，上一级
    1.87 → 2.10 → 2.03 → 3.61，没有连接。
    2.03 → 3.61 里 2.03↑2.36↓2.28↑2.47 是 B 的离开、三买回试与继续，C 之后的 2.38↑2.82↓2.72↑3.61 也是，都不是中枢。"""
    M, P, b = analyze(*SEG_002425, ranges=SEG_002425_RANGES)
    A, B, C = P[1], P[2], P[3]
    assert (A.zd, A.zg, A.gg) == (1.98, 2.02, 2.1) and (B.zd, B.zg, B.dd) == (2.05, 2.09, 2.03) and B.first == 10
    assert A.side == 1 and not A.has_leave and A.parts[-1].end.price == 2.1
    assert B.relation is EXPAND and C.relation is UP and B.has_leave and B.third.price == 2.28
    assert [(t.kind, t.start.price, t.end.price) for t in b.trend_types[1:4]] == [(R, 1.87, 2.1), (R, 2.1, 2.03),
                                                                                  (R, 2.03, 3.61)]
    assert b.trend_types[2].notes == ((2, 'expanded'),) and b.trend_types[1].group is b.trend_types[2].group
    assert not any(t.kind.is_trend for t in b.trend_types)
    L = level_moves(M, b.trend_types)
    assert [(m.start.price, m.end.price) for m in L[1:4]] == [(1.87, 2.1), (2.1, 2.03), (2.03, 3.61)]
    assert not any(m.sub for m in L[:-1])


# 603228.SH 1 分钟图上 2024-07 起的 32 段线段（2024-08 下跌的末端），段内极值不在端点上的给出区间
SEG_603228_DOWN = (28.42, 31.62, 29.55, 30.89, 29.49, 30.33, 29.54, 30.83, 27.98, 28.46, 26.44, 27.21, 26.15, 26.68, 23.93,
                   25.03, 24.21, 25.26, 23.94, 25.93, 25.15, 25.58, 22.86, 23.28, 22.39, 22.79, 22.04, 23.05, 22.79,
                   23.59, 22.85, 23.76, 23.26)
SEG_603228_DOWN_RANGES = {1: (29.55, 32.2), 6: (29.54, 30.94), 9: (25.97, 28.46), 18: (23.68, 25.93), 19: (25.02, 25.93),
                          24: (22.39, 23.22), 27: (22.71, 23.05), 31: (23.22, 23.76)}


def test_reversed_third_segment_is_not_a_leave():
    """规则 2b、2c 的"离开"不包括这种：下跌最后一个中枢 X [22.86, 23.22] 的第三段 22.39↑22.79 是向上的，冲到 23.22 回落、
    收在 ZD 下方——终点落在区间外只因为终点不是段内极值（标准模式的线段），不是向下离开。其后的中枢 [22.79, 23.05] 与它
    扩张，X 仍在下跌里。只看终点在哪一边，X 会被拿出下跌，剩下的盘整 22.86 → 22.04 首尾都是底，前三段 22.86↑23.28↓22.39
    ↑22.79 从底走到更低的顶，Step 9 只能拆出倒挂的一段。"""
    M, P, b = analyze(*SEG_603228_DOWN, ranges=SEG_603228_DOWN_RANGES)
    k = next(i for i, p in enumerate(P) if p.first == 22)
    X = P[k]
    assert (X.zd, X.zg) == (22.86, 23.22) and X.side == -1 and not X.has_leave
    assert X.parts[-1].start.price == 22.39 and X.parts[-1].end.price == 22.79 and X.parts[-1].high == 23.22
    assert P[k + 1].relation is EXPAND
    down = [t for t in b.trend_types if t.kind is D]
    assert down and X in down[-1].pivots and down[-1].end.price == 22.04
    L = level_moves(M, b.trend_types)
    assert all((m.end.price > m.start.price) == (m.direction is Direction.UP) for m in L)


def test_ranges_stepping_up_not_inverted_rule6():
    """规则 6 不倒挂（2026-11-25）：三个中枢区间逐级抬高、震荡区间却重叠（扩张），都是盘整。第二段从顶 24.25 开始，
    按"与起点高低相反"要在底处结束，可分界的底 27.5 比 24.25 还高——从顶走到更高的底，画出来是上升，与前后两段连成
    上升+上升（用户在 603228 5 分钟走势 29.01 → 30.32 上看到的）。改取最高的顶 29，首尾同为顶，上一级在最低点拆开；
    最后一段同样。
    这三个中枢是"第三段冲出、第四段不回"之后从顺势的第五段起找的上下上（Step 5 的旧找法，pivot_skip_enter=False）；
    2026-11-30 起第五段是进入段、从第六段找，这串数据就只有两个上涨关系的中枢了。规则 6 照旧，用旧找法构造。"""
    cfg = ChanConfig(pivot_skip_enter=False)
    M = moves_of(20, 22.5, 21.25, 24.25, 23.5, 26.5, 25.75, 29, 27.5, 29.5, 27, 29.75, 29.25)
    P = find_pivots(M, cfg)
    b = TrendTypeBuilder(cfg)
    b.process(M, P)
    assert [p.relation for p in P[1:]] == [EXPAND, EXPAND] and P[1].zd > P[0].zg and P[2].zd > P[1].zg
    assert spans(b) == [(R, 0, 0, 20, 24.25), (R, 1, 1, 24.25, 29), (R, 2, 2, 29, 29.75)]
    assert M[7].end.price == 27.5 > 24.25                     # 默认取法的终点：倒挂
    L = level_moves(M, b.trend_types)
    assert [(m.start.price, m.end.price, m.sub) for m in L] == [
        (20, 24.25, False), (24.25, 23.5, True), (23.5, 29, False), (29, 27.5, True), (27.5, 29.75, False),
        (29.75, 29.25, True)]


# 688248.SH 5 分钟级别（1 分钟图递归）2025-08 起的 27 段 1 分钟走势：段内极值、连接（sub）都照原样
MV_688248 = (34.36, 38.1, 34.71, 41.19, 39.35, 45.96, 42.21, 53.0, 48.22, 56.22, 55.12, 60.99, 50.5, 58.36, 53.03,
             56.95, 48.5, 51.2, 45.81, 46.47, 42.86, 45.42, 43.18, 44.78, 42.92, 45.51, 44.55, 55.31)
MV_688248_RANGES = {1: (34.71, 39.28), 4: (39.31, 45.96), 7: (47.92, 53.0), 9: (51.56, 59.94), 10: (55.12, 61.29),
                    13: (53.03, 60.05), 16: (48.5, 51.8), 18: (45.38, 46.47), 19: (42.57, 46.47), 21: (42.34, 45.42),
                    22: (42.8, 45.82), 23: (42.07, 44.78), 25: (44.0, 45.51)}


def test_rule6_next_unit_needs_a_path_688248():
    """规则 6 的第二种情况：#2 的盘整从顶 56.22 开始，默认在最低的底 45.81 结束（不倒挂）；但 #3 那段从 45.81 出发，
    到 #4 开始之前（#3 的前三段内部除外）的顶只有 45.42，没有更高的顶可走——它的第一段走势 45.81 → 45.42 会从底出发
    终于更低的顶。改取最高的顶 58.36：#2 的盘整 56.22 → 58.36 首尾同为顶，#3 的盘整 58.36 → 43.18。"""
    from chanlun_oop.core.trend import _Points, _has_path
    M = moves_of(*MV_688248, ranges=MV_688248_RANGES, subs=(3, 5), last='confirmed')
    P = find_pivots(M, None, 'move', '5分钟')
    b = TrendTypeBuilder()
    b.process(M, P)
    assert [(p.first, p.relation) for p in P[2:5]] == [(10, EXPAND), (18, DOWN), (23, EXPAND)]
    t2, t3 = b.trend_types[2], b.trend_types[3]
    assert (t2.kind, t2.start.price, t2.end.price) == (R, 56.22, 58.36) and (t3.start.price, t3.end.price) == (58.36, 43.18)
    pts = _Points(M)
    assert pts.price(18) == 45.81 < 56.22 and not _has_path(pts, 18, P[3], P[4].first) and _has_path(pts, 13, P[3], P[4].first)
    L = level_moves(M, b.trend_types)
    assert all((m.end.price > m.start.price) is (m.direction is Direction.UP) for m in L)


def test_upgraded_pivot_not_in_trend_L33_L43():
    """L33 第2段：中枢延伸出 6 段，连同形成中枢的 3 段共 9 段，就是更大级别的中枢；L43 第11段：一个某级别的
    走势类型中不可能出现比该级别更大的中枢。A 有 9 段震荡，B 在它上方也不构成上涨；A 单独是一个中枢组（9 段升级）。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 19.5, 15.5, 18, 16.5, 18.5, 17, 30, 25, 29, 26, 40, 35)
    assert P[0].upgraded and P[0].done == 10 and P[1].relation is UP
    assert kinds(b) == [R, R] and b.trend_types[0].notes == ((0, 'upgraded'),)
    g = b.groups[0]
    assert g.upgraded and g.units == [b.trend_types[0]] and g.label == '9 段升级'
    assert b.decomposition() == [g, b.trend_types[1]]


def test_pivot_establishment_before_extreme_L99():
    """2007-05-21 答疑4："通过结合律，都可以把归到你说的这种标准形式上，也就是连接点都是高、低点"；
    L99 第6段："划分的原则很明确，就是必须保证中枢的确立"。B = 30→25→40→26 的最高点 40 在 B 的前三段里，
    上涨不能在 40 结束（否则 B 的第三段不在这段上涨里）：终点是 B 确立之后的最高点 35，标为"终点不是段内极值"。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25, 40, 26, 35, 32)
    assert len(P) == 2 and P[1].relation is UP and (P[1].zd, P[1].zg) == (26, 30)
    t = b.trend_types[0]
    assert t.kind is U and t.end.price == 35 and t.high == 40 and t.high_at == 7 == P[1].first + 2
    assert t.start_is_extreme and not t.end_is_extreme and '终点不是段内极值' in t.explain()
    assert t.end_at >= P[1].first + 3


def test_assoc_last_pivot_after_extreme_L99_4_5():
    """Step 5 按结合律改组（ChanConfig.pivot_assoc）以后，下跌的第二个中枢改从最低点 16 起算（17.9→16 的终点是新低，其后
    16→17.5→16.6→17.2 重叠且都不低于 16），整个在 16 之后，按 3c 它属于其后的走势：下跌 22→16.6 变成盘整 22→16 +
    盘整 16→20，连接点 16 是最低点。L99 第4段："a+b+c+d+e+f= a+b+c+（d+e+f）……构成1分钟的上涨是完全合理的"；
    第5段："整个的划分就可以变成a+b+c+d+e+（f+g+h），这样，原来的线段类上涨就可以保持了"。两个中枢的关系（下跌）不变。"""
    pts = (22, 19, 20.5, 19.5, 20.2, 18, 18.8, 17.2, 17.9, 16, 17.5, 16.6, 17.2, 16.8, 19, 18.2, 20)
    M, P, b = analyze(*pts)
    assert (P[1].first, P[1].shift, P[1].relation) == (9, 2, DOWN)
    assert [(k, f, l, s, e) for k, f, l, s, e in spans(b)] == [(R, 0, 0, 22, 16), (R, 1, 1, 16, 20)]
    assert b.trend_types[0].end_is_extreme and b.trend_types[1].start_is_extreme
    P = find_pivots(M, ChanConfig(pivot_assoc=False))                 # 不改组：第二个中枢从 17.2 起，16 在它的前三段里
    b = TrendTypeBuilder()
    b.process(M, P)
    assert spans(b) == [(D, 0, 1, 22, 16.6)] and not b.trend_types[0].end_is_extreme


def test_oriented_pivots_L23():
    """L23 答疑25："如果是向上的走势，里面的中枢一定是下-上-下的，向下的相反"。数据最开头的进入段 10→20 不知道从哪里来，
    照常参与，A 成了上下上（10→20→15→19），oriented() 往后挪一段：用 20→15→19→16，区间 [16, 19]。
    B：30→25→35 三段没有重叠（31 > 30），Step 5 往后挪两段，直接从逆势的 35→31 开始，本来就是下上下
    （35→31→34→32，区间 [32, 34]；ChanConfig.pivot_skip_enter），不用再挪。"""
    M, P, b = analyze(10, 20, 15, 19, 16, 30, 25, 35, 31, 34, 32, 45, 40)
    assert [p.kind for p in P] == ['上下上', '下上下'] and P[1].relation is UP
    t = b.trend_types[0]
    assert t.kind is U
    oa, ob = t.oriented()
    assert oa.shifted and oa.ok and oa.first == 1 and (oa.zd, oa.zg) == (16, 19) and (oa.gg, oa.dd) == (20, 15)
    assert not ob.shifted and ob.ok and ob.first == P[1].first and (ob.zd, ob.zg) == (32, 34)
    assert (ob.gg, ob.dd) == (35, 31)
    M, P, b = analyze(*UPTREND)                                       # B 本来就是下上下：不动
    assert not b.trend_types[0].oriented()[1].shifted
    rng = find_trend_types(M[:6], find_pivots(M[:6]))[0]               # 盘整没有方向（L31 答疑），原样给出
    assert rng.kind is R and not rng.oriented()[0].shifted


# ============================================================================ 手工指定中枢的规则分支
class _Swing:
    is_open = False


class FakePivot:
    """只带分解要用的属性：first、relation、upgraded、has_leave、side、swings、direction。"""

    def __init__(self, first, relation=None, upgraded=False, nswings=3, has_leave=False, side=None,
                 direction=Direction.DOWN):
        self.first, self.relation, self.upgraded = first, relation, upgraded
        self.has_leave, self.side, self.direction = has_leave, side, direction
        self.swings = [_Swing() for _ in range(nswings)]
        self.index = first


def zigzag(*prices):
    return moves_of(*prices)


def test_relay_up_range_up_L43_L16():
    """L43 第3段："由于不允许'上涨+上涨'、'下跌+下跌'的情况"；L16 中继式"上涨+盘整+上涨"。
    第一段上涨在 #1 的震荡里到顶（#1 之后才延伸到 9 段，#2 接不进来），#2 本可以和 #3 再构成上涨，
    但紧挨着同向的趋势，它只能是盘整；#3、#4 是第二段上涨。"""
    M = zigzag(10, 20, 12, 22, 14, 24, 16, 26, 18, 40, 25, 30, 24, 29, 23, 28, 26, 45, 35, 50, 40, 55, 45, 60, 50,
               65, 55, 70, 60)
    P = [FakePivot(1), FakePivot(5, UP, upgraded=True, nswings=9), FakePivot(15, UP), FakePivot(19, UP),
         FakePivot(23, UP)]
    units, groups = decompose(M, P)
    assert [(u.kind, u.first, u.last) for u in units] == [(U, 0, 1), (R, 2, 2), (U, 3, 4)]
    assert units[0].notes == ((2, 'stop_upgraded'),) and units[1].notes == ((2, 'same_dir'),)
    pts = [M[0].start] + [m.end for m in M]
    assert [(pts[u.start_at].price, pts[u.end_at].price) for u in units] == [(10, 40), (40, 35), (35, 70)]
    assert groups == []


def test_shared_segment_edge():
    """Step 5 按 L61 第9段重新组合时，后一个中枢可能从前一个中枢的第三段开始（两者共用一段）：
    它们之间没有分界范围，前一个中枢不能留在趋势里（'shared'），分界点在共用的那段两端里找，每段至少一段线段。"""
    M = zigzag(10, 20, 14, 19, 15, 25, 18, 24, 19, 23, 21, 22)
    P = [FakePivot(1), FakePivot(5, UP), FakePivot(7, EXPAND)]
    units, groups = decompose(M, P)
    assert [u.kind for u in units] == [R, R, R]
    assert units[0].notes == ((0, 'alone'), (1, 'shared')) and units[1].notes == ((1, 'shared'),)
    assert groups and (groups[0].first, groups[0].last) == (1, 2)
    for a, c in zip(units, units[1:]):
        assert a.end_at == c.start_at
    assert all(u.end_at > u.start_at for u in units)


# ============================================================================ 性质
def _shared_at(P, a, b):
    return b.first < len(P) and P[b.first].first < P[a.last].first + 3


def check_units(T, P, S, groups, final=True):
    """走势类型的基本性质（L17、L18、L20、L33、L38、L43、L99）。中枢按分解用的（TrendType.dpivots，2026-11-30：从转折点
    起换组合、与后一个扩张的中枢合并，trend._plan）。"""
    if not P:
        assert T == []
        return
    assert T[0].first == 0 and T[-1].last == len(P) - 1
    D, _, _, fin = _plan(S, P)                                # 增量构造挂上的分解用中枢与从头算的相同
    assert [(d.first, d.zd, d.zg, d.relation) for t in T for d in t.dpivots] == \
        [(d.first, d.zd, d.zg, d.relation) for d in D]
    c = 0                                                     # 前 c 个分解用的中枢都不会再变
    while c < len(fin) and fin[c]:
        c += 1
    for k, t in enumerate(T):
        assert t.index == k and t.pivots == P[t.first:t.last + 1] and t.start_at < t.end_at <= len(S)
        if k:
            assert T[k - 1].end_at == t.start_at and T[k - 1].last + 1 == t.first      # 首尾相接，中枢不漏不重
        dp = t.dpivots
        shared = (k and _shared_at(P, T[k - 1], t)) or (k + 1 < len(T) and _shared_at(P, t, T[k + 1]))
        if not shared:
            for i, p in enumerate(dp):                        # 中枢的前三段都在这段走势类型里（L99）；第一个中枢也可以
                f = t.start_at if i == 0 and t.start_at in t.turns else p.first   # 由从转折点起的三段成立（L99 第5段）
                assert t.start_at <= f and f + 3 <= t.end_at, (k, p.index)
            assert t.segment_count >= 3                       # 走势分解定理二（L17 第12段）
        if t.is_trend:
            assert len(dp) >= 2                               # L17 第8段
            want = UP if t.kind is U else DOWN
            for a, b in zip(dp, dp[1:]):                      # L18 第7段、L20 中心定理二
                assert b.relation is want and relation_of(a, b) is want
            assert not any(p.upgraded for p in dp[:-1])                               # L33、L43 第11段
            if k + 1 < len(T) and T[k + 1].is_trend:
                assert T[k + 1].kind is not t.kind                                     # L43 第3段
            if k:                                             # 规则 2c：第一个中枢不是前一个中枢的同向扩张
                A, B = T[k - 1].dpivots[-1], dp[0]
                assert not (B.relation is EXPAND and A.has_leave and A.side == t.kind.sign), (k, t.first)
        else:
            assert len(dp) == 1
        # 状态：最后一段进行中；已确认是前缀式的，依据的中枢都已确认
        if k == len(T) - 1:
            assert t.status is TrendStatus.OPEN
        else:
            assert t.status is not TrendStatus.OPEN
            if t.is_confirmed:
                last = t.dfirst + len(t.dpivots) - 1
                assert last + TrendTypeBuilder.HORIZON < c and all(x.is_confirmed for x in T[:k])
    # 中枢组：相邻、彼此扩张的盘整，取到最长（规则 5）
    grouped = set()
    for g in groups:
        assert all(not t.is_trend for t in g.units)
        for a, b in zip(g.units, g.units[1:]):
            assert b.index == a.index + 1 and b.dpivots[0].relation is EXPAND
        if len(g.units) == 1:
            assert g.upgraded
        grouped.update(t.index for t in g.units)
    for a, b in zip(T, T[1:]):
        if not a.is_trend and not b.is_trend and b.dpivots[0].relation is EXPAND:
            assert a.group is b.group is not None
    for t in T:
        assert (t.index in grouped) == (t.group is not None)


def _spec(t):
    return t.kind, t.first, t.last, t.start_at, t.end_at, t.notes, t.status, t.group.index if t.group else None


def random_zigzag(n, seed):
    """随机的一串首尾相接的走势（端点价格），偶尔有一段时间向上或向下倾斜，造出趋势、扩张、9 段升级等各种结构。"""
    rng = random.Random(seed)
    p, d, out, drift = 1000.0, 1, [1000.0], 0
    for _ in range(n):
        if rng.random() < 0.04:
            drift = rng.choice([-6, -3, 0, 0, 0, 3, 6])
        size = rng.choice([2, 3, 4, 5, 6, 8, 10, 13])
        if drift * d > 0:
            size += abs(drift)
        p = round(p + d * size, 2)
        out.append(p)
        d = -d
    return out


def feed_moves(prices, on_step=None, verify=False, config=None):
    """逐段增量：每一步新加一段（进行中），前一段改为已确认，依次更新中枢与走势类型。"""
    pts = seg_points(*prices)
    det, b = PivotDetector(config), TrendTypeBuilder(config)
    b.verify = verify
    M, evs = [], []
    for i in range(len(pts) - 1):
        if M:
            last = M[-1]
            M[-1] = Mv(last.index, last.start, last.end, 'confirmed')
        M.append(Mv(i, pts[i], pts[i + 1], 'open'))
        det.update(M, i)
        evs.append(b.update(M, det.pivots, i).event)
        if on_step is not None:
            on_step(M, det, b)
    return M, det, b, evs


def test_properties_on_random_sequences():
    for seed in range(4):
        M, det, b, _ = feed_moves(random_zigzag(2500, 300 + seed))
        check_units(b.trend_types, det.pivots, M, b.groups)
        assert b.counts['violations'] == 0 and sum(t.is_trend for t in b.trend_types) >= 10
    for seed in range(2):                                     # 走完整条流水线（线段会被改动、推翻）
        an = ChanAnalyzer()
        for r in random_raws(20000, 800 + seed):
            an.feed(r)
        check_units(an.trend_types, an.pivots, an.segments, an.pivot_groups)
        assert an.trend_builder.counts['violations'] == 0


def test_incremental_equals_batch():
    """逐段（逐根K线）增量得到的走势类型，与在最终的线段、中枢上一次分解的结果相同（当下与事后一致，L65 第9段）。"""
    for seed in range(3):
        M, det, b, _ = feed_moves(random_zigzag(2000, 400 + seed))
        batch = TrendTypeBuilder()
        batch.process(M, det.pivots)
        assert [_spec(t) for t in b.trend_types] == [_spec(t) for t in batch.trend_types]
        assert [g.to_dict() for g in b.groups] == [g.to_dict() for g in batch.groups]
    an = ChanAnalyzer()
    for r in random_raws(20000, 900):
        an.feed(r)
    batch = TrendTypeBuilder()
    batch.process(an.segments, an.pivots)
    assert [_spec(t) for t in an.trend_types] == [_spec(t) for t in batch.trend_types]


def test_confirmed_trend_types_never_change():
    """已确认的走势类型，以后任何一段（任何K线）到来都不变（逐步检查）；增量分解与从头分解每次都相同（verify）。"""
    for seed in range(3):
        seen = {}

        def check(M, det, b):
            for t in b.trend_types:
                if t.is_confirmed:
                    key = (t.kind, t.first, t.last, t.start_at, t.end_at, t.notes, t.pivots[0])
                    assert seen.setdefault(t.index, key) == key

        M, det, b, _ = feed_moves(random_zigzag(1500, 500 + seed), check, verify=True)
        assert b.counts['violations'] == 0 and b.counts['resume_mismatch'] == 0 and len(seen) > 50
    seen = {}                                                 # 分解时不换组合（trend_turns=False）同样
    M, det, b, _ = feed_moves(random_zigzag(1500, 500), check, verify=True, config=ChanConfig(trend_turns=False))
    assert b.counts['violations'] == 0 and b.counts['resume_mismatch'] == 0 and len(seen) > 50
    assert all(t.turns == () and t.dpivots == t.pivots for t in b.trend_types)
    old = TrendTypeBuilder.verify
    TrendTypeBuilder.verify = True
    try:
        an, seen = ChanAnalyzer(), {}
        for r in random_raws(20000, 950):
            an.feed(r)
            for t in an.trend_types:
                if t.is_confirmed:
                    key = (t.kind, t.first, t.last, t.start_at, t.end_at, t.notes, t.pivots[0])
                    assert seen.setdefault(t.index, key) == key
        c = an.trend_builder.counts
        assert c['violations'] == 0 and c['resume_mismatch'] == 0 and seen
    finally:
        TrendTypeBuilder.verify = old


def test_prefix_consistency():
    """任意前缀单独计算，已确认的走势类型与全量结果一致。"""
    prices = random_zigzag(2400, 77)
    M, det, b, _ = feed_moves(prices)
    fk = {t.index: _spec(t)[:6] for t in b.trend_types}
    checked = 0
    for n in (600, 1200, 1801):
        Mp, dp, bp, _ = feed_moves(prices[:n])
        for t in bp.trend_types:
            if t.is_confirmed:
                assert fk[t.index] == _spec(t)[:6]
                checked += 1
    assert checked > 100


def test_events():
    """事件：成立、种类变化、结束、并入中枢组、确认，说明里带原文出处；ChanAnalyzer 的 'trend_type' 事件。"""
    M, det, b, evs = feed_moves(random_zigzag(1500, 21))
    cats = {name for ev in evs for name in ('formed', 'changed', 'ended', 'confirmed', 'grouped', 'removed')
            if getattr(ev, name)}
    assert {'formed', 'changed', 'ended', 'confirmed', 'grouped'} <= cats
    text = ''.join(ev.text for ev in evs)
    for word in ('L17 第7段', 'L18 第7段', 'L20 中心定理二', 'L38 第3段', '已确认', '变为上涨', '结束于'):
        assert word in text, word
    for ev in evs:
        for v in ev.formed:
            assert v.trend.index == v.index
    an, got = ChanAnalyzer(), []
    an.on('trend_type', lambda a, ev: got.append(ev))
    results = [an.feed(r) for r in random_raws(20000, 21)]
    assert got and all(ev.changes for ev in got)
    assert sum(1 for r in results if r.trend is not None and r.trend.changes) == len(got)


def test_summary_and_repr():
    an = ChanAnalyzer(symbol='RND', freq='5min')
    for r in random_raws(6000, 8):
        an.feed(r)
    sm = an.summary()
    assert sm['trend_types'] == len(an.trend_types) and sm['pivot_groups'] == len(an.pivot_groups)
    assert '走势类型 %d 段' % len(an.trend_types) in repr(an)
    if an.trend_types:
        t = an.trend_types[0]
        assert t.name.startswith('5分钟') and t.explain().startswith('5分钟')
        d = t.to_dict()
        assert d['kind'] == t.kind.value and d['pivots'] == [p.index for p in t.pivots]


# ============================================================================ 单图递归
def test_level_moves_alternate():
    """本级别走势类型的分界点 → 上一级的次级别走势：一上一下交替，首尾相接，确认是前缀式的。"""
    an = ChanAnalyzer()
    for r in random_raws(12000, 5):
        an.feed(r)
    T = an.trend_types
    L = level_moves(an.segments, T)
    assert L and L[0].start is T[0].start
    for a, b in zip(L, L[1:]):
        assert a.end is b.start and a.direction is not b.direction and a.end_at == b.start_at
    assert L[-1].is_open and not any(m.is_open for m in L[:-1])
    seen_ended = False
    for m in L[:-1]:
        if not m.is_confirmed:
            seen_ended = True
        else:
            assert not seen_ended                             # 已确认的总是前面一截
        assert m.high >= max(m.start.price, m.end.price) and m.low <= min(m.start.price, m.end.price)
        assert m.high == m.high_point.price and m.low == m.low_point.price


def test_recursive_levels_L35():
    """L35 第5段："要形成一个30分钟的中枢，显然只能是3个以上5分钟走势类型的连接才可能"；2007-07-11 答疑7：有了最低级别，
    后面的级别按中枢和走势类型的递归定义严格推出。本图的走势类型当作上一级的次级别走势，三段重叠构成上一级的中枢。"""
    assert next_level('1分钟') == '5分钟' and next_level('30分钟') == '日线' and next_level('15分钟') == '15分钟的高一级'
    an = ChanAnalyzer(freq='1min')
    for r in random_raws(30000, 9):
        an.feed(r)
    lv = an.levels(3)
    assert lv[0].depth == 1 and lv[0].label == '1分钟' and lv[0].trend_types == an.trend_types
    assert len(lv) >= 2
    l2 = lv[1]
    assert l2.label == '5分钟' and len(l2.moves) >= 3
    for p in l2.pivots:
        a, b, c = l2.moves[p.first:p.first + 3]
        assert (p.zd, p.zg) == (max(a.low, b.low, c.low), min(a.high, b.high, c.high))
        assert p.unit == '走势' and p.name == '5分钟中枢'
    check_units(l2.trend_types, l2.pivots, l2.moves, l2.groups)
    same = recursive_levels(an.segments, an.pivots, '1分钟', 3)
    assert [len(x.pivots) for x in same] == [len(x.pivots) for x in lv]


# ============================================================================ 回放页面
def test_replay_page_has_trend_tab():
    """回放页面的 Step 6 数据：每一步是走势类型的一次变化；线段、中枢、走势类型按尾部变化还原后与最终结果一致；
    动作、焦点、原文出处齐全。"""
    from chanlun_oop.viz.player import AlgorithmPlayer, _tt_row, _grp_row
    an = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(400, 5):
        an.feed(r)
    piv = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(30000, 9):
        piv.feed(r)
    pl = AlgorithmPlayer(an, 100, 300, pivot_analyzer=piv)
    data = pl.build_data()
    tt = data['tt']
    assert tt and len(tt['steps']) > 5 and tt['meta']['units'] == len(pl.an5.trend_types)
    acts = {e['a6'] for e in tt['steps']}
    assert acts <= {'trend', 'range', 'group', 'tend', 'ended', 'formed', 'extend', 'removed', 'reopen', 'move',
                    'confirm', 'none'}
    assert 'formed' in acts and ('group' in acts or 'trend' in acts)
    rows = []
    for e in tt['steps']:
        keep, tail = e['tt']
        rows = rows[:keep] + tail
        assert e['q6'] and all(q in data['quotes'] for q in e['q6'])
        assert e['f6'] is None or any(r[0] == e['f6'] for r in rows)
        for r in rows:
            assert r[1] in 'udr' and r[4] < r[5] and r[10] in 'oec'
    # 每一步记的是那根K线时的样子：回放到最后一步，与同一根K线时重新算出来的一致。（之后端点价格、中枢的 GG/DD
    # 还可能因为笔的延伸而移动，那不算走势类型的变化，不产生事件，所以不与全部数据算完的最终结果比。）
    a2 = ChanAnalyzer(piv.config, piv.symbol, piv.freq)
    for raw in piv.raw_bars[:tt['steps'][-1]['i'] + 1]:
        a2.feed(raw)
    assert rows == [_tt_row(t) for t in a2.trend_types]
    assert tt['steps'][-1]['gp'] == [_grp_row(g) for g in a2.pivot_groups]
    assert [r[:6] + r[10:13] for r in rows] == [_tt_row(t)[:6] + _tt_row(t)[10:13] for t in pl.an5.trend_types]
    assert set(tt['meta']['notes']) == set(NOTE_LABEL)
    html = pl.render(full=True)
    assert 'Step 6' in html and '"tt":{' in html and 'tab-step6' in html and 'drawInspector6' in html


# ============================================================================ 真实数据
def _real(code, freq):
    if local_data_path(code) is None:
        skip('本地没有 %s 的 1 分钟数据' % code)
    return Resampler.resample(LocalCsvSource().get_bars(code, '1min'), freq)


def test_real_data_properties():
    for code in ('002440.SZ', '300418.SZ', '688248.SH'):
        for freq in ('5min', '30min', 'D'):
            an = ChanAnalyzer.from_dataframe(_real(code, freq), freq=freq)
            check_units(an.trend_types, an.pivots, an.segments, an.pivot_groups)
            assert an.trend_builder.counts['violations'] == 0
            assert an.levels(2)[0].trend_types == an.trend_types


def test_real_example_688248():
    """688248.SH 5 分钟：上涨 25.49 → 36.18（中枢 #1、#2，#2 的 DD 30.47 > #1 的 GG 30.1），
    #3 已有 9 段（L33），下跌 → 42.05（#4、#5）。
    线段按标准模式（L79）划分时，61.16 那个顶被并进了后一段出生时的第一笔（之后的 60.19 落在它里面），线段的顶在 60.99；
    #4 的前三段是 59.94→55.12→60.99→50.5，下跌从 59.94 开始，最高点 61.16 在 #4 的前三段里（L99 第6段：先保证中枢的
    确立），起点不是段内极值。旧做法（segment_standard=False）里 34.71→61.16 是一段，下跌从 61.16 开始。"""
    an = ChanAnalyzer.from_dataframe(_real('688248.SH', '5min'), freq='5min')
    d = an.decomposition()
    ups = [t for t in an.trend_types if t.kind is U]
    downs = [t for t in an.trend_types if t.kind is D]
    assert [(t.first, t.last, t.start.price, t.end.price) for t in ups][:1] == [(1, 2, 25.49, 36.18)]
    assert [(t.first, t.last, t.start.price, t.end.price) for t in downs][:1] == [(4, 5, 59.94, 42.05)]
    t = downs[0]
    assert not t.start_is_extreme and t.high == 61.16 and an.pivots[4].first < t.high_at < an.pivots[4].first + 3
    assert ups[0].notes == ((3, 'upgraded'),)
    g = next(x for x in d if isinstance(x, PivotGroup))
    assert g.pivots == [an.pivots[3]] and g.label == '9 段升级'
    old = ChanAnalyzer.from_dataframe(_real('688248.SH', '5min'), ChanConfig(segment_standard=False), freq='5min')
    downs = [t for t in old.trend_types if t.kind is D]
    assert [(t.first, t.last, t.start.price, t.end.price) for t in downs][:1] == [(4, 5, 61.16, 42.05)]
    assert downs[0].start_is_extreme


def test_real_example_600345():
    """600345.SH 5 分钟：5 个中枢扩张（区间上移）之后，下跌 76.55 → 38.73（#5、#6）。#5 从左到右找是
    60.15→55.54→76.55→60.6（[60.6, 62.5]），最高点 76.55 在它的前三段里；55.54→76.55 的终点是新高、从它起的
    76.55→60.6→67.18→57.86 也重叠且都在 76.55 之下，按结合律改从 76.55 起算（L99 第5–6段，挪两段），下跌从最高点开始。
    Step 5 不改组时（pivot_assoc=False），2026-11-30 起 Step 6 也照 L99 第5段把分界点放在转折点 76.55（中枢 #5 由从它起
    的三段成立，TrendType.turns），下跌照样从最高点开始；之前只能从 61.68 开始，起点不是段内极值（两个都关，
    trend_turns=False，还是这样）。
    （旧做法的线段多出一个中枢：6 个扩张、#6、#7。）"""
    an = ChanAnalyzer.from_dataframe(_real('600345.SH', '5min'), freq='5min')
    d = an.decomposition()
    assert isinstance(d[0], PivotGroup) and len(d[0].pivots) == 5 and d[0].drift == '上移'
    t, p = d[1], an.pivots[5]
    assert t.kind is D and (t.first, t.last, t.start.price, t.end.price) == (5, 6, 76.55, 38.73)
    assert t.start_is_extreme and t.high == 76.55 and p.shift == 2 and p.enter.end.price == 76.55
    assert p.relation is EXPAND and an.pivots[6].relation is DOWN                  # 关系不变
    an = ChanAnalyzer.from_dataframe(_real('600345.SH', '5min'), ChanConfig(pivot_assoc=False), freq='5min')
    t = an.decomposition()[1]
    assert (t.first, t.last, t.start.price, t.end.price) == (5, 6, 76.55, 38.73)
    assert t.start_is_extreme and an.pivots[5].first < t.start_at < an.pivots[5].first + 3 and t.start_at in t.turns
    cfg = ChanConfig(pivot_assoc=False, trend_turns=False)
    an = ChanAnalyzer.from_dataframe(_real('600345.SH', '5min'), cfg, freq='5min')
    t = an.decomposition()[1]
    assert (t.first, t.last, t.start.price, t.end.price) == (5, 6, 61.68, 38.73)
    assert not t.start_is_extreme and t.turns == () and t.dpivots == t.pivots
    old = ChanAnalyzer.from_dataframe(_real('600345.SH', '5min'), ChanConfig(segment_standard=False), freq='5min')
    d = old.decomposition()
    assert len(d[0].pivots) == 6 and (d[1].first, d[1].last, d[1].start.price, d[1].end.price) == (6, 7, 76.55, 38.73)


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
