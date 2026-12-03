# -*- coding: utf-8 -*-
"""
chan_v3 单元测试：手工构造的序列逐条检验 包含、分型、笔、线段、中枢、走势类型 的规则（注明原文课次），
再加随机序列的性质测试，以及真实数据（cl_testdata 下的股票，若存在）上各级别的定义检查。

运行（不依赖 pytest，也可以用 pytest）：
    python cl_verify/test_chan_v3.py
    pytest -q cl_verify/test_chan_v3.py
真实数据目录默认 clfree/cl_testdata，可用环境变量 CL_TESTDATA 指定。
"""
import os
import sys
import glob
import random
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, PARENT)                # chan_v3.py 在上一级（clfree）
sys.path.insert(0, HERE)
import chan_v3 as cv                      # noqa: E402

DATA = os.environ.get('CL_TESTDATA', os.path.join(PARENT, 'cl_testdata'))


# ----------------------------------------------------------------------------- 工具
def points(prices):
    """交替的转折点价格 -> [Point]"""
    return [cv.Point(i, str(i), float(p), i > 0 and p > prices[i - 1]) for i, p in enumerate(prices)]


def moves_of(prices):
    pts = points(prices)
    return [cv.Move(a, b) for a, b in zip(pts, pts[1:])]


def level_of(prices):
    """把一串转折点当作次级别走势，算一个级别：返回 (legs, current, trends)"""
    pts = points(prices)
    moves = [cv.Move(a, b) for a, b in zip(pts, pts[1:])]
    info = {}
    legs, current = cv.split_legs(prices, *cv.trend_rules(moves), info=info)
    return legs, current, cv.make_trends(pts, moves, legs, current, info)


def zigzag(n, rng, lo=0.3, hi=3.0):
    P = [100.0]
    for k in range(n):
        step = rng.uniform(lo, hi)
        P.append(P[-1] + (step if k % 2 == 0 else -step))
    return P


def bars_from_path(path):
    """价格路径 -> 每根K线高低点（相邻价格之间一根），用来生成干净的笔"""
    highs = [max(a, b) for a, b in zip(path, path[1:])]
    lows = [min(a, b) for a, b in zip(path, path[1:])]
    return highs, lows


def strokes_of(highs, lows, new=False):
    return cv.build_strokes(cv.merge_bars(highs, lows), [str(i) for i in range(len(highs))], new=new)


def seg(P):
    return cv.split_legs(P, cv.segment_can_end, cv.segment_ends)


def check_legs(P, legs, current, moves=None, info=None):
    """split_legs 结果的通用性质：
        · 首尾相接；终点是段内极值（按 f+g+h 分组的段除外），起点也是（从定下来的背驰点出发的段、分组的段除外）；
        · 线段（不给 moves）方向交替；
        · 走势类型（给 moves）：完成的段至少三段次级别走势、里面有中枢（17 课分解定理二），
          所有段（含进行中的）都不含更高级别的中枢（43 课）。"""
    info = info or {}
    groups, anchors = info.get('groups', set()), info.get('anchored', set())
    spans = legs + ([current] if current[1] > current[0] else [])
    for (a, b), (c, _) in zip(spans, spans[1:]):
        assert b == c, ('不相接', spans)
    for k, (s, e) in enumerate(spans):
        up = P[e] > P[s]
        seg = P[s:e + 1]
        grouped = (s, e) in groups
        if not grouped:
            assert (max(seg) if up else min(seg)) == P[e], ('终点不是极值', s, e)
            assert (min(seg) if up else max(seg)) == P[s] or s in anchors, ('起点不是极值', s, e)
        if moves is None and k:
            assert up != (P[spans[k - 1][1]] > P[spans[k - 1][0]]), ('方向没有交替', spans[k - 1], (s, e))
        if moves is not None:
            done = k < len(legs)
            stop = e if done else len(moves)
            ps = cv.find_pivots(moves, s, stop) if grouped else cv.leg_pivots(moves, s, stop, 1 if up else -1)
            assert not done or (e - s >= 3 and ps), ('完成的走势类型不到三段次级别走势，或没有中枢', s, e)
            assert not grouped or e - s in (3, 5), ('分组的段不是三段或五段', s, e)
            assert not any(p.upgraded for p in ps), ('走势类型里有 9 段以上的中枢', s, e)
            assert not any(cv.overlap(a, b) for a, b in zip(ps, ps[1:])), ('走势类型里有重叠的中枢', s, e)


# ----------------------------------------------------------------------------- 包含处理、分型（62、65 课）
def test_merge_up_takes_higher_high_and_higher_low():
    bars = cv.merge_bars([10, 12, 11.5], [5, 6, 7])
    assert [(b.high, b.low) for b in bars] == [(10, 5), (12, 7)]
    assert (bars[1].hi_i, bars[1].lo_i) == (1, 2)          # 极值来自哪根原始K线


def test_merge_down_takes_lower_high_and_lower_low():
    bars = cv.merge_bars([12, 10, 9.5], [6, 5, 5.5])
    assert [(b.high, b.low) for b in bars] == [(12, 6), (9.5, 5)]
    assert (bars[1].hi_i, bars[1].lo_i) == (2, 1)


