# -*- coding: utf-8 -*-
"""
Step 2 测试：分型（L62、L77、L82）。

    · 定义用例：顶分型 / 底分型（L62 第4段）；
    · 必须在包含处理之后找分型（原始K线上直接找会多找或漏找）；
    · 等价形式：分型 = 方向转折，与"高低点都最高 / 最低"的原始定义逐个相同；
    · 推论：顶底交替出现；顶价是真实的最高价；分型一经出现永不改变（当下性）；
    · 相邻分型可以共用K线（L77 结合律在笔的层面处理）；
    · 分型力度（L82 第10段）；
    · 与现有 chan_v3.fractals 逐个一致。
"""
from _helpers import raws, raws_ohlc, random_raws, local_data_path, chan_v3_module, run_module, skip
from chanlun_oop import (ChanAnalyzer, FractalDetector, FractalStrength, FractalType, KLineMerger,
                         find_fractals, merge_bars)
from chanlun_oop.data import LocalCsvSource, Resampler


def fractals_of(pairs):
    return find_fractals(merge_bars(raws(pairs)))


def classic(bars):
    """L62 第4段的原始定义，直接比较高低点（作为对照）。"""
    out = []
    for k in range(1, len(bars) - 1):
        a, b, c = bars[k - 1], bars[k], bars[k + 1]
        if b.high > a.high and b.high > c.high and b.low > a.low and b.low > c.low:
            out.append((k, 'top'))
        elif b.low < a.low and b.low < c.low and b.high < a.high and b.high < c.high:
            out.append((k, 'bottom'))
    return out


# ============================================================================ 定义
def test_top_and_bottom_definition_L62():
    fs = fractals_of([(8, 6), (10, 8), (9, 7)])
    assert [(f.type, f.index, f.price) for f in fs] == [(FractalType.TOP, 1, 10)]
    fs = fractals_of([(10, 8), (8, 6), (9, 7)])
    assert [(f.type, f.index, f.price) for f in fs] == [(FractalType.BOTTOM, 1, 6)]
    assert fractals_of([(8, 6), (10, 8), (12, 9)]) == []                 # 上升K线
    assert fractals_of([(12, 9), (10, 8), (8, 6)]) == []                 # 下降K线


def test_must_merge_before_finding_fractals():
    """在原始K线上直接找分型是错的：包含关系会造成多找、漏找（L62 第7段、L77 第9段）。"""
    # ① 原始K线上第 1 根"高点最高"，但它的低点不是最高（被第 2 根包含）；合并后是一路上升，然后才见顶
    pairs = [(8, 6), (10, 7), (9.5, 7.5), (11, 8), (9, 7)]
    fs = fractals_of(pairs)
    assert [(f.type, f.price, f.raw_index) for f in fs] == [(FractalType.TOP, 11, 3)]
    # ② 原始K线上找不到顶分型（第 1 根低点 9 低于第 2 根的 10），合并后 (12,10) 是顶
    pairs = [(10, 8), (12, 9), (11, 10), (11, 9.5)]
    assert classic(raws(pairs)) == []
    fs = fractals_of(pairs)
    assert [(f.type, f.price, f.raw_index) for f in fs] == [(FractalType.TOP, 12, 1)]


def test_equivalent_to_classic_definition():
    """包含处理后：顶分型 ⇔ 方向由上转下，与原始定义逐个相同（L62 图7 的完全分类）。"""
    for seed in range(30):
        bars = merge_bars(random_raws(800, seed))
        ours = [(f.index, f.type.value) for f in find_fractals(bars)]
        assert ours == classic(bars)


# ============================================================================ 推论
def test_tops_and_bottoms_alternate():
    """推论1：分型是方向序列的转折点，顶、底必然交替出现。"""
    for seed in range(30):
        fs = find_fractals(merge_bars(random_raws(800, seed)))
        assert all(a.type is not b.type for a, b in zip(fs, fs[1:]))


def test_extreme_is_a_real_raw_price():
    """推论3：顶分型的中间K线一定是向上合并的（它比前一根高），合并取高高，所以顶价就是中间那根合并K线
    所含原始K线里真实的最高价，并且落在 raw_index 那根原始K线上（底分型同理）。"""
    for seed in range(20):
        data = random_raws(800, seed)
        for f in find_fractals(merge_bars(data)):
            grp = data[f.middle.raw_start:f.middle.raw_end + 1]
            assert f.middle.merge_direction in (None, f.middle.direction)
            if f.is_top:
                assert f.price == data[f.raw_index].high == max(r.high for r in grp)
            else:
                assert f.price == data[f.raw_index].low == min(r.low for r in grp)


def test_extreme_may_hide_in_neighbour_bars():
    """推论3 的边界：顶价不一定是相邻三根合并K线所含全部原始K线的最高价。
    下降途中的包含按"低低"合并，会丢掉被合并K线更高的高点（L62 第7段合并规则的本意）。
    这里第 2 根原始K线最高到 15，但它与第 1 根包含、向下合并成 (13.5, 8.5)，顶分型的顶是 14。"""
    data = raws([(14, 11), (13.5, 9), (15, 8.5), (14, 9), (12, 8.6)])
    fs = find_fractals(merge_bars(data))
    top = [f for f in fs if f.is_top][0]
    assert top.price == 14 and top.raw_index == 3
    assert max(r.high for r in data[top.left.raw_start:top.right.raw_end + 1]) == 15


