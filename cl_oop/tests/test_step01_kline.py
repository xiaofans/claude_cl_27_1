# -*- coding: utf-8 -*-
"""
Step 1 测试：K线包含处理（L62、L65）+ 数据层。

每条规则一个手工构造的用例（注明原文出处），再加随机序列和真实数据上的性质检查：
    · 处理后相邻合并K线无包含、高低点严格同升或同降（推论1）；
    · 合并K线的方向生成后不变（推论2）；
    · 只有最后一根合并K线会变化，前缀结果与全量结果一致（推论3，当下性）；
    · 每组包含K线等价于 [max d, max g] / [min d, min g]（L65 第3段）；
    · 与现有 chan_v3.merge_bars 逐根一致（交叉核对）。
"""
import pandas as pd

from _helpers import raws, random_raws, local_data_path, chan_v3_module, run_module, skip
from chanlun_oop import ChanAnalyzer, ChanConfig, Direction, Inclusion, KLineMerger, MergeAction, merge_bars
from chanlun_oop.core.bar import inclusion_of, make_raw_bar
from chanlun_oop.data import LocalCsvSource, Resampler, TushareSource, normalize_frame


def hl(bars):
    return [(b.high, b.low) for b in bars]


# ============================================================================ 规则用例
def test_inclusion_counts_equal_edges():
    """L62 第7段：一K线的高低点全在另一K线的范围里即为包含，边界相等也算。"""
    assert inclusion_of(10, 8, 10, 8) is Inclusion.NEW_INSIDE           # 完全相同
    assert inclusion_of(10, 8, 10, 9) is Inclusion.NEW_INSIDE           # 等高
    assert inclusion_of(10, 8, 9, 8) is Inclusion.NEW_INSIDE            # 等低
    assert inclusion_of(10, 8, 11, 8) is Inclusion.NEW_COVERS           # 等低、更高 → 新K线包含前一根
    assert inclusion_of(10, 8, 11, 9) is Inclusion.NONE                 # 同升
    assert inclusion_of(10, 8, 9, 7) is Inclusion.NONE                  # 同降


def test_merge_up_takes_high_high():
    """L62 第7段：向上时取两K线最高点为高点、低点中的较高者为低点。"""
    bars = merge_bars(raws([(10, 8), (12, 9), (11.5, 9.5)]))
    assert hl(bars) == [(10, 8), (12, 9.5)]
    assert bars[1].merge_direction is Direction.UP


def test_merge_down_takes_low_low():
    """L62 第7段：向下时取两K线最低点为低点、高点中的较低者为高点。"""
    bars = merge_bars(raws([(12, 9), (10, 8), (9.5, 8.5)]))
    assert hl(bars) == [(12, 9), (9.5, 8)]
    assert bars[1].merge_direction is Direction.DOWN


def test_new_bar_covering_previous_is_merged_too():
    """新K线把前一根完全盖住也是包含，同样按方向合并。"""
    bars = merge_bars(raws([(10, 8), (12, 9), (13, 8.5)]))
    assert hl(bars) == [(10, 8), (13, 9)]                               # 向上：max(g)=13，max(d)=9


def test_direction_definition_L65():
    """L65 第6段：第 n 根与第 n+1 根有包含、与第 n-1 根无包含时，gn >= g(n-1) 向上，dn <= d(n-1) 向下。"""
    m = KLineMerger()
    for r in raws([(10, 8), (12, 9)]):
        m.update(r)
    ev = m.update(raws([(0, 0)] * 2 + [(11, 9.5)])[2])
    assert ev.action is MergeAction.MERGE and ev.direction is Direction.UP and ev.basis == (12, 10)

    m = KLineMerger()
    for r in raws([(12, 9), (10, 8)]):
        m.update(r)
    ev = m.update(raws([(0, 0)] * 2 + [(9.5, 8.5)])[2])
    assert ev.direction is Direction.DOWN and ev.basis == (10, 12)