def test_merge_equal_extreme_keeps_first_bar():
    bars = cv.merge_bars([10, 12, 12], [5, 6, 6.5])          # 第三根与第二根同高：高点仍算第二根的
    assert [(b.high, b.low, b.hi_i) for b in bars] == [(10, 5, 0), (12, 6.5, 1)]


def test_fractals():
    bars = cv.merge_bars([1, 3, 2, 1.5, 2.5], [0.5, 2, 1, 0.8, 1.6])
    assert cv.fractals(bars) == [(1, 1), (3, -1)]


# ----------------------------------------------------------------------------- 笔（77、81 课）
def test_strokes_on_clean_zigzag():
    path = [10, 11, 12, 13, 14, 15, 16, 15, 14, 13, 12, 11, 10, 11, 12, 13, 14, 15, 16, 17]
    st = strokes_of(*bars_from_path(path))
    assert [(p.price, p.top) for p in st] == [(16, True), (10, False)]


def test_strokes_need_min_gap():
    path = [10, 11, 12, 13, 14, 15, 16, 15, 14.5, 15.5, 16.5, 17, 18, 19, 20, 21]   # 顶后两根就回升
    st = strokes_of(*bars_from_path(path))
    assert all(p.top for p in st[:1]) and len(st) <= 1, [(p.price, p.top) for p in st]


def test_strokes_extend_to_higher_top():
    path = [10, 11, 12, 13, 14, 15, 16, 15, 14, 15, 16, 17, 18, 17, 16, 15, 14, 13, 12, 11, 10]
    st = strokes_of(*bars_from_path(path))
    assert st[0].price == 18 and st[0].top                    # 16 那个顶被 18 替换（中间的底太近，成不了笔）


def test_stroke_only_needs_top_high_above_bottom_high():
    # 77 课：顶分型最高K线要有一部分高于底分型最低K线 —— 只比高点；顶K线的低点低于底K线也可以
    B = cv.Bar
    bars = [B(6, 3, 0, 0), B(7, 4, 1, 1), B(8, 5, 2, 2), B(9, 6, 3, 3), B(12, 2.5, 4, 4)]
    assert cv._is_stroke(bars, 0, 4, 1)
    bars[4] = B(5.5, 2.5, 4, 4)                               # 顶的高点不高于底的高点：不成笔
    assert not cv._is_stroke(bars, 0, 4, 1)


def test_equal_tops_keep_the_first():
    # 77 课：连续的顶一样高，取最先一个与新出现的底连成一笔
    highs = [10, 11, 12, 13, 14, 16, 15, 14, 15, 16, 15, 14, 13, 12, 11, 10, 11]
    lows = [h - 1 for h in highs]
    st = strokes_of(highs, lows)
    assert [(p.i, p.price, p.top) for p in st] == [(5, 16, True), (15, 9, False)]


def test_new_stroke_allows_three_merged_bars_apart():
    # 81 课新笔：顶底分型不共用K线（合并后序号差 3），顶、底两根原始K线之间至少 3 根原始K线
    highs = [10, 12, 14, 13, 12.5, 12, 11, 12]
    lows = [9, 11, 13, 12, 12.2, 11, 10, 11]                 # 第 4 根被第 3 根包含
    assert [(p.price, p.top) for p in strokes_of(highs, lows)] == [(14, True)]
    assert [(p.i, p.price, p.top) for p in strokes_of(highs, lows, new=True)] == [(2, 14, True), (6, 10, False)]


# ----------------------------------------------------------------------------- 线段（67、71、81 课）
def test_segment_needs_three_strokes_and_feature_break():
    P = [0, 10, 6, 12, 8, 15, 11, 13, 9, 11, 7]               # 15 之后：向下笔 15->11，然后 13->9 低点更低
    legs, current = cv.split_legs(P, cv.segment_can_end, cv.segment_ends)
    assert legs == [(0, 5)], legs
    assert current[0] == 5


def test_segment_with_gap_waits_for_reverse_fractal():
    P = [0, 10, 8, 20, 17, 18, 16, 17.5, 15, 16]              # 第一、二元素有缺口（17 > 10）
    legs, _ = cv.split_legs(P, cv.segment_can_end, cv.segment_ends)
    assert legs == [], legs                                   # 反向特征序列还没有底分型，线段未结束


def test_segment_gap_is_judged_by_the_first_stroke():
    # 71 课：第二元素就是转折点开始的第一笔。12 下来第一笔到 9.8，已跌破之前的顶 10：没有缺口（第一种情况）；
    # 之后 10.2 那笔被包含，合并后的低点虽高于 10，也不改变这一点
    P = [0, 10, 6, 12, 9.8, 11, 10.2, 10.8, 9.9]
    legs, current = cv.split_legs(P, cv.segment_can_end, cv.segment_ends)
    assert legs == [(0, 3)] and current == (3, 4), (legs, current)


def test_segment_gap_compares_with_highest_earlier_top():
    # 81 课答疑：没创新高的顶（9）不算待破坏的顶点；15 下来第一笔到 9.5，跌破了最高的顶 10：没有缺口
    P = [0, 10, 5, 9, 4, 15, 9.5, 12, 8]
    legs, current = cv.split_legs(P, cv.segment_can_end, cv.segment_ends)
    assert legs == [(0, 5)] and current == (5, 8), (legs, current)


def test_segment_case1_example():
    # 第一种情况（skill 构造例）：特征元素 [15,20] [18,25] [22,30] [19,27]，第一、二元素无缺口，第三元素更低
    P = [10, 20, 15, 25, 18, 30, 22, 27, 19]
    assert seg(P) == ([(0, 5)], (5, 8))