def test_fractal_never_changes_once_detected():
    """推论2（当下性）：第 k+1 根合并K线一出现，第 k 根的分型就确定了，之后不会消失，价格、位置都不变。"""
    for seed in range(10):
        an, seen = ChanAnalyzer(), []
        for r in random_raws(1500, 50 + seed):
            res = an.feed(r)
            if res.fractal is not None:
                f = res.fractal
                seen.append((f.type, f.index, f.price, f.raw_index))
        final = [(f.type, f.index, f.price, f.raw_index) for f in an.fractals]
        assert final == seen


def test_right_bar_merging_keeps_fractal():
    """顶分型出现后，第三根K线继续吸收原始K线（向下合并）只会更低，顶分型不受影响。"""
    m, d = KLineMerger(), FractalDetector()
    data = raws([(8, 6), (10, 8), (9, 7), (8.5, 7)])                      # 第 4 根被第 3 根包含
    for r in data:
        d.update(m.bars, m.update(r))
    assert len(m.bars) == 3 and len(d.fractals) == 1
    f = d.fractals[0]
    assert f.is_top and f.price == 10 and f.right.raw_count == 2 and (f.right.high, f.right.low) == (8.5, 7)


def test_adjacent_fractals_may_share_bars():
    """顶分型 #1（K线 0-2）与底分型 #2（K线 1-3）共用两根K线：分型层面都保留，
    L77 第9段的结合律（相邻分型不能共用K线）是成笔条件，在 Step 3 处理。"""
    fs = fractals_of([(8, 6), (10, 8), (9, 7), (11, 9)])
    assert [(f.type, f.span) for f in fs] == [(FractalType.TOP, (0, 2)), (FractalType.BOTTOM, (1, 3))]


# ============================================================================ 参考信息（L82）
def test_strength_L82():
    """L82 第10段：顶分型第三根跌破第一根的低点、且收盘不高于第一根区间一半 → 强。"""
    top = find_fractals(merge_bars(raws_ohlc([(10, 12, 9, 11.5), (11.5, 13, 10, 12), (11, 12.5, 8.5, 9)])))[0]
    assert top.is_top and top.strength is FractalStrength.STRONG
    top = find_fractals(merge_bars(raws_ohlc([(10, 12, 9, 11.5), (11.5, 13, 10, 12), (11, 12.5, 8.5, 11)])))[0]
    assert top.strength is FractalStrength.NORMAL                        # 收盘 11 高于一半 10.5
    top = find_fractals(merge_bars(raws_ohlc([(10, 12, 9, 11.5), (11.5, 13, 10, 12), (11, 12.5, 9.5, 9.6)])))[0]
    assert top.strength is FractalStrength.NORMAL                        # 没跌破第一根低点 9
    bot = find_fractals(merge_bars(raws_ohlc([(11, 12, 9, 9.5), (9.5, 11, 8, 9), (9, 12.5, 8.5, 12)])))[0]
    assert bot.is_bottom and bot.strength is FractalStrength.STRONG


def test_has_inclusion_flag():
    fs = fractals_of([(8, 6), (10, 8), (9.5, 8.5), (9, 7)])
    assert fs[0].has_inclusion and fs[0].middle.raw_count == 2
    assert not fractals_of([(8, 6), (10, 8), (9, 7)])[0].has_inclusion


def test_analyzer_emits_fractal_events_in_order():
    got = []
    an = ChanAnalyzer()
    an.on('fractal', lambda a, f: got.append((f.type, f.index)))
    for r in random_raws(400, 5):
        an.feed(r)
    assert got == [(f.type, f.index) for f in an.fractals] and got


# ============================================================================ 真实数据
def _real(freq, code='002440.SZ'):
    if local_data_path(code) is None:
        skip('本地没有 %s 的 1 分钟数据' % code)
    return Resampler.resample(LocalCsvSource().get_bars(code, '1min'), freq)


def test_real_data_fractal_invariants():
    for freq in ('1min', '5min', '30min', 'D'):
        an = ChanAnalyzer.from_dataframe(_real(freq))
        fs, bars, data = an.fractals, an.merged_bars, an.raw_bars
        assert [(f.index, f.type.value) for f in fs] == classic(bars)
        assert all(a.type is not b.type for a, b in zip(fs, fs[1:]))
        for f in fs:
            assert f.price == (data[f.raw_index].high if f.is_top else data[f.raw_index].low)


def test_cross_check_with_chan_v3():
    """与 clfree 现有 chan_v3.fractals 逐个比对。"""
    cv = chan_v3_module()
    if cv is None:
        skip('找不到 clfree/chan_v3.py')
    for freq in ('1min', '30min'):
        d = _real(freq)
        ours = [(f.index, 1 if f.is_top else -1) for f in ChanAnalyzer.from_dataframe(d).fractals]
        theirs = cv.fractals(cv.merge_bars(d['high'].round(2).tolist(), d['low'].round(2).tolist()))
        assert ours == theirs, freq


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
