# -*- coding: utf-8 -*-
"""
Step 9 测试：从最小级别的线段递归出各级别（L63 第5段、L35 第4段、L33 第2段、L54 第6–21段、L84 第21–24段、
2007-07-11 答疑7、2007-07-31 答疑7、L63 第6段）。

    · 按中枢划分（2026-11-24）：上一级的每段次级别走势都是一个本级别走势类型——至少含一个本级别中枢、不含更大级别的中枢
      （L18 第9段 技术分析基本原理二、L43 第11段）；凑不成的零头是次级别以下的连接（sub），不算一段走势；
    · L33 第2段：9 段的中枢按中枢拆组（每组恰好一个本级别中枢，3/5/7 段），三组相连、重叠构成上一级的中枢，区间就是
      3+3+3 的区间（2007-07-31 答疑7）；不足 9 段不拆；固定每 3 段一切会切出不重叠的一组，按中枢拆不会；
    · L54 第6–21段的例子：到 d2 形成 [d1, g1]、g3 是第三类卖点；三个 1 分钟走势（小括弧里的都看成线段，高低点取段内
      实际极值）重叠成 5 分钟中枢 [d2, g5]；递归得到的是第二种分解的区间 [d3, g5]，d7g7 只是中枢震荡、不是第三类卖点；
    · L54 第18–19段：g0g5 = g0d1 + {…}，进入段 g0d1 是连接，不参与构成中枢；
    · L18 第19段 中枢定理二：首尾同为顶（底）的走势类型在极值处拆成"含中枢的一段 + 返回或离开的连接"；方向按首尾的顶底；
    · 不切开中枢（L99 第6段）：分界点不落在任何（不到 9 段的）本级别中枢的前三段中间；
    · L35 第4段：上一级的中枢都由三段连续的次级别走势（下一级走势类型的连接）重叠构成，级别逐级上推；
    · 当下性：增量 = 批量（纯函数 move_specs），已确认的次级别走势不再变，前缀一致；
    · 级别视图的接口与 ChanAnalyzer 相同；各级比较力度用对应周期的 MACD（L63 第6段）；区间套、事后的点链（L27 第5段）；
    · 真实数据：递归到 30 分钟级别，每段都合格，没有违规。
"""
from types import SimpleNamespace as NS

import pandas as pd

from _helpers import Mv, local_data_path, moves_of, run_module, seg_points, skip
from test_step09_multilevel import minute_frame
from chanlun_oop import ChanConfig
from chanlun_oop.core.enums import Direction
from chanlun_oop.core.pivot import PivotRelation, find_pivots
from chanlun_oop.core.recursion import (LevelMoveBuilder, _conn_regroups, _conns, _turn_regroups, build_level_moves,
                                      ladder_from, level_pieces, move_specs)
from chanlun_oop.core.trend import TrendKind, TrendTypeBuilder, _plan, find_trend_types
from chanlun_oop.data import LocalCsvSource, date_start, day_range, extreme_start, lookback_start
from chanlun_oop.data.base import normalize_frame
from chanlun_oop.recursive import RecursiveAnalyzer


def one_level(*prices, config=None, **kw):
    """一串线段（端点价格依次给出）→ (线段, 中枢, 走势类型, 上一级的次级别走势, 上一级的中枢)。config：各步都用它。"""
    M = moves_of(*prices, **kw)
    P = find_pivots(M, config)
    T = TrendTypeBuilder(config).process(M, P)
    L2 = build_level_moves(M, T, '5分钟', config)
    P2 = find_pivots(L2, config, 'move', '5分钟')
    return M, P, T, L2, P2


def ends(L, names=None):
    """[(起点价, 终点价, 状态首字母)]"""
    return [(m.start.price, m.end.price, m.status[0]) for m in L]


def pieces(M, T):
    return [(x.a, x.b, x.kind) for x in level_pieces(M, T)]


def overlap(parts) -> bool:
    return len(parts) == 3 and max(x.low for x in parts) <= min(x.high for x in parts)


def anchors_of(lower, p, P=()):
    """中枢 p 可以成立的位置：它自己的前三段，以及与第一段相差不超过两段、三段重叠的区间与它完全相同的地方（同一个中枢按
    结合律换一种组合，L54 第18–20段、L99 第5–6段）；第一段或第二段的终点是转折点时，从转折点起的三段（L99 第5段，
    区间可以不同，2026-11-28，recursion._turn_regroups；新极值从前一个中枢改组前的第一段算起，P 是全部中枢）；与前一个
    中枢扩张、前一个中枢的连接段紧挨着它时，从连接段起的三段（L54 第11段括注，2026-11-29，recursion._conn_regroups）。"""
    out = []
    for i in range(max(0, p.first - 2), p.first + 3):
        a = lower[i:i + 3]
        if len(a) == 3 and (i == p.first or (not any(getattr(x, 'sub', False) or x.is_open for x in a) and
                                             (max(x.low for x in a), min(x.high for x in a)) == (p.zd, p.zg))):
            out.append(i)
    k = next((i for i, q in enumerate(P) if q is p), None)
    if k is None:
        return out
    ref = P[k - 1].first - getattr(P[k - 1], 'shift', 0) if k else 0
    return sorted(set(out + _turn_regroups(lower, p, 0, len(lower), None, ref) +
                      _conn_regroups(lower, p, P[k - 1] if k else None, 0, len(lower), None)))


def check_units(lower, P, M):
    """上一级每一段的检查（模块说明第一节）：奇数段、一上一下、不倒挂；走势至少有三段连续重叠的下一级走势（都不是连接、
    都已完成）、不含某个中枢的 9 段震荡、不在一段里成立两个扩张的中枢（中枢在最早一段含它某一处的走势里成立，与分组的
    做法相同）、含两个依次同向的中枢时方向与它们一致；连接没有中枢；每个不到 9 段的中枢都在某一段走势里成立（它的前三段、
    区间不变的另一种组合，或者从转折点起的三段，anchors_of）——先保证中枢的确立（L99 第6段）。返回连接数。
    中枢按分解用的（Step 6 的 _plan，2026-11-30）：从转折点起换组合后与后一个扩张的中枢合并的两个算一个。"""
    P = _plan(lower, P)[0]
    links = 0
    est = {}                                     # 每个中枢在哪一段走势里成立：最早一段含它某一处（anchors_of）的（同分组）
    for p in P:
        A = anchors_of(lower, p, P)
        est[id(p)] = next((k for k, m in enumerate(M) if not m.sub and
                           any(m.start_at <= i and i + 3 <= m.end_at for i in A)), None)
    for k, m in enumerate(M):
        a, b = m.start_at, m.end_at
        assert (b - a) % 2 == 1, m
        up = m.direction is Direction.UP                     # 不倒挂：从底出发终于更高的顶，从顶出发终于更低的底
        assert (m.end.price > m.start.price) if up else (m.end.price < m.start.price), ('倒挂', m)
        if k:
            assert M[k - 1].end is m.start and M[k - 1].direction is not m.direction, (M[k - 1], m)
        has = any(overlap(lower[i:i + 3]) and not any(getattr(x, 'sub', False) or x.is_open for x in lower[i:i + 3])
                  for i in range(a, b - 2))
        if m.sub:
            links += 1
            assert not has, ('连接里有中枢', m)
            continue
        assert has, ('走势里没有中枢', m)
        inside = [p for p in P if est[id(p)] == k]
        assert not [p for p in P if (p in inside or a <= p.first) and p.first + 9 <= b and p.done >= 9], ('含 9 段的震荡', m)
        assert not [q for p, q in zip(P, P[1:]) if p in inside and q in inside and q.relation is PivotRelation.EXPAND], \
            ('含两个扩张的中枢', m)
        own = [p for p in P if a <= p.first and p.first + 3 <= b]           # 两个依次同向的中枢：方向由它们定（L18 第7段）
        assert not any((q.dd > p.gg and not up) or (q.gg < p.dd and up) for p, q in zip(own, own[1:])), \
            ('方向与中枢相反', m)
    if M:
        lo, hi = M[0].start_at, M[-1].end_at
        for p in P:
            if p.upgraded or p.first < lo or p.first + 3 > hi:
                continue
            assert est[id(p)] is not None, ('切开了中枢', p)
    return links


# ============================================================================ 规则
def test_ladder_names():
    assert ladder_from('1分钟', 4) == ('1分钟', '5分钟', '30分钟', '日线')


def test_L33_nine_segments_grouped_by_pivots():
    """L33 第2段："一旦出现6段的延伸，加上形成中枢本身的那三段，就构成更大级别的中枢"；2007-07-31 答疑7：区间按 3+3+3
    重新确定。9 段中枢的盘整不是一个本级别走势类型，按中枢拆组，每组一个本级别中枢，三组相连、重叠就是上一级的中枢。"""
    prices = (40, 20, 28, 21, 27, 22, 29, 23, 26, 24, 27)
    M, P, T, L2, P2 = one_level(*prices)
    assert len(P) == 1 and P[0].done == 9 and P[0].upgraded and (P[0].zd, P[0].zg) == (21, 28)
    assert [t.kind for t in T] == [TrendKind.RANGE]
    assert pieces(M, T) == [(0, 3, 'move'), (3, 6, 'move'), (6, 9, 'move'), (9, 10, 'link')]
    assert ends(L2) == [(40, 21, 'e'), (21, 29, 'e'), (29, 24, 'e'), (24, 27, 'o')]
    assert [m.split for m in L2] == [True, True, True, False] and [m.sub for m in L2] == [False, False, False, True]
    assert [(m.low, m.high) for m in L2[:3]] == [(20, 40), (21, 29), (23, 29)]        # 段内实际极值
    assert len(P2) == 1 and P2[0].first == 0
    assert (P2[0].zd, P2[0].zg) == P[0].upgrade_zone() == (23, 29)                   # 3+3+3 的区间
    assert P2[0].name == '5分钟中枢' and P2[0].unit == '走势'
    assert check_units(M, P, L2) == 1
    # 第 9 段还没完成：不拆，盘整是一段走势，上一级没有中枢。40 下来的底 20 是中枢第一段的终点，分界点不放在那里（切开中枢）
    M, P, T, L2, P2 = one_level(*prices[:10])
    assert P[0].done == 8 and not P[0].upgraded
    assert pieces(M, T) == [(0, 3, 'move'), (3, 6, 'move')]
    assert ends(L2) == [(40, 21, 'e'), (21, 29, 'o')] and P2 == []


def test_groups_by_pivot_not_by_count():
    """按中枢拆，不按段数拆（2026-11-24）：13 段的震荡，从第一段起每 3 段一切，第三组（端点 6–9：11.5↓10.9↑12.4↓11.6）
    三段不重叠——11.6 整个在 11.5 之上，不是中枢，这一组不是一个本级别的走势类型。按中枢拆，13 段刚好拆完、没有连接的分法
    不止一种：3 + 3 + 7（13↓10.8↑11.5↓11.0）是原来的取法；2026-11-25 起连接一样少时再看端点是不是真正的高低点
    （2007-05-21 答疑4、L54 第19段），取 5 + 3 + 5：13↓10.6↑12.4↓11.0——10.6、12.4 是这一截里最低的底之一和最高的顶，
    原来的 10.8、11.5 在两段的中间，段内的 10.5、10.6、11.9、12.4 都被藏住了。三组相连，重叠成上一级的中枢。"""
    pr = (13, 10.5, 12, 10.8, 11.9, 10.6, 11.5, 10.9, 12.4, 11.6, 11.9, 10.7, 11.4, 11.0, 14, 13, 15)
    M, P, T, L2, P2 = one_level(*pr)
    assert len(P) == 1 and P[0].first == 0 and P[0].done == 13 and (P[0].zd, P[0].zg) == (10.8, 12)
    assert [overlap(M[i:i + 3]) for i in (0, 3, 6, 9)] == [True, True, False, False]   # 固定 3+3+3 的组
    assert pieces(M, T) == [(0, 5, 'move'), (5, 8, 'move'), (8, 13, 'move'), (13, 16, 'link')]
    assert ends(L2)[:3] == [(13, 10.6, 'e'), (10.6, 12.4, 'e'), (12.4, 11.0, 'e')]
    assert [m.split for m in L2] == [True, True, True, False]
    assert check_units(M, P, L2) == 1
    assert len(P2) == 1 and [x.start_at for x in P2[0].parts[:3]] == [0, 5, 8]
    assert (P2[0].zd, P2[0].zg) == (10.7, 12.4)