def test_segment_case2_confirms_two_segments():
    # 第二种情况（67、77 课）：[18,25] 与 [26,30] 有缺口；30 之后的特征序列 [26,28] [21,24] [23,29] 出现底分型，
    # 它就是下一段被再下一段破坏：0-5 与 5-8 两段同时确认，5-8 不再按自己的特征序列分两种情况
    P = [10, 20, 15, 25, 18, 30, 26, 28, 21, 24, 23, 29]
    assert seg(P) == ([(0, 5), (5, 8)], (8, 11))


def test_segment_case2_new_high_before_fractal():
    # 78 课：B 对 A 是第二种情况，C 没形成第二特征序列的分型就创新高 —— A、B、C 只算一段。
    # 第三元素本身创新高：以笔的终点为准，先看到新高，候选转折点作废（skill 第 7 步的约定）
    P = [10, 20, 15, 25, 18, 30, 26, 28, 21, 24, 23, 31]
    assert seg(P) == ([], (0, 11))


def test_segment_second_sequence_inclusion_L81():
    # 81 课答疑：第二特征序列前两个元素 [24,27] [22,26]：7 低于 5 → 底分型 → 三段；
    # 7 不低于 5（这里 27.5）→ [22,27.5] 包含 [24,27]，合并后没有底分型，随后创新高 → 一段
    assert seg([10, 20, 15, 30, 24, 27, 22, 26, 23, 29]) == ([(0, 3), (3, 6)], (6, 9))
    assert seg([10, 20, 15, 30, 24, 27, 22, 27.5, 23, 31]) == ([], (0, 9))


def test_segment_third_stroke_inside_first_L71():
    # 71 课：转折点后第一笔就破坏（18 < 20），第三笔 22-19 在第一笔 25-18 的范围内，方向未定：
    # 先破第一笔的终点 18 → 新线段成立；先破起点 25 → 原线段延续
    assert seg([10, 20, 15, 25, 18, 22, 19, 21, 17]) == ([(0, 3)], (3, 8))
    assert seg([10, 20, 15, 25, 18, 22, 19, 21, 18.5, 26]) == ([], (0, 9))
    assert seg([10, 20, 15, 25, 18, 22, 19, 21, 18.5, 23, 17]) == ([(0, 3)], (3, 10))


def test_segment_break_then_new_high_L77():
    # 77 课：第一笔笔破坏后，接着一笔就创新高，再一笔根本不触及破坏那一笔 —— 构不成线段破坏
    assert seg([10, 20, 15, 25, 18, 27, 26]) == ([], (0, 5))


def test_segment_80_83_L77():
    # 77 课 80-83：向下段 30-15 被一笔破坏（15-22），接着向下的走势 A（22-17-20-16）没创新低，
    # 随后的反弹（16-21-18-23）把 A 线段破坏：笔破坏、A、反弹合成一段向上线段 15-23（81-82）
    assert seg([30, 20, 25, 15, 22, 17, 20, 16, 21, 18, 23, 12]) == ([(0, 3)], (3, 10))
    # 反弹只有一笔就创新低：A 是原来向下段的延续
    assert seg([30, 20, 25, 15, 22, 17, 20, 16, 21, 12]) == ([], (0, 9))


def test_segment_start_not_extreme_is_standardized_L78():
    # 78 课：B（30-14）已确认破坏 A，向上的破坏笔突破了 B 的起点 30 到 33，随后的下跌又破了 14：
    # B 延续，起点不是最高点；按 78 课的标准化，以段内最高点 33 作端点，所以 A 延续到 33
    assert seg([10, 20, 15, 30, 18, 24, 16, 20, 14, 33, 25, 29, 12]) == ([(0, 9)], (9, 12))
    # 下跌没破 14：由那一笔延伸出向上线段，B 被破坏
    assert seg([10, 20, 15, 30, 18, 24, 16, 20, 14, 33, 25, 31, 22, 35]) == ([(0, 3), (3, 8)], (8, 13))


def test_segment_equal_high_is_inclusion():
    # 30 之后的特征元素 [18,30] 与 [16,30]：一样高、低点更低，是包含（合并后不变），不是第三元素；随后创新高，线段延续
    assert seg([10, 20, 15, 30, 18, 30, 16, 33, 25]) == ([], (0, 7))
    assert seg([10, 20, 15, 30, 18, 29, 16, 33, 25]) == ([(0, 3)], (3, 6))      # 29 低于 30：顶分型成立


def test_segment_properties_on_random_sequences():
    rng = random.Random(5)
    for _ in range(300):
        P = zigzag(rng.randint(10, 400), rng)
        legs, current = cv.split_legs(P, cv.segment_can_end, cv.segment_ends)
        check_legs(P, legs, current)
        assert all(e - s >= 3 for s, e in legs)


# ----------------------------------------------------------------------------- 中枢（17、20、33、52 课）
def test_pivot_three_overlapping_moves():
    moves = moves_of([0, 10, 4, 8, 5, 12])
    (p,) = cv.find_pivots(moves)
    assert (p.zd, p.zg) == (4, 8)                             # 前三段 0-10、10-4、4-8 的重叠
    assert len(p.parts) == 5 and p.left and p.leave is moves[4]   # 8-5 仍碰到中枢；5-12 碰到后离开
    assert (p.dd, p.gg) == (0, 10)                            # 不含离开段
    assert cv.third_point(p, moves) is None                   # 离开后还没有下一段


