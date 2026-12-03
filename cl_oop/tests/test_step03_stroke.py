# -*- coding: utf-8 -*-
"""
Step 3 测试：笔（L62、L65、L69、L77、2007-09-18 博文、L91）。

    · 成笔条件：共用K线、没有独立K线（旧笔）、原始K线不足 3 根（新笔）、顶不高于底（L77 第11段）；
    · L77 三步骤：同类更极端的延伸、相等保留先出现的、连续同类取最先一个；
    · 两个边角情形（2026-10-17 确认）：① 撤销（含做不成的两种情况、发生在第一笔、关闭开关）；② 终点必须是极值；
    · 已确认的笔可以证明不会再变：随机序列上逐前缀核对；
    · 笔状态（L91）：状态含义、连接规则（第11段）；
    · 性质：首尾相接、方向交替、距离、终点是区间极值；起点不是极值的笔，都能找到原因；
    · 批量 = 逐根；与 clfree 现有 chan_v3.build_strokes 逐个端点比对（旧笔、新笔）。

构造用例用 walk() 生成逐根移动 1 的中心价、bars_from_centers() 生成没有包含关系的K线，
合并K线 = 原始K线，分型就在拐点上，端点价格写成中心价（顶 = 中心 + 0.4，底 = 中心 - 0.4）。
"""
from _helpers import (walk, bars_from_centers, strokes_of, endpoints_of, raws, random_raws, local_data_path,
                      chan_v3_module, run_module, skip)
from chanlun_oop import (ChanAnalyzer, ChanConfig, Direction, IgnoreReason, Move, StrokeAction, StrokeMode,
                         StrokeStatus, UndoNote, build_strokes)
from chanlun_oop.core.stroke_state import (ALL_STATES, DOWN_BOTTOMING, DOWN_EXTENDING, NEXT, UP_EXTENDING,
                                           UP_TOPPING, allowed, path_between)
from chanlun_oop.data import LocalCsvSource, Resampler


def run(centers, **cfg):
    return strokes_of(bars_from_centers(centers), **cfg)


def events(results):
    return [r.stroke for r in results if r.stroke is not None]


def actions(results):
    return [(e.action, e.reason) for e in events(results)]


# ============================================================================ 成笔条件
def test_minimal_old_stroke_L62():
    """L62 第6段图5：顶和底之间还有一根K线，是一笔最基本的图形。底在第 2 根、顶在第 6 根，中间K线序号差 4。"""
    an, res = run(walk(12, 10, 14, 10))
    assert endpoints_of(an) == [(10, 'B'), (14, 'T')]
    s = an.strokes[0]
    assert isinstance(s, Move) and s.direction is Direction.UP and s.gap == 4 and s.bar_count == 5
    assert (s.low, s.high) == (9.6, 14.4)


def test_shared_bars_is_not_a_stroke_L62():
    """L62 第6段图3：顶和底共用一根K线，违反结合律，不算一笔（两种笔都不允许，2007-09-18 第4段）。"""
    for mode in ('old', 'new'):
        an, res = run(walk(12, 10, 12, 10), stroke_mode=mode)
        assert an.strokes == [] and (StrokeAction.IGNORE, IgnoreReason.SHARED_BARS) in actions(res)


def test_no_independent_bar_is_not_an_old_stroke_L77():
    """L62 第6段图4、L77 第11段：顶和底之间没有一根不属于两个分型的K线，旧笔不算。"""
    an, res = run(walk(12, 10, 13, 10))
    assert an.strokes == [] and (StrokeAction.IGNORE, IgnoreReason.NO_INDEPENDENT_BAR) in actions(res)


