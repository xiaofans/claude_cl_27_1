# -*- coding: utf-8 -*-
"""
Step 7 测试：背驰（L24、L25、L27、L29、L33、L37、L43、L61、L69）。

    · 比较哪两段：中枢的离开 c 对同向的进入 b（L61 第5段、L33 第7段）；两段要同向（L24 第5段）；
      B 的第一段与离开同向时 b 延长到它的终点（L23 答疑25）；
    · 趋势背驰的条件（L37 第3–5段）：趋势、c 含 B 的第三类买卖点、创新高；B 把黄白线拉回 0 轴附近（L24 第6段、L33 答疑19）；
      不满足就按盘整背驰比较；
    · 状态：还没创新高（L61 第6段）、背驰段（L27 第3段：一样弱是信号、两样都弱更标准；L24 答疑13）、
      不成立（L61 第5段）；
    · 结局：回到中枢（L24 第13段）、扩张（L29 第5段 只碰到 GG / 回到中枢 / 穿过）、延伸（L43 第6段）；
    · 区间套：c 里面的线段层、笔层（L61 第7段、L69 第7段）；
    · 当下性：只用当时的数据（前缀一致）、事件；真实数据；ChanAnalyzer 的配置。

构造用例沿用 Step 5、6 的 moves_of / seg_points：端点序号就当作原始K线序号，MACD 用 FakeMacd 直接给出每个端点的
DIF 和柱子，这样每条规则都能单独检查（真实 MACD 的度量在专题 1 的测试里）。
"""
from _helpers import Mv, seg_points, random_raws, local_data_path, run_module, skip
from chanlun_oop import ChanAnalyzer, ChanConfig
from chanlun_oop.core.divergence import (DivergenceTracker, DivKind, DivOutcome, DivState, Leg, assess_pivot,
                                         current_leave, entering_leg, nest)
from chanlun_oop.core.macd import Force
from chanlun_oop.core.pivot import PivotDetector
from chanlun_oop.core.trend import TrendTypeBuilder
from chanlun_oop.data import LocalCsvSource, Resampler


class FakeMacd:
    """按原始K线序号（这里就是端点序号）直接给出 DIF 与柱子的 MACD：只实现背驰要用的 force / extreme。"""
    label = 'FAKE'

    def __init__(self, dif, hist):
        self.dif, self.hist = list(dif), list(hist)

    def force(self, a, b, d):
        a, b = min(a, b), max(a, b)
        ks = range(a, b + 1)
        bi = max(ks, key=lambda k: self.dif[k] * d)
        pos = [max(self.hist[k] * d, 0.0) for k in ks]
        hi = max(ks, key=lambda k: self.hist[k] * d)
        return Force(d, a, b, self.dif[bi], bi, self.dif[bi], bi, sum(pos), max(pos), hi, sum(1 for v in pos if v > 0))

    def extreme(self, a, b, line='dif', direction=-1):
        ks = range(min(a, b), max(a, b) + 1)
        k = max(ks, key=lambda k: self.dif[k] * direction)
        return self.dif[k], k


def feed(prices, dif=None, hist=None, config=None):
    """逐段增量（与 Step 6 测试相同）：每一步新加一段（进行中），前一段改为已确认，依次更新中枢、走势类型、背驰。"""
    n = len(prices)
    macd = FakeMacd(dif if dif is not None else [0.0] * n, hist if hist is not None else [0.0] * n)
    pts = seg_points(*prices)
    det, tb, tr = PivotDetector(config), TrendTypeBuilder(config), DivergenceTracker(macd=macd, inner_macd=macd)
    M, evs = [], []
    for i in range(len(pts) - 1):
        if M:
            last = M[-1]
            M[-1] = Mv(last.index, last.start, last.end, 'confirmed')
        M.append(Mv(i, pts[i], pts[i + 1], 'open'))
        det.update(M, i)
        tb.update(M, det.pivots, i)
        evs.append(tr.update(M, [], det.pivots, tb.trend_types, i).event)
    return M, det, tb, tr, evs


