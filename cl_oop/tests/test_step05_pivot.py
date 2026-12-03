# -*- coding: utf-8 -*-
"""
Step 5 测试：中枢（L18、L20、L23 答疑、L33、L54、L57、L61、L63、2007-05-21 答疑、2007-07-31 答疑）。

    · 区间公式 [max(三段低点), min(三段高点)]（L18 第5段），回升形成与回调形成（L20 第6段），用段的实际区间（L78 第22段）；
    · 前三段都完成才构成中枢（L18 第5段）；只有一个价位的重叠也算（L54 第9段及答疑）；
    · 延伸：区间只由前三段决定（2007-05-21 答疑），GG/DD 只看 Z 走势段（L20 第6段），离开段不算震荡；
    · 第三类买卖点（L18 中枢定理三、L20 第9段）：候选、成立、确认；回抽回到中枢就是延伸；至少 5 段（L61 第9段）；
    · 原文例题：L54 的 g3 第三类卖点与"一个价位"的中枢，L57 的 [4087, 4122] 与 4077 第三类卖点，
      两个中枢之间必须有连接（L54 第11段）：L61 的 71 第三类买点照旧；74 不再按 L61 往前组合成 69-72 的第三类卖点
      （pivot_link=False 时是旧做法）；
    · 前后两个中枢（L20 中心定理二）：上涨、下跌、扩张，相等算重叠；9 段升级与 3+3+3 区间（L33、2007-07-31 答疑）；
    · 确认程度、事件、笔的类中枢选项；增量 = 批量、已确认的中枢不再变、前缀一致；真实数据性质；与 chan_v3 逐个比对；
    · 当下还差什么（Pivot.pending）；回放页面的 Step 5 数据；
    · 按结合律改组（L54 第7–9段、L99 第5–6段、2007-05-21 答疑4；ChanConfig.pivot_assoc）：进入中枢的走势在转折点
      结束，结束、回试、第三类买卖点、9 段、与前后中枢的关系都不变。

构造用例用 moves_of(...)：一串首尾相接的走势，端点价格依次给出，最后一段默认进行中、其余已确认
（PivotDetector 只认 Move 接口，喂线段、喂笔、喂这里的测试走势都一样）。
"""
from _helpers import (moves_of, random_raws, local_data_path, chan_v3_module, run_module, skip)
from chanlun_oop import ChanAnalyzer, ChanConfig, Direction
from chanlun_oop.core.pivot import (PivotDetector, PivotRelation, PivotStatus, find_pivots, relation_of,
                                    scan_pivots, next_start)
from chanlun_oop.data import LocalCsvSource, Resampler


OLD = ChanConfig(pivot_assoc=False)          # 不按结合律改组（2026-11-25 之前的做法）


def pivots_of(*prices, config=None, **kw):
    return find_pivots(moves_of(*prices, **kw), config)


def zone(p):
    return p.zd, p.zg


# ============================================================================ 成立
def test_zone_formula_L18_L20():
    """L18 第5段：[max(a2,b2,c2), min(a1,b1,c1)]；L20 第6段：回升形成（上下上，a1=b1、b2=c2）与
    回调形成（下上下，a2=b2、b1=c1）都可以简化为 [max(a2,c2), min(a1,c1)]。"""
    up = pivots_of(10, 20, 15, 25, 18)                      # 10→20→15→25：上下上
    assert len(up) == 1 and zone(up[0]) == (15, 20) and up[0].kind == '上下上'
    assert up[0].direction is Direction.UP
    down = pivots_of(30, 20, 25, 15, 22)                    # 30→20→25→15：下上下
    assert zone(down[0]) == (20, 25) and down[0].kind == '下上下'
    # 起点不是段内极值的段（L78 第16段）用实际区间（L78 第22段）：第二段 20→15 的段内最高 23
    p = pivots_of(10, 20, 15, 25, 18, ranges={1: (15, 23)})[0]
    assert zone(p) == (15, 20)                              # min(20, 23, 25) 仍是 20
    p = pivots_of(10, 20, 15, 25, 18, ranges={2: (12, 25)})[0]
    assert zone(p) == (15, 20)                              # 第三段段内最低 12：max(10, 15, 12) = 15


def test_first_three_must_be_completed_L18():
    """L18 第5段："次级别的前三个走势类型都是完成的才构成该级别的缠中说禅走势中枢"。"""
    assert pivots_of(10, 20, 15, 25) == []                  # 第三段 15→25 还在进行
    assert len(pivots_of(10, 20, 15, 25, 18)) == 1          # 第三段结束了
    assert len(find_pivots(moves_of(10, 20, 15, 25, last='ended'))) == 1


def test_single_price_overlap_L54():
    """L54 第9段：g0g3 = g0d1+(d1g1+g1d2+d2g2)+g2d3，"在后一式子看来，该中枢就是[d1，g2]，也就是一个价位，
    这时候，也并不影响前面关于g3就是第三类卖点的分析"；答疑："只要有重叠就是"。（d1 = g2 = 17）"""
    p = pivots_of(17, 18, 16.2, 17, 15.5, 16.6, 15)[0]      # 从 d1 开始：d1g1、g1d2、d2g2
    assert zone(p) == (17, 17)
    assert p.leave.index == 3 and p.third.kind == -1 and p.third.price == 16.6   # g2d3 离开，g3 第三类卖点