def test_new_stroke_counts_raw_bars_0918():
    """2007-09-18 第4段 新笔：不共用K线，且顶分型最高K线与底分型最低K线之间不考虑包含至少 3 根K线。
    这里合并后底、顶只差 3 根（旧笔不成），但中间有一根被包含的K线，按原始K线数，两者之间正好 3 根。"""
    pairs = [(11.4, 10.6), (10.4, 9.6),                 # 0 左、1 底
             (11.4, 10.6), (11.2, 10.8),                # 2 上升，3 被 2 包含（合并）
             (12.4, 11.6), (13.4, 12.6), (12.4, 11.6)]  # 4 上升、5 顶、6 下降
    old, res_old = strokes_of(raws(pairs))
    new, res_new = strokes_of(raws(pairs), stroke_mode='new')
    assert old.strokes == [] and (StrokeAction.IGNORE, IgnoreReason.NO_INDEPENDENT_BAR) in actions(res_old)
    assert len(new.strokes) == 1
    s = new.strokes[0]
    assert s.gap == 3 and s.end.raw_index - s.start.raw_index - 1 == 3
    pairs2 = pairs[:3] + pairs[4:]                       # 去掉被包含的那根：原始K线只剩 2 根
    new2, res2 = strokes_of(raws(pairs2), stroke_mode='new')
    assert new2.strokes == [] and (StrokeAction.IGNORE, IgnoreReason.TOO_FEW_RAW_BARS) in actions(res2)


def test_price_condition_L77():
    """L77 第11段：顶分型最高那K线的区间至少要有一部分高于底分型最低那K线的区间，"顶都在低的范围内"不可接受。
    底分型中间是一根很长的K线 [8, 13]，之后的顶 [11.5, 12.5] 整个落在它的范围里。"""
    pairs = [(14, 9), (13, 8), (13.5, 8.5),             # 0 左、1 底（长K线）、2 上升
             (13.2, 8.4), (12.2, 8.3),                  # 3、4 下降（低点仍高于底）
             (12.3, 11.0), (12.5, 11.5), (12.4, 11.1)]  # 5 上升、6 顶（在底的范围内）、7 下降
    an, res = strokes_of(raws(pairs))
    tops = [e for e in events(res) if e.fractal.is_top and e.anchor is not None and e.anchor.is_bottom]
    assert an.strokes == [] and tops and tops[-1].reason is IgnoreReason.PRICE_CONDITION


# ============================================================================ L77 三步骤
def test_higher_top_extends_the_stroke_L77_step2():
    """L77 第19段 步骤二：同类分型，后面的顶更高，只保留后面的。"""
    an, res = run(walk(12, 10, 14, 12, 16, 11))
    assert endpoints_of(an)[:2] == [(10, 'B'), (16, 'T')]
    assert StrokeAction.EXTEND in [a for a, _ in actions(res)]


def test_equal_tops_keep_the_first_L77():
    """L77 第19、21段：相等的先保留；连续的顶中取最先一个和新出现的底连成一笔。"""
    an, res = run(walk(12, 10, 14, 12, 14, 8, 9))
    assert endpoints_of(an) == [(10, 'B'), (14, 'T'), (8, 'B')]
    assert an.strokes[0].end.raw_index == 6                            # 第一个 14
    assert (StrokeAction.IGNORE, IgnoreReason.NOT_BEYOND) in actions(res)


def test_lower_bottom_without_a_stroke_between_L77():
    """L77 第13段："一个底不经过一个顶后就有一个更低的底，这是最典型的笔没完成的情况"——向下笔延伸到更低的底。"""
    an, res = run(walk(9, 16, 12, 14, 10, 13))
    assert endpoints_of(an) == [(16, 'T'), (10, 'B')]


def test_uniqueness_by_steps_L77():
    """L77 第12–16段：笔的划分唯一。同一序列逐根处理、批量处理，以及任意顺序的配置对象，结果相同。"""
    data = random_raws(2000, 42)
    a, _ = strokes_of(data)
    b = build_strokes(a.merged_bars, a.fractals)
    key = lambda S: [(s.start.raw_index, s.end.raw_index, s.start.price, s.end.price) for s in S]
    assert key(a.strokes) == key(b)