def test_sequential_principle_not_transitive_L65():
    """L65 第4段：包含不满足传递律，必须先合并 1、2，再用新K线与 3 比较。
    这里 2⊂1、3⊃2，但 3 与 1 无包含：合并后的 (10,6) 与 3 也无包含，所以 3 是一根新K线。"""
    bars = merge_bars(raws([(8, 4), (10, 5), (9, 6), (9.5, 4)]))
    assert hl(bars) == [(8, 4), (10, 6), (9.5, 4)]
    assert bars[2].direction is Direction.DOWN


def test_group_equivalence_L65():
    """L65 第3段：向上时，顺次 n 根包含关系的K线组等价于 [max di, max gi]。"""
    group = [(10, 5), (9, 6), (10, 7), (11, 6.5)]
    bars = merge_bars(raws([(8, 4)] + group))
    assert hl(bars) == [(8, 4), (max(g for g, _ in group), max(d for _, d in group))]
    assert bars[1].raw_count == 4


def test_first_merge_direction_convention():
    """序列起点没有第 n-1 根：按 ChanConfig.first_merge_direction（实现约定，默认向上）。"""
    data = raws([(10, 8), (9, 8.5)])
    assert hl(merge_bars(data)) == [(10, 8.5)]
    assert hl(merge_bars(data, ChanConfig(first_merge_direction=Direction.DOWN))) == [(9, 8)]


def test_equal_price_keeps_first_source():
    """同价取先出现的原始K线作为极值来源（实现约定，与 L77"相等的保留先出现的"一致）。"""
    bars = merge_bars(raws([(8, 4), (10, 5), (10, 6)]))
    assert hl(bars) == [(8, 4), (10, 6)]
    assert bars[1].high_raw == 1 and bars[1].low_raw == 2


def test_flat_bar_is_processed_normally():
    """一字线（最高=最低）按定义照常参与包含处理。"""
    bars = merge_bars(raws([(8, 6), (11, 9), (10, 10), (10, 10), (12, 10.5)]))
    assert hl(bars) == [(8, 6), (11, 10), (12, 10.5)]


def test_price_precision_L59():
    """L59：先约定精度再比较。10.004 与 10.0 按两位小数是同一个价。"""
    an = ChanAnalyzer(ChanConfig(price_decimals=2))
    an.feed({'time': 0, 'open': 9, 'high': 10.0, 'low': 8, 'close': 9})
    an.feed({'time': 1, 'open': 9, 'high': 10.004, 'low': 8.5, 'close': 9})
    assert len(an.merged_bars) == 1 and an.raw_bars[1].high == 10.0     # 等高 → 包含
    an = ChanAnalyzer(ChanConfig(price_decimals=3))
    an.feed({'time': 0, 'open': 9, 'high': 10.0, 'low': 8, 'close': 9})
    an.feed({'time': 1, 'open': 9, 'high': 10.004, 'low': 8.5, 'close': 9})
    assert len(an.merged_bars) == 2                                     # 3 位小数下同升，不包含


# ============================================================================ 性质（随机序列）
def check_invariants(raw_list, bars):
    n = len(raw_list)
    assert bars[0].raw_start == 0 and bars[-1].raw_end == n - 1
    for k, b in enumerate(bars):
        assert b.index == k
        assert b.raw_start <= b.raw_end
        if k:
            a = bars[k - 1]
            assert b.raw_start == a.raw_end + 1, '合并K线必须首尾相接地覆盖原始序列'
            assert inclusion_of(a.high, a.low, b.high, b.low) is Inclusion.NONE, '推论1：处理后无包含'
            if b.direction is Direction.UP:
                assert b.high > a.high and b.low > a.low, '推论1：向上 = 高低点同升'
            else:
                assert b.direction is Direction.DOWN and b.high < a.high and b.low < a.low
        group = raw_list[b.raw_start:b.raw_end + 1]
        assert b.raw_start <= b.high_raw <= b.raw_end and b.raw_start <= b.low_raw <= b.raw_end
        assert raw_list[b.high_raw].high == b.high and raw_list[b.low_raw].low == b.low
        if b.is_merged:                                                 # L65 第3段：组等价
            pick = max if b.merge_direction is Direction.UP else min
            assert b.high == pick(r.high for r in group) and b.low == pick(r.low for r in group)
        assert b.final == (k < len(bars) - 1)


