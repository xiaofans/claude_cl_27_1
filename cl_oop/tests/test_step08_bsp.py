# -*- coding: utf-8 -*-
"""
Step 8 测试：一、二、三类买卖点（L17、L20、L21、L24、L27、L43、L53、L61、L79、L86、L101），带确认时刻。

    · 第一类：该级别的背驰点（L53 第7段），趋势背驰构成（L27 第8段）；盘整背驰点单列、不是三类买卖点（L27 第2段、L53 第8段），
      它被跌破就是"盘整背驰转化为第三类买卖点"（L27 答疑11）；成立以后 c 继续延伸就被跌破（L43 第6段）；
    · 第二类：一买之后第一次次级别回试的结束点（L17 第13段、L101 第5段）；位置（L21 第6段）；二三合一（L21 第7段、L101 第8段、
      L61 第9段）；跌破一买要构成盘整背驰（L101 第10段）；小级别转大级别（L53 第7段）；结局（L86 第21段）；
    · 第三类：离开后第一次回试不回中枢（L20 第9–10段）；回试回到中枢就失效；同向第几个中枢（L79 第14段）；结局：新生或扩张
      （L21 第4段），回试进了震荡区间的三买其后多半扩张（L30 答疑7）；
    · 当下性：候选、成立、确认三个时刻（第一类看 c 的最后一段，第二类、第三类看回试那一段）；事件与原文出处；真实数据前缀一致。

构造用例沿用 Step 7 的写法：端点序号就当作原始K线序号，FakeMacd 直接给出每个端点的 DIF 和柱子。
"""
from _helpers import Mv, Pt, seg_points, local_data_path, run_module, skip
from chanlun_oop import ChanAnalyzer, ChanConfig
from chanlun_oop.core.bsp import BSKind, BSPTracker, BSStatus, event_for
from chanlun_oop.core.divergence import DivergenceTracker, DivKind, DivState
from chanlun_oop.core.pivot import PivotDetector
from chanlun_oop.core.trend import TrendTypeBuilder
from chanlun_oop.data import LocalCsvSource, Resampler
from test_step07_divergence import FakeMacd


def feed(prices, dif=None, hist=None, lag=False, config=None):
    """逐段增量：每一步新加一段（进行中）。lag=False 时前一段立即改为已确认；lag=True 时前一段先是已结束，再下一步才确认。"""
    n = len(prices)
    dif = list(dif if dif is not None else [0.0] * n) + [0.0] * n
    hist = list(hist if hist is not None else [0.0] * n) + [0.0] * n
    macd = FakeMacd(dif, hist)
    pts = seg_points(*prices)
    det, tb = PivotDetector(config), TrendTypeBuilder(config)
    tr, bt = DivergenceTracker(macd=macd, inner_macd=macd), BSPTracker()
    M, evs = [], []
    for i in range(len(pts) - 1):
        if M:
            last = M[-1]
            M[-1] = Mv(last.index, last.start, last.end, 'ended' if lag else 'confirmed')
            if lag and len(M) >= 2 and M[-2].status != 'confirmed':
                M[-2] = Mv(M[-2].index, M[-2].start, M[-2].end, 'confirmed')
        M.append(Mv(i, pts[i], pts[i + 1], 'open'))
        det.update(M, i)
        tb.update(M, det.pivots, i)
        dv = tr.update(M, [], det.pivots, tb.trend_types, i).event
        evs.append(bt.update(M, det.pivots, tr, dv, i).event)
    return bt, tr, det, M, evs


def snaps(snapshots, dif=None, hist=None, n=24):
    """每个快照是一串端点价格（最后一段进行中，可以原地延伸）；没变的端点、线段沿用同一个对象（与 SegmentBuilder 一样）。"""
    dif = list(dif or []) + [0.0] * n
    hist = list(hist or []) + [0.0] * n
    macd = FakeMacd(dif, hist)
    det, tb, tr, bt = PivotDetector(), TrendTypeBuilder(), DivergenceTracker(macd=macd, inner_macd=macd), BSPTracker()
    cache, mv, evs = {}, {}, []
    for step, ps in enumerate(snapshots):
        first_top = ps[1] < ps[0]
        pts = [cache.setdefault((i, p), Pt(i, p, (i % 2 == 0) == first_top)) for i, p in enumerate(ps)]
        M = []
        for i in range(len(pts) - 1):
            st = 'confirmed' if i < len(pts) - 2 else 'open'
            M.append(mv.setdefault((i, id(pts[i]), id(pts[i + 1]), st), Mv(i, pts[i], pts[i + 1], st)))
        det.update(M, step)
        tb.update(M, det.pivots, step)
        dv = tr.update(M, [], det.pivots, tb.trend_types, step).event
        evs.append(bt.update(M, det.pivots, tr, dv, step).event)
    return bt, det, evs