def test_L54_example():
    """L54 第4–21段（条件 d1=g2、d2=g4，每段看成线段）：到 d2 形成 1 分钟中枢 [d1, g1]，g3 是第三类卖点（第6段）；
    第一种分解里三个 1 分钟中枢重叠成 5 分钟中枢 [d2, g5]（第18–19段：小括弧里的都看成线段）；第二种分解的区间是
    [d3, g5]，"要到g6点才完成"，d7g7 是中枢震荡、不构成第三类卖点（第20–21段）。递归得到的正是第二种分解：
    两个扩张的 1 分钟中枢 [d1, g1]、[d3, g4] 是一个中枢组，整个按中枢分组（2026-11-25），到 g6 就有了 [d3, g5]。"""
    names = 'g0 d1 g1 d2 g2 d3 g3 d4 g4 d5 g5 d6 g6 d7 g7 d8'.split()
    pr = (18.5, 17.0, 18.0, 16.0, 17.0, 15.0, 16.5, 14.0, 16.0, 14.5, 16.3, 14.2, 15.5, 13.0, 15.2, 12.0)
    v = dict(zip(names, pr))
    assert v['d1'] == v['g2'] and v['d2'] == v['g4']
    M, P, T, L2, P2 = one_level(*pr)
    p0 = P[0]
    assert (p0.zd, p0.zg) == (v['d1'], v['g1'])                                       # 第6段
    assert p0.third is not None and p0.third.price == v['g3'] and p0.third.kind < 0    # g3 第三类卖点
    # 第18–19段：三个小括弧（d1g1+g1d2+d2g2）、（g2d3+d3g3+g3d4）、（d4g4+g4d5+d5g5）看成线段，高低点取段内实际极值
    pts = seg_points(*pr)
    groups = [(1, 4), (4, 7), (7, 10)]
    G = [Mv(i, pts[a], pts[b], 'confirmed', max(pr[a:b + 1]), min(pr[a:b + 1])) for i, (a, b) in enumerate(groups)]
    pg = find_pivots(G, None, 'move', '5分钟')
    assert len(pg) == 1 and (pg[0].zd, pg[0].zg) == (v['d2'], v['g5'])
    # 递归：1 分钟的走势类型（中枢组按中枢分出的组）→ 5 分钟的次级别走势 → 5 分钟中枢 [d3, g5]（第20–21段）
    assert len(P2) == 1 and (P2[0].zd, P2[0].zg) == (v['d3'], v['g5'])
    g7 = [m for m in L2 if m.end.price == v['g7']]
    assert g7 and g7[0].high >= P2[0].zd                                               # d7g7 碰到中枢：震荡
    assert P2[0].third is None
    assert check_units(M, P, L2) == 1
    # 第20段："相应的5分钟中枢要到g6点才完成"：到 g6（d6g6 还在走）三组 g0→d3、d3→g4、g4→d6 都完成，[d3, g5] 成立；
    # 到 d6 还没有（中枢组整个分组之前按 9 段规则要到 d8）
    M, P, T, L2, P2 = one_level(*pr[:13])
    assert pieces(M, T) == [(0, 5, 'move'), (5, 8, 'move'), (8, 11, 'move'), (11, 12, 'link')]
    assert len(P2) == 1 and (P2[0].zd, P2[0].zg) == (v['d3'], v['g5'])
    assert one_level(*pr[:12])[4] == []


def test_connector_not_in_pivot_L54_19():
    """L54 第18–19段：g0g5 = g0d1 + {(d1g1+g1d2+d2g2) + (g2d3+d3g3+g3d4) + (d4g4+g4d5+d5g5)}，g0d1 在括弧外，第5段说它是
    1 分钟以下级别的线段：它不是 1 分钟走势，是连接，不参与构成中枢——哪怕它与前两组有重叠（中枢是至少三个连续次级别走势
    类型的重叠，L18 第5段）。最后一截 13↑16↓15.2↑17 还在走（最后一段没完成），还没有中枢，暂时也是连接。"""
    pr = (10, 8, 15, 12, 14.5, 9.5, 14, 12.5, 14.2, 12.8, 14.1, 13, 16, 15.2, 17)
    M, P, T, L2, P2 = one_level(*pr)
    assert len(P) == 1 and P[0].first == 2 and P[0].upgraded   # 10→8→15 三段无重叠、走势向上：中枢从逆势的 15→12 开始
    assert [(m.start_at, m.end_at) for m in L2] == [(1, 2), (2, 5), (5, 8), (8, 11), (11, 14)]
    assert [m.split for m in L2] == [False, True, True, True, False]          # 进入段、最后一截不是分组
    assert [m.sub for m in L2] == [True, False, False, False, True]           # 进入段 8→15 只有一段线段：连接
    enter, g1, g2 = L2[0], L2[1], L2[2]
    assert max(enter.low, g1.low, g2.low) <= min(enter.high, g1.high, g2.high)   # 进入段与前两组有重叠 [9.5, 14.2]
    assert len(P2) == 1 and [x.start_at for x in P2[0].parts[:3]] == [2, 5, 8]  # 5 分钟中枢由三组构成
    assert (P2[0].zd, P2[0].zg) == (12.8, 14.2)
    assert not any(x.sub for p in P2 for x in p.parts[:3])
    assert check_units(M, P, L2) == 2


def test_connector_between_two_groups():
    """相邻两个盘整各有一个 9 段中枢，两串组之间夹着一段线段：它凑不进任何一组，是连接（sub），不标 split，不参与构成中枢。"""
    pr = (10, 14.5, 11.5, 14, 11.2, 13.8, 11, 15, 12.6, 15.2, 12, 16.5, 13.2, 16, 13.4, 15.8, 13, 17, 14.5, 17.5,
          15.5, 18)
    M = moves_of(*pr)
    T1 = NS(kind=TrendKind.RANGE, pivots=[NS(upgraded=True, first=0, done=9)], start_at=0, end_at=9, is_confirmed=True)
    T2 = NS(kind=TrendKind.RANGE, pivots=[NS(upgraded=True, first=10, done=9)], start_at=9, end_at=19,
            is_confirmed=False)
    S = move_specs(M, [T1, T2])
    assert [(s.start_at, s.end_at) for s in S] == [(0, 3), (3, 6), (6, 9), (9, 10), (10, 13), (13, 16), (16, 19),
                                                    (19, 20)]
    assert [s.split for s in S] == [True, True, True, False, True, True, True, False]
    assert [s.sub for s in S] == [False, False, False, True, False, False, False, True]
    assert [s.status for s in S] == ['ended'] * 7 + ['open']                  # T2 还没确认：T1 的各段也只是已结束


def test_even_type_split_at_extreme_L18_19():
    """首尾同为顶的走势类型（上涨 + 盘整 + 下跌 中间那段盘整，15 → 14.2，四段线段）：在它自己的极值（最低的底 11.5）处拆成
    "返回中枢的连接 15→11.5" 和 "含中枢的一段 11.5→14.2"——L18 第19段 中枢定理二：在盘整中，离开、返回中枢的走势类型
    必然是次级别以下的。中枢 11.5↑13.5↓12↑14.2 的前三段不拆开。每段奇数段线段，一上一下。"""
    pr = (10, 14, 12, 15, 11.5, 13.5, 12, 14.2, 9, 11, 8, 9)
    M = moves_of(*pr)
    T = [NS(kind=TrendKind.UP, pivots=[NS(upgraded=False, first=0, done=3)], start_at=0, end_at=3, is_confirmed=True),
         NS(kind=TrendKind.RANGE, pivots=[NS(upgraded=False, first=4, done=3)], start_at=3, end_at=7, is_confirmed=True),
         NS(kind=TrendKind.DOWN, pivots=[NS(upgraded=False, first=7, done=3)], start_at=7, end_at=10,
            is_confirmed=False)]
    assert pieces(M, T) == [(0, 3, 'move'), (3, 4, 'link'), (4, 7, 'move'), (7, 10, 'move'), (10, 11, 'link')]
    L = build_level_moves(M, T, '5分钟')
    # 各块的分界点一起挑（2026-11-29）：盘整确认了，第二块的终点只有 14.2 一种，往回追前一个分界点也只有一种，
    # 前两块的各段都确认
    assert [(m.start.price, m.end.price, m.status[0], m.sub) for m in L] == [
        (10, 15, 'c', False), (15, 11.5, 'c', True), (11.5, 14.2, 'c', False), (14.2, 8, 'e', False), (8, 9, 'o', True)]
    T[1].is_confirmed = False
    assert build_level_moves(M, T, '5分钟')[0].status == 'ended'
    assert [m.direction for m in L] == [Direction.UP, Direction.DOWN] * 2 + [Direction.UP]


def test_direction_by_endpoint_type():
    """上一级走势的方向按首尾的顶底，而且不倒挂（2026-11-25）。逐级抬高的盘整从顶 15 走到更高的底 15.5（五段线段）：
    原来整段算一段向下的走势，终点却比起点高，画出来是上升，与下一段一样向上（用户在 603228 的 5 分钟走势上看到的
    "上升+上升"）。现在在中枢前三段之外的极值处拆成三段：15→14（含中枢的走势）、14→17、17→15.5（连接），
    每段的终点都在方向上越过起点（2007-05-21 答疑4：连接点都是高、低点）。"""
    M = moves_of(15, 13, 16, 14, 17, 15.5, 18)
    T = [NS(kind=TrendKind.RANGE, pivots=[NS(upgraded=False, first=0, done=5)], start_at=0, end_at=5,
            is_confirmed=False)]
    L = build_level_moves(M, T, '5分钟')
    assert [(m.start.price, m.end.price, m.sub) for m in L] == [(15, 14, False), (14, 17, True), (17, 15.5, True),
                                                                (15.5, 18, True)]
    assert [m.direction for m in L] == [Direction.DOWN, Direction.UP] * 2
    assert all((m.end.price > m.start.price) is (m.direction is Direction.UP) for m in L)


def test_even_split_not_inverted():
    """首尾同为顶的一段 20 → 14.25（八段线段，中枢在开头）：原来先要两段都有中枢，在 15.25 拆开，后一段 15.25 → 14.25
    从底出发却终于更低的顶（倒挂）；现在不倒挂优先，在最低点 12.75 拆开：20 → 12.75 是走势，12.75 → 14.25 是连接。"""
    M = moves_of(20, 17, 17.75, 15.25, 16.5, 15, 15.75, 12.75, 14.25, last='confirmed')
    T = [NS(kind=TrendKind.RANGE, pivots=[NS(upgraded=False, first=0, done=3)], start_at=0, end_at=8,
            is_confirmed=False)]
    assert pieces(M, T) == [(0, 7, 'move'), (7, 8, 'link')]


