# -*- coding: utf-8 -*-
"""
Step 4 测试：线段（L65、L67、L71、L77、L78、L79、L81、2007-09-05 / 09-10 / 09-19 答疑）。

    · 两种情况：第一种（L67 第7段）、第二种及两段同时确认（L67 第9–10段、L77 第28段）；
    · 原文的例题（标准模式，ChanConfig.segment_standard=True）：L79 上图（2007-09-10 答疑4：03 38 811）、下图
      （9-10 并入 78，图形未完成；9 跌破 7 就是三段）、L81 图一图二（最后一笔高过转折点；5 高于 7 是三段）、
      L67 情况1 的图、L71 的三张图、L77 第33–34段的 80-83、2007-09-05 答疑2；
    · 第二种情况里没有形成第二特征序列的分型就创新高：A+B+C 只算一段（L78 第19段）；
    · 特征序列的包含：转折点之后的元素合并（L71 第12段、L79 第24段"34、56 合并为 36"）；
      第二特征序列严格按包含处理（L78 第20段、L81 第3–5段）；
    · 待破坏的顶点：之前没创新高的顶不算（2007-09-19 答疑）；
    · 转折点后第一笔就破坏：第三笔破第一笔终点 / 第三笔在第一笔范围内（L71 第6–7段，按 L79 上图取舍）；
    · 笔破坏后立即创新高、再一笔不触及：不构成线段破坏（L77 第25段）；
    · 出生之后起点被越过：继续延伸、起点不是极值（L78 第16、18段），chan_v3 模式则回退；
    · 旧做法（segment_standard=False：暂定结束、推翻、合成）与 chan_v3 模式仍然可用，各留一组用例；
    · 已确认的线段不会再变（随机序列逐根核对）；增量 = 批量；真实数据上的性质；与 chan_v3 逐点比对。

直接测划分规则的用例给出笔端点价格（seg_points）；测增量过程的用例用 walk_raws 生成K线，
笔的端点就是给定的拐点（中心价；顶 = 中心 + 0.4，底 = 中心 - 0.4）。
"""
import random

from _helpers import (seg_points, walk_raws, centers_of, random_raws, local_data_path, chan_v3_module,
                      run_module, skip)
from chanlun_oop import ChanAnalyzer, ChanConfig, Direction, Move
from chanlun_oop.core.segment import (EndCase, SegmentBuilder, SegmentStatus, build_segments, check_end,
                                      explain_end, feature_view, std_end)
from chanlun_oop.data import LocalCsvSource, Resampler

OLD = dict(segment_standard=False)          # 2026-11-13 之前的做法：暂定结束、推翻
MODES = ({}, OLD, dict(segment_extreme_endpoints=True))


def segs_of(*prices, extreme=False, permanent=-1, **cfg):
    cfg.setdefault('segment_extreme_endpoints', extreme)
    return SegmentBuilder(ChanConfig(**cfg)).process(seg_points(*prices), permanent)


def cuts(*prices, **cfg):
    """[(起点序号, 终点序号)]"""
    return [(g.start_at, g.end_at) for g in segs_of(*prices, **cfg)]


def spans(segs):
    """[(起点价, 终点价, 状态, 结束情况)]"""
    return [(s.start.price, s.end.price, s.status.value, s.case.value if s.case else None) for s in segs]


def iv(e):
    return e.low, e.high


# ============================================================================ 两种情况
def test_case1_L67():
    """L67 第7段 第一种情况：特征序列（向下笔）[15,20] [18,25] [22,30] [19,27]；第一元素 [18,25]、
    第二元素 [22,30] 之间没有缺口，第三元素 [19,27] 高低点都更低 → 线段在 30 结束。"""
    segs = segs_of(10, 20, 15, 25, 18, 30, 22, 27, 19)
    assert spans(segs) == [(10, 30, 'ended', 'case1'), (30, 19, 'open', None)]
    info = segs[0].end_info
    assert (iv(info.e1), iv(info.e2), iv(info.e3), info.gap) == ((18, 25), (22, 30), (19, 27), False)
    assert info.turn == 5 and info.decided == 8
    # 第三元素那一笔还没出现时，线段没有结束（它不会因为第二元素就结束）
    assert spans(segs_of(10, 20, 15, 25, 18, 30, 22, 27)) == [(10, 30, 'open', None)]


def test_case2_both_end_L67_L77():
    """L67 第9–10段、L77 第28段 第二种情况：第二元素 [26,30] 与第一元素 [18,25] 之间有缺口；
    从 30 开始的向下走势，特征序列（向上笔）[26,28] [21,24] [23,29] 出现底分型
    → 向上线段止于 30，向下线段同时止于分型的最低点 21。"""
    segs = segs_of(10, 20, 15, 25, 18, 30, 26, 28, 21, 24, 23, 29)
    assert spans(segs) == [(10, 30, 'ended', 'case2'), (30, 21, 'ended', 'case2_next'), (21, 29, 'open', None)]
    a, b = segs[0].end_info, segs[1].end_info
    assert a.gap and (iv(a.e1), iv(a.e2), iv(a.e3)) == ((18, 25), (26, 30), (21, 28))
    assert [iv(x) for x in a.second] == [(26, 28), (21, 24), (23, 29)] and a.next_end == 8
    assert b.case is EndCase.CASE2_NEXT and (iv(b.e1), iv(b.e2), iv(b.e3)) == ((26, 28), (21, 24), (23, 29))
    # 只有一个特征元素时第二种情况不成立：线段还在延续
    assert spans(segs_of(10, 20, 15, 25, 18, 30, 26, 28, 21, 24)) == [(10, 30, 'open', None)]