def test_L54_decomposition():
    """L54 第6段：从 g0 开始，"当走势发展到d2时，一个1分钟级别的中枢就形成，区间是[d1,g1]……由于d1=g2，
    那么d2g2这段就属于[d1,g1]中枢的震荡。而到d3g3这段，显然已经不能触及[d1,g1]，所以g3就是第三类卖点。"
    g0=18.5、d1=17、g1=18、d2=16.2、g2=17、d3=15.5、g3=16.6、d4=15。"""
    p = pivots_of(18.5, 17, 18, 16.2, 17, 15.5, 16.6, 15)[0]
    assert zone(p) == (17, 18) and p.count == 4             # g0d1、d1g1、g1d2、d2g2（d2g2 在 17 碰到区间）
    assert p.leave.index == 4 and p.third.price == 16.6 and p.third.label == '第三类卖点'
    # 同一句后半："如果前面d1>g2，那g2就是第三类卖点了"。只看 g0 之后，这是 4 段（第三段 g1d2 自己离开），
    # 按 L61 第9段（至少 5 段）不构成第三类卖点；把 g0 之前那段上涨（17.5→18.5）也算上，就是 5 段，g2 是第三类卖点。
    p = pivots_of(18.5, 17, 18, 16.2, 16.8, 15.5, 15.6)[0]
    assert p.third is None and p.status is not PivotStatus.EXTENDING
    p = pivots_of(17.5, 18.5, 17, 18, 16.2, 16.8, 15.5, 15.6)[0]
    assert zone(p) == (17.5, 18) and p.third.price == 16.8 and p.third.kind == -1
    # 第7–9段按结合律换成 g0d1+(d1g1+g1d2+d2g2)+g2d3（中枢 [d1, g2]），"并不影响前面关于g3就是第三类卖点的分析"。
    # 程序按结合律改组只为让进入中枢的走势在转折点结束（test_assoc_L99_5_6）：这里 d1 不是转折点（其后 d2 = 16.2 更低），
    # g0 又是数据开头（不知道从哪里来），照第6段的分解
    p = pivots_of(18.5, 17, 18, 16.2, 17, 15.5, 16.6, 15)[0]
    assert (p.first, p.shift, zone(p)) == (0, 0, (17, 18))


def test_L57_third_sell():
    """L57 第8段："这1分钟中枢的区间是[4087，4122]，而56段只到了4077，所以这就是第三类卖点了"。
    （原图未附端点价格，构造的数字满足原文的结论：12、23、34 构成中枢，45 离开，56 反抽。）"""
    p = pivots_of(4087, 4140, 4060, 4122, 4040, 4077, 4015)[0]
    assert zone(p) == (4087, 4122) and [m.index for m in p.parts[:3]] == [0, 1, 2]
    assert p.leave.index == 3 and p.third.kind == -1 and p.third.price == 4077 and p.third.bound == 4087


# ============================================================================ 延伸
def test_extension_keeps_zone_and_gg_dd_on_z_L20():
    """延伸只看前三段的区间（2007-05-21 答疑："延伸的只看前三段的区间，后面都是震荡"）；
    GG/G/D/DD 只看 Z 走势段（L20 第6段），全部震荡的区间另给（L20 第1段"任何瞬间波动"）；离开段不算震荡。"""
    p = pivots_of(30, 20, 25, 18, 26, 19, 31, 10, 14, 5)[0]
    assert zone(p) == (20, 25) and p.count == 6 and len(p.parts) == 7
    assert [m.index for m in p.z] == [0, 2, 4]              # 与第一段（向下）同向的段
    assert (p.gg, p.g, p.d, p.dd) == (30, 25, 20, 18)
    assert (p.high, p.low) == (31, 18)                      # 第 5 段 19→31 不是 Z 走势段
    assert p.leave.index == 6 and p.third.price == 14       # 31→10 离开，不算震荡


def test_third_buy_and_sell_L20():
    """L20 第9段：向上离开后回试低点不跌破 ZG 是第三类买点；向下离开后回抽高点不升破 ZD 是第三类卖点。
    回试还在进行时只是候选（L18 第5段：次级别走势要完成）。"""
    p = pivots_of(10, 20, 14, 18, 15, 25, 19, 30)[0]        # 区间 [14, 18]，15→25 离开，25→19 回试
    assert zone(p) == (14, 18) and p.side == 1 and p.leave.index == 4
    assert p.third.kind == 1 and p.third.price == 19 and p.third.bound == 18 and p.third.status == 'confirmed'
    assert p.status is PivotStatus.CONFIRMED and p.third.point.price == 19
    cand = pivots_of(10, 20, 14, 18, 15, 25, 19)[0]         # 回试还在进行
    assert cand.third.is_candidate and cand.status is PivotStatus.EXTENDING
    sell = pivots_of(30, 20, 26, 22, 25, 15, 21, 10)[0]     # 区间 [22, 26]，25→15 离开，15→21 回抽
    assert zone(sell) == (22, 26) and sell.third.kind == -1 and sell.third.price == 21 and sell.side == -1


def test_pullback_touching_extends_L18():
    """L18 中枢定理三：回抽重新回到中枢，中枢就没有被破坏，继续延伸；已结束的中枢因回试被改动而回到延伸中。"""
    p = pivots_of(10, 20, 14, 18, 15, 25, 17, 30)[0]        # 25→17 碰到 ZG 18：延伸；17→30 正在离开
    assert p.third is None and p.count == 6 and p.leave.index == 6 and p.status is PivotStatus.EXTENDING
    ms = moves_of(10, 20, 14, 18, 15, 25, 19, 30, confirmed=5)       # 回试 25→19 已结束、未确认
    det = PivotDetector()
    det.update(ms)
    assert det.pivots[0].status is PivotStatus.ENDED
    ms2 = moves_of(10, 20, 14, 18, 15, 25, 17, confirmed=5)          # 回试被改动：一直跌到 17（进行中）
    ms2[:5] = ms[:5]                                                 # 前五段还是原来那几个对象
    ms2[5]._start = ms[5].start
    ev = det.update(ms2).event
    assert det.pivots[0].status is PivotStatus.EXTENDING and ev.reopened and det.pivots[0].third is None