def test_standard_pivot_starts_against_the_trend():
    # 标准分解：下跌走势里的中枢是“上下上”，第一段 10-4 是进入段，不算进中枢
    moves = moves_of([10, 4, 8, 5, 7, 2])
    (p,) = cv.find_pivots(moves, d=-1)
    assert p.first == 1 and (p.zd, p.zg) == (5, 7) and p.left and (p.dd, p.gg) == (4, 8)
    (q,) = cv.find_pivots(moves)                              # 不限方向时从第一段起
    assert q.first == 0 and (q.zd, q.zg) == (5, 8)


def test_staircase_has_no_standard_pivot():
    # 每次回调都不回到前一段的高点之下：上涨里找不到“下上下”的重叠，没有中枢（直上直下不成中枢）
    moves = moves_of([10, 20, 18, 30, 28, 40, 38, 50])
    assert cv.find_pivots(moves, d=1) == []
    assert cv.find_pivots(moves) != []                        # 若允许“上下上”，每三段都会有重叠
    (p,) = cv.leg_pivots(moves, 0, 3, 1)                      # 找不到标准中枢：a 不存在，从第一段开始（20、33 课）
    assert p.first == 0 and (p.zd, p.zg) == (18, 20)


def test_single_price_pivot_L54():
    # 54 课：d1 = g2，(d1g1+g1d2+d2g2) 的重叠只有一个价位 [d1, g2]，也是中枢；g3 是第三类卖点
    P = [18.5, 17.0, 17.8, 16.6, 17.0, 16.2, 16.8, 15.8]
    p = cv.find_pivots(moves_of(P), d=-1)[0]
    assert p.first == 1 and p.zd == p.zg == 17.0 and p.left
    assert cv.third_point(p, moves_of(P)).price == 16.8


def test_pivot_third_move_can_be_the_leave():
    moves = moves_of([5, 10, 7, 9, 6, 6.8, 5.5])              # 9-6 碰到 [7,9] 后离开，6-6.8 回不来
    p = cv.find_pivots(moves)[0]
    assert (p.zd, p.zg) == (7, 9) and len(p.parts) == 4 and p.left
    assert cv.third_point(p, moves).price == 6.8              # 回抽不回中枢：第三类卖点
    moves = moves_of([10, 7, 9, 6, 6.8, 5.5])                 # 只有三段重叠、第三段就离开：也是中枢
    p = cv.find_pivots(moves)[0]
    assert len(p.parts) == 3 and p.left and (p.dd, p.gg) == (7, 10)


def test_third_point_on_the_last_move_is_tentative():
    moves = moves_of([5, 10, 7, 9, 6, 6.8])                   # 回抽 6-6.8 是最后一段，还在走
    p = cv.find_pivots(moves)[0]
    assert cv.third_point(p, moves).price == 6.8
    assert cv.third_point(p, moves, final=True) is None


def test_third_point_skips_same_direction_moves_L20():
    # 20 课：一个次级别走势类型向上离开中枢，然后以一个次级别走势类型回试，低点不跌破 ZG。
    # 按结合律分组的走势类型会让相邻两段同向：离开（11->14）之后又是一段向上（14->15，段内回落到 13.5，没碰中枢），
    # 它并进离开的走势；回试是其后第一段向下的 15->12.6，第三类买点在 12.6（以前取紧接离开段那段的终点 15）
    P = [12, 10, 12.5, 11, 14, 15, 12.6, 16]
    pts = points(P)
    ms = [cv.Move(a, b) for a, b in zip(pts, pts[1:])]
    ms[4] = cv.Move(pts[4], pts[5], 13.5, 15, cv.Point(99, '4.5', 13.5, False))
    p = cv.find_pivots(ms, 0, d=1)[0]
    assert (p.zd, p.zg) == (11, 12) and p.leave is ms[3] and p.side == 1
    assert cv.third_point(p, ms).price == 12.6


def test_third_point_side_and_internal_low_L20():
    # 离开段 12.5->12.3 本身向下（段内 10.5~14，按结合律分组的走势类型），终点却在 ZG 12 之上：是向上离开。
    # 其后 12.3->13.5 同向、不碰中枢；回试 13.5->12.9 的最低点 12.6 在段内，不在端点上，第三类买点取 12.6
    P = [12, 10, 12.5, 12.3, 13.5, 12.9, 15]
    pts = points(P)
    ms = [cv.Move(a, b) for a, b in zip(pts, pts[1:])]
    ms[2] = cv.Move(pts[2], pts[3], 10.5, 14)
    low = cv.Point(99, '4.5', 12.6, False)
    ms[4] = cv.Move(pts[4], pts[5], 12.6, 13.5, low)
    p = cv.find_pivots(ms, 0, d=1)[0]
    assert (p.zd, p.zg) == (10.5, 12) and p.leave is ms[2] and p.leave.dir == -1 and p.side == 1
    assert cv.third_point(p, ms) is low
    ms[4] = cv.Move(pts[4], pts[5], 11.8, 13.5, cv.Point(99, '4.5', 11.8, False))
    assert cv.third_point(p, ms) is None                      # 回试的段内低点跌破了 ZG：不是第三类买点


