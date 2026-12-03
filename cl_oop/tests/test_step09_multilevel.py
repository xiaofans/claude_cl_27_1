# -*- coding: utf-8 -*-
"""
Step 9 对照测试：多周期联立与区间套（L91 第12–20段、L27 第4–5段、L102 第11段、L81 第25段、L35 第13段、L17 第15段、L44 第4段）。
2026-11-01 起 Step 9 改为原文的递归路线（chanlun_oop/recursive.py，tests/test_step09_recursive.py）；每个周期各画各的线段的
多周期联立（MultiLevelAnalyzer）保留作对照，这里的测试照旧。

    · 时间对齐：逐根合成的大周期K线与 Resampler 完全相同；大周期只看到已经走完的K线（周线要等下一周的第一根）；
      每一级的结果与单独分析该周期的K线表相同（多周期联立：每个周期各自是一个显微镜，L63）；前缀一致（没有未来函数）；
    · L91 笔状态矩阵：第16段的四个等级（下跌里最恶劣 … 第四恶劣、有可能出现转机）与上涨的对称；第14–15段"病"的阶段；
      第13段（大一级 (1,1)→(1,0) 时小一级至少出现 (1,0) 或 (-1,1)）与 L102 第11段（高级别的改变先从低级别开始）的检验；
      小警告只在一根大周期K线里（第14段"不足以破坏5分钟的结构"）；
    · 区间套（L27 第5段）：小一级的背驰段要以同一个极值为终点、在大一级背驰段里面；当下的跨周期链与事后按买卖点连起来的链；
    · 买卖点的级别关系（L35、L17 第15段）、小背驰-大转折（L44）在真实数据上的检验。
"""
from bisect import bisect_left

import pandas as pd

from _helpers import local_data_path, run_module, skip
from chanlun_oop import ChanAnalyzer
from chanlun_oop.core.multilevel import (CrossNest, StateMatrix, diagnose, live_chain, match_record, sweep_pair,
                                         turn_checks)
from chanlun_oop.core.stroke_state import DOWN_BOTTOMING, DOWN_EXTENDING, UP_EXTENDING, UP_TOPPING
from chanlun_oop.data import LocalCsvSource, Resampler
from chanlun_oop.data.aggregate import BarAggregator, aggregate_frame
from chanlun_oop.multilevel import MultiLevelAnalyzer


# ============================================================================ 工具
def trading_minutes(days, start='2025-03-03'):
    """从 start 起 days 个交易日（跳过周末）的 1 分钟K线时刻：09:30（集合竞价）、09:31 … 11:30、13:01 … 15:00。"""
    out = []
    d = pd.Timestamp(start)
    n = 0
    while n < days:
        if d.weekday() < 5:
            base = d.normalize()
            out.append(base + pd.Timedelta(hours=9, minutes=30))
            out.extend(base + pd.Timedelta(hours=9, minutes=30 + k) for k in range(1, 121))
            out.extend(base + pd.Timedelta(hours=13, minutes=k) for k in range(1, 121))
            n += 1
        d += pd.Timedelta(days=1)
    return out


def minute_frame(days, seed=7, start='2025-03-03', drop=()):
    """随机游走的 1 分钟K线表（价格两位小数），drop：去掉的K线序号（模拟缺数据）。"""
    import random
    rng = random.Random(seed)
    times = trading_minutes(days, start)
    rows, p = [], 20.0
    trend = 0.0
    for i, t in enumerate(times):
        if i % 600 == 0:
            trend = rng.choice([-0.012, -0.006, 0.0, 0.006, 0.012])
        p = max(2.0, p + trend + rng.choice([-3, -2, -1, 0, 1, 2, 3]) * 0.01)
        h, l = round(p + rng.choice([0, 1, 2, 3]) * 0.01, 2), round(p - rng.choice([0, 1, 2, 3]) * 0.01, 2)
        o, c = round(rng.uniform(l, h), 2), round(rng.uniform(l, h), 2)
        if i not in drop:
            rows.append((t, o, h, l, c, 100.0))
    return pd.DataFrame(rows, columns=['time', 'open', 'high', 'low', 'close', 'volume'])