def test_five_moves_rule_L61():
    """L61 第9段："一个第三类买卖点，至少需要有5段次级别的，前三段构成中枢，第四段离开中枢，第5段构成
    第三类买卖点"。形成中枢的第三段自己越出区间、第四段又不回来：中枢结束，但不构成第三类买卖点。"""
    p = pivots_of(10, 20, 15, 30, 22, 35)[0]                # 区间 [15, 20]，第三段 15→30 越出，30→22 不回
    assert zone(p) == (15, 20) and p.left and p.leave is None and p.count == 3
    assert p.third is None and p.status is PivotStatus.CONFIRMED and p.back == 3
    assert '不足 5 段' in p.explain()


def test_link_between_pivots_L54_11():
    """L54 第11段："两个同级别中枢之间必须有次级别的走势连接，例如，g0d4= g0d1+(d1g1+g1d2+d2g2)+（g2d3,+d3g3+g3d4）这样的
    分解是不被允许的"。L61 第6、9段的例子（原图未附价格，构造的数字满足原文的结论；69 = 4244，端点 66…75）：
    66-69 是中枢，69-70 离开，71 第三类买点；69-70 就是它和下一个中枢之间的连接，下一个中枢从 70 开始（70-73），
    不按 L61 往前组合成 69-72（那样两个中枢之间没有连接）。70-73 的第三段 72-73 自己就越出区间、73-74 不回来：
    没有自己的离开段，不构成第三类卖点；73-74 是连接，74-75 又顺着 72-73 越出的方向（向下），是进入下一个中枢的那一段
    （L23 答疑25：向下的走势里中枢一定是上-下-上），下一个中枢从 75 起找（2026-11-30；原来从 74 起）。"""
    ms = moves_of(4280, 4230, 4270, 4244, 4320, 4285, 4335, 4250, 4280, 4200)
    a, b = find_pivots(ms)
    assert (a.first, zone(a)) == (0, (4244, 4270)) and a.leave.index == 3      # 66-69，69-70 离开
    assert a.third.kind == 1 and a.third.price == 4285                         # 71 第三类买点
    assert b.first == 4 and zone(b) == (4285, 4320) and b.first > a.stop - 1    # 70-73：与 66-69 之间隔着 69-70
    assert b.leave is None and b.third is None and b.back == 7                 # 不足 5 段，74 不是第三类卖点
    assert '连接' in b.explain() and 'L54 第11段' in b.explain()
    assert [s.first for s in scan_pivots(ms)] == [0, 4]
    assert next_start(scan_pivots(ms)[1]) == 9                                 # 没有离开段：73-74、74-75 是连接
    assert next_start(scan_pivots(ms)[1], enter5=False) == 8               # 旧做法：从第五段 74-75 开始


def test_no_leave_fifth_is_enter_L23_25():
    """L23 答疑25："如果是向上的走势，里面的中枢一定是下-上-下的"。前一个中枢的第三段自己越出区间、第四段回踩不回来
    （没有离开段）时，第五段又顺着越出的方向走，是进入下一个中枢的那一段：下一个中枢从第六段开始找（2026-11-30）。
    原来从第五段开始，取到的是上下上，Z 走势段是冲出去的那几段，DD 是第四段回踩的低点，总在前一个中枢的 GG（第三段
    冲出去的高点）之下——必然扩张（688248.SH 2025-09 一路上涨里的一串扩张，留下连接 45.63→41.91）。"""
    pts = (10, 20, 15, 30, 22, 35, 31, 34, 32, 40, 35, 45)
    a, b = pivots_of(*pts)
    assert (a.first, a.kind, zone(a), a.leave, a.back) == (0, '上下上', (15, 20), None, 3)   # 15→30 越出，30→22 不回
    assert (b.first, b.kind, zone(b), (b.dd, b.gg)) == (5, '下上下', (32, 34), (31, 35))       # 35→31→34→32
    assert b.relation is PivotRelation.UP and b.dd > a.gg                                   # 31 > 30：上涨
    assert b.leave.index == 8 and b.third.kind == 1 and b.third.price == 35                  # 32→40 离开，回试 35
    assert '这一段和下一段（顺着越出的方向，是进入段' in a.explain()
    assert next_start(scan_pivots(moves_of(*pts))[0]) == 5
    a0, b0 = pivots_of(*pts, config=ChanConfig(pivot_skip_enter=False))                    # 旧做法：从第五段 22→35 开始
    assert (b0.first, b0.kind, zone(b0), b0.dd) == (4, '上下上', (31, 34), 22)
    assert b0.relation is PivotRelation.EXPAND and b0.dd < a0.gg                            # 22 < 30


def test_L61_regroup_without_link():
    """pivot_link=False（旧做法）：L61 第9段"74点是69-72这个中枢的第三类卖点"，按结合律往前组合一段，
    两个中枢共用 69-70、70-71，中间没有连接。"""
    ms = moves_of(4280, 4230, 4270, 4244, 4320, 4285, 4335, 4250, 4280, 4200)
    a, b = find_pivots(ms, ChanConfig(pivot_link=False))
    assert a.third.price == 4285 and b.first == 3 and zone(b) == (4285, 4320) and b.regrouped
    assert b.leave.index == 6 and b.third.kind == -1 and b.third.price == 4280  # 72-73 离开，74 第三类卖点
    assert b.relation is PivotRelation.EXPAND
    raw = scan_pivots(ms, regroup=False, link=False)                           # 不重新组合：70-73，只有 4 段
    assert raw[1].first == 4 and raw[1].stop - raw[1].first == 3 and raw[1].back == 7
    assert [s.first for s in scan_pivots(ms, link=False)] == [0, 3]