# a+A+b+B+c：A = 10→20→15→19→16（区间 [15, 19]），b = 16→30，B = 30→25→29→26（区间 [26, 29]），
# c = 26→40→35→45：离开段 26→40、回试 40→35 不回 B（第三类买点）、再创新高 45，最后 45→42 进行中
TREND = (10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 35, 45, 42)
DIF = [0.0, 0.5, 0.2, 0.4, 0.3, 2.0, 0.1, 0.6, 0.2, 1.2, 0.8, 1.5, 1.0]
HIST = [0.0, 0.4, -0.2, 0.2, -0.1, 1.0, -0.5, 0.3, -0.3, 0.4, -0.2, 0.3, -0.3]
# b = 端点 4→5：DIF 最高 2.0、红柱面积 1.0、最长 1.0；c = 端点 8→11：1.5、0.7、0.4；B（端点 5→8）期间 DIF 最低 0.1


def leave_of(prices, dif=None, hist=None):
    return feed(prices, dif, hist)[3].leave


def with_(base, **kw):
    out = list(base)
    for k, v in kw.items():
        out[int(k[1:])] = v
    return out


# ============================================================================ 比较哪两段
def test_trend_divergence_L37():
    """L37 第3–5段：a+A+b+B+c 是上涨、c 包含 B 的第三类买点、c 创新高，黄白线和柱子面积都弱于 b——标准的趋势背驰；
    L24 第6段：B 把黄白线拉回 0 轴附近。"""
    lv = leave_of(TREND, DIF, HIST)
    cp = lv.comparison
    assert lv.pivot.index == 1 and lv.direction == 1
    assert (cp.b.first, cp.b.stop, cp.c.first, cp.c.stop) == (4, 5, 8, 11)
    assert cp.b.start.price == 16 and cp.b.end.price == 30 and cp.c.start.price == 26 and cp.c.end.price == 45
    assert cp.trend and cp.third and cp.zero_ok and cp.new_extreme and cp.before == 30
    assert cp.kind is DivKind.TREND and cp.state is DivState.CANDIDATE and cp.grade == 2
    assert cp.weaker == (True, True, True)
    assert 'L37' in cp.explain() and 'L27 第3段' in cp.explain()


def test_entering_leg_same_direction_L24_5():
    """L24 第5段："用MACD判断背驰，首先要有两段同向的趋势"。中枢从下方进入、向下离开：没有可比的进入段。"""
    lv = leave_of((10, 20, 15, 19, 16, 12, 14))
    assert lv.direction == -1 and lv.comparison is None
    assert '同向' in lv.reason and 'L24 第5段' in lv.reason


def test_oriented_entering_leg_L23():
    """L23 答疑25：向上的走势里中枢应是下上下的。30→25→35 三段没有重叠，Step 5 从逆势的 35→31 开始找（进入段不算，
    ChanConfig.pivot_skip_enter），B = 35→31→34→32 本来就是下上下，b 到 B 的起点 35 为止。"""
    prices = (10, 20, 15, 19, 16, 30, 25, 35, 31, 34, 32, 40, 38)
    M, det, tb, tr, _ = feed(prices)
    B = det.pivots[-1]
    assert B.first == 7 and int(B.direction) == -1
    b = entering_leg(M, det.pivots, len(det.pivots) - 1, 1)
    assert (b.first, b.stop, b.start.price, b.end.price) == (4, 7, 16, 35)


def test_no_trend_no_divergence_L37_3():
    """L37 第3段："没有趋势，没有背驰"。只有一个中枢：按盘整背驰比较。"""
    cp = leave_of((10, 20, 15, 19, 16, 30, 25)).comparison
    assert cp.kind is DivKind.RANGE and not cp.trend
    assert (cp.b.start.price, cp.b.end.price) == (10, 20)          # 中枢 #0 的第一段向上，b 就是它（L23 答疑25）
    assert '没有趋势' in cp.kind_text()


def test_c_without_third_point_is_range_L37_4():
    """L37 第4段："c至少包含对B的一个第三类买卖点，否则……完全可以用盘整背驰来处理"。离开段刚走完、回试还在走。"""
    cp = leave_of(TREND[:11], DIF[:11], HIST[:11]).comparison
    assert cp.trend and not cp.third and cp.kind is DivKind.RANGE
    assert '第三类买点' in cp.kind_text()