def test_start_at_skips_earlier_fractals_L78_8():
    """划分起点（ChanConfig.start_at，2026-11-28）：L78 第8段，划分不必从第一根K线开始，从显著的高低点开始。笔从起点那根
    K线及以后的第一个分型开始，之前的分型不用；包含处理、分型照旧；批量 = 逐根。起点要正好是那个极值所在的K线：晚一根，
    那个分型就不用了。"""
    c = walk(10, 14, 11, 20, 13, 17, 8, 15, 11, 19, 12, 25, 16, 30)
    an, _ = run(c)
    assert endpoints_of(an)[:5] == [(20, 'T'), (13, 'B'), (17, 'T'), (8, 'B'), (15, 'T')]
    k = c.index(8.0)                                     # 最低点 8 所在的K线
    an2, _ = run(c, start_at=k)
    assert endpoints_of(an2) == endpoints_of(an)[3:]
    assert an2.strokes[0].start.raw_index == k and len(an2.fractals) == len(an.fractals)
    batch = build_strokes(an2.merged_bars, an2.fractals, ChanConfig(start_at=k))
    assert [(s.start.raw_index, s.end.raw_index) for s in batch] == \
           [(s.start.raw_index, s.end.raw_index) for s in an2.strokes]
    an3, _ = run(c, start_at=k + 1)
    assert endpoints_of(an3)[:2] == [(15, 'T'), (11, 'B')]


# ============================================================================ 边角情形 ①
def test_undo_when_price_exceeds_last_stroke_start():
    """边角情形①：向上笔 10→15 成立后，一根K线跌到 9（与 15 共用K线、成不了笔），但已跌破这一笔的起点 10。
    撤销 10→15，前一笔 20→10 延伸到 9。"""
    an, res = run(walk(14, 20, 10, 15, [9], 12))
    assert endpoints_of(an) == [(20, 'T'), (9, 'B')]
    ev = events(res)[-1]
    assert ev.action is StrokeAction.UNDO and ev.reason is IgnoreReason.SHARED_BARS
    assert ev.removed.start.price == 9.6 and ev.removed.end.price == 15.4 and ev.replaced.price == 9.6
    assert '撤销' in ev.explain()


def test_undo_blocked_when_last_end_exceeds_previous_start():
    """撤销做不成①：最后一笔 10→22 的终点越过了再前一笔的起点 20，撤销后前一笔 20→9 的起点就不是极值。"""
    an, res = run(walk(14, 20, 10, 22, [9], 12))
    assert endpoints_of(an) == [(20, 'T'), (10, 'B'), (22, 'T')]
    ev = events(res)[-1]
    assert ev.action is StrokeAction.IGNORE and ev.undo_note is UndoNote.PREV_BEYOND


def test_undo_can_be_turned_off():
    an, res = run(walk(14, 20, 10, 15, [9], 12), stroke_undo_on_exceed=False)
    assert endpoints_of(an) == [(20, 'T'), (10, 'B'), (15, 'T')]
    assert events(res)[-1].action is StrokeAction.IGNORE and events(res)[-1].undo_note is None


def test_undo_on_the_first_stroke():
    """边角情形①发生在第一笔上：第一笔撤销，候选起点移到更低的 9。"""
    an, res = run(walk(12, 10, 15, [9], 12))
    assert an.strokes == [] and endpoints_of(an) == [(9, 'B')]
    assert events(res)[-1].action is StrokeAction.UNDO_START


# ============================================================================ 边角情形 ②
def test_end_must_be_the_extreme():
    """边角情形②：20 之后的底 15 太近被忽略，又出现不如它低、但距离足够的底 16——不以 16 成笔，等到更低的 14。"""
    centers = walk(14, 10, 20, [15], 18, 16, 17, 14, 15)
    an, res = run(centers)
    assert endpoints_of(an) == [(10, 'B'), (20, 'T'), (14, 'B')]
    at16 = [e for e in events(res) if e.fractal.raw_index == 20][0]
    assert at16.action is StrokeAction.IGNORE and at16.reason is IgnoreReason.NOT_EXTREME and at16.extreme == 14.6
    off, res_off = run(centers, stroke_require_extreme_end=False)
    at16 = [e for e in events(res_off) if e.fractal.raw_index == 20][0]
    assert at16.action is StrokeAction.NEW                           # 关掉开关：16 成笔，终点不是极值


