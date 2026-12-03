# -*- coding: utf-8 -*-
"""
专题 L25 第7段测试：MACD、两个中枢的趋势、入场点（二买、三买）与背驰（一卖、一买）。

    · MACD（L25 第2段 12、26、9）：公式与通达信一致（EMA 从第一根收盘价起算，DIF₀ = DEA₀ = 0，柱子 = 2(DIF − DEA)）；
      增量 = 批量；看大一级周期的 MACD（L50 第2段）= 先合成大周期K线再算，没走完的那根用到当下的收盘价；
    · 一段的力度（L25 第7段"1 黄白线 2 柱子面积 3 柱子高度"；L24 第6段红柱看向上、绿柱看向下；L56、L60 同色柱相加）；
    · 趋势：连续同向的中枢（L20 中心定理二），相邻两段趋势可以共用一个中枢；
    · 构造的标准形态（与 docs/img/topic_l25_schematic.png 同一组点）：二买（L21 第6段）与 L25 的 MACD 形态、
      第一个中枢的三买（L20 第9段、L79 第14段）、c 段背驰（L25 第7段、L37 第5段）、背驰后回到 B 就不再是 B 的离开段；
    · 当下性：前缀一致——喂到第 t 根K线时的买卖点记录，与喂完全部数据后记录里 t 之前的部分完全相同；
    · 真实数据上的三种结局（文档里的例子）：回到中枢、构成第三类买点（L24 第10段）、力度超过 b 被否定（L61 第5段）；
    · 回放页面的专题数据。
"""
import math
from types import SimpleNamespace

import pandas as pd

from _helpers import Mv, Pt, local_data_path, random_raws, run_module, skip
from chanlun_oop import ChanAnalyzer, ChanConfig, RawBar, find_pivots, macd_of
from chanlun_oop.core.macd import MacdCalculator
from chanlun_oop.data import LocalCsvSource, Resampler
from chanlun_oop.topics import TrendTracker, analyze, describe_now, find_runs, scan_trends
from chanlun_oop.topics.two_pivot_trend import AUTO_MACD, TrendParams, macd_period_for


# ============================================================================ MACD
def ema_ref(xs, n):
    out, e = [], None
    for x in xs:
        e = x if e is None else e + 2.0 / (n + 1) * (x - e)
        out.append(e)
    return out


def test_macd_formula_L25():
    """DIF = EMA12 − EMA26，DEA = EMA9(DIF)，柱子 = 2(DIF − DEA)；第一根 DIF = DEA = 0（L25 第2段：12、26、9）。"""
    raws = random_raws(800, 11)
    m = macd_of(raws)
    c = [r.close for r in raws]
    dif = [a - b for a, b in zip(ema_ref(c, 12), ema_ref(c, 26))]
    dea = ema_ref(dif, 9)
    assert m.dif[0] == 0 and m.dea[0] == 0 and m.hist[0] == 0
    for k in range(len(raws)):
        assert abs(m.dif[k] - dif[k]) < 1e-12 and abs(m.dea[k] - dea[k]) < 1e-12
        assert abs(m.hist[k] - 2 * (dif[k] - dea[k])) < 1e-12
    m2 = macd_of(raws, ChanConfig(macd=(5, 10, 4)))
    assert (m2.fast, m2.slow, m2.signal) == (5, 10, 4) and m2.dif != m.dif
    for bad in ((26, 12, 9), (12, 26, 0), (0, 26, 9)):
        try:
            ChanConfig(macd=bad)
            assert False, bad
        except ValueError:
            pass
    assert 'macd=(12, 26, 9)' in ChanConfig().describe()


def test_macd_incremental_equals_batch():
    an = ChanAnalyzer()
    raws = random_raws(1500, 4)
    for r in raws:
        an.feed(r)
    m = macd_of(raws)
    assert an.macd.dif == m.dif and an.macd.dea == m.dea and an.macd.hist == m.hist
    assert an.macd.groups == len(raws)                     # 原始周期：每根一组