def test_zero_axis_for_trend_L24_6():
    """L24 第6段"这个中枢一般会把MACD的黄白线……回拉到0轴附近"；L33 答疑19"背驰必须有MACD明显的回拉0轴"：
    B 期间黄白线没回来，就不按趋势背驰。"""
    cp = leave_of(TREND, with_(DIF, i5=2.0, i6=1.5, i7=1.4, i8=1.3), HIST).comparison
    assert cp.trend and cp.third and not cp.zero_ok and cp.kind is DivKind.RANGE
    assert '0 轴' in cp.kind_text()


# ============================================================================ 状态
def test_no_new_high_no_divergence_L61_6():
    """L61 第6段："背驰如果没有创新高，是不存在的"。离开段 16→22 没超过进入段的 25。"""
    cp = leave_of((10, 25, 15, 19, 16, 22, 20)).comparison
    assert not cp.new_extreme and cp.before == 25 and cp.state is DivState.WATCH
    assert 'L61 第6段' in cp.verdict_text()


def test_stronger_c_denied_L61_5():
    """L61 第5段："一旦力度大于前者，那么就可以断定背驰段不成立"。"""
    cp = leave_of(TREND, with_(DIF, i11=2.5), with_(HIST, i9=1.5)).comparison
    assert cp.new_extreme and cp.weaker[:2] == (False, False) and cp.state is DivState.DENIED


def test_one_measure_is_a_signal_L27_3():
    """L27 第3段："只要其中一个符合就可以是一个背弛的信号，两个都满足就更标准了"；L24 答疑13："黄白线创新高一般都不会是
    本级别的背驰"。"""
    cp = leave_of(TREND, DIF, with_(HIST, i9=1.5)).comparison                 # 只有黄白线弱
    assert cp.state is DivState.CANDIDATE and cp.grade == 1 and cp.weaker[:2] == (True, False)
    cp = leave_of(TREND, with_(DIF, i11=2.5), HIST).comparison                # 只有面积弱
    assert cp.state is DivState.CANDIDATE and cp.grade == 1 and cp.weaker[:2] == (False, True)
    assert 'L24 答疑13' in cp.verdict_text()


# ============================================================================ 区间套
class Sg(Mv):
    """带笔序号的测试线段（nest 要从线段找到里面的笔）。"""
    __slots__ = ('start_at', 'end_at')

    def __init__(self, index, start, end, a, z):
        super().__init__(index, start, end, 'confirmed')
        self.start_at, self.end_at = a, z


def test_nesting_layers_L61_7():
    """L61 第7段：65 开始是第一重背驰段，69 开始是第二重，71 开始是第三重，71 的内部背驰是第四重——一层层往下，
    每一层都是"围绕一段的两段同向走势"；L69 第7段"按照线段里笔的类背驰"。
    c = 三段线段（向上 10→18、向下 18→14、向上 14→19），最后一段里三笔（14→17、17→15.5、15.5→19）。"""
    pts = seg_points(10, 14, 12, 18, 15, 16, 14, 17, 15.5, 19)
    strokes = [Mv(i, pts[i], pts[i + 1]) for i in range(9)]
    segs = [Sg(0, pts[0], pts[3], 0, 3), Sg(1, pts[3], pts[6], 3, 6), Sg(2, pts[6], pts[9], 6, 9)]
    macd = FakeMacd([0, .5, .3, 1.0, .4, .5, .2, .8, .5, .6], [0, .4, -.1, .6, -.2, .1, -.3, .5, -.1, .2])
    c = Leg(pts[0], pts[9], 1, 0, 3, '线段')
    layers = nest(c, segs, strokes, macd, macd)
    assert [cp.layer for cp in layers] == [1, 2]
    s1, s2 = layers
    assert (s1.b.first, s1.c.first, s1.before) == (0, 2, 18) and s1.state is DivState.CANDIDATE and s1.grade == 2
    assert (s2.b.first, s2.c.first, s2.before) == (6, 8, 17) and s2.state is DivState.CANDIDATE
    assert s1.kind is DivKind.QUASI and s2.kind is DivKind.QUASI
    assert s2.c.unit == '笔' and s1.c.unit == '线段'
    # 线段层不成立、笔层成立：小级别的背驰（L43 第8段），最里面一层仍是笔层
    strong = FakeMacd([0, .5, .3, 1.0, .4, .5, .2, 1.8, .5, .6], [0, .4, -.1, .6, -.2, .1, -.3, 1.5, -.1, .2])
    s1, s2 = nest(c, segs, strokes, strong, macd)
    assert s1.state is DivState.DENIED and s2.state is DivState.CANDIDATE