class FakeClock:
    """只有时间对照的"多级别分析器"：spans[级别] = 每根K线由哪几根基础K线组成。"""

    def __init__(self, spans):
        self.spans = spans

    def bar_span(self, level, k):
        return self.spans[level][k]

    def base_index(self, level, k):
        return self.spans[level][k][1]

    def level_index(self, level, i):
        return bisect_left([b for a, b in self.spans[level]], i)


def _same_frames(a, b):
    import numpy as np
    return len(a) == len(b) and (a['time'].values == b['time'].values).all() and all(
        np.allclose(a[c].values, b[c].values) for c in ('open', 'high', 'low', 'close', 'volume'))


# ============================================================================ 时间对齐
def test_aggregator_matches_resampler():
    """逐根合成与批量的 Resampler 逐根相同（同一个分组函数）：5、15、30、60 分钟、日、周、月；缺了一组的最后一分钟也一样。"""
    df = minute_frame(12, drop=(4, 300, 1203))                 # 09:34、某组最后一分钟等缺失
    for f in ('5min', '15min', '30min', '60min', 'D', 'W', 'M'):
        assert _same_frames(aggregate_frame(df, f), Resampler.resample(df, f)), f
    if local_data_path('300308.SZ') is not None:
        real = LocalCsvSource().get_bars('300308.SZ', '1min').iloc[:30000]
        for f in ('5min', '30min', 'D', 'W'):
            assert _same_frames(aggregate_frame(real, f), Resampler.resample(real, f)), f


def test_aggregator_hands_over_only_finished_bars():
    """大周期只拿到已经走完的K线：5 分钟在它的结束时刻交出；缺了最后一分钟，等下一组的第一根才交出；
    周线要等下一周的第一根（哪天是一周最后一个交易日事先不知道），交出的K线标在该周最后一个交易日的 15:00。"""
    df = minute_frame(8, drop=(9,))                             # 第一天 09:39 缺失
    a5, aw = BarAggregator('5min'), BarAggregator('W')
    got5, gotw = [], []
    for i, r in enumerate(df.itertuples(index=False)):
        for bar, first, last in a5.update(r, i):
            got5.append((i, bar['time'], first, last))
        for bar, first, last in aw.update(r, i):
            gotw.append((i, bar['time'], first, last))
    t0 = df['time'].iloc[0].normalize()
    assert got5[0] == (5, t0 + pd.Timedelta('09:35:00'), 0, 5)            # 09:30 并入第一组，09:35 那一根交出
    i40 = next(k for k, x in enumerate(got5) if x[1] == t0 + pd.Timedelta('09:40:00'))
    assert got5[i40][0] == got5[i40][3]                                    # 09:40 那一根到了就交出（09:39 缺了不影响）
    assert len(gotw) == 1                                                  # 8 个交易日：第一周的周线在第二周第一根K线时交出
    i, t, first, last = gotw[0]
    assert df['time'].iloc[i].weekday() == 0 and t.weekday() == 4 and t.hour == 15 and last == i - 1
    assert aw.pending is not None and aw.pending.first == i                # 第二周还没走完，没有交出