def five_minute_frame(days=30, seed=7):
    """A 股交易时段的 5 分钟K线（09:35–11:30、13:05–15:00，每天 48 根），收盘价随机游走。"""
    rs = random_raws(days * 48, seed)
    times = []
    for d in pd.bdate_range('2026-03-02', periods=days):
        times += [d + pd.Timedelta(minutes=9 * 60 + 30 + 5 * k) for k in range(1, 25)]
        times += [d + pd.Timedelta(minutes=13 * 60 + 5 * k) for k in range(1, 25)]
    return pd.DataFrame({'time': times, 'open': [r.open for r in rs], 'high': [r.high for r in rs],
                         'low': [r.low for r in rs], 'close': [r.close for r in rs], 'volume': 0.0})


def raws_of(df):
    return [RawBar(i, t, o, h, l, c, 0.0) for i, (t, o, h, l, c) in
            enumerate(zip(df['time'], df['open'], df['high'], df['low'], df['close']))]


def test_macd_on_bigger_period_L50():
    """5 分钟图看 30 分钟的 MACD：每组（一根 30 分钟K线）的值 = 先合成 30 分钟K线再算的 MACD；
    30 分钟K线没走完时，用到当下的收盘价算（与行情软件盘中显示的一样），没有未来函数。"""
    df = five_minute_frame()
    raws = raws_of(df)
    m = macd_of(raws, period='30min', base='5min')
    d30 = Resampler.resample(df, '30min')
    ref = macd_of(raws_of(d30))
    assert m.groups == len(d30) and m.label == 'MACD(12,26,9) · 30min'
    for g in range(m.groups):
        assert abs(m.gdif[g] - ref.dif[g]) < 1e-12 and abs(m.ghist[g] - ref.hist[g]) < 1e-12
        assert m.dif[m.glast[g]] == m.gdif[g]
    for k in (7, 100, 333, 1000):                          # 盘中：只用到第 k 根为止的数据重算，结果相同
        part = macd_of(raws[:k + 1], period='30min', base='5min')
        g = m.group[k]
        assert abs(part.gdif[g] - m.dif[k]) < 1e-12 and part.groups == g + 1
    assert macd_of(raws, period='5min', base='5min').groups == len(raws)   # 同周期
    try:
        MacdCalculator(period='7min')
        assert False
    except ValueError:
        pass


def test_force_measures_L25_L24():
    """一段的力度：黄白线极值、同向柱子面积（向上红柱、向下绿柱，同色柱相加）、最长的一根。"""
    raws = random_raws(600, 21)
    for m in (macd_of(raws), macd_of(raws_of(five_minute_frame(15, 3)), period='30min', base='5min')):
        for a, b in ((40, 90), (100, 350), (200, 230)):
            ga, gb = m.group[a], m.group[b]
            dif, h = m.gdif[ga:gb + 1], m.ghist[ga:gb + 1]
            up, dn = m.force(a, b, 1), m.force(a, b, -1)
            assert abs(up.area - sum(x for x in h if x > 0)) < 1e-9 and abs(dn.area - sum(-x for x in h if x < 0)) < 1e-9
            assert up.height == max([x for x in h if x > 0] or [0.0]) and dn.height == max([-x for x in h if x < 0] or [0.0])
            assert up.dif == max(dif) and dn.dif == min(dif)
            assert up.strength('dif') == max(dif) and dn.strength('dif') == -min(dif)
            assert up.bars == sum(1 for x in h if x > 0)
            assert m.force(a, b, 1) is m.force(a, b, 1) or m.group[b] == m.groups - 1   # 走完的组有缓存


# ============================================================================ 构造的标准形态
L25_POINTS = [(0, 16.5), (60, 12.0), (85, 15.0), (100, 13.9), (120, 15.4), (138, 14.2), (172, 22.5), (192, 19.6),
              (212, 21.8), (232, 20.0), (268, 23.4), (300, 20.6)]


def l25_raws(points=L25_POINTS):
    ys = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        for x in range(x0, x1):
            f = (x - x0) / (x1 - x0)
            ys.append(y0 + (y1 - y0) * (0.5 - 0.5 * math.cos(math.pi * f)))
    ys.append(points[-1][1])
    return [RawBar(i, i, y, y + 0.04, y - 0.04, y) for i, y in enumerate(ys)]