def test_partition_skips_inverted_group_L54_19():
    """9 段中枢拆组时不用倒挂的组（L54 第19段：括弧里的走势当成线段，高低点就是端点）。2026-11-25 之前第三组取
    20.75 → 20.5（五段，从底出发终于更低的顶），之后取 20→21.75→20.75→21.5 三组、余下两段是连接。2026-11-25 起连接
    一样少（两段）时取端点更像高低点的：20→22 是连接，22↓21.25↑22.75↓19.75 三组（22.75、19.75 是整段的最高、最低点），
    最后 19.75→20.5 是连接。每组都不倒挂。"""
    M = moves_of(20, 22, 19.5, 21.75, 21.25, 22.5, 20.75, 22.75, 21, 21.5, 19.75, 20.5, last='confirmed')
    P = find_pivots(M)
    T = TrendTypeBuilder().process(M, P)
    assert len(P) == 1 and P[0].upgraded
    assert pieces(M, T) == [(0, 1, 'link'), (1, 4, 'move'), (4, 7, 'move'), (7, 10, 'move'), (10, 11, 'link')]
    L = build_level_moves(M, T, '5分钟')
    assert check_units(M, P, L) == 2
    assert [(m.start.price, m.end.price) for m in L] == [(20, 22), (22, 21.25), (21.25, 22.75), (22.75, 19.75),
                                                         (19.75, 20.5)]


# 603228.SH 1 分钟图上 2026-03-17 起的 28 段线段（用户图上的第 737–764 段），段内极值不在端点上的给出区间
SEG_603228_APR = (65.77, 60.04, 61.83, 55.34, 58.89, 54.73, 59.34, 56.98, 57.69, 54.88, 57.11, 53.64, 58.15, 55.77, 57.9,
                  53.27, 55.0, 53.58, 58.31, 57.92, 59.23, 58.15, 59.95, 57.95, 60.98, 60.35, 62.5, 59.69, 63.5)
RANGES_603228_APR = {1: (60.04, 62.2), 7: (56.98, 58.11), 13: (55.71, 57.9), 23: (57.95, 61.0), 25: (60.35, 63.31)}


def test_expansion_group_tiled_603228():
    """中枢组整个按中枢分组（2026-11-25，用户在 603228.SH 1 分钟图上指出的连接）。五个 1 分钟中枢（第二个已有 9 段）依次
    扩张，是一个中枢组。原来一个走势类型一个走势类型往上拼：9 段中枢那段盘整在 57.90 结束，其后的盘整 57.90→57.92 首尾
    差 2 分钱、倒挂，被拆成"连接 57.90→53.27 + 走势 53.27→58.31 + 连接 58.31→57.92"。整个分组：57.90↓53.27↑55.00↓53.58
    三段重叠出的区间 [53.58, 55.00] 就是那个中枢（Step 5 从 53.27 起算；结合律换一种组合，区间不变），转折点落在 53.58，
    组与组首尾相接，没有连接——L54 第11段括注：几个括弧构成高一级中枢时括弧之间不要求次级别连接；第18–19段三个括弧首尾
    相接。最后 59.69→63.50 还在走，是连接。"""
    M, P, T, L2, P2 = one_level(*SEG_603228_APR, ranges=RANGES_603228_APR)
    assert [(p.first, p.upgraded) for p in P] == [(0, False), (5, True), (15, False), (20, False), (24, False)]
    assert (P[3].kind, P[3].zd, P[3].zg) == ('下上下', 58.15, 59.23)   # 53.58→58.31 冲出、58.31→57.92 不回：从第六段起
    assert all(p.relation is PivotRelation.EXPAND for p in P[1:])
    assert all(t.kind is TrendKind.RANGE for t in T) and len({id(t.group) for t in T}) == 1 and T[0].group is not None
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns == [65.77, 55.34, 59.34, 53.64, 57.9, 53.58, 60.98, 59.69, 63.5]
    assert [m.sub for m in L2] == [False] * 7 + [True] and all(m.split for m in L2[:7])
    m = L2[4]
    assert (m.start_at, m.end_at) == (14, 17) and P[2].first == 15                  # 同一个中枢，从 57.90 起组合
    assert (max(x.low for x in M[14:17]), min(x.high for x in M[14:17])) == (P[2].zd, P[2].zg) == (53.58, 55.0)
    assert check_units(M, P, L2) == 1
    assert len(P2) == 1 and [x.start_at for x in P2[0].parts[:3]] == [0, 3, 6]


# 603228.SH 1 分钟图上 2025-07-09 起的 59 段线段（本地数据），段内极值不在端点上的给出区间
SEG_603228_JUL = (53.05, 49.22, 50.6, 47.63, 49.47, 46.86, 48.49, 47.4, 51.93, 50.14, 51.31, 48.96, 53.39, 52.13, 54.87,
                  53.23, 57.45, 52.64, 54.33, 52.5, 57.5, 56.26, 62.27, 60.41, 68.19, 63.57, 66.76, 60.91, 62.12, 58.93,
                  61.49, 57.43, 60.53, 57.24, 61.03, 55.9, 59.19, 58.05, 59.86, 54.48, 55.48, 54.28, 55.29, 54.28, 59.24,
                  56.11, 58.14, 56.81, 57.4, 53.11, 54.86, 53.37, 55.05, 53.45, 62.41, 59.79, 63.65, 58.34, 66.15, 59.63)
RANGES_603228_JUL = {5: (46.79, 48.49), 12: (52.13, 57.73), 14: (52.26, 54.87), 22: (60.41, 63.64), 26: (60.91, 68.51),
                     36: (57.97, 59.19), 45: (56.11, 58.74)}


def test_links_minimized_603228_jul():
    """连接尽量少（2026-11-26，用户在 603228.SH 2025-07～08 的 1 分钟走势上指出的三处）。
    1. 中枢组 [60.91, 61.49]、[57.43, 60.53] 之前，一路上涨到 66.76：原来末尾剩下连接 57.24→61.03，最高的 68.51 藏在
       62.27→60.91 里。68.19 在 [63.57, 63.64] 的前三段里（L99 第6段），68.51 在线段 66.76↓60.91 里，66.76 是够得着的
       最高点；现在 66.76→57.43→61.03，没有连接。
       2026-11-30 起这段上涨按 Step 5 的新找法是一段 1 分钟上涨 46.86→66.76：[47.40, 48.49] 的第三段 47.40↑51.93 冲出、
       51.93↓50.14 不回，50.14↑51.31 顺着冲出的方向是进入段，下一个中枢从 51.31↓48.96 起找，到 53.39↓52.13（段内最高
       57.73）起的下上下 [52.26, 54.87]，之后是 [63.57, 63.64]，三个依次上涨（52.13 > 51.93，60.41 > 57.73）。原来从
       第五段起找到的上下上 [50.14, 51.31]、[53.23, 54.87] 都与前一个扩张（DD 不高于第四段的终点，必在前一个的 GG 之下），
       这段是一串扩张的盘整。
    2. 盘整 [54.48, 55.29]（61.03→54.28）与盘整 [56.81, 58.14]（54.28→53.11，首尾都是底）原本在 54.28 分界，后一段
       只能拆出连接 54.28→59.24。分界点在 Step 6 的范围（前一个中枢的第三段结束到后一个中枢开始）里挪到 59.24：前一段
       61.03→59.24 在 54.48 拆成两段，各有三段重叠的线段，都是走势。"""
    M, P, T, L2, P2 = one_level(*SEG_603228_JUL, ranges=RANGES_603228_JUL)
    X = P[2]
    assert (X.zd, X.zg, X.first, X.stop, X.kind) == (52.26, 54.87, 12, 20, '下上下') and X.has_leave   # 离开段 19
    assert (P[1].first, P[1].back, P[1].has_leave) == (5, 8, False) and (P[3].first, P[3].zd, P[3].zg) == (22, 63.57, 63.64)
    assert [p.relation for p in P[2:4]] == [PivotRelation.UP, PivotRelation.UP]
    t = next(t for t in T if t.start_at == 5)
    assert t.kind is TrendKind.UP and (t.end_at, t.end.price) == (26, 66.76) and t.pivots == P[1:4]
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns == [53.05, 46.86, 66.76, 57.43, 61.03, 54.48, 59.24, 53.11, 66.15, 59.63]
    assert [(m.start_at, m.end_at) for m in L2[1:8]] == [(5, 26), (26, 31), (31, 34), (34, 39), (39, 44), (44, 49),
                                                         (49, 58)]
    assert [m.sub for m in L2] == [False] * 8 + [True]                                    # 只有还在走的最后一段是连接
    assert check_units(M, P, L2) == 1


# 603052.SH（tushare 1 分钟，2023-08-14 起 192000 根）5 分钟级别的 34 段次级别走势（1 分钟走势），2026-01-09 46.20 起
SEG_603052 = (46.2, 43.08, 52.18, 45.03, 73.3, 61.0, 62.28, 56.0, 60.87, 54.5, 63.68, 54.04, 68.0, 60.6, 66.61, 59.5,
              67.3, 65.5, 92.88, 81.37, 88.99, 85.06, 104.9, 87.59, 95.35, 83.59, 98.4, 86.54, 90.85, 67.5, 72.9, 44.38,
              54.46, 43.9, 52.4)
RANGES_603052 = {0: (42.5, 46.8), 3: (45.03, 74.79), 5: (60.25, 63.33), 7: (56.0, 61.41), 9: (54.5, 63.78),
                 10: (54.04, 66.0), 11: (54.04, 68.84), 13: (60.07, 66.66), 14: (59.5, 68.15), 16: (64.67, 68.0),
                 17: (65.5, 98.0), 20: (82.3, 93.49), 21: (85.06, 120.47), 23: (87.59, 98.0), 25: (82.29, 98.4),
                 29: (66.49, 75.13), 31: (44.38, 54.78)}


def test_moved_bound_keeps_trend_603052():
    """挪分界点不能并出不合规的走势（2026-11-28，用户在 603052.SH 5 分钟走势上指出 [82.30, 88.99] 那个中枢被跳过）。
    盘整 45.03→56.00 首尾都是底，原本只能拆出连接 45.03→73.30（一段 1 分钟走势）。把它和上涨 56.00→104.90 的分界点挪到
    60.87（范围里的顶），连接没了，上涨却从顶出发、只能终于比 60.87 低的底，范围里只有 44.38：60.87→44.38 把两个依次上升
    的中枢 [54.50, 60.87]、[82.30, 88.99] 和后者的整个 10 段震荡并成了一段"下跌"。含 9 段的震荡就含了上一级的中枢
    （L33 第2段、L43 第11段）；两个依次上升的中枢是上涨，从底到顶（L17 第8段、L18 第7段）。这两条比连接少更要紧，
    所以分界点不挪：45.03→73.30 是连接，73.30→56.00、56.00→104.90、104.90→44.38 各是一段走势。"""
    M, P, T, L2, P2 = one_level(*SEG_603052, ranges=RANGES_603052, confirmed=len(SEG_603052) - 1, last='confirmed')
    up = next(t for t in T if t.kind is TrendKind.UP)
    assert (up.start.price, up.end.price) == (56.0, 104.9) and [(p.zd, p.zg) for p in up.pivots] == [(54.5, 60.87),
                                                                                                   (82.3, 88.99)]
    assert up.pivots[1].done >= 9
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns == [46.2, 45.03, 73.3, 56.0, 104.9, 44.38, 52.4]
    assert [m.sub for m in L2] == [False, True, False, False, False, False]
    assert check_units(M, P, L2) == 1



# 600715.SH（tushare 1 分钟）5 分钟级别 2025-04-16 起的 14 段次级别走势（1 分钟走势），段内极值不在端点上的给出区间
SEG_600715 = (2.15, 2.6, 2.21, 2.54, 2.25, 2.7, 2.58, 3.27, 2.44, 2.71, 2.13, 2.38, 2.21, 2.61, 1.93)
RANGES_600715 = {3: (2.24, 2.54), 5: (2.54, 2.8), 11: (2.2, 2.38), 12: (2.19, 2.61), 13: (1.9, 2.61)}