def kinds(bt, kind):
    return [p for p in bt.points if p.kind is BSKind(kind)]


# 下跌（Step 7 测试里 TREND 的镜像）：A = 40→30→35→31→34（区间 [31, 35]），b = 34→20，B = 20→25→21→24（区间 [21, 24]），
# c = 24→10→15→5：离开段 24→10、回抽 10→15 不回 B（第三类卖点）、再创新低 5；之后 5→22 回到 B、22→12 回试、12→26、26→23……
BASE = [40, 30, 35, 31, 34, 20, 25, 21, 24, 10, 15, 5]
DIF = [0.0, -0.5, -0.2, -0.4, -0.3, -2.0, -0.1, -0.6, -0.2, -1.2, -0.8, -1.5, 0.5, 0.2, 0.8, 0.6, 1.0, 0.9]
HIST = [0.0, -0.4, 0.2, -0.2, 0.1, -1.0, 0.5, -0.3, 0.3, -0.4, 0.2, -0.3, 0.5, -0.2, 0.4, -0.1, 0.3, -0.1]
DOWN = BASE + [22, 12, 26, 23, 30, 27]


def with_(base, **kw):
    out = list(base)
    for k, v in kw.items():
        out[int(k[1:])] = v
    return out


# ============================================================================ 第一类与盘整背驰点
def test_first_class_is_trend_divergence_point_L53_7():
    """L53 第7段"第一类买卖点，就是该级别的背驰点"；L27 第8段"第一类买点肯定是趋势背驰构成的"；L21 第5段：只在下跌确立后的
    中枢下方。点位是 c 的终点，对应的中枢是被离开的 B（L21 第4段）。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST)
    b1 = kinds(bt, 'B1')
    assert len(b1) == 1
    p = b1[0]
    assert p.kind.cls == 1 and p.side == 1 and p.price == 5 and p.point_at == 11 and p.pivot.index == 1
    assert p.seg == 10 and p.status is BSStatus.CONFIRMED
    assert p.info['trend'] and p.info['third'] and p.info['zero_ok'] and p.info['div_kind'] == 'trend'
    assert p.record.last.kind is DivKind.TREND and p.record.last.state is DivState.CANDIDATE
    s = p.explain()
    assert 'L53 第7段' in s and 'L27 第8段' in s and 'L21 第5段' in s and 'L37 第3–5段' in s


def test_range_divergence_point_is_not_three_classes_L27_2():
    """c 还没包含 B 的第三类卖点时只能按盘整背驰比较（L37 第4段）：记为盘整背驰买点，标明不是三类买卖点
    （L27 第2段"小级别的盘整背驰，意义都不太大"；L53 第8段"在第二、三买卖点之间……是不会有该级别的买卖点的"）。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST)
    pb = kinds(bt, 'PB')
    assert len(pb) == 1
    p = pb[0]
    assert p.kind.cls == 0 and p.price == 10 and p.info['div_kind'] == 'range' and not p.info['third']
    assert 'L37 第4段' in p.info['why'] and 'L27 第2段' in p.explain() and 'L27 第8段' in p.explain()