# ============================================================================ 前后两个中枢、升级
def test_relations_L20_theorem2():
    """L20 中心定理二：后DD > 前GG 上涨，后GG < 前DD 下跌，否则震荡区间重叠、构成高一级别中枢；相等算重叠。"""
    up = pivots_of(20, 15, 18, 16, 25, 21, 24, 22, 30, 27, 35)
    assert [zone(p) for p in up] == [(16, 18), (22, 24)] and up[1].relation is PivotRelation.UP
    assert (up[0].gg, up[1].dd) == (20, 21) and up[0].third.price == 21 and up[1].third.price == 27
    exp = pivots_of(22, 15, 18, 16, 25, 21, 24, 22, 30, 27, 35)              # 前一个中枢的 GG 变成 22
    assert exp[1].relation is PivotRelation.EXPAND
    down = pivots_of(*[100 - x for x in (20, 15, 18, 16, 25, 21, 24, 22, 30, 27, 35)])
    assert down[1].relation is PivotRelation.DOWN and down[0].third.kind == -1

    class Z:
        def __init__(self, gg, dd):
            self.gg, self.dd = gg, dd
    assert relation_of(Z(20, 10), Z(30, 20)) is PivotRelation.EXPAND          # 后DD = 前GG
    assert relation_of(Z(20, 10), Z(30, 20.01)) is PivotRelation.UP
    assert relation_of(Z(20, 10), Z(10, 5)) is PivotRelation.EXPAND           # 后GG = 前DD
    assert relation_of(Z(20, 10), Z(9.99, 5)) is PivotRelation.DOWN


def test_nine_segments_upgrade_L33():
    """L33 第2段：中枢延伸出 6 段、连同形成中枢的 3 段共 9 段，就构成高一级别的中枢；
    2007-07-31 答疑："按3+3+3这样组合后确定5分钟的"。这里只做标记（2026-10-18 确认）。"""
    pts = (30, 20, 25, 21, 24, 22, 23.5, 21.5, 24.5, 22.5, 23)
    p = pivots_of(*pts)[0]
    assert p.count == 10 and p.done == 9 and p.upgraded
    assert p.upgrade_zone() == (21.5, 24)                   # [max(20, 21, 21.5), min(30, 24, 24.5)]
    q = pivots_of(*pts[:-1])[0]                              # 只有 8 段已完成
    assert q.done == 8 and not q.upgraded and q.upgrade_zone() is None


# ============================================================================ 按结合律改组
L99 = (10, 12, 11, 11.8, 11.2, 14, 13.2, 16, 15, 17.5, 15.6, 16.6, 15.8, 16.4, 15.9)    # 其后接离开、回试


def test_assoc_L99_5_6():
    """L99 第5段："在a+b+c+d+e+f后又有g\\h，f\\g\\h构成1分钟中枢，那么整个的划分就可以变成a+b+c+d+e+（f+g+h），这样，
    原来的线段类上涨就可以保持了"；第6段："必须保证中枢的确立，在这前提下，可以根据结合律，使得连接中枢的走势保持最完美的
    形态"；2007-05-21 答疑4："通过结合律，都可以把归到你说的这种标准形式上，也就是连接点都是高、低点。"
    第二个中枢从左到右找是 d+e+f = 16→15→17.5→15.6（[15.6, 16]）；e 的终点 17.5 是从前一个中枢以来的新高，从它起的
    f+g+h = 17.5→15.6→16.6→15.8 也重叠、而且都在 17.5 之下（17.5 是转折点）：改成 f+g+h（[15.8, 16.6]，挪两段），
    上涨在 17.5 结束。结束、回试（19→18，第三类买点）、与前一个中枢的关系（上涨）都不变（L54 第9段："并不影响
    前面关于g3就是第三类卖点的分析"）。改不改要等中枢结束：回试那一段还在走时照从左到右找到的三段。"""
    ms = moves_of(*L99, 19, 18, 18.6)
    (_, q), (a, p) = find_pivots(ms, OLD), find_pivots(ms)
    assert (q.first, zone(q), q.kind) == (7, (15.6, 16), '下上下') and not a.shift
    assert (p.first, p.shift, zone(p), p.kind) == (9, 2, (15.8, 16.6), '下上下')
    assert p.enter.end.price == 17.5 and p.found_move is q.parts[0] and (p.stop, p.back) == (q.stop, q.back)
    assert p.third.price == q.third.price == 18 and p.third.is_confirmed
    assert p.relation is q.relation is PivotRelation.UP and (p.dd, q.dd) == (15.6, 15)
    assert 'L99 第5–6段' in p.explain() and '转折点' in p.explain()
    assert pivots_of(*L99, 19, 18)[1].shift == 0                       # 回试 19→18 还在走
    # 极值之后的三段又越过了它（17.5 之后的三段里有更高的 17.8）：17.5 不是转折点，不改
    s = scan_pivots(moves_of(10, 12, 11, 11.8, 11.2, 14, 13.2, 16, 15, 17.5, 15.6, 17.8, 15.8, 16.4, 15.9, 19, 18, 18.6))
    assert s[1].first == 7 and s[1].shift == 0