def test_trend_scene_nested_segment_layer():
    """TREND 的 c 有三段线段：第二层是 35→45 对 26→40（L61 第6段"71点开始的走势力度明显比不上69-70段"）。"""
    lv = leave_of(TREND, DIF, HIST)
    assert [cp.layer for cp in lv.nested] == [1]
    s1 = lv.nested[0]
    assert (s1.b.start.price, s1.b.end.price, s1.c.start.price, s1.c.end.price) == (26, 40, 35, 45)
    assert lv.innermost is s1


# ============================================================================ 当下：记录与结局
def test_record_timeline_and_kind_change():
    """一次离开的记录：离开段出现时按盘整背驰比较（c 还没包含第三类买点），c 回试不回 B、再创新高后改为趋势背驰；
    区间套到了线段层。A 的离开在 B 出现后结束：B 整个在 A 之上——延伸（L43 第6段）。"""
    M, det, tb, tr, evs = feed(TREND, DIF, HIST)
    r0, r1 = tr.records
    assert r0.pivot.index == 0 and r0.outcome is DivOutcome.EXTENDED and r0.closed_at is not None
    assert r1.pivot.index == 1 and r1.is_open and r1.state is DivState.CANDIDATE
    assert [h[1:] for h in r1.history] == [('candidate', 'range', 0), ('candidate', 'trend', 1)]
    assert r1.states_at == {'candidate': 8}
    ev = evs[10]
    assert ev.rekinded and ev.rekinded[0][2] is DivKind.TREND and ev.nested and ev.nested[0][2] == 1
    assert 'L37 第4段' in ev.text and 'L61 第7段' in ev.text
    assert 'L43 第6段' in evs[8].text


def test_outcome_returned_L24_13():
    """L24 第13段"一旦出现背驰，其回跌，一定至少重新回到B段的中枢里"：离开 16→24 之后 24→17 回到了 [15, 19]，
    中枢延伸，这次离开结束。"""
    M, det, tb, tr, evs = feed((10, 20, 15, 19, 16, 24, 17, 18))
    r = tr.records[0]
    assert r.outcome is DivOutcome.RETURNED and r.depth == 'zone' and r.closed_at == 5
    assert 'L24 第13段' in evs[5].text


def test_outcome_expanded_depth_L29_5():
    """L29 第5段：只触及最后一个中枢震荡区间的回头是最弱的，最后一个中枢扩展；回到区间（L24 第13段）；穿过（L29 第9段）。
    A = [15, 19]，GG 20；离开 16→24、回试 24→19.5 不回 A，其后的中枢从回试开始。"""
    for low, depth in ((20.5, 'gg'), (18.5, 'zone'), (14, 'through')):
        M, det, tb, tr, evs = feed((10, 20, 15, 19, 16, 24, 19.5, 23, low, 22))
        r = tr.records[0]
        assert r.outcome is DivOutcome.EXPANDED and r.depth == depth and r.successor is det.pivots[1], (low, r.depth)
    assert 'L29 第5段' in feed((10, 20, 15, 19, 16, 24, 19.5, 23, 20.5, 22))[4][8].text