def test_levels_equal_standalone_analyzers():
    """多周期联立：每个周期各自是一个显微镜（L63），每一级的结果与单独分析该周期的K线表完全相同；时间对照前后一致。"""
    df = minute_frame(24, seed=11)
    ml = MultiLevelAnalyzer.from_dataframe(df, ('1min', '5min', '30min'), symbol='RND')
    for f in ('1min', '5min', '30min'):
        sa = ChanAnalyzer.from_dataframe(Resampler.resample(df, f), symbol='RND', freq=f)
        m = ml[f]
        assert len(sa.raw_bars) == len(m.raw_bars), f
        assert [str(x) for x in sa.strokes] == [str(x) for x in m.strokes], f
        assert [str(x) for x in sa.segments] == [str(x) for x in m.segments], f
        assert [str(x) for x in sa.pivots] == [str(x) for x in m.pivots], f
        assert [str(x) for x in sa.bsps] == [str(x) for x in m.bsps], f
    n = len(ml.raw_bars)
    for f in ('5min', '30min'):
        sp = ml.spans[f]
        assert sp[0][0] == 0 and all(sp[k][0] == sp[k - 1][1] + 1 for k in range(1, len(sp)))
        for k in (0, len(sp) // 2, len(sp) - 1):
            a, b = ml.bar_span(f, k)
            assert ml.level_index(f, a) == k == ml.level_index(f, b) and ml.base_index(f, k) == b
            bar = ml[f].raw_bars[k]
            assert bar.high == max(x.high for x in ml.raw_bars[a:b + 1]) and bar.low == min(x.low for x in ml.raw_bars[a:b + 1])
            x = ml.extreme_base(f, k, -1)
            assert ml.raw_bars[x].high == bar.high and all(ml.raw_bars[j].high < bar.high for j in range(a, x))
    assert ml.level_index('30min', n - 1) <= len(ml['30min'].raw_bars)


def test_prefix_consistency_no_future():
    """当下性：只喂前 N 根 1 分钟K线时的笔状态矩阵记录、各级的K线与笔，与喂完全部时前 N 根里的相同（L65）。"""
    df = minute_frame(16, seed=5)
    full = MultiLevelAnalyzer.from_dataframe(df, ('1min', '5min', '30min'))
    for n in (1500, 2900):
        part = MultiLevelAnalyzer.from_dataframe(df.iloc[:n], ('1min', '5min', '30min'))
        assert [c for c in full.matrix.log if c.at < n] == part.matrix.log
        for f in ('5min', '30min'):
            k = len(part[f].raw_bars)
            assert [b for b in full[f].raw_bars[:k]] == part[f].raw_bars
            assert full.closed_at[f][:k] == part.closed_at[f]
        assert [(i, c.signature) for i, c in full.nest_log if i < n] == [(i, c.signature) for i, c in part.nest_log]


# ============================================================================ L91 笔状态矩阵
def test_grades_L91_16():
    """L91 第16段：周线 (-1,1)+日线 (-1,1) 最恶劣，(-1,1)+(-1,0) 次恶劣，(-1,0)+(-1,1) 第三恶劣，(-1,0)+(-1,0) 第四恶劣、
    "有可能出现转机"；上涨反过来（对称推出）。小一级反向时不分等级。"""
    g = lambda h, l: diagnose('W', 'D', h, l)
    assert g(DOWN_EXTENDING, DOWN_EXTENDING).grade == 1 and '最恶劣' in g(DOWN_EXTENDING, DOWN_EXTENDING).grade_label
    assert g(DOWN_EXTENDING, DOWN_BOTTOMING).grade == 2 and '次恶劣' in g(DOWN_EXTENDING, DOWN_BOTTOMING).grade_label
    assert g(DOWN_BOTTOMING, DOWN_EXTENDING).grade == 3 and '第三恶劣' in g(DOWN_BOTTOMING, DOWN_EXTENDING).grade_label
    p4 = g(DOWN_BOTTOMING, DOWN_BOTTOMING)
    assert p4.grade == 4 and '转机' in p4.grade_label and p4.stage == 'turning'
    assert g(UP_EXTENDING, UP_EXTENDING).grade == 1 and '最强' in g(UP_EXTENDING, UP_EXTENDING).grade_label
    assert g(UP_TOPPING, UP_TOPPING).grade == 4
    assert g(DOWN_EXTENDING, UP_EXTENDING).grade is None and g(UP_TOPPING, DOWN_EXTENDING).grade is None
    assert diagnose('W', 'D', None, UP_EXTENDING) is None
    assert 'L91 第16段' in g(DOWN_BOTTOMING, DOWN_EXTENDING).text()


def test_stages_L91_14_15():
    """L91 第14–15段（以 5 分钟 (1,1) 为例）：1 分钟 (1,0) 是小警告；1 分钟的 (1,0) 被确认（转为 (-1,1)）是重要警告；
    1 分钟 (-1,1) 导致 5 分钟 (1,0) 在形成中，是欲病向已病发展。两级同向延伸时小一级的波动没有价值（第12段）。"""
    d = lambda h, l: diagnose('5min', '1min', h, l).stage
    assert d(UP_EXTENDING, UP_EXTENDING) == 'calm'
    assert d(UP_EXTENDING, UP_TOPPING) == 'warn'
    assert d(UP_EXTENDING, DOWN_EXTENDING) == 'alert' and d(UP_EXTENDING, DOWN_BOTTOMING) == 'alert'
    assert d(UP_TOPPING, DOWN_EXTENDING) == 'sick'
    assert d(UP_TOPPING, UP_EXTENDING) == 'hold'
    assert d(DOWN_EXTENDING, DOWN_BOTTOMING) == 'warn' and d(DOWN_BOTTOMING, UP_EXTENDING) == 'sick'   # 对称
    p = diagnose('5min', '1min', UP_EXTENDING, UP_TOPPING)
    assert 'L91 第14段' in p.text() and '小警告' in p.text()


def _matrix(changes, freqs=('1min', '5min')):
    m = StateMatrix(freqs)
    for at, lv, frm, to, passed, bar, *ref in changes:
        m.record(at, lv, frm, to, passed, bar, ref[0] if ref else None)
    return m


def test_matrix_state_at_and_visited():
    """矩阵按基础K线记下各级的状态；visited 给出一段时间里到过的状态（含一根K线内经过的）。"""
    m = _matrix([(0, '1min', None, UP_EXTENDING, (), 0), (3, '1min', UP_EXTENDING, UP_TOPPING, (), 3),
                 (7, '1min', UP_TOPPING, DOWN_BOTTOMING, (DOWN_EXTENDING,), 7)])
    assert m.state_at('1min', 2) == UP_EXTENDING and m.state_at('1min', 3) == UP_TOPPING
    assert m.state_at('1min', 9) == DOWN_BOTTOMING and m.state_at('1min', -1) is None
    assert m.visited('1min', 2, 7) == [UP_EXTENDING, UP_TOPPING, DOWN_EXTENDING, DOWN_BOTTOMING]
    assert m.visited('1min', 3, 6) == [UP_TOPPING]
    assert m.code() == '1min(-1,0) 5min—'


def test_turn_checks_L91_13_and_L102():
    """L91 第13段：大一级 (1,1)→(1,0) 时，小一级至少出现过 (1,0) 或 (-1,1)，绝大多数是 (-1,1)；
    L102 第11段：大一级转向之前，小一级先转向。这里构造四种情形，检验分类。"""
    U, T, D = UP_EXTENDING, UP_TOPPING, DOWN_EXTENDING
    clock = FakeClock({'5min': [(0, 4), (5, 9), (10, 14), (15, 19), (20, 24), (25, 29)], '1min': [(i, i) for i in range(30)]})
    m = _matrix([
        (0, '1min', None, U, (), 0), (4, '5min', None, U, (), 0),
        (6, '1min', U, T, (), 6), (7, '1min', T, D, (), 7),                 # 1 分钟先转向
        (9, '5min', U, T, (), 1),                                           # 5 分钟 (1,1)→(1,0)：小一级到过反向
        (11, '1min', D, U, (), 11), (14, '5min', T, U, (), 2),              # 5 分钟的分型构造失败
        (16, '1min', U, T, (), 16),
        (19, '5min', U, T, (), 3),                                          # 小一级只到过 (1,0)
        (21, '1min', T, U, (), 21),
        (24, '5min', T, D, (), 4, (20, 24)),                               # 5 分钟转向，极值在 #20 之后小一级没有转向
        (25, '1min', U, D, (), 25),
    ], ('1min', '5min'))
    tc = turn_checks(m, clock, '5min', '1min')
    tops = [t.verdict for t in tc if t.kind == 'top']
    turns = [t for t in tc if t.kind == 'turn']
    assert tops == ['reversed', 'topping'], tops
    assert len(turns) == 1 and turns[0].verdict == 'lagged' and turns[0].now == U
    m2 = _matrix([(0, '1min', None, U, (), 0), (4, '5min', None, U, (), 0), (8, '1min', U, D, (T,), 8),
                  (9, '5min', U, D, (T,), 1, (6, 9))], ('1min', '5min'))
    tc2 = turn_checks(m2, clock, '5min', '1min')
    assert [(t.kind, t.verdict) for t in tc2] == [('top', 'reversed'), ('turn', 'led')]   # 一根K线内走完 (1,0)，也算


def test_warning_episodes_and_stroke_life_L91_14_15():
    """L91 第14段：小一级的 (1,0) 只出现在一根大周期K线里，又回到 (1,1)，"不足以破坏5分钟的结构"（one_bar）；
    跨了两根才回去的不算；转为 (-1,1) 是确认。第15段：大一级转向前，组合依次经过小警告、重要警告、欲病向已病发展。"""
    U, T, D = UP_EXTENDING, UP_TOPPING, DOWN_EXTENDING
    clock = FakeClock({'5min': [(0, 4), (5, 9), (10, 14), (15, 19), (20, 24), (25, 29), (30, 34)],
                       '1min': [(i, i) for i in range(35)]})
    m = _matrix([
        (0, '1min', None, U, (), 0), (4, '5min', None, U, (), 0),
        (5, '1min', U, T, (), 5), (7, '1min', T, U, (), 7),               # 同一根 5 分钟K线里回去：one_bar
        (9, '1min', U, T, (), 9), (11, '1min', T, U, (), 11),             # 跨两根
        (16, '1min', U, T, (), 16), (17, '1min', T, D, (), 17),           # 确认
        (19, '5min', U, T, (), 3), (24, '5min', T, D, (), 4, (15, 24)),    # 欲病向已病发展 → 已病
    ], ('1min', '5min'))
    eps, lives = sweep_pair(m, clock, '5min', '1min')
    assert [(e.outcome, e.one_bar) for e in eps] == [('failed', True), ('failed', False), ('confirmed', False)]
    done = [x for x in lives if x.end is not None]
    assert len(done) == 1 and done[0].d == 1
    assert done[0].stages == ('calm', 'warn', 'alert', 'sick') and done[0].last == 'sick'


# ============================================================================ 区间套
class _Pt:
    def __init__(self, raw_index, price):
        self.raw_index, self.price = raw_index, price


class _Leg:
    def __init__(self, a, pa, b, pb):
        self.start, self.end = _Pt(a, pa), _Pt(b, pb)


class _Rec:
    def __init__(self, index, d, a, pa, b, pb, closed=None):
        self.index, self.direction, self.c, self.closed_at = index, d, _Leg(a, pa, b, pb), closed

    @property
    def is_open(self):
        return self.closed_at is None


def test_match_record_inside_L27_4_5():
    """L27 第4–5段：次级别的背驰段"一定在季度线的背驰段里，而且区间比之小"。小一级里匹配的离开：同一方向、终点落在
    大一级 c 的终点那根K线里、价格相同；起点在大一级 c 的起点之后才算"在里面"；有几条时取还在走的。"""
    clock = FakeClock({'1min': [(i, i) for i in range(200)]})
    clock.closed_at = {'1min': list(range(200))}
    recs = [_Rec(0, 1, 10, 9.0, 60, 12.5, closed=70),                  # 更早的一次离开，终点不同
            _Rec(1, -1, 60, 12.5, 80, 11.0, closed=90),                 # 方向不同
            _Rec(2, 1, 90, 11.2, 121, 13.0, closed=150),                # 终点在那根K线里、价格相同，但已结束
            _Rec(3, 1, 100, 11.5, 122, 13.0),                           # 同上、还在走：优先
            _Rec(4, 1, 100, 11.5, 140, 13.6)]                           # 终点在那根大周期K线之后
    r, inside = match_record(clock, '1min', recs, 1, 13.0, (120, 125), 95)
    assert r is recs[3] and inside
    r, inside = match_record(clock, '1min', recs[:3], 1, 13.0, (120, 125), 95)
    assert r is recs[2] and not inside                                  # 起点 #90 在大一级 c 的起点 #95 之前
    assert match_record(clock, '1min', recs, 1, 13.1, (120, 125), 95) == (None, False)


def _real_ml(code, n):
    if local_data_path(code) is None:
        skip('没有本地数据 %s' % code)
    df = LocalCsvSource().get_bars(code, '1min').iloc[:n]
    return MultiLevelAnalyzer.from_dataframe(df, ('1min', '5min', '30min'), symbol=code)


def test_point_chain_real_data_L27_5():
    """L27 第5段的事后版本：300308 30 分钟的盘卖 658.8，往下 5 分钟、1 分钟在同一个极值上都是背驰点（盘整背驰点）；
    越小的级别越早成立（"1分钟的背驰段，一般就是以分钟计算的事情"）。"""
    ml = _real_ml('300308.SZ', 56000)
    p = next(q for q in ml['30min'].bsps if q.kind.cls == 0 and abs(q.price - 658.8) < 1e-6)
    ch = ml.chain('30min', p)
    assert [n.level for n in ch] == ['30min', '5min', '1min']
    assert all(abs(n.point.price - 658.8) < 1e-6 and n.point.side == p.side for n in ch)
    lags = [n.lag for n in ch]
    assert lags[0] > lags[1] > lags[2] > 0, lags
    assert len({n.extreme for n in ch}) == 1                            # 同一根 1 分钟K线上的极值


def test_live_chain_and_describe_real_data():
    """当下的跨周期区间套：从最大一级当下的离开开始，逐级找同一个极值上的离开；每一层的终点价格相同、方向相同；
    describe_now 写出矩阵、相邻两级的组合（带出处）、各级的中枢位置与区间套。"""
    ml = _real_ml('300308.SZ', 56000)
    assert ml.nest_log, '应当记下区间套的变化'
    for i, ch in ml.nest_log[-30:]:
        nodes = [nd for nd in ch.nodes if nd.record is not None and nd.state != 'ahead']
        assert len({round(nd.price, 6) for nd in nodes}) <= 1           # 记录会原地更新，比较那一刻的快照
        assert len({nd.record.direction for nd in nodes}) <= 1
        assert all(nd.span[0] <= nd.span[1] for nd in nodes)
    ch = ml.nest()
    assert isinstance(ch, CrossNest) and ch.signature == live_chain(ml, ml.freqs).signature
    text = ml.describe_now()
    assert 'L91 笔状态矩阵' in text and 'L91 第1' in text and '30min：' in text and '1min：' in text


def test_l91_checks_real_data():
    """真实数据上：L91 第13段（大一级 (d,1)→(d,0) 时小一级至少出现 (d,0) 或反向）一次不差；绝大多数到过反向；
    L102 第11段（大一级转向前小一级先转向）绝大多数成立；转向前最后的阶段多数是"欲病向已病发展"（第15段）。"""
    ml = _real_ml('300308.SZ', 40000)
    for hi, lo in ml.adjacent():
        tc = ml.turn_checks(hi, lo)
        tops = [t.verdict for t in tc if t.kind == 'top']
        turns = [t.verdict for t in tc if t.kind == 'turn']
        assert tops and tops.count('none') == 0
        assert tops.count('reversed') > 0.6 * len(tops)
        assert turns.count('led') > 0.95 * len(turns)
        eps, lives = ml.sweep(hi, lo)
        done = [x for x in lives if x.end is not None]
        assert sum(1 for x in done if x.last == 'sick') > 0.8 * len(done)
        assert any(e.one_bar for e in eps)


def test_links_and_small_to_large_real_data():
    """买卖点的级别关系（L35 第13段）：大一级点的极值几乎都是小一级线段的端点；L44 的情形字段前后一致。"""
    ml = _real_ml('300418.SZ', 60000)
    links = [L for L in ml.links('5min', '1min') if L.hp.was_ended]
    assert links
    for L in links:
        a, b = ml.bar_span('5min', L.hp.point_at)
        for q in L.lps:
            assert q.side == L.hp.side and abs(q.price - L.hp.price) < 1e-6 and a <= ml.base_index('1min', q.point_at) <= b
    cases = ml.small_to_large('5min', '1min')
    for x in cases:
        assert x.extreme < x.back < x.limit                              # 极值之后、没有再创新极值就回到 B
        assert not x.record.last.is_candidate and x.record.last.third     # c 含第三类买卖点、本级别不是背驰段
        assert x.ok == (x.third is not None and x.extreme < x.third_at < x.limit)
        assert not x.ok or x.ok_around                                    # c′ 自己的第三类买卖点也是"围绕 c′"的
        bars = ml.raw_bars[x.extreme + 1:x.back + 1]
        d = x.record.direction
        assert all((b.high <= x.record.c.end.price) if d > 0 else (b.low >= x.record.c.end.price) for b in bars)


def test_events():
    """事件：'matrix'（某一级笔状态变了）、'nest'（当下的区间套变了）、'bar'。"""
    df = minute_frame(10, seed=3)
    ml = MultiLevelAnalyzer(('1min', '5min', '30min'))
    got = {'matrix': 0, 'nest': 0, 'bar': 0}
    for e in got:
        ml.on(e, lambda a, x, e=e: got.__setitem__(e, got[e] + 1))
    ml.feed_dataframe(df)
    assert got['bar'] == len(df) and got['matrix'] == len(ml.matrix.log) and got['nest'] == len(ml.nest_log)
    try:
        ml.on('nope', print)
        assert False
    except ValueError:
        pass


def test_iter_feed_equals_feed_dataframe():
    """iter_feed 逐根给出 MultiUpdate，与 feed_dataframe、逐根 feed 的结果相同。"""
    df = minute_frame(8, seed=5)
    a = MultiLevelAnalyzer.from_dataframe(df)
    b = MultiLevelAnalyzer()
    ups = list(b.iter_feed(df))
    assert [u.at for u in ups] == list(range(len(df)))
    assert [(c.at, c.level, c.to) for c in a.matrix.log] == [(c.at, c.level, c.to) for u in ups for c in u.changes]
    assert a.summary() == b.summary() and [x[0] for x in a.nest_log] == [x[0] for x in b.nest_log]


def test_multilevel_replay_data():
    """多周期联立的回放数据（viz/ml_player.py，对照用；页面的 Step 9 改为级别递归）：另起一个 MultiLevelAnalyzer 逐根重放，检查
    · 每一步正好是窗口里某一级笔状态变了、或当下的区间套变了的那根K线（第一步是窗口起点）；
    · 按尾部变化还原的各级笔、线段、中枢，与重放到那一刻时直接算的相同；区间套、状态矩阵、相邻两级的组合也相同；
    · 没有未来函数：每一步里所有的点都不晚于这一步的K线（大一级的K线走完才进来）；
    · 动作、说明、原文出处齐全，数据能转成 JSON；AlgorithmPlayer 原样带上（ml，页面不画）。"""
    import json
    from chanlun_oop.viz.ml_player import ACTION_LABEL, LevelSnapshot, MultiLevelReplay
    from chanlun_oop.viz.player import AlgorithmPlayer, QUOTES
    from _helpers import random_raws
    F = ('1min', '5min', '30min')
    df = minute_frame(50, seed=11)
    rep = MultiLevelReplay(df, F, symbol='RND')
    data = rep.build()
    json.dumps(data, ensure_ascii=False)
    m, S = data['meta'], data['steps']
    w0, w1 = m['start'], m['end']
    assert (w0, w1) == rep.window and 2000 <= w1 - w0 + 1 <= 3600 and m['top'] == rep.top in F[1:]
    assert S[0]['i'] == w0 and S[0]['a10'] == 'start' and 0 <= m['start_step'] < len(S)
    acts = [e['a10'] for e in S]
    assert set(acts) <= set(ACTION_LABEL) and {'st', 'top', 'turn', 'nest'} <= set(acts) and acts.count('start') == 1
    assert m['pairs'] == [['5min', '1min'], ['30min', '5min']] and len(m['checks']) == 2
    by_i = {e['i']: e for e in S}
    assert len(by_i) == len(S) and [e['i'] for e in S] == sorted(by_i)

    ml = MultiLevelAnalyzer(F, symbol='RND', track_nest=False)
    snap = None
    sig = live_chain(ml, F, rep.top).signature
    rows = {key: [[] for _ in F] for key in ('sk', 'sg', 'pv')}
    nest, ch, seen = None, None, 0
    for k, up in enumerate(ml.iter_feed(df)):
        if k > w1:
            break
        changed = False
        if k >= w0 and ml._nest_may_change(up.results):
            c2 = live_chain(ml, F, rep.top)
            changed, sig, ch = c2.signature != sig, c2.signature, c2
        elif k < w0 and k == w0 - 1:
            ch = live_chain(ml, F, rep.top)
            sig = ch.signature
        if k < w0:
            continue
        if ch is None:
            ch = live_chain(ml, F, rep.top)
        expect = k == w0 or bool(up.changes) or changed
        assert (k in by_i) == expect, (k, expect, up.changes, changed)
        if not expect:
            continue
        seen += 1
        e = by_i[k]
        if snap is None:
            snap = LevelSnapshot(ml, F, [ml.level_index(f, w0) for f in F])
        for li in range(len(F)):
            sk, sg, pv = snap.rows(li)
            for key, now_rows in (('sk', sk), ('sg', sg), ('pv', pv)):
                d = e[key][li]
                if d is not None:
                    rows[key][li] = rows[key][li][:d[0]] + d[1]
                assert rows[key][li] == now_rows, (k, key, li)
            for r in sk + sg:
                assert r[0] <= r[2] <= k, (k, li, r)                    # 没有未来函数
            for r in pv:
                assert r[1] <= k and r[2] <= k and (r[8] is None or r[8][1] <= k), (k, li, r)
        if 'ns' in e:
            nest = e['ns']
        assert nest == snap.nest(ch), k
        S_ = ml.matrix.states
        assert e['mx'] == [[int(S_[f].direction), S_[f].phase] if S_[f] is not None else None for f in F]
        for (hi, lo), pd in zip(ml.adjacent(), e['pd']):
            p = diagnose(hi, lo, S_[hi], S_[lo])
            assert pd == ([p.stage, p.grade or 0] if p is not None else None), (k, hi, lo)
        assert e['s10'] and e['pl'] and e['q10'] and all(q in QUOTES for q in e['q10']), e
        if e['a10'] in ('top', 'turn'):
            assert e.get('ck') and e['ck'][0][0] in ('L91 第13段', 'L102 第11段')
    assert seen == len(S)
    # 回放页面原样带上
    an = ChanAnalyzer(symbol='RND', freq='1min')
    for r in random_raws(300, 5):
        an.feed(r)
    assert AlgorithmPlayer(an, 50, 200, ml_data=data).build_data()['ml'] is data
    assert AlgorithmPlayer(an, 50, 200).build_data()['ml'] is None


if __name__ == '__main__':
    run_module(globals())