def test_case2_new_high_without_fractal_is_one_segment_L78():
    """L78 第19段：B 对 A 是第二种情况，C 没有形成第二特征序列的分型就直接创新高 → A、B、C 只算一段。
    2007-09-05 答疑2："一个ABC的回拉是第二种情况的，然后一个新的一笔下跌直接就新低，那显然就不符合定义，
    所以就是原来的下跌没结束"。"""
    for cfg in MODES:
        # 第二特征序列只有两个元素 [26,28] [21,31]
        assert spans(segs_of(10, 20, 15, 25, 18, 30, 26, 28, 21, 31, **cfg)) == [(10, 31, 'open', None)]
        # [21,29] 包含 [26,28]，合并后与 [23,31] 构不成分型
        assert spans(segs_of(10, 20, 15, 25, 18, 30, 26, 28, 21, 29, 23, 31, **cfg)) == [(10, 31, 'open', None)]
        assert spans(segs_of(40, 30, 35, 10, 18, 14, 22, 8, **cfg)) == [(40, 8, 'open', None)]         # 答疑2


def test_case2_third_element_makes_new_high_L81():
    """L81 第1–5段，图一、图二：0-3 是向上线段，34 与 12 之间有缺口（第二种情况），最后一笔 89 高过了 3。
    "如果５＝７或者５低于７，都是一段，如果５高于７，都是３段。这两种情况，都属于线段破坏的第二种情况，所以必须考虑
    高点下来走势的特征序列，而且必须考虑包含关系"。5 高于 7 时第二特征序列 45、67、89 是底分型——它在 89 越过 3 之前
    就成立了，所以先看分型、后看新高。价格按原图的格子读出。"""
    fig1 = lambda p5: (1, 4, 2, 10.3, 6.7, p5, 5.6, 9.3, 6.7, 11.5)
    fig2 = lambda p5: (1, 4, 2, 9.3, 5.65, p5, 3.6, 8.3, 5.65, 10.5)
    for fig, p7 in ((fig1, 9.3), (fig2, 8.3)):
        assert cuts(*fig(p7)) == [(0, 9)]                              # 5 = 7（原图）
        assert cuts(*fig(p7 - 0.3)) == [(0, 9)]                        # 5 低于 7
        segs = segs_of(*fig(p7 + 0.3))                                 # 5 高于 7
        assert [(g.start_at, g.end_at, g.case) for g in segs] == [
            (0, 3, EndCase.CASE2), (3, 6, EndCase.CASE2_NEXT), (6, 9, None)]
        assert segs[2].end.price > segs[0].end.price                   # 第三段已经高过第一段的顶
    # 旧做法：第三元素自己创了新高就不算分型，一律一段
    assert cuts(*fig1(9.6), **OLD) == [(0, 9)]
    # 第三元素没有高过转折点时，新旧做法相同（原来的用例）
    for cfg in MODES:
        assert spans(segs_of(10, 20, 15, 30, 22, 27, 18, 25, 19, 29, **cfg)) == [
            (10, 30, 'ended', 'case2'), (30, 18, 'ended', 'case2_next'), (18, 29, 'open', None)]


def test_case2_third_element_extends_beyond_T_live():
    """当下过程：第二特征序列的第三元素那一笔先在 34 成立，分型出现，两段同时结束；这一笔随后延伸到 44，越过了
    转折点 40。标准模式：分型早已成立，三段不变（L81）；旧做法：之前的判定被推翻，A 延续到 44。"""
    walk = (10, 22, 16, 26, 20, 40, 32, 37, 24, 30, 25, 34, 32, 44)
    an = ChanAnalyzer()
    seen = []
    an.on('segment', lambda a, ev: seen.append(ev))
    for r in walk_raws(*walk):
        an.feed(r)
    assert centers_of(an.stroke_builder.endpoints) == [10, 22, 16, 26, 20, 40, 32, 37, 24, 30, 25, 44]
    both = next(ev for ev in seen if len(ev.ended) == 2)
    assert [v.case for v in both.ended] == [EndCase.CASE2, EndCase.CASE2_NEXT]
    assert centers_of([both.ended[1].end]) == [24]
    assert not any(ev.removed or ev.reopened or ev.revoked for ev in seen[seen.index(both) + 1:])
    assert [(g.direction, g.is_open) for g in an.segments] == [
        (Direction.UP, False), (Direction.DOWN, False), (Direction.UP, True)]
    assert centers_of([g.end for g in an.segments]) == [40, 24, 44]
    assert an.segments[0] is both.ended[0].segment and an.segments[1] is both.ended[1].segment
    # 旧做法
    an = ChanAnalyzer(ChanConfig(**OLD))
    seen = []
    an.on('segment', lambda a, ev: seen.append(ev))
    for r in walk_raws(*walk):
        an.feed(r)
    both = next(ev for ev in seen if len(ev.ended) == 2)
    undo = seen[seen.index(both) + 1]
    assert undo.extended.segment is both.ended[0].segment and undo.reopened and undo.revoked == 0
    assert [v.segment for v in undo.removed] == [both.ended[1].segment, both.opened.segment]
    assert '推翻' in undo.explain()
    assert [(g.direction, g.is_open) for g in an.segments] == [(Direction.UP, True)]
    assert centers_of([an.segments[0].start, an.segments[0].end]) == [10, 44]


# ============================================================================ 特征序列的包含
def test_merge_after_turn_L79():
    """L79 第24段：转折点之后的 34、56 包含，合并为 36（区间），78 与 12、36 构成底分型。
    向下线段：12=[20,25]、34=[10,22]、56=[14,19]、78=[16,21]。不合并的话 78 落在 34 里，构不成分型。"""
    for cfg in MODES:
        segs = segs_of(30, 20, 25, 10, 22, 14, 19, 16, 21, **cfg)
        info = segs[0].end_info
        assert segs[0].direction is Direction.DOWN and info.case is EndCase.CASE1
        assert (iv(info.e1), iv(info.e2), info.e2.count, iv(info.e3)) == ((20, 25), (10, 19), 2, (16, 21))
        assert spans(segs_of(30, 20, 25, 10, 22, 14, 19, 16, **cfg)) == [(30, 10, 'open', None)]
    # 标准模式：新的一段出生时就是三笔（36、67、78），顶在第三元素的终点 21，不是合并掉的 22
    new = segs_of(30, 20, 25, 10, 22, 14, 19, 16, 21)[1]
    assert (new.start_at, new.end_at, new.end.price, new.high, new.high_at) == (3, 8, 21, 22, 4)
    assert new.is_established and not new.end_is_extreme and 'L79' in new.explain()
    # 旧做法：新的一段的极值还是第一笔的终点 22，不足三笔
    old = segs_of(30, 20, 25, 10, 22, 14, 19, 16, 21, **OLD)[1]
    assert (old.start_at, old.end_at) == (3, 4) and not old.is_established