def test_outcome_after_successor_L29_5():
    """B = [22, 28]（DD 20），离开 27→12、回抽 12→14（三卖）、再到 10（c 的终点），回升 10→21 只碰到 DD——最弱的反弹
    （L29 第5段）：扩张，successor 是其后的中枢 Q。两个中枢之间有连接（L54 第11段）：Q 从回抽 12→14 开始，[12, 14]。
    pivot_link=False（旧做法）时 Q 按 L61 第9段往前组合、把 B 的离开段 27→12 也包进来：回头仍只看 c 的终点之后，
    不能因为 Q 里有离开段的起点 27 就算"回到区间"。"""
    for cfg, first, high in ((None, 5, 21), (ChanConfig(pivot_link=False), 4, 27)):
        M, det, tb, tr, evs = feed((30, 20, 28, 22, 27, 12, 14, 10, 21, 16, 19), config=cfg)
        B, Q = det.pivots[:2]
        assert (B.zd, B.zg, B.dd) == (22, 28, 20) and Q.first == first and Q.high == high
        r = tr.records[0]
        assert r.pivot is B and r.c.end.price == 10
        assert r.outcome is DivOutcome.EXPANDED and r.depth == 'gg' and r.successor is Q


def test_denied_stays_denied_L61_5():
    """c 越走面积越大、黄白线极值越极端：不成立之后不会再成立。"""
    M, det, tb, tr, evs = feed(TREND, with_(DIF, i9=2.5, i11=2.6), with_(HIST, i9=1.5))
    r1 = tr.records[1]
    assert r1.states_at.get('denied') == 8 and r1.state is DivState.DENIED and 'candidate' not in r1.states_at


# ============================================================================ 真实数据
def _df(code, freq):
    if local_data_path(code) is None:
        skip('没有本地数据 %s' % code)
    return Resampler.resample(LocalCsvSource().get_bars(code, '1min'), freq)


def test_analyzer_real_data():
    """ChanAnalyzer 自动跟踪背驰：5 分钟图的中枢层看 30 分钟的 MACD（L50 第2段，与专题 1 相同），事件带原文出处。"""
    df = _df('688248.SH', '5min')
    an = ChanAnalyzer(freq='5min')
    evs = []
    an.on('divergence', lambda a, ev: evs.append(ev))
    an.feed_dataframe(df)
    assert an.div_macd is not an.macd and an.div_macd.label.endswith('30min')
    R = an.divergences
    assert len(R) >= 20 and evs and all(ev.text for ev in evs)
    assert any('L61 第5段' in ev.text for ev in evs)
    for r in R:
        assert r.first_at <= (r.closed_at if r.closed_at is not None else r.first_at)
        if r.last is not None and r.last.state is DivState.CANDIDATE:
            assert r.last.new_extreme and r.last.grade >= 1
        if r.outcome is DivOutcome.EXPANDED:
            assert r.depth in ('gg', 'zone', 'through') and r.successor is not None
    s = an.summary()
    assert s['divergence_leaves'] == len(R) and s['divergence_macd'] == an.div_macd.label


def test_prefix_consistency_real_data():
    """当下性：只喂前 N 根K线时的记录，与喂完全部数据时同一次离开在前 N 根里的记录完全一样（没有未来函数）。"""
    df = _df('300418.SZ', '5min')
    full = ChanAnalyzer.from_dataframe(df, freq='5min')
    for n in (4000, 9000, 15000):
        part = ChanAnalyzer.from_dataframe(df.iloc[:n], freq='5min')
        idx = {(r.pivot.index, r.start.raw_index, r.direction): r for r in full.divergences}
        for r in part.divergences:
            key = (r.pivot.index, r.start.raw_index, r.direction)
            if r.pivot.index >= len(full.pivots) or full.pivots[r.pivot.index].start.raw_index != r.pivot.start.raw_index:
                continue                                        # 这个中枢后来被改了（尾部暂定），全量里没有它
            g = idx.get(key)
            if g is None:
                assert r.outcome is DivOutcome.REVISED or not r.pivot.is_confirmed, key
                continue
            assert g.first_at == r.first_at, key
            assert {k: v for k, v in g.states_at.items() if v < n} == r.states_at, (key, g.states_at, r.states_at)
            if r.closed_at is not None and r.final:
                assert g.closed_at == r.closed_at and g.outcome is r.outcome, key