def test_regroup_from_turning_point_L99_5_600715():
    """中枢组分组时，中枢可以从转折点起换一种组合（L99 第5段，2026-11-28，用户在 600715.SH 5 分钟走势上指出的红框）。
    Step 5 从左到右找到的中枢是 2.58↑3.27↓2.44↑2.71（[2.58, 2.71]），最高点 3.27 在它的前三段里，原来的分组只能是
    2.15→2.70→2.13，3.27 藏在 2.70→2.13 里。3.27 是从前一个中枢以来的新高，其后三段 3.27↓2.44↑2.71↓2.13 有重叠、都在它
    之下：按 L99 第5段，划分可以变成 a+b+c+d+e+（f+g+h），中枢从 3.27 起算 [2.44, 2.71]，上涨保持到 3.27。Step 5 的中枢
    不改（从 3.27 起算，2.13↑2.38 之前只剩四段，第三类卖点就没了，L61 第9段），分组用这种组合。"""
    M, P, T, L2, P2 = one_level(*SEG_600715, ranges=RANGES_600715, confirmed=len(SEG_600715) - 1, last='confirmed')
    p = P[1]
    assert (p.first, p.zd, p.zg, p.gg, M[p.first].start.price) == (6, 2.58, 2.71, 3.27, 2.58)
    assert p.third is not None and p.third.price == 2.38                    # Step 5 的第三类卖点还在
    assert _turn_regroups(M, p, 0, len(M), None, P[0].first) == [7]         # 从 3.27 起的三段
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns == [2.15, 3.27, 2.13, 2.61, 1.93] and [m.sub for m in L2] == [False, False, False, True]
    assert [(x.zd, x.zg) for x in P2] == [(2.15, 2.61)]
    assert check_units(M, P, L2) == 1


# 600566.SH（tushare 1 分钟）30 分钟级别 2023-08-07 起的 35 段次级别走势（5 分钟走势，2026-11-29 页面上的），
# 段内极值不在端点上的给出区间
SEG_600566 = (20.03, 22.16, 21.32, 22.71, 22.59, 36.25, 31.03, 33.19, 26.49, 28.53, 23.77, 29.87, 24.68, 28.6, 23.78,
              24.62, 23.07, 24.95, 21.68, 25.4, 24.45, 26.0, 23.04, 26.56, 24.4, 25.21, 23.79, 27.18, 23.12, 27.34, 24.14,
              26.06, 24.01, 26.45, 24.35, 27.83)
RANGES_600566 = {0: (20.03, 22.92), 1: (21.22, 22.24), 2: (21.32, 23.24), 3: (20.28, 23.24), 5: (31.03, 37.78),
                 6: (31.03, 33.49), 8: (25.82, 28.53), 9: (23.62, 29.88), 10: (20.68, 29.87), 13: (23.78, 28.68),
                 14: (23.74, 25.23), 15: (22.98, 24.62), 16: (23.07, 26.35), 19: (24.06, 25.4), 20: (24.45, 26.69),
                 22: (22.6, 26.56), 23: (23.97, 26.56), 24: (24.13, 25.21), 25: (23.79, 25.45), 27: (22.53, 27.18),
                 28: (23.04, 27.65), 30: (21.13, 26.06), 31: (24.01, 28.33), 34: (24.35, 28.0)}


def test_group_split_at_forced_link_600566():
    """中枢组整个分不成一串时，在两个中枢之间只能是连接的那段处断开（2026-11-29，用户问 600566.SH 30 分钟走势
    2023-10-16→11-13 的连接段）。四个 30 分钟中枢依次扩张，是一个中枢组：[21.32, 22.24]（GG 23.24）、[31.03, 33.49]
    （DD 22.59）、[25.82, 28.53]、[23.74, 24.62]（20 段）。22.71→22.59 是第一个中枢的离开段，也是 Step 5 的连接段：
    归前一组，20.03→22.59 首尾都是底；归后一组要从顶 22.71 出发、终于更低的底，含第二个中枢前三段的五段、七段却终于
    26.49、23.77，倒挂。一串组里不能夹连接（L54 第11段括注），整个分不成；原来退回各段盘整照旧，23.78→27.34 一段含了
    [23.74, 24.62] 的前 15 段震荡（L33 第2段、L43 第11段）。在这段连接处断开，前后各按中枢分组：两个中枢之间次级别
    以下的连接（L18 第16段 中枢定理一，L54 第18段的 g0d1 也在括弧外），后一串 23.78→25.40→23.04→27.18→24.35 每组
    一个中枢。"""
    M, P, T, L2, P2 = one_level(*SEG_600566, ranges=RANGES_600566, confirmed=5, last='ended')
    assert [(p.first, p.zd, p.zg) for p in P] == [(0, 21.32, 22.24), (4, 31.03, 33.49), (8, 25.82, 28.53),
                                                  (14, 23.74, 24.62)]
    assert [p.relation for p in P[1:]] == [PivotRelation.EXPAND] * 3 and P[3].upgraded and P[3].done == 20
    assert [t.kind for t in T] == [TrendKind.RANGE] * 4 and len({id(t.group) for t in T}) == 1
    assert P[0].has_leave and P[0].stop == 4 and 3 in _conns(T)
    assert pieces(M, T) == [(0, 3, 'move'), (3, 4, 'link'), (4, 7, 'move'), (7, 14, 'move'), (14, 19, 'move'),
                            (19, 22, 'move'), (22, 27, 'move'), (27, 34, 'move'), (34, 35, 'link')]
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns == [20.03, 22.71, 22.59, 33.19, 23.78, 25.4, 23.04, 27.18, 24.35, 27.83]
    assert check_units(M, P, L2) == 2



# 600566.SH 30 分钟级别 2023-08-07 起的 39 段 5 分钟走势（2026-11-29 断开分组以后的），段内极值不在端点上的给出区间；
# GROUPS_600566B：哪几段是下一级（5 分钟级别）同一个中枢组按中枢分出的组
SEG_600566B = (20.03, 23.24, 20.28, 27.43, 25.67, 27.73, 23.91, 32.88, 30.68, 34.97, 27.93, 29.6, 25.82, 28.53, 23.77,
               29.87, 24.68, 28.6, 23.78, 24.62, 23.07, 24.95, 21.68, 25.4, 24.45, 26.0, 23.04, 26.56, 24.4, 25.21, 23.79,
               27.18, 23.12, 27.34, 24.14, 26.06, 24.01, 26.45, 24.35, 27.83)
RANGES_600566B = {4: (25.67, 28.26), 7: (28.85, 32.88), 8: (30.68, 37.78), 10: (27.17, 29.7), 13: (23.62, 29.88),
                  14: (20.68, 29.87), 17: (23.78, 28.68), 18: (23.74, 25.23), 19: (22.98, 24.62), 20: (23.07, 26.35),
                  23: (24.06, 25.4), 24: (24.45, 26.69), 26: (22.6, 26.56), 27: (23.97, 26.56), 28: (24.13, 25.21),
                  29: (23.79, 25.45), 31: (22.53, 27.18), 32: (23.04, 27.65), 34: (21.13, 26.06), 35: (24.01, 28.33),
                  38: (24.35, 28.0)}
GROUPS_600566B = ((0, 3), (3, 10), (10, 39))


def test_conn_regroup_L54_11_note_600566():
    """扩展成高一级中枢时，中枢可以从前面的连接段起组合（L54 第11段括注，2026-11-29，接着上一项 600566.SH 的 30 分钟
    走势）。第一个 30 分钟中枢 [20.28, 23.24] 的第三段 20.28↑27.43 直接越出区间，第四段 27.43↓25.67 不回来：两个同级别
    中枢之间必须有次级别的连接（第11段），Step 5 从第五段找下一个中枢，是 25.67↑27.73↓23.91↑32.88 的 [25.67, 27.73]，
    27.43→25.67 只能当连接（第五段 25.67↑27.73 顺着冲出的方向，2026-11-30 起一般算进入段、从第六段找；这里第五到七段
    是下一级同一个中枢组分出的组，下一级已经把它们分成构成这一级中枢的组，照旧从第五段找，pivot._lower_pivot）。括注又说三次级别构成中枢的情况"允许三个括弧相加而之间没有次级别"，因为那是扩展成高一级
    中枢的情况：这两个中枢扩张（DD 23.91 < GG 27.43），27.43↓25.67↑27.73↓23.91 有重叠 [25.67, 27.43]、与前一个中枢不
    相交，而且正是下一级同一个中枢组（5 分钟中枢 [25.94, 26.97] 等）按中枢分出的三组——下一级已经把它们分成构成这一级
    中枢的组（L33 第2段、L54 第19段），这里不能把第一组当连接。分组时第二个中枢也可以在这三段成立，连接就没了：
    20.03→27.43→23.91→34.97……；Step 5 的中枢不变。不是下一级同一个中枢组分出的（例如最低一级的线段），不这样换。"""
    M, P, T, L2, P2 = one_level(*SEG_600566B, ranges=RANGES_600566B, confirmed=3, last='ended')
    assert _conn_regroups(M, P[1], P[0], 0, len(M)) == []                  # 没标下一级的分组：不换
    M, P, T, L2, P2 = one_level(*SEG_600566B, ranges=RANGES_600566B, confirmed=3, last='ended', groups=GROUPS_600566B)
    assert [(p.first, p.zd, p.zg) for p in P[:3]] == [(0, 20.28, 23.24), (4, 25.67, 27.73), (9, 27.93, 29.6)]
    assert (P[0].has_leave, P[0].back, P[1].relation, P[1].dd, P[0].gg) == (False, 3, PivotRelation.EXPAND, 23.91, 27.43)
    assert 3 in _conns(T) and len({id(t.group) for t in T}) == 1
    assert (max(m.low for m in M[3:6]), min(m.high for m in M[3:6])) == (25.67, 27.43)
    assert _conn_regroups(M, P[1], P[0], 0, len(M)) == [3]
    assert pieces(M, T)[:3] == [(0, 3, 'move'), (3, 6, 'move'), (6, 9, 'move')]
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns == [20.03, 27.43, 23.91, 34.97, 23.77, 28.6, 21.68, 26.56, 23.79, 27.34, 24.35, 27.83]
    assert [k for k, m in enumerate(L2) if m.sub] == [10]                  # 只剩当下还在走的最后一段
    assert check_units(M, P, L2) == 1


# 600410.SH（auto 1 分钟）2026-03-12 起的 88 段线段（页面上 2026-11-29 读出），段内极值不在端点上的给出区间
SEG_600410 = (32.31, 27.21, 29.36, 26.92, 28.24, 26.24, 27.88, 26.48, 27.88, 25.5, 26.23, 24.66, 25.44, 23.87, 26.16, 23.98,
              24.67, 24.03, 26.15, 24.78, 26.68, 24.88, 25.96, 25.37, 28.14, 26.99, 28.04, 26.58, 27.77, 26.83, 27.58, 26.78,
              28.15, 27.58, 29.95, 27.6, 28.09, 27.12, 28.96, 25.99, 28.36, 21.8, 22.81, 21.66, 22.19, 21.82, 23.77, 22.68,
              22.98, 22.06, 24.53, 23.01, 23.48, 22.78, 23.45, 21.98, 22.46, 21.78, 21.91, 20.33, 21.46, 19.3, 20.51, 18.74,
              19.47, 17.7, 18.68, 18.39, 18.93, 17.56, 18.28, 16.88, 18.09, 17.53, 19.09, 17.14, 17.76, 17.44, 18.14, 17.59,
              19.64, 17.23, 17.84, 15.82, 16.04, 15.19, 15.55, 15.36, 16.05)