# L79 的两张图，价格按原图的格子读出（上图也是 2007-09-10 答疑4 的图）
L79_UPPER = (9.3, 5, 8.6, 4, 12.6, 5, 9.5, 7, 11.6, 4, 6.5, 1)
L79_LOWER = (11.6, 3, 6.6, 2, 10.6, 3, 7.6, 5, 9.6, 6, 8.5, 1)


def test_L79_upper_figure_three_segments():
    """L79 第23–25段："前提是这两个的前面都没有其他走势了……34、56、78，其中前两者可以进行包含关系处理，因此可以合并为
    36（指区间），所以78显然和12、36构成底分型，第一种类型笔破坏后延伸出标准的特征序列分型，那显然满足线段破坏的标准
    ……对于上图，显然89属于第一种情况的笔破坏，后面也延伸出特征序列分型，所以左图的第二线段也被破坏了，所以就是三线段。"
    2007-09-10 答疑4（同一张图）："如果前面没有任何走势，那就是三段""笔破坏后延伸出线段破坏，所以当然是03 38 811"。
    图上 4 比 8 高、9 与 3 一样低、11 跌破了 3：第二段在 8 结束，终点不是段内最高点；第一段也没有因为跌破 3 而延续。"""
    segs = segs_of(*L79_UPPER)
    assert [(g.start_at, g.end_at, g.case) for g in segs] == [(0, 3, EndCase.CASE1), (3, 8, EndCase.CASE1), (8, 11, None)]
    one, two = segs[0], segs[1]
    assert (iv(one.end_info.e1), iv(one.end_info.e2), one.end_info.e2.count, iv(one.end_info.e3)) == (
        (5, 8.6), (4, 9.5), 2, (7, 11.6))                              # 12、36、78
    assert (iv(two.end_info.e1), iv(two.end_info.e2), iv(two.end_info.e3)) == ((7, 9.5), (4, 11.6), (1, 6.5))  # 67、89、10-11
    assert not two.end_is_extreme and (two.high, two.high_at) == (12.6, 4) and two.end.price == 11.6
    assert segs[2].is_established                                      # 第三段出生就是三笔
    # 78 一出现，第一段就结束了（"两者都至少有两个线段"），与后面怎么走无关
    assert cuts(*L79_UPPER[:9]) == [(0, 3), (3, 8)]
    assert cuts(*L79_UPPER[:8]) == [(0, 3)] and segs_of(*L79_UPPER[:8])[0].is_open
    # 逐笔喂入的过程里，已经结束的线段不再改动
    b = SegmentBuilder(ChanConfig())
    pts, seen = seg_points(*L79_UPPER), []
    for n in range(2, len(pts) + 1):
        segs = b.process(pts[:n])
        ended = [(g.start_at, g.end_at) for g in segs if not g.is_open]
        assert ended[:len(seen)] == seen
        seen = ended
    assert seen == [(0, 3), (3, 8)] and b.stats['revoke'] == 0
    # 旧做法给不出原文的答案：第二段的极值是 4，一直"不足三笔"，11 跌破 3 时把第一段的结束推翻了
    assert cuts(*L79_UPPER, **OLD) == [(4, 11)]


def test_L79_lower_figure_unfinished():
    """L79 第26段："下图，由于9-10是78的包含关系，所以可以认为线段二延伸到了10，而后面的10-11，只有一笔，因此必须再看两笔
    才知道是否满足第一种类型后继续延伸出特征序列分型的基本线段破坏要求，所以该图属于未完成的图。如果9跌破7，而10的位置
    不变，那么就显然是三线段了。"
    78 是结束第一段的那个分型的第三元素，9-10 落在它里面、并进去；89、9-10 不算特征序列的元素，10-11 才是从顶下来的
    第一笔。顶还是 8（L67 第7段：线段在顶分型的高点处结束）。"""
    segs = segs_of(*L79_LOWER)
    assert [(g.start_at, g.end_at, g.is_open) for g in segs] == [(0, 3, False), (3, 8, True)]     # 未完成：第二段没有结束
    fv = segs[1].feature_view()
    assert fv.turn == 8 and (fv.e2.first, fv.e2.last, iv(fv.e2)) == (8, 11, (1, 9.6)) and fv.e3 is None
    b = SegmentBuilder(ChanConfig())
    b.process(seg_points(*L79_LOWER))
    assert b.stats['absorb'] == 1
    # 再看两笔：11-12、12-13 构成第三元素，第二段在 8 结束，说明里写明第一笔从 10 算起
    more = segs_of(*L79_LOWER, 4, 0.5)
    assert [(g.start_at, g.end_at) for g in more] == [(0, 3), (3, 8), (8, 13)]
    info = more[1].end_info
    assert info.base == 10 and (iv(info.e1), iv(info.e2), iv(info.e3)) == ((5, 7.6), (1, 9.6), (0.5, 4))
    assert 'L79 第26段' in info.explain(Direction.UP)
    # 再看两笔却创了新高：第二段延续
    assert cuts(*L79_LOWER, 4, 12) == [(0, 3), (3, 13)]
    # "如果9跌破7，而10的位置不变，那么就显然是三线段了"
    broke = list(L79_LOWER)
    broke[9] = 4
    assert cuts(*broke) == [(0, 3), (3, 8), (8, 11)]
    # 不照 L79 第26段（segment_third_inclusion=False，L71 第6段的字面）：10-11 一出现就是三段
    assert cuts(*L79_LOWER, segment_third_inclusion=False) == [(0, 3), (3, 8), (8, 11)]
    # 旧做法：一段
    assert cuts(*L79_LOWER, **OLD) == [(0, 11)]