def test_assoc_nine_segments_L99_6():
    """L99 第6段："如果后面包括d+e+f延伸出9段，然后又直接上去了，划分中，必须首先保证5分钟中枢的成立"：从 d 起正好 9 段时，
    改从 f 起只剩 7 段，5 分钟中枢就没了，不改；从 d 起 11 段时，从 f 起也有 9 段，照样改。"""
    p = pivots_of(*L99, 16.3, 15.95, 19, 18, 18.6)[1]                 # 从 d 起 9 段
    assert (p.first, p.shift, p.done, p.upgraded) == (7, 0, 9, True)
    p = pivots_of(*L99, 16.3, 15.95, 16.25, 15.85, 19, 18, 18.6)[1]   # 从 d 起 11 段
    assert (p.first, p.shift, p.done, p.upgraded) == (9, 2, 9, True)


# 下跌到 15 的中枢 [16.5, 17]（第一段 16.5→20 是数据开头）：20→15 的终点 15 是新低，从它起的三段都不低于 15，
# 改从 15 起是 [15.5, 16.8]，GG 从 20 变成 17（20 不再是这个中枢的震荡）
DROP = (16.5, 20, 15, 17, 15.5, 16.8, 16, 22, 19, 21)


def test_assoc_keeps_relations_L20():
    """改组不能改变前后两个中枢的关系（L20 中心定理二）：扩张就是高一级别的中枢（级别延续定理二），"必须保证中枢的确立"
    （L99 第6段）；上涨、下跌也不能因为换了分解就变成扩张。
    · 与前一个中枢：A = [15, 19]（GG 20），回试 19.5 是第三类买点，19.5→35 的终点 35 是新高。后一个中枢 30→19.5→35→28
      （40→36 回试，第三类买点 36）要是改从 35 起（35→28→33→29），DD 从 19.5 变成 28，扩张就成了上涨：不改。
    · 与后一个中枢（DROP）：先改从 15 起（GG 17）；后一个中枢 [19.6, 21] 出来以后，它的 DD 19 在 (17, 20] 里，改组会把
      扩张变成上涨，退回不改组。"""
    pts = (10, 20, 15, 19, 16, 30, 19.5, 35, 28, 33, 29, 40, 36, 45)
    P, Q = pivots_of(*pts), pivots_of(*pts, config=OLD)
    assert (P[1].first, P[1].shift, P[1].dd, P[1].third.price) == (Q[1].first, 0, 19.5, 36)
    assert P[1].relation is PivotRelation.EXPAND and P[1].dep == P[1].back      # 候选看过了，被关系挡下
    a = pivots_of(*DROP)[0]                                           # 后一个中枢还没有：先改组
    assert (a.first, a.shift, zone(a), a.gg, a.third.price) == (2, 2, (15.5, 16.8), 17, 19)
    a, b = pivots_of(*DROP, 19.6, 20.5)
    assert (a.first, a.shift, a.gg, b.dd) == (0, 0, 20, 19) and b.relation is PivotRelation.EXPAND
    assert a.status is PivotStatus.ENDED and not a.zone_confirmed     # 回试 22→19 已确认，还要看后一个中枢
    assert '后一个中枢' in a.pending() and 'L20 中心定理二' in a.pending()


def test_assoc_incremental_same_object():
    """逐段喂入：改组、退回都是同一个中枢对象原地更新（Pivot.found_move 是改组前的第一段），与一次性检测相同。
    DROP 之后：后一个中枢 [19.6, 21]（DD 19）出来退回；它的 Z 走势段 20.5→16.9 确认以后 DD 16.9 ≤ 17，两种分解都与它
    扩张，再改从 15 起——差别已经盖住，以后不会再变，这个中枢这时才确认。"""
    ms, det, seen = moves_of(*DROP, 19.6, 20.5, 16.9, 20, 19.7), PivotDetector(), []
    for k in range(3, len(ms) + 1):
        for m in ms[:k - 1]:
            m.status = 'confirmed'
        ms[k - 1].status = 'open'
        det.update(ms[:k])
        if det.pivots:
            p = det.pivots[0]
            seen.append((p, p.first, p.status is PivotStatus.CONFIRMED))
        assert [_key(x) for x in det.pivots] == [_key(x) for x in find_pivots(ms[:k])]
    assert len({id(p) for p, _, _ in seen}) == 1                      # 始终是同一个对象
    # 中枢延伸中、回试 22→19 还在走时照从左到右找到的三段；回试走完改组；后一个中枢出来退回；差别盖住再改组
    assert [f for _, f, _ in seen] == [0, 0, 0, 0, 0, 2, 2, 0, 0, 2, 2]
    assert [c for _, _, c in seen] == [False] * 9 + [True] * 2
    a, b = det.pivots
    assert a.shift == 2 and b.dd == 16.9 and b.relation is PivotRelation.EXPAND


# ============================================================================ 确认程度与事件
def test_statuses_and_confirmation():
    """区间已确认：前三段都已确认；已确认：回试那一段也已确认；已结束：回试已结束但还没确认。"""
    pts = (10, 20, 14, 18, 15, 25, 19, 30)
    p = pivots_of(*pts)[0]
    assert p.status is PivotStatus.CONFIRMED and p.zone_confirmed and p.third.is_confirmed
    p = pivots_of(*pts, confirmed=5)[0]                     # 回试 25→19 已结束、未确认
    assert p.status is PivotStatus.ENDED and p.zone_confirmed and p.third.status == 'ended'
    p = pivots_of(*pts, confirmed=2)[0]                     # 第三段还没确认
    assert p.status is PivotStatus.ENDED and not p.zone_confirmed
    # 两个中枢之间有连接时，后一个中枢的区间只看它自己的前三段（第三段 72-73 还没确认）
    ms = moves_of(4280, 4230, 4270, 4244, 4320, 4285, 4335, 4250, 4280, 4200, confirmed=6)
    b = find_pivots(ms, OLD)[1]
    assert b.first == 4 and not b.zone_confirmed
    pts = (4280, 4230, 4270, 4244, 4320, 4285, 4335, 4250, 4280, 4200)
    assert find_pivots(moves_of(*pts, confirmed=7), OLD)[1].zone_confirmed
    # 默认按结合律改组：70-71 的终点 4335 是新高，从它起的三段要等这个中枢在哪里结束（回试 73-74）才知道能不能改组
    b = find_pivots(moves_of(*pts, confirmed=7))[1]
    assert (b.first, b.shift, b.dep) == (4, 0, 7) and not b.zone_confirmed
    assert find_pivots(moves_of(*pts, confirmed=8))[1].zone_confirmed
    # pivot_link=False：紧接着前一个中枢的，要等第四段确认（决定是否按 L61 重新组合）
    b = find_pivots(ms, ChanConfig(pivot_link=False))[1]
    assert b.first == 3 and not b.zone_confirmed