def test_range_point_broken_becomes_third_sell_L27_ans11():
    """盘整背驰买点（10）之后回抽不回中枢（第三类卖点 15），再创新低：盘整背驰点被跌破失效——"盘整背驰一定要防止变成第三类
    买卖点"（L27 答疑11）；新低处按趋势背驰比较，出现第一类买点（L37 第4段：c 包含了 B 的第三类卖点）。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST)
    pb, b1 = kinds(bt, 'PB')[0], kinds(bt, 'B1')[0]
    assert pb.status is BSStatus.FAILED and pb.reason == 'broken' and pb.closed_at == 10 == b1.first_at
    assert pb.was_ended and pb.ended_at == 9
    assert 'L27 答疑11' in pb.explain() and 'L43 第6段' in pb.explain()
    s3 = [p for p in kinds(bt, 'S3') if p.pivot.index == 1][0]
    assert s3.price == 15 and s3.ended_at <= b1.first_at


def test_first_class_denied_L61_5():
    """c 的力度不弱于 b：背驰段不成立（L61 第5段），没有第一类买点。"""
    bt, tr, det, M, evs = feed(DOWN, with_(DIF, i11=-2.5), with_(HIST, i9=-1.5))
    assert not kinds(bt, 'B1')
    assert tr.records[1].state is DivState.DENIED


def test_first_class_broken_after_ended_L43_6():
    """一买 5 成立以后，回升连 B 的 DD 都没碰到（没有形成新中枢，这次离开还没结束），又创新低 3：原来的一买被跌破失效
    （L43 第6段"小级别的延伸足以使得大级别最终摆脱背驰"），新低处另起一个一买；其后的中枢整个在 B 下方，结局是延伸。
    其后的中枢是 5→9→3→12（上下上，下跌里的中枢；进入段 15→5 不算，ChanConfig.pivot_skip_enter），3→12 走完才成立。"""
    bt, tr, det, M, evs = feed(BASE + [9, 3, 12, 8], with_(DIF + [0.0] * 5, i13=-1.2), HIST + [0.0] * 5)
    assert det.pivots[-1].first == 11 and det.pivots[-1].kind == '上下上'
    b1 = kinds(bt, 'B1')
    assert [p.price for p in b1] == [5, 3]
    assert b1[0].status is BSStatus.FAILED and b1[0].reason == 'broken' and b1[0].was_ended
    assert b1[1].is_live and b1[1].outcome == 'extended'
    assert '跌破' in b1[0].status_text()


def test_candidate_moves_then_ends():
    """候选时点位随 c 的新低移动（moved），c 的最后一段结束才成立、点位不再动。"""
    U = [40, 30, 35, 31, 34, 20, 25, 21, 24, 10, 15]
    bt, det, evs = snaps([U + [8], U + [6], U + [5], U + [5, 9]], DIF, HIST)
    b = [p for p in bt.points if p.kind.cls in (0, 1) and p.side > 0 and p.is_live]
    assert len(b) == 1 and b[0].moved == 2 and b[0].price == 5 and b[0].first_at == 0 and b[0].ended_at == 3
    assert any(m for ev in evs for m in ev.moved)


# ============================================================================ 第二类
def test_second_class_after_first_L17_13_L101_5():
    """L17 第13段"在第一类买点出现后第一次次级别回调制造的低点"；L101 第5段"第一类买点的次级别回抽结束后再次探底或回试的那个
    次级别走势的结束点"：一买 5 之后，线段 5→22 结束，回试 22→12 的终点 12。在 B [21, 24] 之下（L21 第6段）。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST)
    b1, b2 = kinds(bt, 'B1')[0], kinds(bt, 'B2')
    assert len(b2) == 1
    p = b2[0]
    assert p.price == 12 and p.seg == 12 and p.basis is b1 and p.info['basis'] == 'b1' and p.info['h1'] == 22
    assert p.info['position'] == 'outside' and p.pivot is b1.pivot
    s = p.explain()
    assert 'L17 第13段' in s and 'L101 第5段' in s and 'L17 第15段' in s and 'L21 第6段' in s


def test_second_and_third_coincide_L21_7():
    """一买之后一段线段凌厉地上破下跌的最后一个中枢 B（5→30），回抽 30→26 不触及 B（26 > ZG 24）：二、三类买点合一
    （L21 第7段、L101 第8段）。一买后的中枢 [10, 15]（10→15→5→30）第三段自己就越出区间，30→26 不回来：没有自己的
    离开段，26 不是它的第三类买点；30→26 是它和下一个中枢之间的连接（L54 第11段）。pivot_link=False（旧做法）时按
    L61 第9段往前组合，[10, 15] 恰好在 26 有第三类买点（"74点既是一个第二类卖点，又是一个第三类卖点"）。"""
    for cfg, has_b3 in ((None, False), (ChanConfig(pivot_link=False), True)):
        bt, tr, det, M, evs = feed(BASE + [30, 26, 35, 31, 38, 33], DIF, HIST, config=cfg)
        b2, b3 = kinds(bt, 'B2'), kinds(bt, 'B3')
        assert len(b2) == 1 and b2[0].price == 26 and b2[0].info['position'] == 'third'
        assert any(p.point_at == b2[0].point_at and p.price == 26 for p in b3) is has_b3
        assert 'L21 第7段' in b2[0].explain() and 'L101 第8段' in b2[0].explain()