def test_top_stroke_inclusion_only_at_birth_L67():
    """L67 情况1 的图：顶之后的向上笔落在创出顶的那一笔里（第一笔回落没有跌破那一笔的起点），线段照样在顶结束——
    那一笔不是出生时的第三元素，之后的同类元素不并进去。价格按原图读出（1000 − 像素）。"""
    for cfg in MODES:
        segs = segs_of(700, 785, 742, 878, 825, 940, 858, 928, 857, **cfg)
        assert spans(segs)[0] == (700, 940, 'ended', 'case1')
        info = segs[0].end_info
        assert (iv(info.e1), iv(info.e2), iv(info.e3)) == ((825, 878), (858, 940), (857, 928)) and info.base is None


def test_second_sequence_strict_inclusion_L81():
    """L81 第3–5段（第二种情况，第二特征序列必须考虑包含关系）："5=7 或者 5 低于 7，都是一段；5 高于 7，是 3 段"。
    向上线段 10→30 之后，第二元素 [22,30] 与第一元素 [15,20] 有缺口；反向走势的特征序列前两个元素是 [22,27]、[18,P7]。
    （最后一笔没有高过转折点的版本；高过的见 test_case2_third_element_makes_new_high_L81。）"""
    for cfg in MODES:
        for p7 in (27, 28):                              # 5=7、5 低于 7：两者包含，合并后构不成底分型
            assert spans(segs_of(10, 20, 15, 30, 22, 27, 18, p7, 19, 29, **cfg)) == [(10, 30, 'open', None)]
        segs = segs_of(10, 20, 15, 30, 22, 27, 18, 25, 19, 29, **cfg)          # 5 高于 7
        assert spans(segs) == [(10, 30, 'ended', 'case2'), (30, 18, 'ended', 'case2_next'), (18, 29, 'open', None)]


def test_second_fractal_must_be_the_low():
    """第二种情况里，下一段在第二特征序列分型的最低点结束（L77 第28段），所以分型的中间元素得是转折点之后的最低点。
    向上线段到 40 之后：40→30（有缺口）→35→32→38→31→37→33→39。第二特征序列 [30,35] [32,38] [31,37] [33,39] 里
    的底分型 [32,38] [31,37] [33,39] 中间元素 31 不是最低点（30 更低）——不算，线段没有结束；之后创新高，延续。"""
    head = (10, 20, 15, 25, 18, 40, 30, 35, 32, 38, 31, 37, 33, 39)
    segs = segs_of(*head)
    assert len(segs) == 1 and segs[0].is_open and segs[0].end_at == 5
    fv = segs[0].feature_view()
    assert fv.gap and fv.e3 is not None and len(fv.second) == 4 and fv.second_fractal is None
    assert cuts(*head, 34, 41) == [(0, 15)]
    # 之后跌出新的最低点 28，再出现底分型 [.., ..] [28,36] [29,37]：两段同时结束
    done = segs_of(*head, 28, 36, 29, 37)
    assert [(g.start_at, g.end_at, g.case) for g in done] == [
        (0, 5, EndCase.CASE2), (5, 14, EndCase.CASE2_NEXT), (14, 17, None)]


def test_lower_top_is_not_a_top_to_break_0919():
    """2007-09-19 答疑8–9："首先要选择原线段待破坏的顶点，这里显然是1，3还没1高，显然不构成待破坏的顶点……
    那就是标准的第一种情况""对1来说，他的特征段是12，对于5是56，对于7是78，12、56、78，就是顶分型"。
    若以 34=[16,18] 作第一元素，56=[19,25] 与它有缺口，就成了第二种情况，这里还结束不了。"""
    segs = segs_of(10, 20, 14, 18, 16, 25, 19, 23, 17)
    info = segs[0].end_info
    assert info.case is EndCase.CASE1 and not info.gap
    assert (iv(info.e1), iv(info.e2), iv(info.e3)) == ((14, 20), (19, 25), (17, 23))


# ============================================================================ 转折点后第一笔就破坏
def test_third_stroke_breaks_first_end_L71():
    """L71 第6段：转折点后第一笔就破坏了前线段，延伸出三笔，第三笔破了第一笔的结束位置 → 新线段形成，前线段结束。"""
    for cfg in MODES:
        segs = segs_of(10, 20, 15, 25, 18, 30, 19, 26, 17, **cfg)
        assert spans(segs) == [(10, 30, 'ended', 'case1'), (30, 17, 'open', None)]
    assert spans(segs_of(10, 20, 15, 25, 18, 30, 19, 26, 17, permanent=8))[0][2] == 'confirmed'
    assert spans(segs_of(10, 20, 15, 25, 18, 30, 19, 26, 17, permanent=8, **OLD))[0][2] == 'confirmed'


def test_L71_figures():
    """L71 文末的图（价格按原图读出，1000 − 像素）。
    左上"第一笔破坏后先破第一笔结束点形成新线段"；右上"第一笔破坏后先破第一笔开始点旧线段延续"（之后的向下笔一个比一个
    高，都被第二元素包含，分型没成立就创了新高）；左下"二段"——图注说第一、二元素间有缺口，但按 2007-09-19 答疑，
    待破坏的顶点是之前最高的那个顶，从它出发的一笔与第二元素没有缺口，是第一种情况，第三元素一出现就是两段。
    （右下那张原文在 L81 第5段说画错了，更正后的图形见 test_case2_third_element_makes_new_high_L81。）"""
    for cfg in MODES:
        assert cuts(680, 735, 697, 805, 780, 845, 775, 825, 800, 822, 752, **cfg) == [(0, 5), (5, 10)]       # 左上
        assert cuts(678, 742, 710, 805, 775, 857, 778, 820, 797, 817, 810, 942, **cfg) == [(0, 11)]          # 右上
        segs = segs_of(75, 265, 182, 458, 388, 632, 508, 565, 422, 755, 572, 660, 503, **cfg)                # 左下
        assert [(g.start_at, g.end_at, g.case) for g in segs] == [(0, 9, EndCase.CASE1), (9, 12, None)]
        assert iv(segs[0].end_info.e1) == (508, 632)                   # 第一元素是从最高的顶 632 出发的那一笔