# ============================================================================ 确认与当下性
def _key(s):
    return s.index, s.start.raw_index, s.end.raw_index, s.start.price, s.end.price


def test_confirmed_strokes_never_change():
    """已确认的笔（StrokeBuilder._refresh_status 的证明）在以后任何K线到来后都不变：逐根检查，30 组随机序列。"""
    for seed in range(30):
        an, seen = ChanAnalyzer(), {}
        for r in random_raws(2500, 300 + seed):
            an.feed(r)
            for s in an.strokes:
                if s.is_confirmed:
                    k = _key(s)
                    assert seen.setdefault(s.index, k) == k
        assert an.stroke_builder.counts['violations'] == 0
        final = {s.index: _key(s) for s in an.strokes}
        assert all(final[i] == k for i, k in seen.items())


def test_prefix_consistency():
    """任意前缀单独计算，已确认的笔与全量结果一致（L65 第9段：当下的分析和事后的分析是一样的）。"""
    data = random_raws(3000, 7)
    full, _ = strokes_of(data)
    fk = [_key(s) for s in full.strokes]
    for p in (50, 333, 1000, 1777, 2999):
        part, _ = strokes_of(data[:p])
        for s in part.strokes:
            if s.is_confirmed:
                assert fk[s.index] == _key(s)


def test_statuses():
    an, res = run(walk(14, 20, 10, 22, 12, 25, 15))                # 每一笔都创新高（低）
    st = [s.status for s in an.strokes]
    assert st[-1] is StrokeStatus.OPEN and all(x is StrokeStatus.CONFIRMED for x in st[:-2])
    assert all(s.confirmed_at is not None and s.confirmed_at >= s.created_at for s in an.strokes if s.is_confirmed)


# ============================================================================ L91 笔状态
def test_l91_states_on_a_clean_zigzag():
    """10→16→11→17：顶分型出现即 (1,0)；跌到能成笔的距离、创新低 (-1,1)；底分型出现 (-1,0)；涨到能成笔的距离 (1,1)。"""
    c = walk(12, 10, 16, 11, 17, 15)
    an, res = run(c)
    st = {r.raw.index: r.state for r in res}
    assert st[8] is None                                            # 第一笔还没成立
    assert st[9] == UP_TOPPING and st[11] == UP_TOPPING              # 16 处顶分型构造中，还没跌出一笔的距离
    assert st[12] == DOWN_EXTENDING and st[13] == DOWN_EXTENDING     # 顶分型确认，向下笔延伸
    assert st[14] == DOWN_BOTTOMING and st[16] == DOWN_BOTTOMING     # 11 处底分型构造中
    assert st[17] == UP_EXTENDING and st[19] == UP_EXTENDING
    assert st[20] == UP_TOPPING
    assert [str(x) for x in an.stroke_builder.tracker.sequence()] == ['(1,0)', '(-1,1)', '(-1,0)', '(1,1)', '(1,0)']


def test_l91_failed_top_returns_to_extending():
    """(1,0) → (1,1)：顶分型构造失败，价格又创新高（L91 第11段）。"""
    an, res = run(walk(12, 10, 16, 14, 18, 17))
    seq = [str(x) for x in an.stroke_builder.tracker.sequence()]
    assert seq[:3] == ['(1,0)', '(1,1)', '(1,0)']


