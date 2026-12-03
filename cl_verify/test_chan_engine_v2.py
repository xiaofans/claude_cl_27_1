# -*- coding: utf-8 -*-
"""
chan_engine_v2 单元测试。手工构造的K线/端点序列，逐条检验 包含、分型、笔、线段、中枢 的规则，
再加随机序列的性质测试和真实数据（cl_testdata/001317.SZ.csv.gz，若存在）的定义检查。

运行（在 clfree 目录或 cl_verify 目录下都可以）：
    python cl_verify/test_chan_engine_v2.py          （不依赖 pytest）
    pytest -q cl_verify/test_chan_engine_v2.py
"""
import io
import os
import sys
import random
import contextlib
import traceback

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, PARENT)    # chan_engine_v2.py 在上一级（clfree）
sys.path.insert(0, HERE)
import chan_engine_v2 as ce   # noqa: E402

ce.PERSIST_DEFAULT = False    # 测试不写库


# ----------------------------------------------------------------------------- 工具
def bars_from_lh(lh):
    """[(low, high), ...] -> make_fenxing 需要的 DataFrame"""
    n = len(lh)
    return pd.DataFrame({
        'trade_time': ['2026-01-01 09:%02d:%02d' % (k // 60, k % 60) for k in range(n)],
        'open': [h for _, h in lh], 'close': [l for l, _ in lh],
        'low': [l for l, _ in lh], 'high': [h for _, h in lh],
        'datetime': list(range(n)),
    })


def bars_from_turns(turns, legs):
    """按转折价生成无包含关系的K线：每段 legs 根，线性插值，K线 = (p-0.01, p+0.01)。
    返回 (DataFrame, 各转折点所在的原始K线位置)"""
    prices, turn_pos = [], []
    for a, b, m in zip(turns[:-1], turns[1:], legs):
        seg = np.linspace(a, b, m + 1)
        if prices:
            seg = seg[1:]
        else:
            turn_pos.append(0)
        prices.extend(seg.tolist())
        turn_pos.append(len(prices) - 1)
    lh = [(round(p - 0.01, 4), round(p + 0.01, 4)) for p in prices]
    return bars_from_lh(lh), turn_pos


def bi_vertices_raw(df):
    """make_fenxing + build_bi，返回 [(原始K线位置, 类型, 价格)]"""
    fx = ce.make_fenxing('X', 'd', df, '1min').reset_index(drop=True)
    pts = ce.build_bi(fx['low'].values, fx['high'].values, fx['od'].values)
    out = []
    for i, t in pts:
        px = fx['high'].iat[i] if t == 1 else fx['low'].iat[i]
        out.append((int(fx['datetime'].iat[i]), t, round(float(px), 4)))
    return out


def quiet_buy_sell(*a, **k):
    with contextlib.redirect_stdout(io.StringIO()):        # 原有买卖点函数会打印调试信息
        return ce.buy_sell(*a, **k)


def set_df1(n):
    ce.df1 = pd.DataFrame({'low': 0.0, 'high': 0.0, 'od': 0, 'datetime': list(range(n)),
                           'trade_time': ['t%d' % k for k in range(n)]})


def lines_from_prices(V):
    return [[(k, V[k]), (k + 1, V[k + 1])] for k in range(len(V) - 1)]


# ----------------------------------------------------------------------------- 包含处理 / 分型
def test_inclusion_processes_last_pair():
    # 最后一根 (7.5, 8.3) 被前一根 (7.4, 8.4) 包含；向上合并 -> (7.5, 8.4)。原实现漏掉最后一对。
    lh = [(9.0, 10.0), (8.0, 9.0), (7.0, 8.0), (7.5, 8.5), (8.0, 9.0), (7.6, 8.6), (7.2, 8.2), (7.4, 8.4), (7.5, 8.3)]
    fx = ce.make_fenxing('X', 'd', bars_from_lh(lh), '1min')
    last = fx.iloc[-1]
    assert fx.index[-1] == 7, fx.index[-1]                 # 9 根 -> 合并后 8 根
    assert (last['low'], last['high']) == (7.5, 8.4), (last['low'], last['high'])
    assert last['datetime'] == 8 and last['trade_time'].endswith('00:08')


def test_inclusion_downward_merge():
    # 向下时包含：取低高、低低；向上时取高高、低高；合并后沿用最后一根的时间
    low = [9.0, 8.0, 7.0, 7.2, 6.5, 7.0, 7.1]
    high = [10.0, 9.0, 8.0, 7.8, 7.5, 8.0, 7.9]
    n = len(low)
    L, H, O, C, T, D = ce._include(low, high, high, low, list(range(n)), list(range(n)))
    assert list(zip(L, H)) == [(9.0, 10.0), (8.0, 9.0), (7.0, 7.8), (6.5, 7.5), (7.1, 8.0)], list(zip(L, H))
    assert D == [0, 1, 3, 4, 6], D


def test_fenxing_marks():
    df, pos = bars_from_turns([10, 12, 10.5, 12.5, 11, 13], [6, 6, 6, 6, 6])
    fx = ce.make_fenxing('X', 'd', df, '1min')
    tops = set(fx.loc[fx['od'] == 1, 'datetime']); bots = set(fx.loc[fx['od'] == -1, 'datetime'])
    assert {pos[1], pos[3]} <= tops | {pos[1]} and pos[3] in tops, (tops, pos)
    assert {pos[2], pos[4]} <= bots, (bots, pos)


# ----------------------------------------------------------------------------- 笔
def test_bi_basic_alternation_and_gap():
    df, pos = bars_from_turns([10, 12, 10.5, 12.5, 11, 13, 11.5], [6, 6, 6, 6, 6, 6])
    v = bi_vertices_raw(df)
    prices = [p for _, _, p in v]
    for want in (12.51, 10.99, 13.01):                     # 顶取 high、底取 low
        assert want in prices, (want, v)
    types = [t for _, t, _ in v]
    assert all(a != b for a, b in zip(types, types[1:])), types


def test_bi_too_close_is_not_bi():
    # 12.5 之后只回落 2 根就再创新高：这次回落不能成笔，笔延伸到 13
    turns = [10, 12, 10.5, 12.5, 12.2, 13, 11]
    df, pos = bars_from_turns(turns, [6, 6, 6, 2, 6, 6])
    v = bi_vertices_raw(df)
    prices = [p for _, _, p in v]
    assert 12.19 not in prices and 12.51 not in prices, v   # 小回落及其前面的顶都不是端点
    assert 13.01 in prices, v


def test_bi_revision_when_opposite_too_close_but_more_extreme():
    # 顶 13 -> 底 11 -> 顶 12.4（低于 13）-> 2 根后跌破 11：
    # 12.4 到新低太近成不了笔，但新低比 11 更低，回退：13 -> 新低 直接成一笔
    turns = [14, 10, 13, 11, 12.4, 10.6, 12]
    df, pos = bars_from_turns(turns, [6, 6, 6, 6, 3, 6])
    v = bi_vertices_raw(df)
    prices = [p for _, _, p in v]
    assert 13.01 in prices and 10.59 in prices, v
    assert 12.41 not in prices and 10.99 not in prices, v


def test_bi_endpoint_is_extreme():
    rng = random.Random(7)
    turns = [10.0]
    for k in range(80):
        turns.append(turns[-1] + (1 if k % 2 == 0 else -1) * rng.uniform(0.2, 1.5))
    legs = [rng.randint(1, 7) for _ in range(len(turns) - 1)]
    df, _ = bars_from_turns(turns, legs)
    fx = ce.make_fenxing('X', 'd', df, '1min').reset_index(drop=True)
    pts = ce.build_bi(fx['low'].values, fx['high'].values, fx['od'].values)
    lo, hi = fx['low'].values, fx['high'].values
    for (a, ta), (b, tb) in zip(pts[:-2], pts[1:-1]):      # 最后一笔未确认
        assert ta != tb and b - a >= ce.MIN_BI_GAP
        if ta == -1:
            assert lo[a] <= lo[a:b + 1].min() + 1e-12 and hi[b] >= hi[a:b + 1].max() - 1e-12
        else:
            assert hi[a] >= hi[a:b + 1].max() - 1e-12 and lo[b] <= lo[a:b + 1].min() + 1e-12


# ----------------------------------------------------------------------------- 线段
def test_segment_no_gap_ends_at_feature_fenxing():
    P = [10, 12, 11, 14, 13, 16, 13.8, 15, 13, 14, 12, 13.5, 12.6, 14.2, 13.2, 15.0]
    segs, cur = ce.build_segments(P, confirm=True)
    assert segs == [(0, 5), (5, 10)], segs
    assert cur == (10, 15), cur


def test_segment_feature_sequence_inclusion():
    # 最高点 20 之后：向下笔 (20,14) 为第二元素，(17,15) 被包含 -> 合并后低点抬到 15；
    # (16.5,14.5) 低点 14.5 < 15 即为第三元素，顶分型成立（不需要跌破 14）
    P = [10, 15, 11, 17, 13, 20, 14, 17, 15, 16.5, 14.5, 16, 13, 14.2, 13.6, 15]
    segs, cur = ce.build_segments(P, confirm=True)
    assert segs[:2] == [(0, 5), (5, 12)], segs


def test_segment_gap_case_needs_second_sequence():
    # 第二元素低点 15 高于第一元素高点 14（缺口）。跌破 15 之后、反向特征序列出现底分型之前又创新高 21，
    # 所以线段不在 20 结束，而是延续到 21
    P = [10, 13, 11, 14, 12, 20, 15, 17, 14.5, 21, 18, 19.5, 17.5, 18.5, 16, 17.2, 15.5, 18.8, 16.5, 19]
    segs, cur = ce.build_segments(P, confirm=True)
    assert segs and segs[0] == (0, 9), segs
    segs2, _ = ce.build_segments(P[:9], confirm=True)
    assert segs2 == [], segs2                              # 只有缺口突破、没有反向分型：不能结束


def test_segment_confirm_extends_previous_segment():
    # 16 处特征序列分型成立，但下跌段在成立之前，17 越过了 16 且之后又创新低 12.5：
    # 线段被线段破坏不成立，上升段延续到 17
    P = [10, 12, 11, 14, 13, 16, 13.8, 15, 13, 17, 12.5, 16, 15, 16.5, 14]
    segs_c, _ = ce.build_segments(P, confirm=True)
    assert segs_c and segs_c[0] == (0, 9), segs_c
    segs_s, _ = ce.build_segments(P, confirm=False)
    assert segs_s[:2] == [(0, 5), (5, 10)], segs_s         # 只看特征序列：下跌段 16->12.5 内含 17（起点不是极值）


def _random_vertices(rng, n):
    P = [100.0]
    for k in range(n):
        step = rng.uniform(0.3, 3.0)
        P.append(P[-1] + (step if k % 2 == 0 else -step))
    return P


def test_segment_properties_random():
    rng = random.Random(20261012)
    for trial in range(400):
        P = _random_vertices(rng, rng.randint(30, 260))
        segs, cur = ce.build_segments(P, confirm=True)
        for k, (s, e) in enumerate(segs):
            assert e - s >= 3 and (e - s) % 2 == 1, (trial, s, e)
            up = P[e] > P[s]
            inner = P[s:e + 1]
            if up:
                assert P[e] >= max(inner) and P[s] <= min(inner), (trial, s, e)
            else:
                assert P[e] <= min(inner) and P[s] >= max(inner), (trial, s, e)
            if k:
                assert segs[k - 1][1] == s, (trial, segs[k - 1], (s, e))
                assert (P[segs[k - 1][1]] > P[segs[k - 1][0]]) != up
        if segs and cur:
            assert cur[0] == segs[-1][1]


# ----------------------------------------------------------------------------- 中枢
def test_pivot_enter_three_constituents_leave():
    V = [5, 10, 7, 9, 6.5, 8.5, 7.2, 12, 9.5, 11]
    set_df1(len(V))
    piv, tails = ce.get_pivot(lines_from_prices(V))
    assert len(piv) == 1, len(piv)
    p = piv[0]
    assert (p.zg, p.zd) == (9, 7), (p.zg, p.zd)            # 前三段 (10-7, 7-9, 9-6.5) 的重叠
    assert (p.dd, p.gg) == (6.5, 10), (p.dd, p.gg)         # 全部组成段（不含离开段 7.2->12）
    assert p.n_constituents == 5 and p.start_index == 1 and p.end_index == 6
    assert (p.leave_start_price, p.leave_end_price) == (7.2, 12)
    assert p.aft_l_price == 9.5 and p.finished == 1        # 9.5 > ZG：三买位置


def test_pivot_needs_three_constituents_besides_leave():
    # 三段重叠，但第三段 9->6 已经离开（下一段 6->6.8 回不到 [7,9]）：组成段只有两段，不算中枢
    V = [5, 10, 7, 9, 6, 6.8, 5.5]
    set_df1(len(V))
    piv, _ = ce.get_pivot(lines_from_prices(V))
    assert piv == [], [(p.zg, p.zd) for p in piv]


def test_pivot_level_up_uses_three_groups():
    V = [1, 10, 5, 9, 6, 8.5, 5.5, 9.5, 6.2, 8.8, 5.8, 9.2, 6.5, 20, 15]
    set_df1(len(V))
    piv, _ = ce.get_pivot(lines_from_prices(V))
    assert len(piv) == 1
    p = piv[0]
    assert p.level == 2 and (p.zg, p.zd) == (9.5, 5.8), (p.level, p.zg, p.zd)
    assert (p.dd, p.gg) == (5, 10) and p.n_constituents == 11 and p.aft_l_price == 15


def test_pivot_scan_continues_after_capped_pivot():
    V = [1, 10]
    for k in range(32):
        V.append(5 if k % 2 == 0 else 9)
    V += [30, 25, 29, 26, 28.5, 25.5, 40, 35]
    set_df1(len(V))
    piv, _ = ce.get_pivot(lines_from_prices(V))
    assert len(piv) >= 2 and piv[0].finished == 0.5, [(p.finished, p.zg, p.zd) for p in piv]
    assert any(p.zd >= 25 for p in piv[1:])


# ----------------------------------------------------------------------------- 接口
def _random_bars(n, seed=1):
    rng = np.random.default_rng(seed)
    c = 20 * np.exp(np.cumsum(rng.normal(0, 0.002, n)))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * (1 + rng.uniform(0, 0.001, n)); l = np.minimum(o, c) * (1 - rng.uniform(0, 0.001, n))
    t = pd.date_range('2026-01-05 09:31', periods=n, freq='min').strftime('%Y-%m-%d %H:%M:%S')
    return pd.DataFrame({'trade_time': t, 'open': o.round(2), 'close': c.round(2), 'low': l.round(2), 'high': h.round(2),
                         'datetime': np.arange(n)})


def test_buy_sell_interface_and_no_db():
    df = _random_bars(6000)
    fx = ce.make_fenxing('X', '20260105', df, '1min')
    lines = []
    for lv in range(3):
        r = quiet_buy_sell('X', '20260105', fx.copy(), '1min', lv, lines)
        assert r is not None and len(r) == 5
        df1, lines_arr, pro_a_arr, tails, buy_list = r
        assert lines_arr and set(lines_arr[0]) == {'start_index', 'start_price', 'end_index', 'end_price',
                                                   'start_time', 'end_time'}
        assert all(a['end_index'] == b['start_index'] for a, b in zip(lines_arr, lines_arr[1:]))
        assert isinstance(buy_list, list) and isinstance(tails, dict)
        lines = lines_arr
    assert 'db.basic.DayRecordModel' not in sys.modules     # PERSIST_DEFAULT=False 时不碰数据库


def test_real_data_definitions():
    path = os.path.join(PARENT, 'cl_testdata', '001317.SZ.csv.gz')
    if not os.path.exists(path):
        print('    (跳过：没有 cl_testdata/001317.SZ.csv.gz)')
        return
    bars = pd.read_csv(path)
    bars['datetime'] = bars.index
    fx = ce.make_fenxing('X', 'd', bars, '1min')
    P = fx.reset_index(drop=True)
    lo, hi = P['low'].values, P['high'].values
    old_base = ce.LEVEL_BASE
    ce.LEVEL_BASE = 'bi'
    try:
        lines, levels = [], []
        for lv in range(4):
            r = quiet_buy_sell('X', 'd', fx.copy(), '1min', lv, lines)
            lines = r[1]
            levels.append(lines)
    finally:
        ce.LEVEL_BASE = old_base
    bi = levels[0]
    start_bad = 0
    for l in bi[:-1]:
        s, e = l['start_index'], l['end_index']
        assert e - s >= ce.MIN_BI_GAP
        if l['end_price'] > l['start_price']:
            assert l['end_price'] >= hi[s:e + 1].max() - 1e-9          # 笔的终点必须是极值
            start_bad += l['start_price'] > lo[s:e + 1].min() + 1e-9
        else:
            assert l['end_price'] <= lo[s:e + 1].min() + 1e-9
            start_bad += l['start_price'] < hi[s:e + 1].max() - 1e-9
    # 起点：密集小锯齿里间隔 >=4 的约束下不一定存在处处极值的划分（chan.py 同样只要求终点），允许极少数
    assert start_bad <= 0.03 * len(bi), (start_bad, len(bi))
    for lv in (1, 2, 3):
        sub = levels[lv - 1]
        vi = [sub[0]['start_index']] + [l['end_index'] for l in sub]
        vp = [sub[0]['start_price']] + [l['end_price'] for l in sub]
        pos = {x: k for k, x in enumerate(vi)}
        for l in levels[lv][:-2]:                          # 最后两条是未完成段/尾段
            a, b = pos[l['start_index']], pos[l['end_index']]
            assert b - a >= 3, (lv, l)
            inner = vp[a:b + 1]
            if l['end_price'] > l['start_price']:
                assert l['end_price'] >= max(inner) and l['start_price'] <= min(inner), (lv, l)
            else:
                assert l['end_price'] <= min(inner) and l['start_price'] >= max(inner), (lv, l)


# ----------------------------------------------------------------------------- runner
if __name__ == '__main__':
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print('PASS', name)
        except Exception:
            failed += 1
            print('FAIL', name)
            traceback.print_exc()
    print('%d/%d passed' % (len(tests) - failed, len(tests)))
    sys.exit(1 if failed else 0)