def test_invariants_on_random_sequences():
    for seed in range(30):
        data = random_raws(800, seed)
        check_invariants(data, merge_bars(data))


def test_direction_fixed_at_creation():
    """推论2：合并K线的方向在生成时确定，之后吸收原始K线不会改变。"""
    for seed in range(10):
        m, born = KLineMerger(), {}
        for r in random_raws(600, 100 + seed):
            ev = m.update(r)
            if ev.action is MergeAction.NEW:
                born[ev.bar.index] = ev.direction
            elif ev.bar.index > 0:
                assert ev.direction is ev.bar.direction                # 合并方向 = 本K线方向
        assert all(b.direction is born[b.index] for b in m.bars)


def test_only_last_bar_changes():
    """推论3（当下性，L65 第9段）：每处理一根原始K线，只有最后一根合并K线可能变化。"""
    m = KLineMerger()
    for r in random_raws(1500, 7):
        before = [b.to_dict() for b in m.bars[:-1]]
        m.update(r)
        assert [b.to_dict() for b in m.bars[:len(before)]] == before


def test_prefix_consistency():
    """任意前缀单独计算的结果，除最后一根外与全量结果相同：当下分析与事后分析一样（L65 第9段）。"""
    data = random_raws(1000, 11)
    full = [b.to_dict() for b in merge_bars(data)]
    for p in (1, 2, 3, 10, 57, 333, 999):
        part = merge_bars(data[:p])
        n = len(part) - 1
        assert [b.to_dict() for b in part[:n]] == full[:n]


def test_feed_paths_are_equivalent():
    """逐根 feed（映射）与 feed_dataframe 批量结果完全一致。"""
    data = random_raws(500, 3)
    rows = [{'time': r.index, 'open': r.open, 'high': r.high, 'low': r.low, 'close': r.close} for r in data]
    a = ChanAnalyzer()
    for row in rows:
        a.feed(row)
    df = pd.DataFrame(rows).assign(time=pd.date_range('2026-01-05 09:31', periods=len(rows), freq='min'))
    b = ChanAnalyzer.from_dataframe(df)
    assert [x.to_dict() for x in a.merged_bars] == [x.to_dict() for x in b.merged_bars]


# ============================================================================ 真实数据
def _real_1min(code='002440.SZ'):
    if local_data_path(code) is None:
        skip('本地没有 %s 的 1 分钟数据' % code)
    return LocalCsvSource().get_bars(code, '1min')


def test_real_data_invariants():
    df = _real_1min()
    for freq in ('1min', '5min', '30min', 'D'):
        an = ChanAnalyzer.from_dataframe(Resampler.resample(df, freq))
        check_invariants(an.raw_bars, an.merged_bars)


def test_cross_check_with_chan_v3():
    """与 clfree 现有 chan_v3.merge_bars 逐根比对（两者同样按 L65 处理，结果应完全一致）。"""
    cv = chan_v3_module()
    if cv is None:
        skip('找不到 clfree/chan_v3.py')
    df = _real_1min()
    for freq in ('1min', '30min'):
        d = Resampler.resample(df, freq)
        ours = ChanAnalyzer.from_dataframe(d).merged_bars
        theirs = cv.merge_bars(d['high'].round(2).tolist(), d['low'].round(2).tolist())
        assert len(ours) == len(theirs), (freq, len(ours), len(theirs))
        for a, b in zip(ours, theirs):
            assert (a.high, a.low, a.high_raw, a.low_raw) == (b.high, b.low, b.hi_i, b.lo_i)


# ============================================================================ 数据层
def _minute_frame(day='2026-03-02'):
    """一整天 241 根 1 分钟K线：09:30、09:31…11:30、13:01…15:00。"""
    t0 = pd.Timestamp(day)
    times = [t0 + pd.Timedelta(hours=9, minutes=30)]
    times += [t0 + pd.Timedelta(hours=9, minutes=30 + k) for k in range(1, 121)]
    times += [t0 + pd.Timedelta(hours=13, minutes=k) for k in range(1, 121)]
    n = len(times)
    return pd.DataFrame({'trade_time': [str(t) for t in times], 'open': range(n), 'high': [x + 0.5 for x in range(n)],
                         'low': [x - 0.5 for x in range(n)], 'close': range(n), 'vol': [1.0] * n})