def l25_moves(n_points, last='open'):
    """前 n_points 个端点连成的线段（端点的原始K线序号就是横坐标），最后一段的状态是 last。"""
    pts = []
    for i, (x, p) in enumerate(L25_POINTS[:n_points]):
        nxt = L25_POINTS[i + 1][1] if i + 1 < len(L25_POINTS) else None
        prv = L25_POINTS[i - 1][1] if i else None
        top = (nxt is not None and p > nxt) or (nxt is None and prv is not None and p > prv)
        q = Pt(i, p, top)
        q.raw_index = x
        pts.append(q)
    n = len(pts) - 1
    return [Mv(i, pts[i], pts[i + 1], last if i == n - 1 else 'confirmed') for i in range(n)]


def test_runs_L20_theorem2():
    """趋势 = 连续同向的中枢（后 DD > 前 GG 上涨，后 GG < 前 DD 下跌）；相邻两段趋势共用顶部（底部）那个中枢。"""
    up = find_pivots(l25_moves(11))
    assert [p.relation and p.relation.value for p in up] == [None, 'up'] and find_runs(up) == [(1, 0, 1)]
    from _helpers import moves_of
    dn = find_pivots(moves_of(*[40 - p for _, p in L25_POINTS[:11]]))
    assert find_runs(dn) == [(-1, 0, 1)]
    three = find_pivots(moves_of(10, 20, 15, 18, 16, 28, 24, 27, 25, 36, 33, 35, 34, 30))
    assert [p.relation.value for p in three[1:]] == ['up', 'up'] and find_runs(three) == [(1, 0, 2)]
    both = find_pivots(moves_of(10, 20, 15, 18, 16, 28, 24, 27, 25, 14, 17, 12, 15, 13))
    assert [p.relation.value for p in both[1:]] == ['up', 'down'] and find_runs(both) == [(1, 0, 1), (-1, 1, 2)]
    assert both[1].third.kind == -1                          # 顶部那个中枢：向下离开（三卖），它既是上涨的 B、又是下跌的 A


def test_schematic_signals_L25():
    """标准两个中枢的上涨：二买（u1 后第一次回调，L21 第6段）MACD 形态标准；第一个中枢的三买；c 创新高、
    三样力度都弱于 b，B 把黄白线拉回 0 轴附近——背驰段候选（c 还在走）。"""
    m = macd_of(l25_raws())
    ms = l25_moves(11)
    P = find_pivots(ms)
    snap = scan_trends(ms, P, m)
    assert len(snap.runs) == 1
    run = snap.runs[0]
    assert (run.direction, run.first, run.last) == (1, 0, 1) and run.start.at == 60 and run.start.price == 12.0
    assert run.u1.index == 1 and run.d1.index == 2 and run.label == '2 个中枢的上涨'
    kinds = {s.kind: s for s in snap.signals}
    assert set(kinds) == {'B2', 'B3', 'S1'}
    b2 = kinds['B2']
    assert (b2.at, b2.price, b2.grade, b2.ok, b2.info['coincide']) == (100, 13.9, 2, True, False)
    assert b2.info['cross_at'] is not None and 60 < b2.info['cross_at'] <= 85 and b2.info['hold'] >= 0
    assert 'L21 第6段' in b2.text and '标准' in b2.text
    b3 = kinds['B3']
    assert (b3.at, b3.price, b3.order, b3.ok, b3.status) == (192, 19.6, 1, True, 'confirmed') and 'L79 第14段' in b3.text
    s1 = kinds['S1']
    cp = run.comps[0]
    assert (s1.at, s1.price, s1.status, s1.order, s1.grade, s1.ok) == (268, 23.4, 'candidate', 2, 3, True)
    assert cp.new_extreme and cp.weaker == (True, True, True) and cp.near_zero and cp.zero < 0
    assert cp.fb.dif > cp.fc.dif > 0 and cp.fb.area > cp.fc.area and cp.fb.height > cp.fc.height
    assert 'L25 第7段' in s1.text and 'c 还在走' in s1.text
    # c 结束、下一段回到 B：c 成了 B 的震荡段，不再有离开段，也就没有一卖了（回到 B = 趋势背驰成立，L24 第13段）
    ms2 = l25_moves(12)
    P2 = find_pivots(ms2)
    assert P2[1].count == 5 and not P2[1].has_leave
    assert not [s for s in scan_trends(ms2, P2, m).signals if s.kind == 'S1']
    # c 没创新高：谈不上背驰（L37 第5段）
    pts = list(L25_POINTS)
    L25_POINTS[10] = (268, 22.4)
    try:
        ms3 = l25_moves(11)
        snap3 = scan_trends(ms3, find_pivots(ms3), m)
        assert not snap3.runs[0].comps[0].new_extreme and not [s for s in snap3.signals if s.kind == 'S1']
    finally:
        L25_POINTS[:] = pts