def test_no_pivot_without_overlap():
    moves = moves_of([5, 6, 0, 1])                            # 中间一段比两边都长、两边互不重叠
    assert cv.find_pivots(moves) == []
    moves = moves_of([0, 10, 9, 20, 19, 30])                  # 0-10/10-9/9-20 重叠在 [9,10]，9-20 即离开
    assert [(p.zd, p.zg, len(p.parts), p.left) for p in cv.find_pivots(moves)] == [(9, 10, 3, True)]


def test_pivot_still_extending():
    moves = moves_of([0, 10, 4, 8, 5, 7])
    (p,) = cv.find_pivots(moves)
    assert not p.left and p.leave is None and len(p.parts) == 5


def test_nine_moves_make_a_higher_level_pivot():
    # 33 课：延伸出 6 段（连同前三段共 9 段）就构成高一级别的中枢
    P = [0, 10, 4, 8, 5, 9, 4.5, 8.5, 5.5, 9.5, 6, 20]
    p = cv.find_pivots(moves_of(P), d=1)[0]
    assert len(p.swings) == 9 and p.upgraded
    p = cv.find_pivots(moves_of(P[:5] + [20]), d=1)[0]
    assert len(p.swings) == 3 and not p.upgraded


def test_overlapping_pivots_count_as_one_center():
    # 17 课答疑：两个同向中枢震荡区间重叠，构成高一级别的中枢，本级别也看成一个中枢；趋势里中枢之间绝对不重叠
    def pivot(prices):
        m = moves_of(prices)
        return cv.Pivot(0, m, min(x.high for x in m[:3]), max(x.low for x in m[:3]), False)
    a, b, c = pivot([10, 4, 8, 5]), pivot([11, 9, 12, 9.5]), pivot([16, 14, 17, 15])
    move = cv.Move(cv.Point(0, '0', 0.0, False), cv.Point(1, '1', 20.0, True))
    parts = a.parts
    assert cv.overlap(a, b) and not cv.overlap(b, c)
    assert cv.Trend(move, parts, [a, b], 'ended').kind == '盘整'
    t = cv.Trend(move, parts, [a, b, c], 'ended')
    assert len(t.centers) == 2 and t.kind == '上涨趋势'
    d = pivot([18, 15.5, 17, 9])                              # 与 c 重叠，并入后这一组的低点 9 又碰到了 a、b 那组
    t = cv.Trend(move, parts, [a, b, c, d], 'ended')
    assert len(t.centers) == 1 and t.kind == '盘整'


# ----------------------------------------------------------------------------- 走势类型（17、18、20、71 课）
def test_consolidation_then_reversal():
    # 0->12 上涨，中枢（下上下）[5,8]、GG 10；12 之后下跌的中枢（上下上）[9,10]，震荡低点 7 回到了 GG 10 之下
    legs, current, trends = level_of([0, 10, 4, 8, 5, 12, 9, 11, 7, 10, 3])
    assert legs == [(0, 5)] and current == (5, 10), (legs, current)
    assert trends[0].kind == '盘整' and trends[0].state == 'ended' and trends[1].state == 'open'
    assert trends[0].pivots[0].first == 1                     # 0-10 是进入段


def test_uptrend_with_two_pivots():
    P = [0, 10, 4, 8, 5, 14, 12, 13.5, 12.5, 20, 15, 18, 13, 16, 9]
    legs, current, trends = level_of(P)
    assert legs == [(0, 9)] and current == (9, 14), (legs, current)   # 20 之后的中枢回到了前中枢 GG 14 之下
    t = trends[0]
    assert t.kind == '上涨趋势' and len(t.pivots) == 2 and t.pivots[1].dd > t.pivots[0].gg
    assert all(p.parts[0].dir == -1 for p in t.pivots)       # 上涨里的中枢都是下上下


def test_new_pivot_above_last_pivot_keeps_trend_going():
    P = [0, 10, 4, 8, 5, 14, 12, 13.5, 12.5, 13.8]            # 14 之后的中枢完全在前中枢（GG 10）之上
    legs, current, _ = level_of(P)
    assert legs == [] and current == (0, 5), (legs, current)


def test_stalled_pivots_after_peak_end_trend():
    # 30 之后形成的两个中枢都在前中枢（GG 10）之上，但后一个比前一个低：高点之后已是下跌，在 30 结束
    P = [0, 10, 4, 8, 5, 30, 26, 28, 24, 27, 20, 23, 21, 22]
    legs, current, _ = level_of(P)
    assert legs == [(0, 5)] and current == (5, 10), (legs, current)


def test_v_reversal_keeps_higher_pivot_out():
    # 12->3 的下跌已成立（有中枢），随后一段直接冲到 14 越过了下跌的起点，又跌破 3。
    # 若按“被破坏才结束”让 0->12 的上涨延续到 14，它会把 12->3 里的中枢（震荡低点 3 回到了前中枢 GG 10 之下）
    # 包进来，形成更高级别的中枢 —— 43 课不允许。所以 0->12 在 12 结束并确定下来，12->3 在最低点结束，也定下来。
    # 3 之后 3->14、14->2 只有两段，还构不成中枢：从 3 出发的这段还在走，2 跌破了 3，它就朝下走，起点仍是 3
    # （以前 3->14 被当成连接段；99 课：背驰点之后的走势就是下一段走势类型，不留单段次级别走势）
    legs, current, trends = level_of([0, 10, 4, 8, 5, 12, 9, 11, 7, 10, 3, 14, 2])
    assert legs == [(0, 5), (5, 10)] and current == (10, 12), (legs, current)
    assert [t.kind for t in trends] == ['盘整', '盘整', '未成形']
    t = trends[2]
    assert t.anchored and t.move.dir == -1 and (t.move.low, t.move.high) == (2, 14)