def test_l91_transition_rules_on_random_and_real_data():
    """L91 第11段：(1,1) 只能接 (1,0)；(-1,1) 只能接 (-1,0)；(1,0) 接 (1,1) 或 (-1,1)；(-1,0) 接 (-1,1) 或 (1,1)。
    一根K线里跳过中间状态的，记录里补出经过的状态，展开后的序列必须完全符合规则。"""
    assert set(NEXT) == set(ALL_STATES)
    assert path_between(UP_EXTENDING, DOWN_EXTENDING) == [UP_TOPPING, DOWN_EXTENDING]
    seqs = []
    for seed in range(15):
        an, _ = strokes_of(random_raws(3000, 900 + seed))
        seqs.append(an.stroke_builder.tracker)
    path = local_data_path('002440.SZ')
    if path:
        df = LocalCsvSource().get_bars('002440.SZ', '1min')
        for freq in ('1min', '30min'):
            seqs.append(ChanAnalyzer.from_dataframe(Resampler.resample(df, freq)).stroke_builder.tracker)
    for tr in seqs:
        for seq in tr.segments():                                   # 没有笔的时候（数据开头）状态为 None，分段检查
            assert all(allowed(a, b) for a, b in zip(seq, seq[1:]))
        for t in tr.log:
            if t.frm is not None and t.to is not None:
                assert bool(t.passed) == (not allowed(t.frm, t.to))


# ============================================================================ 性质
def check_strokes(an):
    bars, S, mode = an.merged_bars, an.strokes, an.config.stroke_mode
    for a, b in zip(S, S[1:]):
        assert a.end is b.start and a.direction is not b.direction            # 首尾相接、方向交替
    for s in S:
        assert s.start.type is not s.end.type
        if mode is StrokeMode.OLD:
            assert s.gap >= 4
        else:
            assert s.gap >= 3 and s.end.raw_index - s.start.raw_index - 1 >= 3
        assert s.top.middle.high > s.bottom.middle.high                       # L77 第11段
        if s.skip_upto is not None:                                           # 边角情形③：极值当不了终点，② 不适用
            assert an.config.stroke_skip_blocked_extreme and s.start.index < s.skip_upto < s.end.index
            continue
        seg = bars[s.start.index:s.end.index + 1]
        if s.direction is Direction.UP:                                       # 终点是区间极值（边角情形②）
            assert s.end.price >= max(b.high for b in seg)
        else:
            assert s.end.price <= min(b.low for b in seg)


def test_blocked_extreme_does_not_swallow_swing():
    """边角情形③（ChanConfig.stroke_skip_blocked_extreme）：底 10 之后一根K线就跳到 18（顶，离底太近、成不了笔），18 已高过
    最后一笔的起点 16，而撤销做不成（底 10 低于再前一个底 12）。旧做法：之后的顶 17 "不如 18 高"不采用，等跌破 10，
    下笔 16 → 8 把 10 → 18 → 17 这一整段吞进去，笔的起点 16 不是笔内最高。打开后：18 当不了这一笔的终点，不再用它卡后面
    的顶——17 成笔（10 → 17），再 17 → 8。真实数据上打开后的性质（已确认的笔不再变、L91 状态机）一并检查。"""
    path = walk(22, 20, 12, 16, 10, [18, 17, 16, 15], 17, 8, 10)
    old, _ = strokes_of(bars_from_centers(path), stroke_skip_blocked_extreme=False)
    assert endpoints_of(old) == [(12.0, 'B'), (16.0, 'T'), (8.0, 'B')]
    assert old.strokes[-1].high < max(b.high for b in old.merged_bars[old.strokes[-1].start.index:])
    an, res = strokes_of(bars_from_centers(path), stroke_skip_blocked_extreme=True)
    assert endpoints_of(an) == [(12.0, 'B'), (16.0, 'T'), (10.0, 'B'), (17.0, 'T'), (8.0, 'B')]
    assert [s.skip_upto is not None for s in an.strokes] == [False, False, True, False]
    assert an.stroke_builder.counts['blocked_extreme'] == 1 and an.stroke_builder.counts['violations'] == 0
    for s in an.strokes:                                                       # 每一笔的起点都是笔内极值
        seg = an.merged_bars[s.start.index:s.end.index + 1]
        assert s.start.price == (min(b.low for b in seg) if s.direction is Direction.UP else max(b.high for b in seg))
    for r in random_raws(3000, 7), random_raws(3000, 11):                     # 打开后：性质、状态机、当下性照旧
        an, res = strokes_of(r, stroke_skip_blocked_extreme=True)
        check_strokes(an)
        assert an.stroke_builder.counts['violations'] == 0