def test_third_stroke_inside_first_L71_L79():
    """L71 第7段：第三笔完全在第一笔 [19,30] 的范围内，三笔分不出方向，"1、最终还是先破了第一笔的结束位置，这时候，
    新的线段显然成立……2、最终，先破第一笔的开始位置……旧线段依然延续"。
    按特征序列（L71 第12段）：之后的元素合并为 [21,30]，[20,26] 低于它，顶分型成立——它没有破第一笔的结束位置 19，
    只破了合并后的低点 21。这正是 L79 上图的图形（56 在 34 里，78 高过合并后的 36、没高过 4，后来跌破了 3），原文判为
    分型成立、"当然是03 38 811"。标准模式照 L79：线段在 30 结束，之后即使先破 30 也不推翻（下一段起点不是极值）。
    旧做法照 L71 第7段的字面：下一段的原始极值仍是 19、还没成立，先破 30 就推翻。"""
    head = (10, 20, 15, 25, 18, 30, 19, 27, 21, 26, 20)
    # 标准模式
    assert spans(segs_of(*head)) == [(10, 30, 'ended', 'case1'), (30, 20, 'open', None)]
    b = SegmentBuilder(ChanConfig())
    segs = b.process(seg_points(*head, 31), permanent=11)
    assert spans(segs) == [(10, 30, 'confirmed', 'case1'), (30, 20, 'open', None)]                # 先破 30：不推翻
    assert b.stats['revoke'] == 0 and (segs[1].start_at, segs[1].end_at, segs[1].low) == (5, 10, 19)
    assert spans(segs_of(*head, 28, 18))[:2] == [(10, 30, 'ended', 'case1'), (30, 18, 'open', None)]   # 先破 19
    # 分型在端点 10 成立：端点 0..10 不变，这一段就确认了
    assert spans(segs_of(*head, 28, 18, permanent=9))[0][2] == 'ended'
    assert spans(segs_of(*head, 28, 18, permanent=10))[0][2] == 'confirmed'
    # 合并后的第二元素没有被跌破（之后的向下笔都被它包含）：分型没成立，先破 30 就是旧线段延续——两种做法一样
    for cfg in MODES:
        assert spans(segs_of(10, 20, 15, 25, 18, 30, 19, 27, 21, 26, 23, 31, **cfg)) == [(10, 31, 'open', None)]
    # 旧做法、chan_v3 模式
    assert spans(segs_of(*head, **OLD)) == [(10, 30, 'ended', 'case1'), (30, 19, 'open', None)]
    for cfg in (OLD, dict(segment_extreme_endpoints=True)):
        b = SegmentBuilder(ChanConfig(**cfg))
        assert spans(b.process(seg_points(*head, 31))) == [(10, 31, 'open', None)]        # 先破 30：旧线段延续
        assert b.stats['revoke'] == 1
        assert spans(b.process(seg_points(*head, 28, 18)))[:1] == [(10, 30, 'ended', 'case1')]   # 先破 19
    # 旧做法：下一段在 18 才成立，端点 0..11 不变时它还不能确认，0..12 都不变才确认
    assert spans(segs_of(*head, 28, 18, permanent=11, **OLD))[0][2] == 'ended'
    assert spans(segs_of(*head, 28, 18, permanent=12, **OLD))[0][2] == 'confirmed'


def test_first_case_pullback_ends_the_decline_0905():
    """2007-09-05 答疑2："如果ABC的回拉是第一种情况，那么原来的下跌肯定结束了，这就是第一、二种情况的区别"
    （第二种情况的对照在 test_case2_new_high_without_fractal_is_one_segment_L78）。下跌 30→10，ABC 回拉 10→21→14→24
    （A 回到了第一元素 [20,25] 的范围，没有缺口），随后一笔跌到 8 创新低：原来的下跌已经在 10 结束。"""
    segs = segs_of(30, 20, 25, 10, 21, 14, 24, 8)
    assert spans(segs) == [(30, 10, 'ended', 'case1'), (10, 24, 'open', None)]
    # 再走两笔：向上的那一段也被破坏了，三段——原来的下跌仍然止于 10
    assert spans(segs_of(30, 20, 25, 10, 21, 14, 24, 8, 12, 5)) == [
        (30, 10, 'ended', 'case1'), (10, 24, 'ended', 'case1'), (24, 5, 'open', None)]


def test_live_no_revoke_standard_and_revoke_legacy():
    """逐根K线的当下过程，L71 第7段的图形：线段在 40 结束（分型：合并后的 [28,40] 与 [26,33]），随后价格越过 40。
    标准模式：结束不推翻，下一段起点被越过；旧做法：暂定的结束被推翻，前一段延续。"""
    walk = (10, 22, 16, 26, 20, 40, 24, 35, 28, 33, 26, 44)
    an = ChanAnalyzer()
    seen = []
    an.on('segment', lambda a, ev: seen.append(ev))
    for r in walk_raws(*walk):
        an.feed(r)
    ended = next(ev for ev in seen if ev.ended)
    assert centers_of([ended.ended[0].end]) == [40] and ended.ended[0].case is EndCase.CASE1
    assert not any(ev.revoked or ev.removed for ev in seen)
    assert [g.is_open for g in an.segments] == [False, True] and centers_of([g.end for g in an.segments]) == [40, 26]
    assert an.stroke_builder.endpoints[-1].price > an.segments[1].start.price   # 最后一笔越过了下一段的起点 40
    # 旧做法
    an = ChanAnalyzer(ChanConfig(**OLD))
    seen = []
    an.on('segment', lambda a, ev: seen.append(ev))
    for r in walk_raws(*walk):
        an.feed(r)
    ended = next(ev for ev in seen if ev.ended)
    assert centers_of([ended.ended[0].end]) == [40] and ended.ended[0].case is EndCase.CASE1
    rev = next(ev for ev in seen if ev.revoked)
    assert rev.extended.segment is ended.ended[0].segment and rev.removed and 'L71' in rev.explain()
    assert len(an.segments) == 1 and centers_of([an.segments[0].end]) == [44]


