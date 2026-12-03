# -*- coding: utf-8 -*-
"""
专题 2 测试：L25 第7段在 30 分钟级别上的策略（chanlun_oop/backtest/l25.py）与长数据的前复权。

    · 数据：tushare 官方算法的前复权（价格 × 当日因子 / 最后一个因子，两位小数），没有因子列时原样；复权过的数据
      回测器不再找除权缺口；
    · 30 分钟K线的收盘时刻（X0 只在这些时刻看收盘价）；
    · 入场：二买要依据已成立的一买、不跌破一买（L25 第7段、L17 第13段、L86 第21段）；三买只要第一个中枢（L79 第14段）；
      离点位已远不买（L49 第7段）；
    · 出场：X0 收盘跌回 ZG 之下；E1 只看入场后第一段向上（L79 第12段），越过以后持有到背驰（L79 第13段）；
      XS 30 分钟一卖 / 盘卖；XN 区间套（L27 第5段、L61）；背驰出场后在 B 的三买回补（L24 第10段）；
      三买被改动后在同一个中枢上换点、不买不卖；
    · 真实数据：前缀一致（没有未来函数），每笔买入都在信号之后，理由带原文出处。
"""
import datetime as dt
from types import SimpleNamespace

import pandas as pd

from _helpers import local_data_path, run_module, skip
from chanlun_oop.backtest import BacktestConfig, Backtester, Bar, Broker, L25Program, StrategyContext, half_hour_close
from chanlun_oop.backtest import l25 as L25
from chanlun_oop.backtest.engine import StrategyResult
from chanlun_oop.core.bsp import BSKind, BSStatus
from chanlun_oop.core.divergence import DivState
from chanlun_oop.data import LocalCsvSource, qfq_frame

LV = '30分钟'
T0 = dt.datetime(2024, 3, 4, 9, 30)


# ============================================================================ 工具（与 Step 10 的测试同一套假结构）
def t_of(i):
    """第 i 根假K线的时刻：每根 1 分钟，从 09:31 起（i = 29 是 10:00，一根 30 分钟K线的收盘）。"""
    return T0 + dt.timedelta(minutes=i + 1)


def bar(i, o):
    return Bar(i, t_of(i), o, o, o, o, 100.0)


class FakePoint:
    def __init__(self, index, kind, price, point_at, seg, status=BSStatus.ENDED, info=None, record=None, pivot=1,
                 zg=11.0):
        self.index, self.kind, self.price, self.point_at, self.seg = index, kind, price, point_at, seg
        self.status, self.info, self.record = status, info or {}, record
        self.pivot = SimpleNamespace(index=pivot, zg=zg)

    side = property(lambda self: self.kind.side)
    is_live = property(lambda self: self.status.live)

    def name(self):
        return '%s #%d' % (self.kind.short, self.index)

    def status_text(self):
        return self.status.label


class FakeSeg:
    def __init__(self, k, d, a, b, lo, hi, is_open=False):
        self.index, self.is_open, self.direction = k, is_open, d
        self.start, self.end = SimpleNamespace(raw_index=a), SimpleNamespace(raw_index=b)
        self.low, self.high = lo, hi


def zigzag(n, open_last=True):
    """n 段首尾相接：偶数序号向下、奇数向上，端点在第 10k 根K线。"""
    return [FakeSeg(k, -1 if k % 2 == 0 else 1, 10 * k, 10 * (k + 1), 10.0 + k, 11.0 + k, open_last and k == n - 1)
            for k in range(n)]


class FakeML:
    def __init__(self):
        self.base = '1分钟'
        self.freqs = ('1分钟', LV)
        self.an = SimpleNamespace(segments=[], div_macd=None, bsps=[])
        self.chain = None

    def __getitem__(self, f):
        return self.an

    def extreme_base(self, lv, k, side, price):
        return k

    def nest(self, top):
        return self.chain


def harness(strategy):
    ml = FakeML()
    eng = SimpleNamespace(ml=ml, trading=True, day_no=0)
    res = StrategyResult(strategy, Broker(BacktestConfig(initial_cash=1000000), '600036.SH'))
    return ml, res, StrategyContext(eng, res)


def step(ctx, s, i, points=(), base_points=(), seg_changed=False, price=12.0):
    """第 i 根K线：先撮合挂单（开盘价 price），再调用策略。points：30 分钟级别 [(点, 旧状态, 新状态)]；base_points：1 分钟级别。"""
    b = ctx.broker
    if b.orders:
        b.new_day(None)
        for f in b.match(bar(i, price)):
            ctx._set(i, bar(i, price), None)
            s.on_fill(ctx, f)
    r = SimpleNamespace(bsp=SimpleNamespace(changed=list(points)), segment=SimpleNamespace(changes=seg_changed))
    rb = SimpleNamespace(bsp=SimpleNamespace(changed=list(base_points)), segment=None)
    ctx._set(i, bar(i, price), SimpleNamespace(results={LV: r, '1分钟': rb}))
    b.mark(bar(i, price))
    s.on_bar(ctx)