def test_resample_minutes_align_with_sessions():
    df = _minute_frame()
    r5 = Resampler.resample(df, '5min')
    assert len(r5) == 48
    t = r5['time'].dt.strftime('%H:%M').tolist()
    assert t[0] == '09:35' and t[23] == '11:30' and t[24] == '13:05' and t[-1] == '15:00'
    first = r5.iloc[0]                                                   # 09:30 竞价并入第一根
    assert first['open'] == 0 and first['close'] == 5 and first['volume'] == 6 and first['low'] == -0.5
    r30 = Resampler.resample(df, '30min')
    assert r30['time'].dt.strftime('%H:%M').tolist() == ['10:00', '10:30', '11:00', '11:30',
                                                         '13:30', '14:00', '14:30', '15:00']
    r60 = Resampler.resample(df, '60min')
    assert r60['time'].dt.strftime('%H:%M').tolist() == ['10:30', '11:30', '14:00', '15:00']


def test_resample_days_weeks_months():
    df = pd.concat([_minute_frame(d) for d in ('2026-03-05', '2026-03-06', '2026-03-09', '2026-03-31', '2026-04-01')])
    d = Resampler.resample(df, 'D')
    assert d['time'].dt.strftime('%m-%d %H:%M').tolist() == ['03-05 15:00', '03-06 15:00', '03-09 15:00',
                                                             '03-31 15:00', '04-01 15:00']
    w = Resampler.resample(df, 'W')
    assert w['time'].dt.strftime('%m-%d').tolist() == ['03-06', '03-09', '04-01']   # 每周最后一个交易日
    m = Resampler.resample(df, 'M')
    assert m['time'].dt.strftime('%m-%d').tolist() == ['03-31', '04-01']


def test_normalize_tushare_frames():
    """tushare 分钟线（倒序、带整数 datetime 列）与日线（trade_date=YYYYMMDD）都能整理成统一格式。"""
    mins = pd.DataFrame({'ts_code': ['X'] * 3, 'trade_time': ['2026-03-02 09:33:00', '2026-03-02 09:32:00',
                                                              '2026-03-02 09:31:00'],
                         'open': [3, 2, 1], 'close': [3, 2, 1], 'high': [3.5, 2.5, 1.5], 'low': [2.5, 1.5, 0.5],
                         'vol': [30, 20, 10], 'datetime': [0, 1, 2]})
    n = normalize_frame(mins)
    assert list(n.columns) == ['time', 'open', 'high', 'low', 'close', 'volume']
    assert n['open'].tolist() == [1, 2, 3] and n['time'].iloc[0] == pd.Timestamp('2026-03-02 09:31')
    days = pd.DataFrame({'trade_date': ['20260303', '20260302'], 'open': [2, 1], 'high': [3, 2], 'low': [1, 0],
                         'close': [2, 1], 'vol': [5, 6]})
    n = normalize_frame(days)
    assert n['time'].tolist() == [pd.Timestamp('2026-03-02 15:00'), pd.Timestamp('2026-03-03 15:00')]


def test_tushare_adapter_with_fake_source():
    """TushareSource 只做接口转换：用一个假的 TSDataSource 验证调用参数和格式整理。"""
    calls = []

    class FakeTS:
        def getStockInfoFreq(self, code, start, end, freq, page=1):
            calls.append((code, start, end, freq, page))
            return _minute_frame('2026-03-02').iloc[::-1]               # tushare 返回倒序

    src = TushareSource(ts_ds=FakeTS(), pages=3)
    df = src.get_bars('002440.SZ', '1min', start='20260301', end='2026-03-02')
    assert calls == [('002440.SZ', '20260301', '20260302', '1min', 3)]
    assert len(df) == 241 and df['time'].is_monotonic_increasing
    w = src.get_bars('002440.SZ', 'W', start='20260301', end='20260302')
    assert calls[-1][3] == 'D' and len(w) == 1                          # 周线由日线合成


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