def test_chart_period_and_int_times():
    """divergence_macd='' 用K线图本身的 MACD；时间不是日期时间（测试用的序号）时也退回K线图的 MACD，不报错。"""
    an = ChanAnalyzer(ChanConfig(divergence_macd=''), freq='5min')
    assert an.div_macd is an.macd
    an = ChanAnalyzer(freq='5min')
    for r in random_raws(3000, 7):
        an.feed(r)
    assert an.div_macd is an.macd and an.divergence_tracker.macd is an.macd
    assert ChanAnalyzer(ChanConfig(divergence_macd=None), freq='5min').div_macd is not None


def test_current_leave_matches_tracker():
    """an.divergence 就是当下最后一个中枢的离开（重新计算一遍相同）。"""
    df = _df('002440.SZ', '5min')
    an = ChanAnalyzer.from_dataframe(df.iloc[:12000], freq='5min')
    lv = current_leave(an.segments, an.strokes, an.pivots, an.trend_types, an.div_macd, an.macd)
    got = an.divergence
    assert (lv is None) == (got is None)
    if lv is not None:
        assert lv.pivot is got.pivot and lv.c == got.c
        assert (lv.comparison is None) == (got.comparison is None)
        if lv.comparison is not None:
            assert lv.comparison.state is got.comparison.state and lv.comparison.weaker == got.comparison.weaker


# ============================================================================ 回放页面
def test_replay_page_has_divergence_tab():
    """回放页面的 Step 7 数据：每一步只有一条记录的变化；每条记录最后一次出现时与最终的记录相同；线段、中枢按尾部变化
    还原后与那一刻重算的结果相同；动作、原文出处齐全；打开时停在"背驰段之后的结局"上。"""
    from chanlun_oop.viz.player import AlgorithmPlayer, _dv_row, _piv_row, _SEG_STATUS
    an = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(400, 5):
        an.feed(r)
    piv = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(30000, 9):
        piv.feed(r)
    pl = AlgorithmPlayer(an, 100, 300, pivot_analyzer=piv)
    data = pl.build_data()
    dv = data['dv']
    R = pl.an5.divergences
    assert dv and len(dv['steps']) > 20 and dv['meta']['leaves'] == len(R) and len(dv['macd']) > 100
    acts = {e['a7'] for e in dv['steps']}
    assert acts <= {'open', 'nc', 'cand', 'deny', 'trend', 'nest', 'kind', 'upd', 'close', 'ret', 'exp', 'ext', 'rev',
                    'rvs'}
    assert {'open', 'cand', 'ret'} <= acts
    last, sg, pv = {}, [], []
    for e in dv['steps']:
        assert len(e['rc']) == 1 and e['f7'] == e['rc'][0][0] == e['dt']['r'] and e['s7']
        assert e['q7'] and all(q in data['quotes'] for q in e['q7'])
        ks, tail = e['sg']
        sg = sg[:ks] + tail
        kp, tail = e['pv']
        pv = pv[:kp] + tail
        last[e['f7']] = e['rc'][0]
        if 'cmp' in e['dt']:
            cmp = e['dt']['cmp']
            assert cmp[0] == 0 and cmp[1][0] < cmp[1][2] <= cmp[2][0] < cmp[2][2]      # b 在 c 之前
    assert len(last) == len(R)
    for k, row in last.items():
        want = _dv_row(R[k])
        if want[-1] == -1:               # 还没结束的离开：c 延伸而比较的结论没变时不产生事件，回放里 c 的终点停在上一次事件
            row, want = row[:4] + row[6:], want[:4] + want[6:]
        assert row == want, (k, row, want)
    a2 = ChanAnalyzer(piv.config, piv.symbol, piv.freq)
    for raw in piv.raw_bars[:dv['steps'][-1]['i'] + 1]:
        a2.feed(raw)
    assert sg == [[g.start.raw_index, g.start.price, g.end.raw_index, g.end.price, _SEG_STATUS[g.status], g.high,
                   g.low] for g in a2.segments]
    assert pv == [_piv_row(p) for p in a2.pivots]
    st = dv['steps'][dv['meta']['start']]
    assert st['a7'] in ('ret', 'exp') and st['rc'][0][6] == 1
    html = pl.render(full=True)
    assert 'Step 7' in html and '"dv":{' in html and 'tab-step7' in html and 'render7' in html


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