def est(p):
    return (p, BSStatus.CANDIDATE, BSStatus.ENDED)


def with_assess(states, fn):
    old = L25.assess_pair
    L25.assess_pair = lambda segs, k, d, macd, layer, unit, lo: (
        SimpleNamespace(state=states[k], force_text=lambda: '黄白线 c < b ✓') if k in states else None)
    try:
        fn()
    finally:
        L25.assess_pair = old


def bought(s, ctx, res, p, i=1, price=12.0):
    """30 分钟级别的买点 p 成立 → 第 i+1 根开盘成交。"""
    step(ctx, s, i, [est(p)], price=price)
    step(ctx, s, i + 1, price=price)
    assert ctx.position > 0 and s.hold.filled


def b3(index=0, price=12.0, order=1, leave=15.0, zg=11.0, pivot=1, point_at=30, seg=2):
    return FakePoint(index, BSKind.B3, price, point_at, seg, info={'order': order, 'zg': zg, 'leave_ext': leave},
                     pivot=pivot, zg=zg)


# ============================================================================ 数据：前复权
def test_qfq_official_formula():
    """tushare 的前复权：价格 × 当日因子 / 最后一个因子，保留两位小数；成交量不动；没有因子列原样返回。"""
    df = pd.DataFrame({'trade_time': ['2024-01-02 09:31', '2024-01-03 09:31'], 'open': [10.0, 6.0],
                       'high': [10.5, 6.2], 'low': [9.9, 5.9], 'close': [10.2, 6.1], 'vol': [100, 200],
                       'adj_factor': [1.0, 1.7]})
    q = qfq_frame(df)
    assert list(q['close']) == [round(10.2 / 1.7, 2), 6.1] and list(q['vol']) == [100, 200]
    assert list(q['open']) == [round(10.0 / 1.7, 2), 6.0]
    plain = df.drop(columns=['adj_factor'])
    assert qfq_frame(plain) is plain


def test_adjusted_data_has_no_gap_adjustment():
    """前复权的数据（attrs['adjust'] = 'qfq'）：回测器不再找除权缺口——复权价四舍五入，涨停开盘比算出来的涨停价多
    1 分钱，不能当成除权抹掉（这一天的涨幅要算进持仓）。没有标记的原始价格照旧自动复权。"""
    from chanlun_oop.backtest import BuyAndHold
    rows = []
    for day, base in ((2, 10.0), (3, 11.01)):                 # 第二天开盘 11.01 > 涨停价 11.00
        for m in range(240):
            t = dt.datetime(2024, 1, day, 9, 31) + dt.timedelta(minutes=m)
            rows.append((t, base, base + 0.02, base - 0.02, base, 1000.0))
    df = pd.DataFrame(rows, columns=['time', 'open', 'high', 'low', 'close', 'volume'])
    run = Backtester(df.copy(), [BuyAndHold()], ('1min',), symbol='600036.SH').run()
    assert len(run.adjustments) == 1 and run.config.adjust_gaps
    df.attrs['adjust'] = 'qfq'
    bt = Backtester(df, [BuyAndHold()], ('1min',), symbol='600036.SH')
    run = bt.run()
    assert run.adjustments == [] and not run.config.adjust_gaps and '不复权' in run.config.describe()
    assert run['BH'].equity[-1] > run['BH'].equity[239] * 1.09      # 跳空的 10% 算进了持仓


def test_half_hour_close_times():
    """30 分钟K线的收盘：10:00 … 11:30、13:30 … 15:00；09:30 的开盘集合竞价那根和 13:00 不算。"""
    at = lambda h, m: dt.datetime(2024, 3, 4, h, m)
    assert all(half_hour_close(at(h, m)) for h, m in ((10, 0), (10, 30), (11, 30), (13, 30), (14, 30), (15, 0)))
    assert not any(half_hour_close(at(h, m)) for h, m in ((9, 30), (9, 31), (10, 1), (13, 0), (14, 59)))
    assert not half_hour_close(None)