RANGES_600410 = {1: (27.21, 29.78), 16: (24.03, 24.77), 21: (24.67, 25.96), 51: (22.83, 23.48), 53: (22.78, 23.8),
                 55: (21.98, 22.78), 67: (18.39, 18.98), 75: (17.09, 17.76), 77: (17.43, 18.14), 79: (17.5, 19.64)}


def test_boundaries_chosen_together_600410():
    """各块的分界点一起挑（2026-11-29，用户在 600410.SH 5 分钟级别上指出 2026-05-12→13 的连接 22.06→24.53）。
    1 分钟中枢 [21.80, 22.19]、[22.68, 22.98] 扩张，是一个中枢组；其后的 [23.01, 23.48] 与它扩张，却是 1 分钟下跌
    24.53→17.70 的第一个中枢，归后一块。原来定每一块的终点只往后看一块：定 4 月那个中枢组（[26.99, 28.04] 16 段）的
    终点时，看下一块止于 22.06 正好没有连接，连接却被推到了下跌那一块的开头，就是 22.06→24.53 这一根线段。走势分解
    定理一（L17 第11段）：任何级别的任何走势，都可以分解成同级别走势类型的连接；L35 第7–8段 a+B+b =（a+B1）+B2+
    （B3+b），拆散重分，零头都并进相邻的走势类型。各块的分界点一起挑：4 月那组止于 26.58，其后
    29.95→27.12→28.36→21.82→24.53→17.70，一段连接也没有。"""
    M, P, T, L2, P2 = one_level(*SEG_600410, ranges=RANGES_600410, confirmed=len(SEG_600410) - 1, last='confirmed')
    assert [(p.first, p.zd, p.zg) for p in P[3:6]] == [(41, 21.8, 22.19), (46, 22.68, 22.98), (50, 23.01, 23.48)]
    assert P[5].relation is PivotRelation.EXPAND and [t.kind for t in T[4:6]] == [TrendKind.RANGE, TrendKind.DOWN]
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns[8:14] == [29.95, 27.12, 28.36, 21.82, 24.53, 17.7]
    assert not any(m.sub for m in L2)
    assert check_units(M, P, L2) == 0


# 600410.SH（auto 1 分钟）30 分钟级别 2023-11-09 起的 31 段次级别走势（1 分钟走势，页面上 2026-11-30 读出），段内极值不在
# 端点上的给出区间；GROUPS：下一级同一个中枢组按中枢分出的组
SEG_600410B = (8.6, 7.52, 7.68, 6.42, 6.68, 5.83, 6.79, 3.93, 5.97, 5.59, 6.14, 4.51, 4.98, 4.65, 4.87, 3.79, 4.24, 3.52,
               3.91, 3.43, 5.78, 4.94, 5.98, 5.34, 9.55, 7.95, 8.64, 7.39, 7.62, 6.52, 7.81, 7.1)
RANGES_600410B = {1: (7.25, 7.8), 3: (6.42, 6.72), 8: (5.23, 5.97), 10: (4.51, 6.27), 11: (4.51, 5.01), 12: (4.56, 5.26),
                  17: (3.52, 4.0), 20: (4.94, 6.05), 22: (5.34, 6.38), 23: (5.34, 13.46), 27: (7.34, 7.76), 28: (6.34, 7.62),
                  29: (6.52, 8.04), 30: (7.1, 7.9)}
GROUPS_600410B = ((1, 3), (3, 7), (7, 10), (11, 14), (15, 20), (20, 23), (23, 27), (27, 31))


def test_trend_split_at_true_low_600410():
    """趋势从顶出发时，在它真正的最低点拆开（2026-11-30，用户在 600410.SH 30 分钟级别上指出 2024-05-20→06-06 的连接
    4.87→3.79）。5 分钟中枢 [7.52, 7.68]、[5.83, 6.68]、[4.65, 4.87] 彼此扩张（第二个的震荡低到 3.93），是一个中枢组；
    其后 [3.79, 4.00] 在 [4.65, 4.87] 下方（下跌关系），与 [5.34, 5.98] 构成上涨 3.79→9.55。中枢组怎么分组都只能止于顶
    4.87（止于 3.79 就要拆开 [5.83, 6.68] 的前三段），上涨却从底 3.79 出发，中间那根 1 分钟走势只能是连接；分界点挪到
    4.87，上涨从顶出发，原来只在第一个中枢之前拆，还是这根连接。
    走势分解定理一（L17 第11段）不留零头。上涨的第一个中枢 [3.79, 4.00] 是上下上（L23 答疑25：向下的走势里的中枢），
    在 4.87 下方形成，震荡一直跌到整段的最低点 3.43（2024-08-28）才止：这一截是之前那段下跌的尾巴（与 Step 6 规则 3c
    对称）。在 3.43 拆开：4.87→3.43 含 [3.79, 4.00]，3.43→9.55 含 [5.34, 5.98]，都是走势，转折点就是真正的低点
    （2007-05-21 答疑4）。拆开趋势只在不拆就要留连接时才做（挑法里排在连接之后、挪动之前）。"""
    M, P, T, L2, P2 = one_level(*SEG_600410B, ranges=RANGES_600410B, groups=GROUPS_600410B)
    assert [(p.first, p.zd, p.zg) for p in P[1:5]] == [(4, 5.83, 6.68), (11, 4.65, 4.87), (15, 3.79, 4.0), (20, 5.34, 5.98)]
    assert [p.relation for p in P[2:5]] == [PivotRelation.EXPAND, PivotRelation.DOWN, PivotRelation.UP]
    up = T[3]
    assert up.kind is TrendKind.UP and (up.start_at, up.end_at) == (15, 24) and up.pivots == [P[3], P[4]]
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns[:7] == [8.6, 6.42, 6.79, 4.51, 4.87, 3.43, 9.55]
    assert [(m.start_at, m.end_at) for m in L2[4:6]] == [(14, 19), (19, 24)]
    assert [k for k, m in enumerate(L2) if m.sub] == [len(L2) - 1]           # 只剩当下还在走的最后一段
    assert check_units(M, P, L2) == 1


# 603052.SH（auto→tushare 1 分钟，start=ext：2024-02-06 的 11.40 起）30 分钟级别开头的 60 段次级别走势（1 分钟走势，页面上
# 2026-11-30 读出），段内极值不在端点上的给出区间；GROUPS：下一级同一个中枢组按中枢分出的组
SEG_603052C = (11.4, 17.01, 14.95, 19.63, 17.36, 20.32, 19.28, 21.99, 15.35, 17.44, 15.96, 18.44, 17.62, 19.31, 18.65,
               21.13, 20.02, 22.38, 19.17, 21.74, 19.39, 20.75, 19.03, 21.37, 19.98, 21.57, 19.18, 20.28, 17.89,
               19.32, 18.54, 21.95, 18.16, 24.54, 23.49, 31.94, 29.38, 31.13, 27.73, 29.59, 28.02, 35.64, 28.21,
               31.35, 27.1, 29.22, 27.41, 28.5, 27.59, 28.37, 25.78, 27.2, 25.76, 26.87, 22.88, 26.13, 24.91, 27.18,
               26.65, 28.37, 27.16)
RANGES_603052C = {1: (14.95, 17.24), 2: (14.95, 20.48), 3: (17.26, 19.63), 6: (18.57, 21.99), 7: (15.35, 22.39),
                  9: (15.66, 17.44), 11: (17.59, 18.44), 14: (18.65, 21.23), 15: (19.86, 21.13), 16: (19.93, 22.38),
                  20: (19.39, 21.02), 21: (19.03, 20.94), 23: (19.89, 21.38), 26: (19.18, 20.53), 33: (21.94, 27.52),
                  36: (28.91, 31.13), 41: (28.21, 36.53), 42: (28.21, 31.76), 46: (26.88, 28.5), 55: (24.82, 26.13),
                  57: (26.65, 27.45)}
GROUPS_603052C = ((0, 2), (2, 7), (8, 11), (13, 33), (33, 35), (35, 50), (50, 56), (56, 60))
ENTER = ChanConfig(pivot_enter_first=True)      # 划分起点是选定的转折点：起点出发的第一段是进入段（start_at 给定时自动）


def test_enter_first_removes_link_603052():
    """起点出发的第一段是进入段（2026-11-30，用户在 603052.SH 30 分钟级别上指出连接 18.44→17.62，又指出"第一个中枢没有
    连接段，是以中枢开始的"）。旧做法 5 分钟的第一个中枢 [14.95, 17.01] 就是从起点 11.40 起的上下上三段，紧接着
    [19.28, 20.32] 与它扩张，两个不能同在一组（L43 第11段），分组只能 11.40→20.32、20.32→15.35，其后奇偶对不上，留下
    连接 18.44→17.62。L23 答疑25：向上的走势里中枢一定是下-上-下，还要加上前面低部回拉的第一段。起点那段当进入段：
    m1–m3 不重叠（m3 低点 17.26 比 m1 高点 17.24 高 0.02），第一个中枢是 m3 起的下上下 [19.28, 19.63]，m7 跌到 15.35
    离开、m8 17.44 第三类卖点；两个中枢变成一个，分组 11.40→21.99→17.62→22.38，连接没有了。上一级（30 分钟）的第一个
    中枢也从第二段起：[19.03, 22.38]，下上下。
    不从选定的转折点开始时（从第一根K线开始的数据），2026-11-30 起没有离开段的中枢之后第五段是进入段：[15.96, 17.44] 的
    第三段 15.96↑18.44 冲出、18.44↓17.62 不回，17.62↑19.31 顺着冲出的方向，上下上 [18.65, 19.31] 不再是中枢，连接
    18.44→17.62 也没有了（只剩当下还在走的最后一段）。"""
    M, P, T, L2, P2 = one_level(*SEG_603052C, ranges=RANGES_603052C, groups=GROUPS_603052C)
    assert [(p.first, p.zd, p.zg) for p in P[:3]] == [(0, 14.95, 17.01), (4, 19.28, 20.32), (8, 15.96, 17.44)]
    assert P[2].back == 11 and not P[2].has_leave and P[3].first == 17
    assert [k for k, m in enumerate(L2) if m.sub] == [len(L2) - 1]
    M, P, T, L2, P2 = one_level(*SEG_603052C, ranges=RANGES_603052C, groups=GROUPS_603052C, config=ENTER)
    assert [(p.first, p.zd, p.zg, p.kind) for p in P[:2]] == [(3, 19.28, 19.63, '下上下'), (8, 15.96, 17.44, '上下上')]
    assert [(m.start_at, m.end_at) for m in L2[:3]] == [(0, 7), (7, 12), (12, 17)]
    turns = [L2[0].start.price] + [m.end.price for m in L2]
    assert turns[:6] == [11.4, 21.99, 17.62, 22.38, 19.03, 21.57]
    assert [k for k, m in enumerate(L2) if m.sub] == [len(L2) - 1]            # 只剩当下还在走的最后一段
    assert [(p.first, p.zd, p.zg, p.kind) for p in P2[:1]] == [(1, 19.03, 22.38, '下上下')]
    assert check_units(M, P, L2) == 1