def test_events_live():
    """逐段喂入时的事件：成立、延伸、离开、第三类买点候选、成立、确认；说明里带原文出处。"""
    ms = moves_of(10, 20, 14, 18, 15, 17, 16, 25, 19, 30, 26, 33)
    det, evs = PivotDetector(level='30分钟'), []
    for k in range(3, len(ms) + 1):
        for m in ms[:k - 1]:
            m.status = 'ended'
        for m in ms[:k - 3]:
            m.status = 'confirmed'
        ms[k - 1].status = 'open'
        evs.append(det.update(ms[:k], at=k).event)
    kinds = {f for ev in evs for f in ('formed', 'extended', 'left', 'third', 'ended', 'confirmed')
             if getattr(ev, f)}
    assert kinds == {'formed', 'extended', 'left', 'third', 'ended', 'confirmed'}
    text = ' '.join(ev.explain() for ev in evs)
    for cite in ('L18 第5段', 'L20 中心定理一', 'L18 中枢定理三', 'L20 第9段'):
        assert cite in text, cite
    p = det.pivots[0]
    assert p.name == '30分钟中枢' and p.created_at == 4 and p.ended_at is not None and p.confirmed_at is not None
    assert not any(ev.removed for ev in evs)                 # 同一个中枢对象原地更新


def test_stroke_pivots_option():
    """笔的类中枢（L64、L66 答疑）：ChanConfig.stroke_pivots=True 时另外维护，规则相同、标为类中枢。"""
    data = random_raws(3000, 21)
    an = ChanAnalyzer(ChanConfig(stroke_pivots=True))
    got = []
    an.on('stroke_pivot', lambda a, ev: got.append(ev))
    for r in data:
        an.feed(r)
    assert an.stroke_pivots and got and all(p.is_quasi and p.name == '类中枢' for p in an.stroke_pivots)
    assert [_key(p) for p in an.stroke_pivots] == [_key(p) for p in find_pivots(an.strokes, source='stroke')]
    plain = ChanAnalyzer()
    for r in data:
        plain.feed(r)
    assert plain.stroke_pivots == [] and plain.summary()['stroke_pivots'] == 0
    assert [_key(p) for p in plain.pivots] == [_key(p) for p in an.pivots]


# ============================================================================ 当下性、增量 = 批量
def _key(p):
    t = p.third
    return (p.index, p.first, p.stop, p.zg, p.zd, p.left, p.back, p.status, p.zone_confirmed,
            None if t is None else (t.kind, t.price, t.status), p.relation)


def test_incremental_equals_batch():
    """逐根喂K线的中枢（含状态）= 在最终的线段上一次性检测（L65 第9段）。两种线段做法、笔的类中枢都一样。"""
    for seed in range(8):
        data = random_raws(5000, 500 + seed)
        for extreme in (False, True):
            an = ChanAnalyzer(ChanConfig(segment_extreme_endpoints=extreme, stroke_pivots=True))
            for r in data:
                an.feed(r)
            assert [_key(p) for p in an.pivots] == [_key(p) for p in find_pivots(an.segments)]
            assert [_key(p) for p in an.stroke_pivots] == [_key(p) for p in find_pivots(an.strokes, source='stroke')]


def test_confirmed_pivots_never_change():
    """已确认的中枢、区间已确认的中枢区间，在以后任何K线到来后都不变：逐根检查，随机序列。"""
    for seed in range(10):
        an, seen, zones = ChanAnalyzer(ChanConfig(stroke_pivots=True)), {}, {}
        for r in random_raws(5000, 600 + seed):
            an.feed(r)
            for src, P in (('s', an.pivots), ('b', an.stroke_pivots)):
                for p in P:
                    if p.is_confirmed:
                        assert seen.setdefault((src, p.index), _key(p)) == _key(p)
                    if p.zone_confirmed:
                        z = (p.first, p.zg, p.zd)
                        assert zones.setdefault((src, p.index), z) == z
        assert an.pivot_detector.counts['violations'] == 0 and an.stroke_pivot_detector.counts['violations'] == 0


def test_prefix_consistency():
    """任意前缀单独计算，已确认的中枢与全量结果一致。"""
    data = random_raws(8000, 33)
    full = ChanAnalyzer(ChanConfig(stroke_pivots=True))
    for r in data:
        full.feed(r)
    fk = {p.index: _key(p) for p in full.stroke_pivots}
    for n in (1500, 4000, 6666):
        part = ChanAnalyzer(ChanConfig(stroke_pivots=True))
        for r in data[:n]:
            part.feed(r)
        for p in part.stroke_pivots:
            if p.is_confirmed:
                assert fk[p.index] == _key(p)