# ============================================================================ 入场
def test_entry_kinds_B2_needs_b1_basis_and_B3_first_pivot():
    """二买要依据已成立的一买、不跌破一买（L17 第13段、L86 第21段）；三买只要第一个中枢（L79 第14段）。"""
    s = L25Program(LV)
    ok2 = FakePoint(1, BSKind.B2, 10.0, 30, 2, info={'basis': 'b1', 'position': 'inside'})
    small = FakePoint(2, BSKind.B2, 10.0, 30, 2, info={'basis': 'small', 'position': 'inside'})
    past = FakePoint(3, BSKind.B2, 10.0, 30, 2, info={'basis': 'b1', 'position': 'past'})
    assert s._kind(ok2) == 'B2' and s._kind(small) is None and s._kind(past) is None
    assert s._kind(b3(order=1)) == 'B3' and s._kind(b3(order=2)) is None
    assert L25Program(LV, entries=('B3',))._kind(ok2) is None
    assert L25Program(LV, entries=('B2',))._kind(b3()) is None
    names = [L25Program(LV).name, L25Program(LV, nest_exit=False).name, L25Program(LV, near=False, stop=False).name,
             L25Program(LV, entries=('B3',)).name]
    assert names == ['L25@30分钟', 'L25-n@30分钟', 'L25-fs@30分钟', 'L25B3@30分钟']


def test_near_filter_L49_7():
    """三买成立时现价已高过回试之前那段向上的高点，或点位之后的向上已经走完：不是刚形成，不买（L49 第7段）；near=False 照买。"""
    s = L25Program(LV)
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    step(ctx, s, 1, [est(b3(leave=11.5))], price=12.0)
    assert not ctx.has_pending(1) and res.notes[-1][2] == 'FAR' and 'L49 第7段' in res.notes[-1][3]
    s2 = L25Program(LV, near=False)
    ml, res, ctx = harness(s2)
    ml.an.segments = zigzag(4)
    step(ctx, s2, 1, [est(b3(leave=11.5))], price=12.0)
    assert ctx.has_pending(1) and ctx.broker.orders[0].tag == 'B3'
    s3 = L25Program(LV)                                            # 价格没越过，但点位之后的向上（#3）已经走完
    ml, res, ctx = harness(s3)
    ml.an.segments = zigzag(5)
    step(ctx, s3, 1, [est(b3(leave=15.0))], price=12.0)
    assert not ctx.has_pending(1) and res.notes[-1][2] == 'FAR' and '刚形成' in res.notes[-1][3]


def test_X0_stop_only_at_half_hour_close():
    """持有三买：收盘跌回 ZG 之下，只在 30 分钟K线收盘那根才卖（X0）。"""
    s = L25Program(LV)
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    bought(s, ctx, res, b3(zg=11.0))
    step(ctx, s, 10, price=10.8)                                   # 09:41：不是 30 分钟收盘
    assert not ctx.has_pending(-1)
    step(ctx, s, 29, price=10.8)                                   # 10:00：30 分钟收盘
    o = ctx.broker.orders[0]
    assert o.side < 0 and o.tag == 'X0' and 'ZG' in o.reason


def test_E1_first_up_only_then_hold_to_divergence():
    """入场后第一段向上没越过 → E1（L79 第12段）；越过 → 中枢上移，之后的向上不再比（L79 第13段），等背驰。"""
    s = L25Program(LV)
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    bought(s, ctx, res, b3())
    ml.an.segments = zigzag(5)
    with_assess({3: DivState.WATCH}, lambda: step(ctx, s, 3, seg_changed=True))
    assert ctx.broker.orders[0].tag == 'E1' and 'L79 第12段' in ctx.broker.orders[0].reason

    s = L25Program(LV)
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    bought(s, ctx, res, b3())
    ml.an.segments = zigzag(5)
    with_assess({3: DivState.DENIED}, lambda: step(ctx, s, 3, seg_changed=True))
    assert s.hold.phase == 'trend' and not ctx.has_pending(-1)
    ml.an.segments = zigzag(7)
    with_assess({5: DivState.WATCH}, lambda: step(ctx, s, 4, seg_changed=True))
    assert not ctx.has_pending(-1)                                 # 中枢上移中不做短差


def test_XS_exit_then_B3R_reentry_L24_10():
    """30 分钟盘卖成立 → XS 全部卖出；之后 B（盘卖所在的中枢）的三买 → 回补（L24 第10段）；reenter=False 不回补。"""
    for reenter in (True, False):
        s = L25Program(LV, reenter=reenter)
        ml, res, ctx = harness(s)
        ml.an.segments = zigzag(4)
        bought(s, ctx, res, b3(pivot=1))
        ps = FakePoint(5, BSKind.PS, 16.0, 60, 5, pivot=2)
        step(ctx, s, 6, [est(ps)])
        o = ctx.broker.orders[0]
        assert o.tag == 'XS' and s.watch == 2 and 'L25 第7段' in o.reason
        ctx.broker.new_day(None)
        step(ctx, s, 7)
        step(ctx, s, 8)
        assert ctx.position == 0 and s.hold is None
        step(ctx, s, 9, [est(b3(index=6, order=2, pivot=2, leave=17.0, zg=14.0, point_at=80, seg=7))])
        if reenter:
            assert ctx.has_pending(1) and ctx.broker.orders[0].tag == 'B3R' and 'L24 第10段' in ctx.broker.orders[0].reason
        else:
            assert not ctx.has_pending(1)