# 600715.SH（tushare 1 分钟，start=ext：0.90 起）开头的 60 段线段（页面上 2026-11-28 读出）
SEG_600715C = (0.9, 1.76, 1.38, 2.45, 1.99, 2.41, 2.01, 2.61, 2.4, 2.81, 2.32, 2.71, 2.55, 2.68, 1.85, 2.12, 1.34,
               1.68, 1.41, 1.57, 1.32, 1.5, 1.2, 1.32, 1.27, 1.36, 1.18, 1.25, 1.21, 1.3, 1.21, 1.38, 1.27, 1.35, 1.3,
               1.63, 1.51, 1.64, 1.44, 1.51, 1.47, 1.57, 1.53, 1.71, 1.57, 1.75, 1.57, 1.87, 1.51, 1.76, 1.65, 1.81,
               1.68, 2.06, 1.94, 2.04, 1.88, 2.24, 1.94, 2.13, 1.87)
RANGES_600715C = {12: (2.55, 2.81), 14: (1.85, 2.18), 16: (1.32, 1.68), 21: (1.2, 1.53), 23: (1.26, 1.32),
                  27: (1.2, 1.25), 32: (1.27, 1.36), 39: (1.44, 1.51), 51: (1.65, 1.81), 54: (1.94, 2.05)}


def test_enter_rally_in_first_group_600715():
    """起点那一组的进入段可以是几段（2026-11-30）。从 0.90 起的三根线段 0.90→1.76→1.38→2.45 有重叠，却是上下上，不是
    中枢（L23 答疑25 低部回拉的第一段）；第一个 1 分钟中枢 [2.01, 2.41] 从 2.45 起（下上下），延伸、离开到真正的高点 2.81，
    一共 9 段：进入段当一段算，组长上限随之放宽。按 7 段为限只能截在 2.61，2.81 藏进下一段，还要多一段连接 2.32→2.71。
    旧做法（不从选定的转折点开始）：第一个中枢是从起点起的 [1.38, 1.76]（上下上）。它没有离开段（第三段 1.38↑2.45
    自己越出、2.45↓1.99 不回来），2026-11-30 起第四、五段是连接，下一个中枢从第六段找：[2.40, 2.41]（2.41↓2.01↑2.61↓2.40），
    原来从第五段找是 [2.01, 2.41]。连接 1.85→2.12 没有了，代价是 1.99、2.81 藏进 2.45→2.40、2.40→2.71 两段（从选定的
    转折点开始时没有这个问题，见下）。
    从选定的转折点开始时，连接 1.85→2.12 同样没有了：[2.55, 2.68] 没有离开段（第三段 2.68↓1.85 越出、1.85↑2.12 不回来），
    第四、五段是连接，下一个中枢从 1.34 起（[1.41, 1.57]，原来从 2.12 起），2.81→1.34 一段到底。"""
    M, P, T, L2, P2 = one_level(*SEG_600715C, ranges=RANGES_600715C)
    assert [(p.first, p.zd, p.zg) for p in P[:2]] == [(0, 1.38, 1.76), (5, 2.4, 2.41)]
    assert not P[0].has_leave and P[0].back == 3
    assert [(m.start_at, m.end_at) for m in L2[:5]] == [(0, 3), (3, 8), (8, 11), (11, 16), (16, 19)]
    assert [k for k, m in enumerate(L2) if m.sub] == [len(L2) - 1]            # 只剩当下还在走的最后一段
    assert (P2[0].first, P2[0].zd, P2[0].zg) == (0, 2.32, 2.45)
    M, P, T, L2, P2 = one_level(*SEG_600715C, ranges=RANGES_600715C, config=ENTER)
    assert [(p.first, p.zd, p.zg, p.kind) for p in P[:1]] == [(3, 2.01, 2.41, '下上下')]
    assert [(m.start_at, m.end_at, m.start.price, m.end.price) for m in L2[:3]] == \
        [(0, 9, 0.9, 2.81), (9, 16, 2.81, 1.34), (16, 19, 1.34, 1.57)]
    assert (P[1].zd, P[1].zg, P[1].has_leave, P[1].back, P[2].first) == (2.55, 2.68, False, 14, 16)
    assert [k for k, m in enumerate(L2) if m.sub] == [len(L2) - 1]            # 只剩当下还在走的最后一段
    assert (P2[0].first, P2[0].zd, P2[0].zg, P2[0].kind) == (1, 1.34, 1.57, '下上下')
    assert check_units(M, P, L2) == 1


def test_extreme_start_L78_8():
    """划分的起点（data.start.extreme_start，2026-11-28；L78 第8段：一般从近期的最高或最低点开始，要分析清楚一波行情就从
    它的起点开始）：数据前段的最高点、最低点里，此后一直没被越过的那个（都没被越过取先出现的，都被越过取更久才被越过的）。"""
    hi = [20, 19, 18, 15, 12, 10, 13, 16, 19, 22, 25, 28, 30, 27, 26, 29, 33, 35, 32, 36]
    lo = [h - 1 for h in hi]
    sp = extreme_start((hi, lo), head=0.5)                  # 先跌后涨：前段的最低点 9 此后不再被跌破
    assert (sp.index, sp.kind, sp.price, sp.broken, sp.held) == (5, 'bottom', 9.0, False, 15)
    assert sp.other == (9, 22.0, 1, True)                   # 最高点 22 下一根就被越过
    sp = extreme_start((hi, lo), head=0.25)                 # 前段到 12 为止，跌势还没完：最低点 11 下一根就被跌破
    assert (sp.index, sp.kind, sp.held, sp.broken) == (0, 'top', 9, True)   # 两个都被越过：取更久才被越过的
    sp = extreme_start((hi[:12], lo[:12]), head=0.5)        # 最高点 20 过 9 根才被越过，最低点 9 到末尾 7 根都没被跌破
    assert (sp.index, sp.kind, sp.held, sp.broken, sp.other[2]) == (5, 'bottom', 7, False, 9)   # 没被越过的优先
    hi = list(range(40, 20, -1))                            # 一路下跌：起点留在开头的最高点
    sp = extreme_start((hi, [h - 1 for h in hi]))
    assert (sp.index, sp.kind, sp.broken) == (0, 'top', False)
    hi = [12, 20, 14, 11, 13, 15, 16, 14, 13, 15]           # 最高、最低都没被越过：取先出现的
    sp = extreme_start((hi, [h - 1 for h in hi]), head=0.5)
    assert (sp.index, sp.kind, sp.broken, sp.other[0], sp.other[3]) == (1, 'top', False, 3, False)
    assert extreme_start(([1, 2], [0, 1])) is None


def test_date_start_L78_8():
    """划分的起点按开始日期固定（data.start.date_start，2026-12-01；L78 第8段：要分析一波行情，就从这波行情的起点开始，
    作者举的也是具体某天的点位）：那天的最高点、最低点里，取此前更久没出现过的那个——那天是新低就从最低点、新高就从
    最高点开始；只看这天和它之前的K线，换结束日期不变。那天不是交易日用其后的第一个交易日。"""
    rows = [('2025-03-03 09:31', 20), ('2025-03-03 10:00', 19), ('2025-03-03 14:00', 21),
            ('2025-03-04 09:31', 18), ('2025-03-04 10:00', 15), ('2025-03-04 14:00', 17),
            ('2025-03-05 09:31', 22), ('2025-03-05 10:00', 25), ('2025-03-05 14:00', 23),
            ('2025-03-10 09:31', 24), ('2025-03-10 10:00', 20), ('2025-03-10 14:00', 26)]
    df = pd.DataFrame({'time': pd.to_datetime([t for t, _ in rows]), 'high': [p + 0.5 for _, p in rows],
                       'low': [p - 0.5 for _, p in rows]})
    sp = date_start(df, '20250304')                                  # 15 是数据以来的新低；当天最高 18.5 前面就有更高的
    assert (sp.index, sp.kind, sp.price, sp.day, sp.since, sp.other_since) == (4, 'bottom', 14.5, '2025-03-04', 4, 0)
    assert (sp.held, sp.broken) == (8, False) and '开始日期 2025-03-04 那天的最低点' in sp.describe(df['time'])
    sp2 = date_start(df.iloc[:6], '2025-03-04')                      # 换结束日期（数据少几天）：同一根（held 只是说明）
    assert (sp2.index, sp2.kind, sp2.price) == (sp.index, sp.kind, sp.price)
    sp = date_start(df, '2025-03-05')                                # 25 是新高
    assert (sp.index, sp.kind, sp.price) == (7, 'top', 25.5)
    sp = date_start(df, '20250308')                                  # 周六：用其后的第一个交易日 2025-03-10
    assert (sp.index, sp.kind, sp.day, sp.asked) == (11, 'top', '2025-03-10', '2025-03-08')
    assert '2025-03-08 不是交易日' in sp.describe(df['time'])
    assert day_range(df, '20250304') == (3, 6) and day_range(df, '20250311') is None
    assert date_start(df, '20250311') is None and date_start(df, 'x') is None
    assert lookback_start(df, '20250305', days=1) == 3 and lookback_start(df, '20250310', days=2) == 3   # 留几个交易日，从那天第一根起
    assert lookback_start(df, '20250304', days=5) == 0 and lookback_start(df, '20250311') is None


def test_start_at_rolling_window_300308():
    """数据窗口往后挪 5 个交易日（起点晚 1200 根、终点相同）：从显著的高低点开始划分，两次挑中同一个最低点，各级的次级别
    走势一模一样；从第一根开始划分时，1 分钟走势有 6 段不同，5 分钟走势连最后几段都变了（docs 第 4.5 节）。
    2026-11-30：5 分钟走势 39 段→35 段（没有离开段的中枢之后从第六段找）；30 分钟走势 3 段→1 段——5 分钟级别最后的
    448.00 是转折点，从它起的三段与后一个扩张的中枢合成一个（L99 第5段），67.20→457.01 是一段还在走的上涨，原来的
    356.58→344.00 把 448.00 藏在里面。"""
    code = '300308.SZ'
    if local_data_path(code) is None:
        skip('没有 %s 的数据' % code)
    df = normalize_frame(LocalCsvSource().get_bars(code, '1min'))
    out = []
    for off in (0, 1200):
        d = df.iloc[off:36000].reset_index(drop=True)
        sp = extreme_start(d)
        ra = RecursiveAnalyzer.from_dataframe(d, depth=3, config=ChanConfig(start_at=sp.index), symbol=code)
        assert ra.analyzer.strokes[0].start.raw_index == sp.index
        out.append((sp.index + off, sp.kind, [[(m.start.raw_index + off, m.start.price, m.end.raw_index + off,
                                                m.end.price, m.status) for m in ra[f].segments] for f in ra.freqs]))
    assert out[0][:2] == out[1][:2] == (8289, 'bottom')
    assert out[0][2] == out[1][2] and [len(x) for x in out[0][2]] == [175, 35, 1]
    assert [(x[1], x[3], x[4]) for x in out[0][2][2]] == [(67.2, 457.01, 'open')]