def test_rush_to_extreme_can_end_L33():
    # 0->10->9->20 一口气冲到最高点：标准分解在最高点之前找不到中枢，以前这段就结束不了，
    # 之后几个月的震荡全被它吞掉。a 不存在时中枢从第一段开始（[9,10]），20 之后的两个中枢依次走低 → 在 20 结束
    legs, current, trends = level_of([0, 10, 9, 20, 15, 18, 15.5, 17.5, 12, 14, 11, 13, 10])
    assert legs == [(0, 3)], (legs, current)
    p = trends[0].pivots[0]
    assert p.first == 0 and (p.zd, p.zg) == (9, 10)


def test_pivot_after_peak_in_trend_direction_L43():
    # 12 之后：12-9、9-11、11-9.5 构成中枢（“下上下”，按上涨的分解），它的震荡低点 9 回到了前中枢 GG 10 之下，
    # 两个中枢震荡区间重叠（中枢中心定理二）。还没等“上下上”的中枢形成就创了新高 13：
    # 上涨不能延续到 13（会含更高级别中枢），在 12 结束（43 课：分解点就是那个背驰点）。
    # 99 课 a+b+c+d+e+(f+g+h)：12 之后的 f+g+h = 12-9、9-11、11-9.5 就是下一段走势类型的中枢 [9.5,11]，
    # 这段从 12 出发、越过 12 之后朝上走，起点不是段内最低点（以前 12-9 被当成连接段）
    legs, current, trends = level_of([0, 10, 4, 8, 5, 12, 9, 11, 9.5, 13])
    assert legs == [(0, 5)] and current == (5, 9), (legs, current)
    t = trends[1]
    assert t.anchored and t.move.dir == 1 and t.move.low == 9 and [(p.zd, p.zg) for p in t.pivots] == [(9.5, 11)]


def test_long_oscillation_after_peak_L33():
    # 20 之后在 15~18.5 之间震荡，一直碰着同一个中枢，延伸到 9 段就是更大级别的中枢（33 课），上涨在 20 结束。
    # 20->15 只有一段就到了这段的最低点，之后的震荡已是更大级别的中枢，这段必须结束：99 课 f+g+h，
    # 从 20 起取三段 20-15、15-18、18-15.5 构成一段走势类型（终点 15.5 不是段内最低点）；
    # 震荡本身也按三段一组分下去（33、66 课：9 段的大中枢按 3+3+3 结合）
    P = [0, 10, 4, 8, 5, 20, 15, 18, 15.5, 18.5, 15.2, 18.2, 15.8, 18.4, 15.3, 18.1, 15.6, 17.9, 15.4]
    legs, current, trends = level_of(P)
    assert legs == [(0, 5), (5, 8), (8, 11), (11, 14)] and current == (14, 15), (legs, current)
    assert [t.grouped for t in trends[:3]] == [False, True, True] and trends[1].move.low == 15
    assert all(len(t.parts) >= 3 and t.pivots for t in trends if t.state != 'open')
    assert not any(p.upgraded for t in trends for p in t.pivots)       # 进行中的那段里也没有


def test_rush_then_long_oscillation_L33():
    # 0->20 一段次级别走势冲到最高点（之前没有中枢），之后在 15~18.5 震荡，20 之后的中枢延伸到 9 段已是
    # 更大级别的中枢，这段必须结束。只有一段不成走势类型（分解定理二），按 99 课 f+g+h：
    # 0-20、20-15、15-18 三段构成中枢 [15,18]，就是第一段走势类型（终点 18 不是段内最高点 20）
    P = [0, 20, 15, 18, 15.5, 18.5, 15.2, 18.2, 15.8, 18.4, 15.3, 18.1, 15.6]
    legs, current, trends = level_of(P)
    assert legs == [(0, 3), (3, 6), (6, 9)] and current == (9, 10), (legs, current)
    t = trends[0]
    assert t.grouped and t.kind == '盘整' and (t.pivots[0].zd, t.pivots[0].zg) == (15, 18) and t.move.high == 20
    # 只有紧接分组之后、从定下来的 18 出发的那段是 anchored；它照常在极值处结束，之后的段又是一般的段
    assert [t.anchored for t in trends] == [False, True, False, False]


def test_rush_then_reverse_trend_L99():
    # 0->20 一段冲到最高点，之后按“上下上”分解，[13,15]、[9,10.5] 两个中枢依次走低：最高点之后已是下跌（②），
    # 这段必须结束，却只有一段次级别走势（以前是连接段）。99 课 f+g+h：0-20、20-12、12-16 构成中枢 [12,16]，
    # 就是第一段走势类型，16 之后是下一段（从定下来的 16 出发）
    P = [0, 20, 12, 16, 13, 15, 8, 11, 9, 10.5, 9.5]
    legs, current, trends = level_of(P)
    assert legs == [(0, 3)] and current == (3, 6), (legs, current)
    assert trends[0].grouped and (trends[0].pivots[0].zd, trends[0].pivots[0].zg) == (12, 16)
    assert trends[1].anchored and trends[1].move.dir == -1