def test_second_below_first_needs_range_divergence_L101_10():
    """"第二类买点跌破第一类买点……这是完全可以的，这里一般都构成盘整背驰"（L101 第10段）：一买所在的离开已经结束（中枢
    [10, 15] 已形成）后，回试 22→4 跌破一买 5；对 c 的最后一段（15→5）力度更弱就是第二类买点（位置'跌破转折点'），
    力度不弱就不是。"""
    bt, tr, det, M, evs = feed(BASE + [22, 4, 20, 12, 25], with_(DIF, i13=-1.0), HIST)
    b2 = kinds(bt, 'B2')
    assert len(b2) == 1 and b2[0].price == 4 and b2[0].info['position'] == 'past'
    assert b2[0].info['cmp']['state'] == 'candidate' and 'L101 第10段' in b2[0].explain()
    bt, tr, det, M, evs = feed(BASE + [22, 4, 20, 12, 25], with_(DIF, i13=-2.2), with_(HIST, i12=-1.5))
    assert not kinds(bt, 'B2')


def test_small_to_large_second_class_L53_7():
    """小级别转大级别（L53 第7段）："在这种情况下，没有该级别的第一类买卖点"，"高点一次级别向下后一次级别向上，如果不创新高
    或盘整背驰，都构成第二类卖点"——下跌离开了 B（第三类卖点 15）、在 5 转折却不是背驰（力度更大），其后 5→22、22→12：
    第二类买点 12，依据 'small'。"""
    bt, tr, det, M, evs = feed(DOWN, with_(DIF, i11=-2.5), with_(HIST, i9=-1.5))
    b2 = kinds(bt, 'B2')
    assert not kinds(bt, 'B1') and len(b2) == 1
    p = b2[0]
    assert p.price == 12 and p.info['basis'] == 'small' and p.basis is None and p.info['basis_price'] == 5
    assert 'L53 第7段' in p.explain() and '小级别转大级别' in p.explain() and '不弱于' in p.info['why']


def test_no_second_class_without_trend_L21_5():
    """L21 第5段"一个上涨趋势确定后，不可能再有第一类与第二类买点"、"盘整的情况下，中枢下也不必然产生买点"：只有一个中枢
    （盘整）时，向下离开再转折，不记第二类买点（只有盘整背驰点、第三类卖点）。"""
    P = [10, 20, 15, 19, 16, 8, 12, 6, 14, 9, 16]
    bt, tr, det, M, evs = feed(P, [0.0, 0.5, 0.2, 0.4, 0.3, -1.0, -0.2, -0.6, 0.3, 0.1, 0.4],
                              [0.0, 0.3, -0.2, 0.2, -0.1, -0.8, 0.2, -0.3, 0.3, -0.1, 0.2])
    assert not kinds(bt, 'B1') and not kinds(bt, 'B2')