def test_first_unit_at_data_start_inverted():
    """数据开头的第一段走势类型（数据从半截开始，起点不一定是它方向上的极值）拆不出不倒挂的段时，上一级从它之后开始。
    300308.SZ 30 分钟级别开头的 21 段走势（段内极值与端点相差很大）：第一段盘整 75.91→451.80 首尾都是底，中枢
    [436.96, 448] 的前三段 356.58↓344↑538↓451.80 从顶出发、终于更高的底，怎么拆都倒挂；原来拆成"连接 75.91→356.58 +
    走势 356.58→451.80"，日线级别一开头就是上升接上升。
    2026-11-30 起这个中枢没有离开段（第三段 538↓451.80 终于区间外、451.80↑613 不回来），第四、五段是连接，下一个中枢
    从第六段 570.28 起（[572.01, 645]，上下上），与它不再扩张：整个是一段上涨 75.91→949.73，没有倒挂的第一段了。这个
    情形用旧做法（pivot_link=False，下一个中枢从 451.80 起、与它扩张）照样构造出来。"""
    pr = (114.83, 75.91, 356.58, 344.0, 538.0, 451.8, 613.0, 570.28, 600.0, 572.01, 658.58, 525.01, 878.98, 870.0,
          1144.78, 1126.9, 1315.57, 835.0, 949.73, 814.06, 904.79, 730.0)
    rg = {0: (67.2, 114.83), 2: (341.6, 448.0), 3: (337.0, 538.0), 4: (436.96, 538.0), 6: (545.01, 627.11),
          7: (558.85, 658.8), 8: (567.01, 645.0), 10: (506.0, 658.58), 12: (816.23, 919.99), 14: (1085.56, 1320.0),
          15: (1093.0, 1416.88), 16: (793.03, 1315.57), 17: (835.0, 1014.87), 19: (804.02, 974.99)}
    M = moves_of(*pr, ranges=rg, subs=(20,), confirmed=6)
    P = find_pivots(M, None, 'move', '30分钟')
    T = TrendTypeBuilder().process(M, P)
    assert [(t.kind, t.start_at, t.end_at) for t in T] == [(TrendKind.UP, 1, 18)]
    assert [(p.first, p.zd, p.zg, p.relation) for p in P[:2]] == [(2, 436.96, 448.0, None), (7, 572.01, 645.0, PivotRelation.UP)]
    assert not P[0].has_leave and P[0].back == 5
    assert pieces(M, T) == [(1, 18, 'move'), (18, 21, 'link')]
    assert check_units(M, P, build_level_moves(M, T, '日线')) == 1
    cfg = ChanConfig(pivot_link=False)
    P = find_pivots(M, cfg, 'move', '30分钟')
    T = TrendTypeBuilder(cfg).process(M, P)
    assert [(t.kind, t.start_at, t.end_at) for t in T][0] == (TrendKind.RANGE, 1, 5)
    assert P[0].first == 2 and (P[0].zd, P[0].zg) == (436.96, 448.0) and M[4].end.price > M[2].start.price
    assert P[1].first == 5 and P[1].relation is PivotRelation.EXPAND
    assert pieces(M, T)[0] == (5, 14, 'move')                                  # 上一级从 451.80 开始
    L = build_level_moves(M, T, '日线')
    assert check_units(M, P, L) == 1


def test_tail_after_last_trend_type():
    """最后一段走势类型之后的线段：到与它的终点反向的极值为止（当下的那段走势跟到当下的极值），没有中枢是连接。
    下跌 20→11 之后 11↑12.5↓11.5↑12.2：到 12.5 为止（这一截的最高点），其后的还在走、不算进任何一段。"""
    M, P, T, L2, P2 = one_level(20, 16, 18, 17, 19, 15, 16.5, 12, 14, 13, 15, 11, 12.5, 11.5, 12.2)
    assert [(t.kind, t.start_at, t.end_at) for t in T] == [(TrendKind.DOWN, 0, 11)]
    assert pieces(M, T) == [(0, 11, 'move'), (11, 12, 'link')]
    assert ends(L2) == [(20, 11, 'e'), (11, 12.5, 'o')]
    assert level_pieces(M, []) == []
    # 最后一个是中枢组（L54 的两个扩张的中枢）：震荡越过了 Step 6 的终点 g5，分组到震荡结束（d7），其后 d7→g7 还在走，是连接
    pr = (18.5, 17.0, 18.0, 16.0, 17.0, 15.0, 16.5, 14.0, 16.0, 14.5, 16.3, 14.2, 15.5, 13.0, 15.2)
    M, P, T, L2, P2 = one_level(*pr)
    assert T[-1].end_at == 10 and len(M) == 14                                         # Step 6 的最后一段止于 g5
    assert pieces(M, T)[-2:] == [(10, 13, 'move'), (13, 14, 'link')]
    assert ends(L2)[-2:] == [(16.3, 13.0, 'e'), (13.0, 15.2, 'o')]


# 001388.SZ 1 分钟图上的 41 段线段（2026-07-09 起，K线序号 58579…71125），段内极值不在端点上的给出区间
SEG_001388 = (18.84, 16.72, 19.39, 18.89, 26.75, 24.0, 26.72, 20.48, 22.17, 20.85, 21.3, 19.2, 20.1, 19.68, 24.6, 22.24,
              25.29, 21.9, 22.29, 21.97, 23.35, 22.2, 22.5, 21.14, 21.89, 20.72, 21.36, 20.58, 21.63, 21.02, 21.55, 21.18,
              22.22, 21.78, 22.26, 21.4, 22.35, 20.85, 21.4, 21.14, 23.28, 20.5)
RANGES_001388 = {6: (20.27, 26.72), 18: (21.97, 22.49), 28: (20.91, 21.63), 31: (21.09, 22.22), 35: (21.4, 22.52),
                 38: (21.12, 21.4)}


def test_link_on_real_segments_001388():
    """同一组 41 段线段，两个中枢之间必须有连接（L54 第11段，默认）：26.75 顶上的中枢 [24, 26.72] 第三段自己就越出
    区间、下一段 20.48→22.17 不回来——没有离开段，这一段是连接，再下一段 22.17→20.85 顺着越出的方向走，是进入段
    （L23 答疑25，2026-11-30）；从第六段找：20.85↑21.30↓19.20↑20.10 不重叠，21.30→19.20 也是进入段，下一个中枢从 19.20
    起（[19.68, 20.10]，下跌里的上下上）。它同样没有离开段（19.68↑24.60 越出、24.60↓22.24 不回来，22.24↑25.29 是进入段），
    再下一个中枢从 25.29 起（[21.97, 22.29]）——原来从左到右找到的是 [22.24, 24.60]（24.60 起），要按结合律改从 25.29
    起算，现在直接就从 25.29 起，pivot_assoc=False 也一样。每两个中枢之间至少隔着一段，不共用任何一段。"""
    M = moves_of(*SEG_001388, ranges=RANGES_001388)
    P = find_pivots(M)
    assert [(p.first, p.stop, p.zd, p.zg) for p in P[:3]] == [(4, 7, 24.0, 26.72), (11, 14, 19.68, 20.1),
                                                              (16, 23, 21.97, 22.29)]
    assert [(p.has_leave, p.back) for p in P[:2]] == [(False, 7), (False, 14)]
    assert [(p.first, p.stop, p.zd, p.zg) for p in find_pivots(M, ChanConfig(pivot_assoc=False))] == \
        [(p.first, p.stop, p.zd, p.zg) for p in P]
    for a, b in zip(P, P[1:]):
        assert b.first >= a.stop                                   # 不共用任何一段
        assert b.first >= a.back + (0 if a.has_leave else 2)       # 中间至少隔着连接：离开段，或第四、五段
    old = find_pivots(M, ChanConfig(pivot_link=False))            # 旧做法：两处没有连接
    assert [(b.first, a.stop, a.has_leave) for a, b in zip(old, old[1:])
            if b.first < a.stop or (not a.has_leave and b.first == a.back)] == [(7, 7, False), (10, 11, True)]


def test_units_keep_pivots_001388():
    """001388.SZ 同一组线段：每段 1 分钟走势都至少含一个 1 分钟中枢、不含更大的，每个 1 分钟中枢都在某一段里成立（先保证
    中枢的确立，L99 第6段）。下跌从最高点 25.29 开始：2026-11-30 起 [19.68, 20.10] 之后的 24.60↓22.24↑25.29 是连接
    （第四段、进入段），下一个中枢直接从 25.29 起找（25.29↓21.90↑22.29↓21.97，[21.97, 22.29]），pivot_assoc=False 也一样。
    原来从 24.60 起找到 [22.24, 24.60]（24.60↓22.24↑25.29↓21.90，最高点 25.29 在里面，不能在那里分界），要按结合律改从
    25.29 起算（L99 第5–6段）；旧做法（pivot_link=False）照旧如此。
    前两个盘整（[24.00, 26.72]、[19.68, 20.10]）扩张，是一个中枢组，整个按中枢分组（2026-11-25）：16.72↑26.72↓19.20↑25.29。
    原来在 22.17 分界，最高的 26.75 藏在第一段里；[24.00, 26.72] 的前三段 26.75↓24↑26.72↓20.48 跨在 26.72 两边，同一个
    区间也由 18.89↑26.75↓24↑26.72 构成（结合律），整个在第一段里，所以中枢照样成立。最后两个盘整（[21.78, 22.22]、
    [21.14, 21.40]）也扩张：20.58↑22.26↓20.85↑23.28，其后 23.28↓20.50 还在走，是连接。"""
    M = moves_of(*SEG_001388, ranges=RANGES_001388)
    for cfg, found, shift in ((None, 16, 0), (ChanConfig(pivot_assoc=False), 16, 0), (ChanConfig(pivot_link=False), 14, 2)):
        P = find_pivots(M, cfg)
        T = TrendTypeBuilder(cfg).process(M, P)
        L = build_level_moves(M, T, '5分钟')
        assert check_units(M, P, L) == 1 and L[-1].sub and L[-1].is_open
        turns = [L[0].start.price] + [m.end.price for m in L]
        assert turns == [16.72, 26.72, 19.2, 25.29, 20.58, 22.26, 20.85, 23.28, 20.5]
        p = [q for q in P if q.zd == 21.97][0]
        assert p.found_move is M[found] and (p.first, p.shift) == (16, shift)


# ============================================================================ 递归与当下性
def _feed(df, depth=3, **kw):
    ra = RecursiveAnalyzer(ChanConfig(**kw), depth=depth)
    seen = {}
    for up in ra.iter_feed(df):
        for lv in ra.upper:
            for m in lv.segments:
                if m.is_confirmed:
                    key = (lv.label, m.index)
                    sig = (m.start_at, m.end_at, m.start.price, m.end.price, m.high, m.low)
                    assert seen.setdefault(key, sig) == sig, '已确认的次级别走势变了：%s' % (key,)
    return ra


def test_incremental_equals_batch_and_confirmed_never_change():
    """增量 = 批量：每一级的次级别走势、中枢、走势类型与对最终结果从头计算的完全相同；已确认的次级别走势逐根不变；
    每次都从已确认的各段之后接着算（LevelMoveBuilder），逐次与从头算核对（verify）。2026-11-30 起 seed=7 的上一级
    一段都没确认（没有离开段的中枢之后从第六段找），换成 seed=10。"""
    df = minute_frame(150, seed=10)
    LevelMoveBuilder.verify = True
    try:
        ra = _feed(df, depth=4)
    finally:
        LevelMoveBuilder.verify = False
    assert ra['5分钟'].pivots, '随机数据应当递归出 5 分钟中枢'
    assert any(lv.move_builder._k0 for lv in ra.upper)                 # 确实有已确认、不再重算的段
    for lv in ra.upper:
        lower = lv.lower
        M = build_level_moves(lower.segments, lower.trend_types, lv.label)
        assert [(m.start_at, m.end_at, m.status, m.high, m.low, m.split) for m in M] == \
               [(m.start_at, m.end_at, m.status, m.high, m.low, m.split) for m in lv.segments]
        P = find_pivots(M, None, 'move', lv.label)
        assert [(p.first, p.stop, p.zd, p.zg) for p in P] == [(p.first, p.stop, p.zd, p.zg) for p in lv.pivots]
        T = find_trend_types(M, P, None, lv.label)
        assert [(t.kind, t.start_at, t.end_at) for t in T] == [(t.kind, t.start_at, t.end_at) for t in lv.trend_types]
        assert lv.move_builder.counts['violations'] == 0 and lv.move_builder.counts['resume_mismatch'] == 0
        assert lv.pivot_detector.counts['violations'] == 0 and lv.trend_builder.counts['violations'] == 0