def test_divergence_point_starts_next_trend_L99():
    # 001317 在 1 分钟级别的一段（2026-05-21 ~ 06-29，单位元）：58.56 起的下跌在 50.69 截断（再跌到 50.30，
    # 就会把与前中枢重叠的 [51.77,53.30] 包进来），50.69 就此定下。之后 50.69->55.26 还没成中枢就跌破了 50.69，
    # 以前切成三段连接段。现在从 50.69 出发的这段不会“不成立”（99 课：背驰点之后就是下一段走势类型），
    # 先改朝下、再改朝上，50.69-55.26、55.26-50.30、50.30-61.80 构成中枢 [50.69,55.26]：
    # 一段 50.69->61.80，起点不是段内最低点（50.30 在中间），上一级别用它的实际区间
    P = [58.56, 55.46, 56.25, 53.28, 55.86, 51.77, 53.30, 50.69, 55.26, 50.30, 61.80, 45.06, 47.24, 45.69, 46.43, 37.73]
    legs, current, trends = level_of(P)
    assert legs == [(0, 7), (7, 10)] and current == (10, 15), (legs, current)
    t = trends[1]
    assert t.anchored and t.kind == '盘整' and [(p.zd, p.zg) for p in t.pivots] == [(50.69, 55.26)]
    assert (t.move.low, t.move.high) == (50.30, 61.80)
    up = cv.span(points(P), moves_of(P), 7, 10)
    assert (up.low, up.high) == (50.30, 61.80)


def test_price_past_start_reaches_upper_level():
    # 20->5 的下跌里有中枢 [11,13]，之后一段次级别走势直接拉到 25，越过了起点 20。这段下跌还没被确认结束
    # （其后还没有中枢），仍是进行中，它的中枢被 5->25 向上离开。上一级别要看到 25：转折点补上 25，
    # 否则上一级别停在 5，以为中枢是向下离开的
    P = [20, 10, 14, 11, 13, 5, 25]
    legs, current, trends = level_of(P)
    assert legs == [] and current == (0, 5), (legs, current)
    p = trends[0].pivots[0]
    assert (p.zd, p.zg) == (11, 13) and p.left and p.leave.dir == 1
    assert cv.upper_index(P, legs, current) == [0, 5, 6]
    assert cv.upper_index(P[:6], legs, (0, 5)) == [0, 5]                 # 没越过起点：不补


def test_pivot_straddling_the_peak_is_cut_L43():
    # 中枢 [5,8]、[15,18] 依次抬高，30 是最高点，之后才走了一段，最高点之后的分解还看不出什么。
    # 但按本段的分解，25-19、19-30、30-21 已构成中枢 [21,25]，震荡低点 19 回到了前一个中枢的 GG 20 之下，
    # 两中枢重叠成更大级别的中枢（中枢中心定理二）。上涨不能把它包进来，在 30 截断
    P = [0, 10, 4, 8, 5, 20, 14, 18, 15, 25, 19, 30, 21, 28, 23]
    legs, current, trends = level_of(P)
    assert legs == [(0, 11)] and current == (11, 12), (legs, current)
    assert trends[0].kind == '上涨趋势' and len(trends[0].pivots) == 2


def test_group_takes_five_moves_when_three_do_not_overlap():
    # 48.88 截断定下之后，48.88-39.16、39.16-52、52-50 三段不重叠（50 在 48.88 之上），这段越过 48.88 后朝上走，
    # 最高点 52 之前只有两段次级别走势，没有中枢；52 之后的震荡延伸到 9 段，这段必须结束。
    # 按 99 课取 f+g+h 不成中枢，就取五段：48.88-39.16、39.16-52、52-50、50-51.5、51.5-50.2，
    # 其中 39.16-52、52-50、50-51.5 重叠成中枢 [50,51.5]
    P = [28.10, 42.31, 36.12, 41.50, 35.69, 47.92, 43.38, 48.88, 39.16, 52, 50, 51.5, 50.2,
         51.8, 50.4, 51.6, 50.1, 51.7, 50.3, 51.4, 50.5]
    legs, current, trends = level_of(P)
    assert legs[:2] == [(0, 7), (7, 12)], (legs, current)
    t = trends[1]
    assert t.grouped and len(t.parts) == 5 and (t.pivots[0].zd, t.pivots[0].zg) == (50, 51.5)
    assert (t.move.low, t.move.high) == (39.16, 52)


def test_cut_at_divergence_point_L43():
    # 001317 在 5 分钟级别的一段（2025-02 ~ 08，单位元）：中枢 [36.12,41.50]（GG 42.31）之后，
    # 43.38-48.88-39.16 形成的中枢震荡低点 39.16 回到了 42.31 之下，两中枢重叠成更大级别的中枢。
    # 上涨在 48.88 截断（43 课：分解点就是两中枢之间的高点）。之后的 f+g+h = 48.88-39.16、39.16-49.36、
    # 49.36-43.88 构成中枢 [43.88,48.88]，就是下一段（99 课），它越过 48.88 后朝上走到 55.19
    # （以前 48.88-39.16 是连接段，39.16 起新的一段）
    P = [28.10, 42.31, 36.12, 41.50, 35.69, 47.92, 43.38, 48.88, 39.16, 49.36, 43.88, 55.19]
    legs, current, trends = level_of(P)
    assert legs == [(0, 7)] and current == (7, 11), (legs, current)
    t = trends[1]
    assert t.anchored and t.move.dir == 1 and t.move.low == 39.16
    assert [(p.zd, p.zg) for p in t.pivots] == [(43.88, 48.88)] and cv.overlap(trends[0].pivots[0], t.pivots[0])