def test_no_break_when_next_stroke_makes_new_high_L77():
    """L77 第25段：第一笔笔破坏之后，接着一笔就创新高，再后一笔根本不触及笔破坏那一笔 → 三笔没有重合，
    构不成线段对线段的破坏，也不可能形成特征序列的分型。"""
    assert spans(segs_of(10, 20, 15, 25, 18, 30, 24, 33, 31)) == [(10, 33, 'open', None)]


# ============================================================================ 确认之后起点被越过
def test_start_not_extreme_after_confirmation_L78():
    """L78 第16、18段：B（30 开始的向下线段）对 A 的破坏已经确认（B 在 19 成立）；之后一笔向上笔破坏了 B、
    越过了 B 的起点 30，但没有发展成线段，接着的下跌破了这笔向上笔的底 19 → B 没结束，继续延续，
    "线段的开始点并不是最高点"。chan_v3 的做法（segment_extreme_endpoints=True）是把 A 延伸到 32。"""
    pts = (10, 20, 15, 25, 18, 30, 22, 27, 19, 32, 17, 23, 16)
    b = SegmentBuilder(ChanConfig())
    segs = b.process(seg_points(*pts), permanent=len(pts) - 1)
    assert spans(segs) == [(10, 30, 'confirmed', 'case1'), (30, 16, 'open', None)]
    assert not segs[1].start_is_extreme and segs[1].high == 32 and segs[0].start_is_extreme
    assert b.stats['kept'] == 1
    v3 = segs_of(*pts, extreme=True, permanent=len(pts) - 1)
    assert spans(v3) == [(10, 32, 'ended', 'case1'), (32, 16, 'open', None)]          # v3 模式不标已确认


# ============================================================================ 判定函数
def _norm(x):
    return 'no' if x is None or x is False else ('yes' if x is True else int(x))


def test_check_end_matches_chan_v3_on_random_points():
    """check_end 与 chan_v3.segment_ends 在随机笔端点序列上逐个 (起点, 极值, 读到的端点) 比对。"""
    cv = chan_v3_module()
    if cv is None:
        skip('找不到 clfree/chan_v3.py')
    rng = random.Random(4)
    n = 0
    for _ in range(300):
        p, P = 50.0, []
        for i in range(24):
            p += rng.randint(2, 12) if i % 2 == 0 else -rng.randint(2, 12)
            P.append(p)
        for s in range(0, 6):
            d = 1 if P[s + 1] > P[s] else -1
            for peak in range(s + 3, 18, 2):
                if any((P[j] - P[peak]) * d > 0 for j in range(s, peak)) or any((P[j] - P[s]) * -d > 0 for j in range(s, peak)):
                    continue
                for k in range(peak + 3, len(P)):
                    if any((P[j] - P[peak]) * d > 0 for j in range(peak, k + 1)):
                        break
                    ours, theirs = check_end(P, s, d, peak, k), cv.segment_ends(P, s, d, peak, k)
                    assert _norm(ours) == _norm(theirs), (P, s, peak, k, ours, theirs)
                    if ours:
                        info = explain_end(P, s, d, peak, k)
                        assert info.turn == peak and (info.next_end is not None) == (ours is not True)
                    n += 1
    assert n > 1000


def test_v3_mode_matches_chan_v3_on_random_points():
    """segment_extreme_endpoints=True 时，与 chan_v3.upper_points 在随机笔端点序列上完全一致。"""
    cv = chan_v3_module()
    if cv is None:
        skip('找不到 clfree/chan_v3.py')
    rng = random.Random(9)
    for case in range(400):
        p, prices = 100.0, []
        up = rng.random() < 0.5
        for i in range(rng.randint(5, 60)):
            p += (1 if (i % 2 == 0) == up else -1) * rng.randint(1, 15)
            prices.append(round(p, 2))
        pts = seg_points(*prices)
        segs = SegmentBuilder(ChanConfig(segment_extreme_endpoints=True)).process(pts)
        ours = ([segs[0].start.index] + [s.end.index for s in segs]) if segs else [0]
        vp = [cv.Point(i, str(i), x, x > prices[i - 1] if i else prices[1] < x) for i, x in enumerate(prices)]
        theirs = [q.i for q in cv.upper_points(vp, cv.segment_can_end, cv.segment_ends)]
        assert ours == theirs, (case, prices)


# ============================================================================ 确认、当下性、增量 = 批量
def _key(s):
    return s.index, s.start_at, s.end_at, s.start.price, s.end.price, s.start.raw_index, s.end.raw_index


def test_confirmed_segments_never_change():
    """已确认的线段在以后任何K线到来后都不变：逐根检查，随机序列。"""
    for seed in range(12):
        an, seen = ChanAnalyzer(ChanConfig(**(OLD if seed % 4 == 3 else {}))), {}
        for r in random_raws(6000, 700 + seed):
            an.feed(r)
            for s in an.segments:
                if s.is_confirmed:
                    k = _key(s)
                    assert seen.setdefault(s.index, k) == k
        assert an.segment_builder.counts['violations'] == 0
        final = {s.index: _key(s) for s in an.segments}
        assert all(final[i] == k for i, k in seen.items())
        assert sum(s.is_confirmed for s in an.segments) >= len(an.segments) - 4