def unexplained_starts(an, results):
    """起点不是区间极值的笔：找出区间里比起点更极端的那根K线（必然是一个分型），它当时没被采用，
    原因只能是"撤销做不成"或"延伸后不满足成笔条件"。返回找不到原因的笔。"""
    ev_by_bar = {r.stroke.fractal.index: r.stroke for r in results if r.stroke is not None}
    bars, bad = an.merged_bars, []
    for s in an.strokes:
        seg = list(range(s.start.index, s.end.index + 1))
        if s.direction is Direction.UP:
            k = min(seg, key=lambda i: (bars[i].low, i))
            beyond = bars[k].low < s.start.price
        else:
            k = max(seg, key=lambda i: (bars[i].high, -i))
            beyond = bars[k].high > s.start.price
        if not beyond:
            continue
        ev = ev_by_bar.get(k)
        ok = ev is not None and ev.action is StrokeAction.IGNORE and (
            ev.undo_note is not None or (ev.anchor is not None and ev.anchor.type is ev.fractal.type))
        if not ok:
            bad.append(s)
    return bad


def test_properties_on_random_sequences():
    for seed in range(25):
        for mode in ('old', 'new'):
            an, res = strokes_of(random_raws(2500, 500 + seed), stroke_mode=mode)
            check_strokes(an)
            assert unexplained_starts(an, res) == []


def test_analyzer_events():
    got, results = [], []
    an = ChanAnalyzer()
    an.on('stroke', lambda a, e: got.append(e.action))
    an.on('stroke_state', lambda a, t: got.append(t.to))
    for r in bars_from_centers(walk(12, 10, 14, 12, 16, 11, 17, 15)):
        results.append(an.feed(r))
    assert StrokeAction.NEW in got and UP_TOPPING in got and StrokeAction.IGNORE not in got
    evs = events(results)
    assert any(e.action is StrokeAction.IGNORE for e in evs)          # "不采用"只在 UpdateResult 里，不发事件
    assert all(len(e.explain()) > 10 for e in evs)
    assert an.summary()['strokes'] == len(an.strokes) and an.summary()['stroke_state'] == '(1,0)'


def test_config_accepts_strings():
    assert ChanConfig(stroke_mode='new').stroke_mode is StrokeMode.NEW
    assert 'stroke_mode=OLD' in ChanConfig().describe()


# ============================================================================ 真实数据
def _real(freq, code='002440.SZ'):
    if local_data_path(code) is None:
        skip('本地没有 %s 的 1 分钟数据' % code)
    return Resampler.resample(LocalCsvSource().get_bars(code, '1min'), freq)


def test_real_data_properties():
    for freq in ('1min', '5min', '30min', 'D'):
        df = _real(freq)
        for mode in ('old', 'new'):
            an = ChanAnalyzer(ChanConfig(stroke_mode=mode))
            res = []
            an.on('bar', lambda a, r: res.append(r))
            an.feed_dataframe(df)
            check_strokes(an)
            assert unexplained_starts(an, res) == []
            assert an.stroke_builder.counts['violations'] == 0


def test_cross_check_with_chan_v3():
    """与 clfree 现有 chan_v3.build_strokes 逐个端点比对：旧笔、新笔，四个周期。"""
    cv = chan_v3_module()
    if cv is None:
        skip('找不到 clfree/chan_v3.py')
    for freq in ('1min', '5min', '30min', 'D'):
        d = _real(freq)
        bars = cv.merge_bars(d['high'].round(2).tolist(), d['low'].round(2).tolist())
        for mode in ('old', 'new'):
            S = ChanAnalyzer.from_dataframe(d, ChanConfig(stroke_mode=mode, stroke_skip_blocked_extreme=False)).strokes
            ours = [(f.raw_index, f.price, f.is_top) for f in [S[0].start] + [s.end for s in S]]
            theirs = [(p.i, p.price, p.top) for p in cv.build_strokes(bars, d['time'].astype(str).tolist(),
                                                                       new=(mode == 'new'))]
            assert ours == theirs, (freq, mode)


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