def test_decomposition_L54():
    # 54 课的图（每段都是线段，d1 = g2、d2 = g4）：从 g0 下来的走势，按标准分解第一个中枢是
    # (d1g1+g1d2+d2g2) = [d1, g2]，g0d1 是进入段，g3 是第三类卖点 —— 正是原文说“比较符合一般的习惯”的分解
    names = 'g0 d1 g1 d2 g2 d3 g3 d4 g4 d5 g5 d6 g6 d7 g7 d8'.split()
    P = [18.5, 17.0, 17.8, 16.6, 17.0, 16.2, 16.8, 15.8, 16.6, 16.1, 16.7, 15.9, 16.75, 15.6, 16.4, 15.0]
    legs, current, trends = level_of(P)
    first = trends[0]
    assert names[legs[0][0]] == 'g0' and first.move.dir == -1
    p = first.pivots[0]
    assert names[p.first] == 'd1' and p.zd == p.zg == 17.0
    assert cv.third_point(p, moves_of(P)).price == 16.8                 # g3


def test_trend_level_properties_on_random_sequences():
    rng = random.Random(11)
    for _ in range(300):
        P = zigzag(rng.randint(20, 400), rng)
        moves = moves_of(P)
        info = {}
        legs, current = cv.split_legs(P, *cv.trend_rules(moves), info=info)
        check_legs(P, legs, current, moves, info)


# ----------------------------------------------------------------------------- 真实数据
def _real_files(n=3):
    files = sorted(glob.glob(os.path.join(DATA, '*.csv.gz')))
    pick = [f for f in files if '001317' in f] + files[::max(1, len(files) // n)]
    return list(dict.fromkeys(pick))[:n + 1]


def test_real_data_levels():
    files = _real_files()
    if not files:
        print('    (跳过：没有真实数据 %s)' % DATA)
        return
    import pandas as pd
    for f in files:
        res = cv.analyze(pd.read_csv(f))
        assert res.levels and res.levels[0].name == '1min'
        P = [p.price for p in res.strokes]
        idx = {id(p): k for k, p in enumerate(res.strokes)}
        v = [idx[id(p)] for p in res.segments]                # 线段端点都是笔的端点
        check_legs(P, list(zip(v, v[1:-1])), (v[-2], v[-1]))
        pts = res.segments                                    # 最低级别由线段构成
        for lv in res.levels:
            assert [m.start for m in lv.moves] + [lv.moves[-1].end] == pts, lv.name   # 组成段 = 次级别走势类型
            P = [p.price for p in pts]
            idx = {id(p): k for k, p in enumerate(pts)}
            legs = [(idx[id(t.move.start)], idx[id(t.move.end)]) for t in lv.trends if t.state != 'open']
            cur = [(idx[id(t.move.start)], idx[id(t.move.end)]) for t in lv.trends if t.state == 'open']
            info = {'groups': {(idx[id(t.move.start)], idx[id(t.move.end)]) for t in lv.trends if t.grouped},
                    'anchored': {idx[id(t.move.start)] for t in lv.trends if t.anchored}}
            check_legs(P, legs, cur[0] if cur else (legs[-1][1], legs[-1][1]), lv.moves, info)
            for t in lv.trends:
                s = idx[id(t.move.start)]
                for p in t.pivots:
                    a, b, c = p.parts[:3]
                    assert p.parts[0].dir == -t.move.dir or p.first == s or t.grouped   # 标准分解；找不到时从第一段开始
                    assert p.zg == min(a.high, b.high, c.high) and p.zd == max(a.low, b.low, c.low) and p.zd <= p.zg
                    assert all(m.low <= p.zg and m.high >= p.zd for m in p.parts)
                    assert p.dd <= p.zd <= p.zg <= p.gg
            pts = [lv.trends[0].move.start] + [t.move.end for t in lv.trends] + ([lv.tail] if lv.tail else [])


def test_daily_frequency_names():
    import pandas as pd
    rng = random.Random(3)
    path = []
    for k in range(400):                                      # 一段段有起伏的走势：每段 3~12 根K线
        step = rng.uniform(0.5, 3.0) * (1 if k % 2 == 0 else -1)
        n = rng.randint(3, 12)
        start = path[-1] if path else 100.0
        path += [start + step * (j + 1) / n for j in range(n)]
    h, l = bars_from_path(path)
    df = pd.DataFrame({'trade_time': ['d%05d' % i for i in range(len(h))], 'high': h, 'low': l})
    res = cv.analyze(df, freq='D')
    assert res.levels and res.levels[0].name == 'D'


if __name__ == '__main__':
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print('ok  ', name)
        except Exception:
            failed += 1
            print('FAIL', name)
            traceback.print_exc()
    print('\n%d 项，失败 %d' % (len(tests), failed))
    sys.exit(1 if failed else 0)