# ============================================================================ 性质
def check_pivots(P, moves):
    """中枢的基本性质（L18、L20、L61）。"""
    for k, p in enumerate(P):
        a, b, c = moves[p.first:p.first + 3]
        assert (p.zd, p.zg) == (max(a.low, b.low, c.low), min(a.high, b.high, c.high)) and p.zd <= p.zg
        assert not c.is_open                                  # 前三段都已完成
        for m in p.parts:
            assert m.low <= p.zg and m.high >= p.zd           # 碰到中枢的才算
        if p.back_move is not None:
            assert p.back_move.low > p.zg or p.back_move.high < p.zd
            assert p.left and (k + 1 == len(P) or P[k + 1].first >= p.back - 1)
        if p.third is not None:
            assert len(p.parts) >= 4 and p.leave is p.parts[-1]                 # 至少 5 段（L61）
            assert (p.third.price > p.zg) if p.third.kind > 0 else (p.third.price < p.zd)
        if p.leave is not None:
            assert not (p.zd <= p.leave.end.price <= p.zg)
        z = p.swings[0::2]
        assert p.gg == max(m.high for m in z) and p.dd == min(m.low for m in z)
        assert (p.relation is None) == (k == 0)
        if k:
            assert p.relation is relation_of(P[k - 1], p)
        if p.is_confirmed:
            assert p.back_move.is_confirmed and all(q.is_confirmed for q in P[:k])


def test_properties_on_random_sequences():
    for seed in range(10):
        an = ChanAnalyzer(ChanConfig(stroke_pivots=True))
        for r in random_raws(5000, 700 + seed):
            an.feed(r)
        check_pivots(an.pivots, an.segments)
        check_pivots(an.stroke_pivots, an.strokes)


def test_summary_and_repr():
    an = ChanAnalyzer(symbol='RND', freq='5min')
    for r in random_raws(6000, 8):
        an.feed(r)
    sm = an.summary()
    assert sm['pivots'] == len(an.pivots) and 'pivots_confirmed' in sm and 'third_points' in sm
    assert '中枢 %d 个' % len(an.pivots) in repr(an)
    if an.pivots:
        assert an.pivots[0].name == '5分钟中枢' and an.pivots[0].explain().startswith('5分钟中枢 #0')


def test_pending_text():
    """Pivot.pending()：当下还差什么——延伸中、离开中、第三类买卖点候选、不足 5 段、已结束、已确认。"""
    cases = [((10, 20, 14, 18, 15), '延伸中'),                       # 第四段还在区间里
             ((10, 20, 14, 18, 15, 25), '离开中'),                   # 15→25 正在离开
             ((10, 20, 14, 18, 15, 25, 19), '第三类买点候选'),       # 回试 25→19 还在进行
             ((10, 20, 15, 30, 25), '不足 5 段'),                    # 第三段自己越出区间，第四段不回
             ((10, 20, 14, 18, 15, 25, 19, 30, 26), '已确认')]
    for prices, word in cases:
        p = pivots_of(*prices)[0]
        assert word in p.pending(), (prices, p.pending())
    assert '已结束' in pivots_of(10, 20, 14, 18, 15, 25, 19, 30, confirmed=5)[0].pending()


def test_replay_page_has_pivot_tab():
    """回放页面的 Step 5 数据：每一步是中枢的一次变化；线段、中枢按尾部变化还原后与最终结果一致；
    动作、焦点中枢、原文出处齐全。"""
    from chanlun_oop.viz.player import AlgorithmPlayer, _piv_row
    an = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(400, 5):
        an.feed(r)
    piv = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(12000, 9):                      # 这个种子的窗口里各种动作都出现（线段改按标准模式后重选的）
        piv.feed(r)
    pl = AlgorithmPlayer(an, 100, 300, pivot_analyzer=piv)
    data = pl.build_data()
    pv = data['piv']
    assert pv and len(pv['steps']) > 20 and len(pv['bars']) <= 1600 and pv['meta']['per'] >= 8
    acts = {e['a5'] for e in pv['steps']}
    assert {'formed', 'third', 'end4', 'upgrade'} <= acts and 'regroup' not in acts    # 不再按 L61 往前组合
    assert acts <= {'third', 'end4', 'removed', 'formed', 'regroup', 'reopen', 'cand', 'cand2', 'left', 'upgrade',
                    'extend', 'confirm', 'zone', 'none'}
    sg, rows = [], []
    for e in pv['steps']:
        keep, tail = e['sg']
        sg = sg[:keep] + tail
        keep, tail = e['pv']
        rows = rows[:keep] + tail
        assert e['s5'] and e['q5'] and all(q in data['quotes'] for q in e['q5'])
        assert e['f5'] is None or any(r[0] == e['f5'] for r in rows)
        for r in rows:                                        # 第一段、止、回试都指向当时的线段
            assert 0 <= r[1] < r[2] <= len(sg) and r[3] < len(sg)
    # 最后一次变化之后中枢没再变：还原出的中枢就是最终的中枢（只比事件会报告的字段）
    cols = (0, 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19)
    assert [[r[c] for c in cols] for r in rows] == [[r[c] for c in cols] for r in map(_piv_row, pl.an5.pivots)]
    html = pl.render(full=True)
    assert 'Step 5' in html and '"piv":{' in html and 'tab-step5' in html
def _real(freq, code='002440.SZ'):
    if local_data_path(code) is None:
        skip('本地没有 %s 的 1 分钟数据' % code)
    return Resampler.resample(LocalCsvSource().get_bars(code, '1min'), freq)


def test_real_data_properties():
    for freq in ('5min', '30min', 'D'):
        df = _real(freq)
        for extreme in (False, True):
            an = ChanAnalyzer.from_dataframe(df, ChanConfig(segment_extreme_endpoints=extreme, stroke_pivots=True))
            check_pivots(an.pivots, an.segments)
            check_pivots(an.stroke_pivots, an.strokes)
            assert an.pivot_detector.counts['violations'] == 0