def test_describe_now_L25():
    m = macd_of(l25_raws())
    for n, word in ((11, '背驰段候选'), (8, '回试进行中'), (7, '离开中枢'), (9, '第一个中枢的三买'), (12, '延伸中')):
        ms = l25_moves(n)
        P = find_pivots(ms)
        tr = TrendTracker(params=TrendParams())
        tr.snapshot = scan_trends(ms, P, m)
        text = ' '.join(describe_now(SimpleNamespace(pivots=P, segments=ms), tr))
        assert word in text, (n, text)
    assert ' '.join(describe_now(SimpleNamespace(pivots=[], segments=[]), TrendTracker())).startswith('还没有中枢')


def test_macd_period_choice():
    assert macd_period_for('5min', 'auto') == '30min' and macd_period_for('1min', 'auto') == '5min'
    assert macd_period_for('5min', None) is None and macd_period_for('5min', '60min') == '60min'
    assert set(AUTO_MACD) >= {'1min', '5min', '15min', '30min', '60min', 'D', 'W'}
    an = ChanAnalyzer(freq='5min')                         # 时间不是日期时间：只能看同周期的 MACD
    tr = TrendTracker(an)
    for r in random_raws(50, 1):
        an.feed(r)
    assert tr.macd.period is None and len(tr.macd.dif) == 50


# ============================================================================ 当下性
def records_until(tr, t):
    """t 之前（含 t）能看到的事实：第一次认出、各状态第一次达到、t 之前定下的结局。"""
    out = {}
    for k, r in tr.records.items():
        if r.known > t:
            continue
        out[k] = (r.known, r.first, {s: a for s, a in r.status_at.items() if a <= t},
                  r.outcome if (r.outcome_at is not None and r.outcome_at <= t) else None)
    return out


def check_prefix(df, freq, cuts):
    an, tr = analyze(df, 'X', freq)
    for t in cuts:
        a2, t2 = analyze(df.iloc[:t + 1], 'X', freq)
        assert records_until(t2, t) == records_until(tr, t), t
        assert set(t2.active) == {k for k, r in tr.records.items() if r.known <= t and _active_at(r, t)}, t


def _active_at(r, t):
    """完整数据跑完后的记录里，第 t 根K线时这个信号还在不在（消失过又出现的，按最后一次消失算）。"""
    return r.gone_at is None or r.gone_at > t