def test_incremental_equals_batch():
    """逐根喂K线的最终划分（含状态）= 在最终的笔端点上一次性划分（L65 第9段）。标准模式、旧做法、chan_v3 模式。"""
    for seed in range(10):
        data = random_raws(5000, 900 + seed)
        for mode in MODES:
            cfg = ChanConfig(**mode)
            an = ChanAnalyzer(cfg)
            for r in data:
                an.feed(r)
            sb = an.stroke_builder
            batch = build_segments(sb.endpoints, cfg, sb._final_upto, sb.strokes)
            assert [(s.start_at, s.end_at, s.status, s.end_info) for s in batch] == \
                   [(s.start_at, s.end_at, s.status, s.end_info) for s in an.segments]


def test_prefix_consistency():
    """任意前缀单独计算，已确认的线段与全量结果一致。"""
    data = random_raws(8000, 13)
    full = ChanAnalyzer()
    for r in data:
        full.feed(r)
    fk = {s.index: _key(s) for s in full.segments}
    for p in (900, 2500, 4444, 7999):
        part = ChanAnalyzer()
        for r in data[:p]:
            part.feed(r)
        for s in part.segments:
            if s.is_confirmed:
                assert fk[s.index] == _key(s)


def test_L77_80_83():
    """L77 第33–34段（原文 80-83）："对80-81，出现了第一笔的笔破坏，然后接着是一个符合线段标准的走势A，但没有创新低……
    接着，一个反弹，也满足线段的要求，然后就转头继续创新低。……如果这个反弹只是一笔，那么就没有破坏走势A，后面接着的
    新底，就意味着走势A依然延续，所以走势A就是原来80-81的延续。但现在的问题是，这个反弹把走势A给线段破坏了……唯一合理
    的划分，就是把第一笔的笔破坏、走势A、一个反弹合成一个线段"。
    100→…→65 是下段（80-81）；65→88 笔破坏；88→76→82→73 走势 A（没破 65）；73→80→77→86 反弹（成段，破坏了 A，
    没过 88）；然后 86→75→79→60 创新低。标准模式不需要特判：破坏笔与走势 A 里被它包含的向上笔合并成第二元素 [65,80]，
    反弹里高过它的那一笔 [77,86] 是第三元素，底分型成立，80-81 在 65 结束；新的一段 81-82 的顶是 86，比破坏笔的顶 88 低
    （原图里 82 也比破坏笔的顶低）。"""
    def ends(*prices, **cfg):
        return [(prices[g.start_at], prices[g.end_at]) for g in build_segments(seg_points(*prices), ChanConfig(**cfg))]
    full = (60, 90, 80, 100, 85, 92, 70, 78, 65, 88, 76, 82, 73, 80, 77, 86, 75, 79, 60, 65)
    assert ends(*full) == [(60, 100), (100, 65), (65, 86), (86, 60)]
    segs = build_segments(seg_points(*full))
    down, mid = segs[1], segs[2]
    info = down.end_info
    assert (iv(info.e1), iv(info.e2), info.e2.count, iv(info.e3)) == ((70, 78), (65, 80), 3, (77, 86))
    assert not mid.end_is_extreme and mid.high == 88 and mid.high_at == mid.start_at + 1 and mid.stroke_count == 7
    assert 'L77 第33–34段' in mid.explain()
    # 反弹只是一笔、没有高过走势 A 里最后那个顶 82：被第二元素包含，新低就是 80-81 的延续（第33段）
    assert ends(60, 90, 80, 100, 85, 92, 70, 78, 65, 88, 76, 82, 73, 80, 60, 64) == [(60, 100), (100, 60)]
    # 反弹高过破坏笔的终点
    assert ends(60, 90, 80, 100, 85, 92, 70, 78, 65, 88, 76, 82, 73, 80, 77, 91, 75, 79, 60, 64) == \
        [(60, 100), (100, 65), (65, 91), (91, 60)]
    # 没有创新低而是继续向上（L78 第17段：没破破坏笔的底，线段 B 肯定被破坏了）：向上线段延伸到新高
    assert ends(*full[:16], 80, 96, 90)[:3] == [(60, 100), (100, 65), (65, 96)]
    # 旧做法靠 segment_compound 的特判得到同样的划分；关掉特判就一律算前一段的延续
    assert ends(*full, **OLD) == [(60, 100), (100, 65), (65, 86), (86, 60)]
    assert ends(*full, segment_compound=False, **OLD) == [(60, 100), (100, 60)]
    b = SegmentBuilder(ChanConfig(**OLD))
    b.process(seg_points(*full))
    assert b.stats['compound'] == 1 and b.counts['violations'] == 0
    b = SegmentBuilder(ChanConfig())
    b.process(seg_points(*full))
    assert b.stats['compound'] == 0 and b.stats['revoke'] == 0 and b.counts['violations'] == 0