def test_XN_nest_exit_L27_5():
    """1 分钟一卖成立，30 分钟 → 1 分钟同一个极值上都是向上的背驰段，最下面一层正是这个点 → XN（L27 第5段、L61）。"""
    s = L25Program(LV)
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    bought(s, ctx, res, b3())
    rec_top = SimpleNamespace(direction=1, c=SimpleNamespace(end=SimpleNamespace(raw_index=70)),
                              pivot=SimpleNamespace(index=2))
    rec_low = SimpleNamespace(direction=1)
    node = lambda lv, rec: SimpleNamespace(level=lv, record=rec, is_candidate=True, cmp=None)
    ml.chain = SimpleNamespace(nodes=(node(LV, rec_top), node('1分钟', rec_low)), inner=())
    other = FakePoint(9, BSKind.S1, 16.0, 70, 9, record=SimpleNamespace())
    step(ctx, s, 5, base_points=[est(other)])                      # 不是这一层的点：不卖
    assert not ctx.has_pending(-1)
    s1 = FakePoint(10, BSKind.S1, 16.0, 70, 9, record=rec_low)
    step(ctx, s, 6, base_points=[est(s1)])
    o = ctx.broker.orders[0]
    assert o.tag == 'XN' and 'L27 第5段' in o.reason and s.watch == 2


def test_moved_B3_on_same_pivot_keeps_position():
    """三买被改动、同一个中枢上另起一个更低的三买：持仓跟到新的点，不买不卖（依据还在）。"""
    s = L25Program(LV)
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    bought(s, ctx, res, b3(pivot=1))
    ml.an.segments = zigzag(6)
    q = b3(index=3, price=11.5, pivot=1, point_at=50, seg=4)
    step(ctx, s, 5, [est(q)])
    assert s.hold.point is q and s.hold.anchor == 50 and not ctx.has_pending(0) and res.notes[-1][2] == 'MV'


def test_same_basis_only_once_L79_15():
    """在中枢 #1 的三买上买过、X0 卖出之后，同一个中枢上另起的三买不再买（AGAIN）；别的中枢的第一个三买照买。"""
    s = L25Program(LV)
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    bought(s, ctx, res, b3(pivot=1))
    step(ctx, s, 29, price=10.8)                                   # 10:00 收盘跌回 ZG 之下：X0
    assert ctx.broker.orders[0].tag == 'X0'
    ctx.broker.new_day(None)
    step(ctx, s, 30, price=10.8)
    assert ctx.position == 0 and s.hold is None
    step(ctx, s, 31, [est(b3(index=4, pivot=1, point_at=60, seg=5))])
    assert not ctx.has_pending(1) and res.notes[-1][2] == 'AGAIN' and 'L79 第15段' in res.notes[-1][3]
    step(ctx, s, 32, [est(b3(index=5, pivot=3, point_at=70, seg=6))])
    assert ctx.has_pending(1) and ctx.broker.orders[0].tag == 'B3'


# ============================================================================ 真实数据
def _real_frame():
    src = LocalCsvSource.long()
    if '300308.SZ' in src.available_codes():
        return src.get_bars('300308.SZ', '1min', '2023-01-01', '2024-12-31'), '300308.SZ'
    if local_data_path('300308.SZ') is None:
        return None, None
    return LocalCsvSource().get_bars('300308.SZ', '1min'), '300308.SZ'


def test_real_data_prefix_and_reasons():
    """真实数据：只喂前 2/3 时的成交与喂完全部时前 2/3 里的成交相同（没有未来函数）；每笔买入在信号之后、理由带出处。"""
    df, code = _real_frame()
    if df is None:
        skip('没有 300308.SZ 的数据')
    mk = lambda: [L25Program(LV), L25Program(LV, nest_exit=False, near=False)]
    tf = len(df) // 5
    full = Backtester(df, mk(), ('1min',), symbol=code, trade_from=tf).run()
    n = len(df) * 2 // 3
    part = Backtester(df.iloc[:n], mk(), ('1min',), symbol=code, trade_from=tf).run()
    for name in full.results:
        a = [(f.at, f.side, f.qty, f.price, f.tag) for f in full[name].fills if f.tag != 'END' and f.at < n]
        b = [(f.at, f.side, f.qty, f.price, f.tag) for f in part[name].fills if f.tag != 'END']
        assert a == b, name
    for name in full.results:
        for t in full[name].trades:
            meta = full[name].broker.order_of(t.entry).meta
            assert t.entry_at > meta['signal_base'] and meta['entry'] in ('B2', 'B3', 'B3R')
            assert 'L' in t.reason_in


if __name__ == '__main__':
    run_module(globals())