def test_second_class_outcome_L86_21():
    """L86 第21段：二买之后下一个次级别上去，越过第一个次级别上去的高点 H1 就拿着（'beyond'），不越过就坚决卖掉（'within'）。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST)
    p = kinds(bt, 'B2')[0]
    assert p.outcome == 'beyond' and p.final and 'L86 第21段' in p.outcome_text()
    bt, tr, det, M, evs = feed(BASE + [22, 12, 20, 14, 18], DIF, HIST)
    p = kinds(bt, 'B2')[0]
    assert p.outcome == 'within' and '坚决卖掉' in p.outcome_text()


def test_second_class_fails_with_first_broken():
    """一买 5 成立后，回试那一段还在走（二买候选 7）就跌破了一买：这次离开还没结束（回试那一段还没走完，其后的中枢还没形成），
    c 延伸到 3，一买被跌破，以它为依据的二买随之失效（L43 第6段）。"""
    bt, det, evs = snaps([BASE + [9], BASE + [9, 7], BASE + [9, 3]], with_(DIF, i13=-1.0), HIST)
    b1, b2 = kinds(bt, 'B1'), kinds(bt, 'B2')
    assert [p.price for p in b1] == [5, 3]
    assert b1[0].status is BSStatus.FAILED and b1[0].reason == 'broken' and b1[0].was_ended
    assert len(b2) == 1 and b2[0].basis is b1[0] and b2[0].status is BSStatus.FAILED and b2[0].reason == 'broken'
    assert b2[0].closed_at == 2 and not b2[0].was_ended


# ============================================================================ 第三类
def test_third_class_from_pivot_L20_9_and_order_L79_14():
    """L20 第9段：离开后第一次回抽不升破 ZD 是第三类卖点——就是 Step 5 的 ThirdPoint；对应被离开的中枢（L21 第4段）。
    下跌里 A 的三卖是第一个中枢的（L79 第14段、L86 第18段），B 的三卖是第二个中枢的。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST)
    s3 = kinds(bt, 'S3')
    assert [(p.pivot.index, p.price, p.info['order']) for p in s3] == [(0, 25, 1), (1, 15, 2)]
    for p in s3:
        t = p.pivot.third
        assert t is not None and t.price == p.price and t.point is p.point and p.seg == p.pivot.back
    assert 'L79 第14段' in s3[0].explain() and '第 2 个中枢' in s3[1].explain()


def test_third_class_pullback_returns_L20_9():
    """回试还在走时只是候选，低点随之移动；碰到中枢区间就不构成第三类买点（L20 第9段），中枢继续延伸。"""
    U = [10, 20, 15, 19, 16, 30]
    bt, det, evs = snaps([U + [25], U + [22], U + [17], U + [17, 33]])
    p = kinds(bt, 'B3')[0]
    assert p.moved == 1 and p.price == 22 and p.status is BSStatus.FAILED and p.reason == 'returned'
    assert p.ended_at is None and p.closed_at == 2 and 'L20 第9段' in p.status_text()


def test_third_class_outcome_L21_4_L30_ans7():
    """L21 第4段：第三类买点之后只有中枢新生（上涨）或扩张两种情况。回试 25 高于 A 的 GG 20：其后的中枢整个在 GG 之上，新生；
    回试 19.5 只是没破 ZG 19、进了震荡区间：三买照样成立（L30 答疑7"关键是中枢，而不是围绕中枢的瞬间波动"），其后的中枢从回试
    那一段开始，DD 不高于 19.5，与 A 扩张（L20 中心定理二）。"""
    bt, tr, det, M, evs = feed([10, 20, 15, 19, 16, 30, 25, 35, 28, 33, 29, 40])
    p = kinds(bt, 'B3')[0]
    assert p.pivot.index == 0 and p.price == 25 and p.info['beyond'] and p.outcome == 'new'
    bt, tr, det, M, evs = feed([10, 20, 15, 19, 16, 30, 19.5, 35, 28, 33, 29, 40])
    p = kinds(bt, 'B3')[0]
    assert p.price == 19.5 and not p.info['beyond'] and p.outcome == 'expand' and 'L30 答疑7' in p.explain()


def test_third_class_follow_L79_12():
    """L79 第12段（第三类买点买卖法）："买入后，一旦新的次级别向上不能新高或出现盘整背驰，坚决卖掉"：info['follow'] 记回试之后
    下一段线段有没有越过离开段的高点。"""
    bt, tr, det, M, evs = feed([10, 20, 15, 19, 16, 30, 25, 35, 28, 33, 29, 40])
    assert kinds(bt, 'B3')[0].info['follow'] == 'beyond'
    bt, tr, det, M, evs = feed([10, 20, 15, 19, 16, 30, 25, 29, 26, 33])
    assert kinds(bt, 'B3')[0].info['follow'] == 'within'