# ============================================================================ 性质
def check_segments(an):
    """线段的基本性质（L77 第23–24段、L78 第5–7段）。"""
    S, P = an.segments, an.stroke_builder.endpoints
    cfg, sb = an.config, an.segment_builder
    px = [p.price for p in P]
    for a, b in zip(S, S[1:]):
        assert a.end is b.start and a.end_at == b.start_at and a.direction is not b.direction
    for i, s in enumerate(S):
        assert isinstance(s, Move) and s.high > s.low
        up = s.direction is Direction.UP
        d = 1 if up else -1
        assert s.start.is_bottom == up and s.end.is_top == up
        prices = px[s.start_at:s.end_at + 1]
        assert (s.high, s.low) == (max(prices), min(prices))
        if s.end_is_extreme:                                                          # 终点是段内极值
            assert s.end.price == (s.high if up else s.low)
        elif sb.std:
            # 标准模式：比终点更极端的价格只能在出生时合并成第一笔的那几笔里（L79 上图的 4、L77 的破坏笔）
            assert i > 0 and S[i - 1].end_info is not None
            first_end = S[i - 1].end_info.e2.last                      # 合并后的第二元素（第二种情况：分型的中间元素）
            ext = s.high_at if up else s.low_at
            assert s.start_at < ext <= first_end, (s, ext, first_end)
        else:                                               # 旧做法 L77 第33–34段：破坏笔 + 走势 + 反弹合成，极值在第一笔的终点
            assert cfg.segment_compound and not cfg.segment_extreme_endpoints and s.stroke_count >= 7
            assert (s.high_at if up else s.low_at) == s.start_at + 1
        if s.stroke_count >= 3:                                                      # 前三笔有重叠（L65）
            q = prices[:4]
            assert max(min(q[j], q[j + 1]) for j in range(3)) <= min(max(q[j], q[j + 1]) for j in range(3))
        if not s.is_open:
            assert s.stroke_count >= 3 and s.stroke_count % 2 == 1 and s.end_info is not None
            assert len(s.strokes) == s.stroke_count and s.strokes[0].direction is s.direction
            info = s.end_info
            assert info.turn == s.end_at and info.decided > s.end_at
            if info.case is not EndCase.CASE2_NEXT:
                # 分型三元素：第二元素从转折点出发，第三元素高低点都更低（规整化后）；有没有缺口与情况一致
                e1, e2, e3 = info.e1, info.e2, info.e3
                assert e2.first == s.end_at and (e2.high if up else e2.low) == s.end.price
                assert (e3.high < e2.high and e3.low < e2.low) if up else (e3.low > e2.low and e3.high > e2.high)
                assert ((px[(info.base or s.end_at) + 1] - (e1.high if up else e1.low)) * d > 0) == info.gap
                assert info.gap == (info.case is EndCase.CASE2)
            if sb.std and i + 1 < len(S):                                            # 下一段出生就是三笔
                assert S[i + 1].stroke_count >= 3
    if cfg.segment_extreme_endpoints:
        assert all(s.start_is_extreme for s in S[1:])
    else:
        st = sb.stats
        assert sum(not s.start_is_extreme for s in S[1:]) <= st['kept'] + st['kept_start']
    if sb.std:
        assert sb.stats['revoke'] == sb.stats['compound'] == 0
        assert sb.stats['end_case1'] + 2 * sb.stats['end_case2'] == len(S) - 1       # 结束了就不再推翻


def test_properties_on_random_sequences():
    for seed in range(15):
        for cfg in MODES + (dict(segment_third_inclusion=False),):
            an = ChanAnalyzer(ChanConfig(**cfg))
            for r in random_raws(5000, 1300 + seed):
                an.feed(r)
            check_segments(an)


def test_events_and_summary():
    an = ChanAnalyzer()
    got = []
    an.on('segment', lambda a, ev: got.append(ev))
    for r in walk_raws(10, 22, 16, 26, 20, 40, 24, 34, 18):
        an.feed(r)
    assert got and all(ev.changes and ev.explain() for ev in got)
    ended = [(ev, v) for ev in got for v in ev.ended]
    assert len(ended) == 1 and ended[0][1].case is EndCase.CASE1 and 'L67 第7段' in ended[0][0].explain()
    sm = an.summary()
    assert sm['segments'] == 2 and sm['segment_last'] == '向下'
    assert '线段 2 段' in repr(an)
    assert 'segment_extreme_endpoints=False' in ChanConfig().describe()


def test_replay_page_has_segment_tab():
    """回放页面的 Step 4 数据：每一步是笔的一次变化；笔按尾部变化还原后与当时的笔一致；线段、特征序列齐全。"""
    from chanlun_oop.viz.player import AlgorithmPlayer
    an = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(3000, 77):
        an.feed(r)
    pl = AlgorithmPlayer(an, 100, 300, seg_window=(200, 2900))
    data = pl.build_data()
    seg = data['seg']
    assert seg and len(seg['steps']) > 50 and len(seg['bars']) == 2701
    acts = {e['a4'] for e in seg['steps']}
    assert {'end', 'extend'} <= acts and acts <= {'end', 'end2', 'revoke', 'reopen', 'kept', 'restart', 'confirm',
                                                    'open', 'extend', 'none'}
    sk = []
    for e in seg['steps']:
        keep, tail = e['sk']
        sk = sk[:keep] + tail
        assert e['s4'] and all(q in data['quotes'] for q in e['q4'])
        if e['fv'] is not None:
            assert e['fv']['e1'] is None or 0 <= e['fv']['e1'] < len(e['fv']['b'])
    final = [[s.start.raw_index, s.start.price, s.end.raw_index, s.end.price] for s in pl.an.strokes
             if s.end.raw_index >= 200]
    assert [x[:4] for x in sk] == final
    html = pl.render(full=True)
    assert 'Step 4' in html and '"seg":{' in html


# ============================================================================ 真实数据
def _real(freq, code='002440.SZ'):
    if local_data_path(code) is None:
        skip('本地没有 %s 的 1 分钟数据' % code)
    return Resampler.resample(LocalCsvSource().get_bars(code, '1min'), freq)


def test_real_data_properties():
    for freq in ('5min', '30min', 'D'):
        df = _real(freq)
        for mode in MODES:
            an = ChanAnalyzer.from_dataframe(df, ChanConfig(**mode))
            check_segments(an)
            assert an.segment_builder.counts['violations'] == 0
            if not mode.get('segment_extreme_endpoints'):
                assert sum(s.is_confirmed for s in an.segments) >= len(an.segments) - 3


def test_cross_check_with_chan_v3():
    """segment_extreme_endpoints=True 时与 clfree 现有 chan_v3（upper_points + segment_ends）逐个端点一致。"""
    cv = chan_v3_module()
    if cv is None:
        skip('找不到 clfree/chan_v3.py')
    for freq in ('1min', '5min', '30min', 'D'):
        d = _real(freq)
        S = ChanAnalyzer.from_dataframe(d, ChanConfig(segment_extreme_endpoints=True)).segments
        ours = [(f.raw_index, f.price) for f in [S[0].start] + [s.end for s in S]]
        bars = cv.merge_bars(d['high'].round(2).tolist(), d['low'].round(2).tolist())
        pts = cv.build_strokes(bars, d['time'].astype(str).tolist())
        theirs = [(p.i, p.price) for p in cv.upper_points(pts, cv.segment_can_end, cv.segment_ends)]
        assert ours == theirs, freq


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