def test_prefix_consistency_random():
    rs = random_raws(9000, 8)
    times = pd.date_range('2026-01-05 09:31', periods=len(rs), freq='min')   # 周期名空着：MACD 看同周期
    df = pd.DataFrame({'time': times, 'open': [r.open for r in rs], 'high': [r.high for r in rs],
                       'low': [r.low for r in rs], 'close': [r.close for r in rs], 'volume': 0.0})
    an, tr = analyze(df, 'RND', '')
    assert tr.records and tr.events and tr.macd.period is None
    cuts = sorted({e.at for e in tr.events[::max(1, len(tr.events) // 6)]} | {len(rs) // 2})
    check_prefix(df, '', cuts)


def test_prefix_consistency_real():
    if local_data_path('300418.SZ') is None:
        skip('本地没有 300418.SZ 的数据')
    df = LocalCsvSource().get_bars('300418.SZ', '5min').iloc[:9000]
    check_prefix(df, '5min', [4865, 6356, 6863, 7275, 7367, 7406, 8999])


# ============================================================================ 真实数据上的例子（文档里的图）
def _rec(code, kind, price, freq='5min'):
    if local_data_path(code) is None:
        skip('本地没有 %s 的数据' % code)
    an, tr = analyze(LocalCsvSource().get_bars(code, freq), code, freq)
    r = next((x for x in tr.signals([kind]) if x.last.price == price), None)
    assert r is not None, [x for x in tr.signals([kind])]
    return an, tr, r


def test_example_returned_300418():
    """300418.SZ 5 分钟：两个中枢的上涨，二买 33.65（与前一个中枢的三买重合）、第一个中枢的三买 36.25，
    c 段到 54 三样力度都弱于 b，之后回到 B——趋势背驰成立（L24 第13段）。
    三买的位置随线段的划分而定：标准模式下，离开第一个中枢的那一段在 37.89 结束（第二种情况，第二特征序列的分型
    在最后一笔冲到 45.19 之前就成立了——L81），回试 37.89→36.25 没回到中枢，三买在 36.25；旧做法
    （segment_standard=False）里 33.43→45.19 是一段，三买在其后的回试低点 39.8。"""
    an, tr, r = _rec('300418.SZ', 'S1', 54.0)
    assert r.outcome == 'returned' and r.last.grade == 3 and r.last.order == 2 and r.known < r.outcome_at
    b2 = next(x for x in tr.signals(['B2']) if x.last.price == 33.65)
    assert b2.last.ok and b2.known > b2.last.at and not b2.realtime
    b3 = next(x for x in tr.signals(['B3']) if x.last.price == 36.25)
    assert b3.last.order == 1 and b3.established_at < r.known
    assert tr.macd.label == 'MACD(12,26,9) · 30min'


def test_example_third_688248():
    """688248.SH 5 分钟：c 段背驰（一卖 36.18），之后回试没回到 B，构成 B 的三买——只是盘整背驰，在这里回补（L24 第10段）。"""
    an, tr, r = _rec('688248.SH', 'S1', 36.18)
    assert r.outcome == 'third'
    b3 = [x for x in tr.signals(['B3']) if x.last.pivot == r.last.pivot and x.last.at > r.last.at]
    assert b3 and b3[0].last.order == 2 and b3[0].established_at == r.outcome_at


def test_example_denied_and_b1():
    """002466.SZ：c 段先像背驰，后来力度超过 b，背驰段被否定（L61 第5段）；600345.SH：两个中枢的下跌，一买 38.73 回到 B。"""
    an, tr, r = _rec('002466.SZ', 'S1', 36.17)
    assert r.outcome == 'denied'
    an, tr, r = _rec('600345.SH', 'B1', 38.73)
    assert r.outcome == 'returned' and r.last.grade == 3


# ============================================================================ 回放页面
def test_replay_page_has_l25_tab():
    from chanlun_oop.viz.player import AlgorithmPlayer
    an = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(400, 5):
        an.feed(r)
    piv = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(12000, 3):
        piv.feed(r)
    pl = AlgorithmPlayer(an, 100, 300, pivot_analyzer=piv)
    data = pl.build_data()
    tr = data['tr']
    assert tr and tr['steps'] and len(tr['macd']) <= 1600 and tr['meta']['macd'].startswith('MACD(12,26,9)')
    acts = {e['a8'] for e in tr['steps']}
    assert acts <= {'two', 'thr', 'thre', 'div', 'dive', 'ret', 'thd', 'den', 'wd3', 'dis', 'wd', 'upd'}
    sig = {}
    for e in tr['steps']:
        assert e['s8'] and e['n8'] and e['q8'] and all(q in data['quotes'] for q in e['q8'])
        for row in e['sc']:
            sig[row[0]] = row
        assert e['f8'] is None or e['f8'] in sig
    recs = pl.tracker.signals()
    assert len(sig) == len(recs) == tr['meta']['signals']
    last = {r[0]: r for r in sig.values()}
    assert sorted((r[1], r[2], r[3]) for r in last.values()) == sorted((x.kind, x.last.at, x.last.price) for x in recs)
    html = pl.render(full=True)
    assert 'tab-l25' in html and '"tr":{' in html


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