# ============================================================================ 卖点、时刻、事件
def test_sell_side_mirror():
    """上涨里对称：第一类卖点（趋势背驰，45）、第二类卖点（45 之后 45→28、28→38 的终点 38）、第三类买点。"""
    T = (10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 35, 45, 28, 38, 20, 24)
    D = [0.0, 0.5, 0.2, 0.4, 0.3, 2.0, 0.1, 0.6, 0.2, 1.2, 0.8, 1.5, -0.2, 0.1, -0.8, -0.5]
    H = [0.0, 0.4, -0.2, 0.2, -0.1, 1.0, -0.5, 0.3, -0.3, 0.4, -0.2, 0.3, -0.5, 0.2, -0.4, 0.1]
    bt, tr, det, M, evs = feed(T, D, H)
    s1, s2 = kinds(bt, 'S1'), kinds(bt, 'S2')
    assert [p.price for p in s1] == [45] and s1[0].side == -1
    assert [p.price for p in s2] == [38] and s2[0].basis is s1[0] and s2[0].info['h1'] == 28
    assert s2[0].outcome == 'beyond' and '买回' not in s2[0].outcome_text()
    assert [p.price for p in kinds(bt, 'B3')][:2] == [25, 35]


def test_times_candidate_ended_confirmed():
    """每个点有点位、出现（候选）、成立、确认四个时刻：线段先是已结束、下一步才确认时，成立早于确认（回测只能用成立之后的价格）。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST, lag=True)
    for p in bt.points:
        if p.was_ended:
            assert p.first_at <= p.ended_at and p.point_at <= p.ended_at
            assert p.lag == p.ended_at - p.point_at
        if p.confirmed_at is not None:
            assert p.ended_at < p.confirmed_at
    b1 = kinds(bt, 'B1')[0]
    assert (b1.first_at, b1.ended_at, b1.confirmed_at) == (10, 11, 12)
    assert [row[1] for row in b1.history] == ['candidate', 'ended', 'confirmed']


def test_events_and_text():
    """BSPEvent：新出现、移动、状态变化、改类、结局；说明带原文出处；event_for 只留一个点的变化（回放拆步用）。"""
    bt, tr, det, M, evs = feed(DOWN, DIF, HIST)
    allp = [p for ev in evs for p in ev.added]
    assert allp == bt.points
    text = ''.join(ev.text for ev in evs)
    for q in ('L20 第9段', 'L53 第7段', 'L17 第13段', 'L27 答疑11', 'L86 第21段', 'L21 第4段'):
        assert q in text, q
    ev = next(e for e in evs if len(e.points()) >= 2)
    one = event_for(ev, ev.points()[0])
    assert one.changes and all(p is ev.points()[0] for p in one.points()) and one.text
    assert BSKind.of(1, 1) is BSKind.B1 and BSKind.of(0, -1) is BSKind.PS and BSKind.of(3, -1) is BSKind.S3
    d = bt.points[0].to_dict()
    assert d['kind'] == 'S3' and d['cls'] == 3 and isinstance(d['info'], dict)


def test_no_coincidence_of_first_with_second_or_third_L21_7():
    """L21 第7段：第一类与第二类前后出现、不可能重合；第一类与第三类一下一上、也不可能重合。"""
    for prices, dif, hist in ((DOWN, DIF, HIST), (BASE + [30, 26, 35, 31, 38, 33], DIF, HIST)):
        bt, tr, det, M, evs = feed(prices, dif, hist)
        ones = [(p.point_at, p.side) for p in bt.points if p.kind.cls == 1]
        for p in bt.points:
            if p.kind.cls in (2, 3):
                assert (p.point_at, p.side) not in ones


# ============================================================================ 真实数据
def _df(code, freq):
    if local_data_path(code) is None:
        skip('没有本地数据 %s' % code)
    return Resampler.resample(LocalCsvSource().get_bars(code, '1min'), freq)


def test_analyzer_real_data():
    """ChanAnalyzer 自动跟踪买卖点：第三类与中枢的第三类买卖点一致；第一类、盘整背驰点与背驰记录一致；第二类的依据、位置齐全；
    各时刻有序；事件都有说明。"""
    df = _df('688248.SH', '1min').iloc[:30000]
    an = ChanAnalyzer(freq='1min')
    evs = []
    an.on('bsp', lambda a, ev: evs.append(ev))
    an.feed_dataframe(df)
    P = an.bsps
    assert len(P) >= 30 and evs and all(ev.text for ev in evs)
    seen = set()
    for p in P:
        assert p.first_at <= (p.ended_at if p.ended_at is not None else p.first_at)
        if p.ended_at is not None:
            assert p.point_at <= p.ended_at
            if p.confirmed_at is not None:
                assert p.ended_at <= p.confirmed_at
        if p.kind.cls == 3 and p.is_live:
            t = p.pivot.third
            assert t is not None and t.point.raw_index == p.point_at and t.kind == p.side
            seen.add(p.pivot)
        if p.kind.cls in (0, 1) and p.is_live:
            cp = p.record.last
            assert cp.state is DivState.CANDIDATE and (cp.kind is DivKind.TREND) == (p.kind.cls == 1)
        if p.kind.cls == 2:
            assert p.info['basis'] in ('b1', 'small') and p.info['position'] in ('third', 'inside', 'outside', 'past')
            assert (p.basis is not None) == (p.info['basis'] == 'b1')
    for pv in an.pivots:                                       # 每个已结束的第三类买卖点都有对应的点
        if pv.third is not None and not pv.third.is_candidate:
            assert pv in seen, pv
    s = an.summary()
    assert s['bsps'] == len(P) and sum(s['bsps_ended'].values()) == sum(1 for p in P if p.was_ended)


def test_prefix_consistency_real_data():
    """当下性：只喂前 N 根K线时的每个点，与喂完全部数据时同一个点在前 N 根里的历史完全一样（没有未来函数）。"""
    df = _df('300418.SZ', '5min')
    full = ChanAnalyzer.from_dataframe(df, freq='5min')
    for n in (5000, 11000, 17000):
        part = ChanAnalyzer.from_dataframe(df.iloc[:n], freq='5min')
        for p in part.bsps:
            g = full.bsps[p.index]
            assert g.kind is p.kind or any(row[2] == p.kind.value for row in g.history), (n, p, g)
            assert g.first_at == p.first_at and [row for row in g.history if row[0] < n] == p.history, (n, p, g)


def test_replay_page_has_bsp_tab():
    """回放页面的 Step 8 数据：每一步只有一个点的变化；每个点最后一次出现时与最终的点相同；线段、中枢按尾部变化还原后
    与最后一刻相同；动作、原文出处齐全；页面模板里有 Step 8 标签页。"""
    from chanlun_oop.viz.player import AlgorithmPlayer, _bp_row, template_html
    from _helpers import random_raws
    an = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(400, 5):
        an.feed(r)
    piv = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(30000, 9):
        piv.feed(r)
    pl = AlgorithmPlayer(an, 100, 300, pivot_analyzer=piv)
    data = pl.build_data()
    bp = data['bp']
    P = pl.an5.bsps
    assert bp and len(bp['steps']) > 50 and bp['meta']['points'] == len(P)
    acts = {e['a9'] for e in bp['steps']}
    assert acts <= {'new0', 'new1', 'new2', 'new3', 'move', 'end', 'conf', 'back', 'fail', 'rvk', 'kind', 'oc'}
    assert {'new3', 'end', 'move', 'fail'} <= acts
    last, sg, pv = {}, [], []
    for e in bp['steps']:
        assert len(e['bp']) == 1 and e['f9'] == e['bp'][0][0] == e['dt']['p'] and e['s9']
        assert e['q9'] and all(q in data['quotes'] for q in e['q9'])
        assert ('ex' in e['dt']) == (e['a9'] != 'move')
        ks, tail = e['sg']
        sg = sg[:ks] + tail
        kp, tail = e['pv']
        pv = pv[:kp] + tail
        last[e['f9']] = e['bp'][0]
    for i, row in last.items():
        assert row == _bp_row(P[i]), (row, _bp_row(P[i]))
    an5 = pl.an5
    assert 0 < len(sg) <= len(an5.segments) and 0 < len(pv) <= len(an5.pivots)    # 最后一步之后还可能有线段的变化
    st = bp['meta']['start']
    assert st is not None and 0 <= st < len(bp['steps'])
    html = template_html()
    assert 'id="tab-step8"' in html and 'function render8' in html and "'#step8'" in html


def test_tracker_standalone_repeatable():
    """BSPTracker 可以不经过 ChanAnalyzer 单独用（自己喂线段、中枢、背驰跟踪器，本文件的 feed 就是这样）：同样的输入两次
    结果相同。与 ChanAnalyzer 的配合由 test_analyzer_real_data、test_prefix_consistency_real_data 检查。"""
    a = [str(p) for p in feed(DOWN, DIF, HIST)[0].points]
    b = [str(p) for p in feed(DOWN, DIF, HIST)[0].points]
    assert a == b and len(a) >= 6


if __name__ == '__main__':
    run_module(globals())