def test_enter_move_is_not_first_part_L23():
    """L23 答疑25："如果是向上的走势，里面的中枢一定是下-上-下的，向下的相反"。三段没有重叠说明走势正朝中间那段的
    方向走，下一组候选往后挪两段，不把顺势的进入段算作中枢的第一段（ChanConfig.pivot_skip_enter）。
    6.79→6.6→7.36→6.91→8.5→7.97→9→8.6：每次回试都不破前一个顶（7.97 > 7.36，8.6 > 8.5），是一段没有中枢的上涨；
    旧做法从进入段 6.6→7.36 起取"上下上"三段，得到一个本不存在的中枢 [6.91, 7.36]。"""
    ms = moves_of(6.79, 6.6, 7.36, 6.91, 8.5, 7.97, 9, 8.6, confirmed=7, last='ended')
    assert scan_pivots(ms) == []
    old = scan_pivots(ms, skip_enter=False)
    assert [(p.first, p.zd, p.zg) for p in old] == [(1, 6.91, 7.36)]
    assert find_pivots(ms) == [] and len(find_pivots(ms, ChanConfig(pivot_skip_enter=False))) == 1
    # 回试破了前一个顶才有中枢，而且从回试那一段（逆势的一段）开始：下上下，区间只由这三段决定
    ms = moves_of(6.79, 6.6, 7.36, 6.91, 8.5, 7.2, 8.3, 7.5, 9, confirmed=8, last='ended')
    new, old = scan_pivots(ms), scan_pivots(ms, skip_enter=False)
    assert [(p.first, p.zd, p.zg) for p in new] == [(2, 7.2, 7.36)]
    assert [(p.first, p.zd, p.zg) for p in old] == [(1, 6.91, 7.36)]
    assert find_pivots(ms)[0].kind == '下上下'
    # 向下对称
    ms = moves_of(20, 21, 15, 18, 10, 14, 8, 9.5, confirmed=7, last='ended')
    assert scan_pivots(ms) == [] and len(scan_pivots(ms, skip_enter=False)) == 1


def test_enter_first_at_chosen_start_L23():
    """划分起点是选定的转折点时，从它出发的第一段是进入段（ChanConfig.pivot_enter_first，2026-11-30；用户在 603052.SH
    指出 5 分钟的第一个中枢 [14.95, 17.01] 没有进入段，是从起点 11.40 起的上下上）。L23 答疑25 问的正是这种情形：次级别上
    从底部起已经三段重叠，为什么还不算中枢？答：向上的走势里中枢一定是下-上-下，还要"加上前面低部回拉的第一段"。
    从第一根K线开始时第一段不知道从哪里来，照常参与（L57 的图从下跌途中的低点 1 画起，12、23、34 就是中枢）。"""
    from chanlun_oop.core.pivot import enters_first
    ms = moves_of(10, 20, 15, 25, 18, 24, 19, 30, confirmed=7, last='ended')
    assert [(p.first, p.zd, p.zg) for p in scan_pivots(ms)] == [(0, 15, 20)]              # 上下上，从起点那段起
    assert [(p.first, p.zd, p.zg) for p in scan_pivots(ms, enter0=True)] == [(1, 18, 20)]  # 下上下，起点那段是进入段
    assert find_pivots(ms, ChanConfig(pivot_enter_first=True))[0].kind == '下上下'
    assert find_pivots(ms)[0].kind == '上下上'
    # 起点那段之后三段不重叠：照 L23 往后挪两段
    ms = moves_of(10, 20, 15, 22, 21, 26, 21.5, 30, confirmed=7, last='ended')
    assert [(p.first, p.zd, p.zg) for p in scan_pivots(ms, enter0=True)] == [(3, 21.5, 22)]
    assert [(p.first, p.zd, p.zg) for p in scan_pivots(ms)][0] == (0, 15, 20)
    # 开关：不给时看划分起点（start_at）给没给
    assert not enters_first(ChanConfig()) and enters_first(ChanConfig(start_at=100))
    assert enters_first(ChanConfig(pivot_enter_first=True))
    assert not enters_first(ChanConfig(start_at=100, pivot_enter_first=False))


def test_cross_check_with_chan_v3():
    """不要求中枢之间有连接、不按 L61 重新组合、不要求前三段完成、不跳过进入段、不按结合律改组时，线段上的中枢与 clfree 现有
    chan_v3.find_pivots 逐个相同
    （chan_v3 做法的线段，即 segment_extreme_endpoints=True）。"""
    cv = chan_v3_module()
    if cv is None:
        skip('找不到 clfree/chan_v3.py')
    for freq in ('1min', '5min', '30min', 'D'):
        d = _real(freq)
        S = ChanAnalyzer.from_dataframe(d, ChanConfig(segment_extreme_endpoints=True)).segments
        ours = [(p.first, p.stop - p.first, p.zg, p.zd, p.left)
                for p in scan_pivots(S, completed=False, regroup=False, skip_enter=False, link=False, assoc=False)]
        bars = cv.merge_bars(d['high'].round(2).tolist(), d['low'].round(2).tolist())
        pts = cv.upper_points(cv.build_strokes(bars, d['time'].astype(str).tolist()), cv.segment_can_end,
                              cv.segment_ends)
        moves = [cv.Move(a, b) for a, b in zip(pts, pts[1:])]
        theirs = [(p.first, len(p.parts), p.zg, p.zd, p.left) for p in cv.find_pivots(moves)]
        assert ours == theirs, freq


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