def test_prefix_consistency():
    """前缀一致：只喂前 n 根得到的结果，与喂完全部时第 n 根那一刻的结果相同（没有未来函数）。"""
    df = minute_frame(80, seed=3)
    n = len(df) * 2 // 3
    a = RecursiveAnalyzer(depth=3).feed_dataframe(df.iloc[:n])
    b = RecursiveAnalyzer(depth=3)
    snap = None
    for up in b.iter_feed(df):
        if up.at == n - 1:
            snap = [[(m.start_at, m.end_at, m.status) for m in b[lv].segments] for lv in b.freqs[1:]]
    assert snap == [[(m.start_at, m.end_at, m.status) for m in a[lv].segments] for lv in a.freqs[1:]]


def test_incremental_and_prefix_with_enter_first():
    """起点出发的第一段是进入段（pivot_enter_first）时同样：增量 = 批量、已确认的次级别走势逐根不变、前缀一致。"""
    df = minute_frame(150, seed=7)
    LevelMoveBuilder.verify = True
    try:
        ra = _feed(df, depth=4, pivot_enter_first=True)
    finally:
        LevelMoveBuilder.verify = False
    cfg = ra.config
    for lv in ra.upper:
        lower = lv.lower
        M = build_level_moves(lower.segments, lower.trend_types, lv.label, cfg)
        assert [(m.start_at, m.end_at, m.status, m.split, m.sub) for m in M] == \
               [(m.start_at, m.end_at, m.status, m.split, m.sub) for m in lv.segments]
        P = find_pivots(M, cfg, 'move', lv.label)
        assert [(p.first, p.stop, p.zd, p.zg) for p in P] == [(p.first, p.stop, p.zd, p.zg) for p in lv.pivots]
        assert all(p.first >= 1 for p in lv.pivots)
        assert lv.move_builder.counts['violations'] == 0 and lv.move_builder.counts['resume_mismatch'] == 0
        assert lv.pivot_detector.counts['violations'] == 0 and lv.trend_builder.counts['violations'] == 0
    df = minute_frame(80, seed=3)
    n = len(df) * 2 // 3
    a = RecursiveAnalyzer(ENTER, depth=3).feed_dataframe(df.iloc[:n])
    b = RecursiveAnalyzer(ENTER, depth=3)
    snap = None
    for up in b.iter_feed(df):
        if up.at == n - 1:
            snap = [[(m.start_at, m.end_at, m.status) for m in b[lv].segments] for lv in b.freqs[1:]]
    assert snap == [[(m.start_at, m.end_at, m.status) for m in a[lv].segments] for lv in a.freqs[1:]]


def test_L35_each_level_from_three_lower_trend_types():
    """L35 第4段：三个最低级别走势类型的重叠形成高一级的中枢，逐级上推。上一级的次级别走势一上一下首尾相接，每一段是
    下一级的一个走势类型（或中枢组按中枢分出的一组）、或者次级别以下的连接，区间就是这些下一级走势的区间。"""
    df = minute_frame(150, seed=11)
    ra = RecursiveAnalyzer(depth=4).feed_dataframe(df)
    for lv in ra.upper:
        M, low = lv.segments, lv.lower.segments
        for a, b in zip(M, M[1:]):
            assert a.end is b.start and a.end_at == b.start_at and a.direction is not b.direction
        assert all(not m.is_open for m in M[:-1]) and (not M or M[-1].is_open)
        check_units(low, lv.lower.pivots, M)
        for m in M:
            seg = low[m.start_at:m.end_at]
            assert m.high == max(x.high for x in seg) and m.low == min(x.low for x in seg)
            assert m.units and all(u.level == lv.lower.pivot_detector.level for u in m.units)
        for p in lv.pivots:
            a, b, c = M[p.first:p.first + 3]
            assert (p.zd, p.zg) == (max(a.low, b.low, c.low), min(a.high, b.high, c.high))
            assert not c.is_open
    assert [lv.label for lv in ra.upper] == ['5分钟', '30分钟', '日线']


def test_level_view_interface_and_macd_L63_6():
    """级别视图的接口与 ChanAnalyzer 相同（segments 是次级别走势、strokes 是再下一级）；各级比较力度用对应周期的 MACD
    （L63 第6段），第 1 级也看自己周期的（2026-11-01）；序号都是 1 分钟K线的序号。"""
    df = minute_frame(40, seed=5)
    ra = RecursiveAnalyzer(depth=3).feed_dataframe(df)
    assert ra.freqs == ('1分钟', '5分钟', '30分钟') and ra.base == '1分钟'
    assert ra['5min'] is ra['5分钟'] and '30min' in ra and ra.sub_level('30分钟') == '5分钟'
    assert ra['1分钟'] is ra.analyzer and ra.analyzer.div_macd is ra.analyzer.macd
    l2 = ra['5分钟']
    assert l2.strokes is ra.analyzer.segments and l2.raw_bars is ra.raw_bars
    assert l2.div_macd.period == '5min' and ra['30分钟'].div_macd.period == '30min'
    assert l2.div_macd.groups == (len(df) + 4) // 5 or abs(l2.div_macd.groups - len(df) / 5.0) < 60
    assert ra.bar_span('5分钟', 123) == (123, 123) and ra.base_index('30分钟', 7) == 7
    for nm in ('segments', 'pivots', 'trend_types', 'divergences', 'bsps', 'live_bsps', 'pivot_groups'):
        assert isinstance(getattr(l2, nm), list), nm
    s = ra.summary()
    assert s['levels'] == list(ra.freqs) and '5分钟' in s and 'RecursiveAnalyzer' in repr(ra)
    try:
        ra['周线']
        assert False
    except KeyError:
        pass


def test_events():
    df = minute_frame(60, seed=9)
    ra = RecursiveAnalyzer(depth=3)
    got = {'bar': 0, 'segment': 0}
    ra.on('bar', lambda a, up: got.__setitem__('bar', got['bar'] + 1))
    ra['5分钟'].on('segment', lambda lv, ev: got.__setitem__('segment', got['segment'] + 1))
    ra.feed_dataframe(df)
    assert got['bar'] == len(df) and got['segment'] > 0
    try:
        ra.on('nope', print)
        assert False
    except ValueError:
        pass


# ============================================================================ 真实数据
def _real(code='300308.SZ', depth=4):
    if local_data_path(code) is None:
        skip('没有 %s 的数据' % code)
    df = LocalCsvSource().get_bars(code, '1min')
    return RecursiveAnalyzer.from_dataframe(df, depth=depth, symbol=code)


def test_real_data_recursion():
    """300308.SZ 一年多的 1 分钟数据：递归到 30 分钟级别；5 分钟中枢里有中枢组分出来的组；没有违规；每一级的每一段
    都合格（至少一个本级别中枢、不含更大的、不切开中枢、连接没有中枢、一上一下）；连接只占少数。"""
    ra = _real()
    assert len(ra['5分钟'].pivots) >= 10 and len(ra['30分钟'].pivots) >= 1
    assert '30分钟' in ra.reached() and ra.top() in ('30分钟', '日线')
    assert any(m.split for m in ra['5分钟'].segments)
    for lv in ra.upper:
        assert lv.move_builder.counts['violations'] == 0 and lv.trend_builder.counts['violations'] == 0
        M = lv.segments
        links = check_units(lv.lower.segments, lv.lower.pivots, M)
        assert links * 10 <= len(M) + 10, (lv.label, links, len(M))
        st = [m.status for m in M]
        assert st == sorted(st, key=lambda s: {'confirmed': 0, 'ended': 1, 'open': 2}[s])
    txt = ra.describe_now()
    assert '5分钟' in txt and '30分钟' in txt


def test_nest_and_chain_real_data_L27_5():
    """区间套（L27 第5段）：当下从最高一级的离开往下，各级 c 的终点是同一个极值（同一根 1 分钟K线、同一价格）；
    事后的点链：每一级的背驰点往下逐级同一个极值上的背驰点。"""
    ra = _real()
    ns = ra.nest()
    if ns.nodes:                                   # 数据末尾最高一级不一定正好有一次离开（随划分而变），有才核对
        assert ns.nodes[0].level == ra.top()
    recs = [nd for nd in ns.nodes if nd.record is not None]
    for a, b in zip(recs, recs[1:]):
        assert a.record.c.end.raw_index == b.record.c.end.raw_index and a.record.c.end.price == b.record.c.end.price
    n = 0
    for p in ra['5分钟'].bsps:
        if p.kind.cls in (0, 1) and p.was_ended:
            ch = ra.chain('5分钟', p)
            assert ch[0].point is p
            for x, y in zip(ch, ch[1:]):
                assert x.point.price == y.point.price and x.extreme == y.extreme
            n += len(ch) > 1
    assert n >= 1


# ============================================================================ 回放页面
def test_replay_tab_data():
    """回放页 Step 9（viz/rec_player.py）：另起一个 RecursiveAnalyzer 逐根重放，按尾部变化还原的各级次级别走势、中枢与重放到那一刻
    直接算的相同；没有未来函数；动作、说明、原文出处齐全；同一遍带上 5 分钟级别的同级别分解（Step 11）；模板里是递归的那一页。"""
    import json
    from chanlun_oop.viz.ml_player import LevelSnapshot
    from chanlun_oop.viz.player import QUOTES, template_html
    from chanlun_oop.viz.rec_player import ACTION_LABEL, RecursiveReplay
    df = minute_frame(120, seed=11)
    rep = RecursiveReplay(df, depth=3, symbol='RND')
    data = rep.build()
    json.dumps(data, ensure_ascii=False)
    rc = data['rc']
    m, S = rc['meta'], rc['steps']
    assert m['levels'] == ['1分钟', '5分钟', '30分钟'] and S[0]['a'] == 'start' and 0 <= m['start_step'] < len(S)
    assert len(rc['macd']) == 3 and rc['macd'][0] is None and rc['macd'][1]
    assert all(r[3] - r[0] < m['fine'] for r in rc['bars'])
    by_i = {e['i']: e for e in S}
    assert len(by_i) == len(S)
    ra = RecursiveAnalyzer(depth=3)
    snap = LevelSnapshot(ra, ra.freqs, [0, 0, 0])
    rows = {'mv': [[], [], []], 'pv': [[], [], []]}
    for up in ra.iter_feed(df):
        e = by_i.get(up.at)
        if e is None:
            continue
        for li in range(3):
            an = ra[ra.freqs[li]]
            mv = [[x.start.raw_index, x.start.price, x.end.raw_index, x.end.price,
                   {'open': 'o', 'ended': 'e', 'confirmed': 'c'}.get(x.status, None) or x.status.value[0],
                   int(getattr(x, 'split', False)), int(getattr(x, 'sub', False))] for x in an.segments]
            pv = [snap.pivot(li, p) + [int(p.upgraded)] for p in an.pivots]
            for key, now_rows in (('mv', mv), ('pv', pv)):
                d = e[key][li]
                if d is not None:
                    rows[key][li] = rows[key][li][:d[0]] + d[1]
                assert rows[key][li] == now_rows, (up.at, key, li)
            assert all(r[2] <= up.at for r in mv) and all(r[2] <= up.at for r in pv)      # 没有未来函数
        assert e['a'] in ACTION_LABEL and e['x'] and all(q in QUOTES for q in e['q']), e
    sl = data['sl']
    if sl is not None:
        assert sl['meta']['rc'] and sl['meta']['unit'] == '次级别走势' and sl['meta']['level'] == '5分钟'
        assert all(st['i'] <= len(df) - 1 for st in sl['steps'])
    html = template_html()
    assert 'id="tab-step9"' in html and 'function render9' in html and 'RC = DATA.rc' in html and 'MINOR9R' in html


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(globals()) else 1)
