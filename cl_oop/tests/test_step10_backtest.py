# -*- coding: utf-8 -*-
"""
Step 10 测试：独立的回测器与原文的操作程式。

    · 交易规则（实现约定，BacktestConfig）：下一根K线开盘成交、滑点、一手、费用（佣金最低 5 元、印花税只收卖出）、T+1、
      一字涨跌停、买单过期、0 成交量K线、除权缺口自动复权、数据结束计价；
    · 没有未来函数：策略在第 i 根K线收盘后只看到前 i 根；只喂一段前缀时，前缀里的成交与喂完全部时相同；
    · 原文的操作程式（library）：入场 B1 / B2（不含跌破一买）/ B3（第一个中枢，L79 第14段）/ B3A / PB / NEST，
      出场 E1（新的次级别向上不能新高或盘整背驰，L79 第12段、L86 第21段）、E2（背驰先卖一半，L79 第13段）、
      E3（二卖、三卖，L49 第9段）、E4（依据失效、撤销、被跌破）；L38 第8段同级别分解程式的每一步；
    · 统计量与报告；回放页 Step 10 的数据（每个决定那一刻的结构，没有未来）。
"""
import random
from types import SimpleNamespace

import pandas as pd

from _helpers import local_data_path, run_module, skip
from chanlun_oop.backtest import (BacktestConfig, Backtester, Bar, Broker, BuyAndHold, ChanProgram, SameLevelProgram,
                                  Strategy, StrategyContext, find_down_end, fresh_points, limit_pct, limit_prices,
                                  max_drawdown, round_price, standard_strategies, trade_report, trade_rows)
from chanlun_oop.backtest import library as LIB
from chanlun_oop.backtest.engine import StrategyResult
from chanlun_oop.core.bsp import BSKind, BSStatus
from chanlun_oop.core.divergence import DivState
from chanlun_oop.data import LocalCsvSource
from chanlun_oop.viz.bt_player import BacktestReplay, make_strategy
from chanlun_oop.viz.player import template_html


# ============================================================================ 工具
def trading_minutes(days, start='2025-03-03'):
    """从 start 起 days 个交易日的 1 分钟K线时刻（09:30 集合竞价、09:31 … 11:30、13:01 … 15:00）。"""
    out, d, n = [], pd.Timestamp(start), 0
    while n < days:
        if d.weekday() < 5:
            base = d.normalize()
            out.append(base + pd.Timedelta(hours=9, minutes=30))
            out.extend(base + pd.Timedelta(hours=9, minutes=30 + k) for k in range(1, 121))
            out.extend(base + pd.Timedelta(hours=13, minutes=k) for k in range(1, 121))
            n += 1
        d += pd.Timedelta(days=1)
    return out


def minute_frame(days, seed=7, start='2025-03-03', p0=20.0):
    """随机游走的 1 分钟K线表（两位小数，有趋势段）。"""
    rng = random.Random(seed)
    rows, p, trend = [], p0, 0.0
    for i, t in enumerate(trading_minutes(days, start)):
        if i % 600 == 0:
            trend = rng.choice([-0.012, -0.006, 0.0, 0.006, 0.012])
        p = max(2.0, p + trend + rng.choice([-3, -2, -1, 0, 1, 2, 3]) * 0.01)
        h, l = round(p + rng.choice([0, 1, 2, 3]) * 0.01, 2), round(p - rng.choice([0, 1, 2, 3]) * 0.01, 2)
        rows.append((t, round(rng.uniform(l, h), 2), h, l, round(rng.uniform(l, h), 2), 100.0))
    return pd.DataFrame(rows, columns=['time', 'open', 'high', 'low', 'close', 'volume'])


def bar(i, o, h=None, l=None, c=None, v=100.0, t=None):
    h = o if h is None else h
    l = o if l is None else l
    c = o if c is None else c
    return Bar(i, t if t is not None else i, o, h, l, c, v)


class Script(Strategy):
    """按脚本下单：plan = {K线序号: ('buy' / 'sell', 比例)}；记下每根K线看到的东西。"""

    def __init__(self, plan, name='script'):
        self.plan = plan
        self.name = name
        self.seen = []
        self.fills = []

    def on_bar(self, ctx):
        an = ctx.ml[ctx.base]
        self.seen.append((ctx.i, len(an.raw_bars), an.raw_bars[-1].close, ctx.bar.close))
        act = self.plan.get(ctx.i)
        if act is not None:
            (ctx.buy if act[0] == 'buy' else ctx.sell)(act[1], 'plan', act[0])

    def on_fill(self, ctx, fill):
        self.fills.append(fill)


# ============================================================================ 交易规则
def test_limit_pct_and_prices():
    """涨跌幅：创业板、科创板 20%，北交所 30%，其余 10%；涨跌停价四舍五入到分（交易所的算法）。"""
    assert limit_pct('300308.SZ') == 0.2 and limit_pct('688009.SH') == 0.2 and limit_pct('301377.SZ') == 0.2
    assert limit_pct('600036.SH') == 0.1 and limit_pct('000999.SZ') == 0.1 and limit_pct('002466.SZ') == 0.1
    assert limit_pct('430047.BJ') == 0.3
    assert round_price(11.055) == 11.06 and round_price(8.991) == 8.99 and round_price(10.005) == 10.01
    assert limit_prices(10.05, 0.1) == (11.06, 9.05)
    assert limit_prices(None, 0.1) == (None, None)


def test_fees_min_commission_and_stamp_duty():
    """佣金万 2.5、最低 5 元；印花税 0.05% 只收卖出；过户费 0.001% 双向。"""
    b = Broker(BacktestConfig())
    assert b.fees_of(1, 100, 10.0) == (5.0, 0.0, 0.01)                   # 1000 元：佣金按最低 5 元
    com, stamp, tr = b.fees_of(-1, 10000, 50.0)                          # 50 万元卖出
    assert com == 125.0 and stamp == 250.0 and tr == 5.0


def test_next_open_fill_slippage_and_lots():
    """第 i 根收盘下的单，第 i+1 根开盘成交；买入加一个最小价位的滑点；数量是一手的整数倍，含费用后现金不为负。"""
    b = Broker(BacktestConfig(initial_cash=100000), '600036.SH')
    b.new_day(10.0)
    o = b.submit(1, 1.0, 'x', 'IN', at=5)
    assert o.is_pending and o.qty is None
    fs = b.match(bar(6, 10.0, 10.2, 9.9, 10.1))
    assert len(fs) == 1
    f = fs[0]
    assert f.at == 6 and f.price == 10.01 and f.qty % 100 == 0 and f.qty == 9900
    assert b.cash >= 0 and abs(b.cash - (100000 - 9900 * 10.01 - f.fees)) < 1e-6
    assert b.shares == 9900 and b.sellable == 0                          # T+1：当天买的不能卖


def test_t_plus_one():
    """T+1：当天买入的股票当天卖不出，卖单留到下一个交易日的第一根K线。"""
    b = Broker(BacktestConfig(initial_cash=100000), '600036.SH')
    b.new_day(10.0)
    b.submit(1, 1.0, at=0)
    b.match(bar(1, 10.0))
    o = b.submit(-1, 1.0, at=1)
    assert o.qty == b.shares
    assert b.match(bar(2, 10.5)) == [] and o.is_pending
    b.new_day(10.5)                                                      # 第二天
    fs = b.match(bar(3, 10.6))
    assert len(fs) == 1 and fs[0].price == 10.59 and b.shares == 0 and not b.orders
    assert len(b.trades) == 1 and not b.trades[0].is_open


def test_limit_up_blocks_buy_and_limit_down_blocks_sell():
    """一字涨停（整根K线最高 = 最低 = 涨停价）买不进，订单留着；开盘价在涨停价、但盘中打开的，按涨停价成交（不加滑点越过）。
    一字跌停卖不出。"""
    b = Broker(BacktestConfig(initial_cash=100000), '600036.SH')
    b.new_day(10.0)                                                      # 涨停 11.0、跌停 9.0
    o = b.submit(1, 1.0, at=0)
    assert b.match(bar(1, 11.0)) == [] and o.is_pending                  # 一字涨停
    fs = b.match(bar(2, 11.0, 11.0, 10.8, 10.9))                         # 打开
    assert len(fs) == 1 and fs[0].price == 11.0
    b.new_day(10.9)                                                      # 跌停 9.81
    s = b.submit(-1, 1.0, at=2)
    assert b.match(bar(3, 9.81)) == [] and s.is_pending                  # 一字跌停
    fs = b.match(bar(4, 9.81, 9.95, 9.81, 9.9))
    assert len(fs) == 1 and fs[0].price == 9.81                          # 开盘在跌停价：不加滑点越过跌停价


def test_buy_ttl_and_zero_volume():
    """买单 buy_ttl 根K线还没成交就作废；成交量为 0 的K线不撮合（订单留到下一根）。"""
    b = Broker(BacktestConfig(initial_cash=100000, buy_ttl=3), '600036.SH')
    b.new_day(10.0)
    o = b.submit(1, 1.0, at=0)
    assert b.match(bar(1, 10.0, v=0.0)) == [] and o.is_pending           # 0 成交量
    for i in (2, 3):
        assert b.match(bar(i, 11.0)) == []                               # 一字涨停
    b.match(bar(4, 10.5, 10.6, 10.4))
    assert o.status == 'expired' and b.shares == 0


def test_partial_sells_make_one_trade():
    """一笔交易 = 从空仓到再次空仓：先卖一半、再卖剩下的，记为一笔，收益 = (卖出所得 - 费用) / (买入金额 + 费用) - 1。"""
    b = Broker(BacktestConfig(initial_cash=100000, slippage_ticks=0), '600036.SH')
    b.new_day(10.0)
    b.submit(1, 1.0, at=0)
    b.match(bar(1, 10.0))
    b.mark(bar(1, 10.0, 10.2, 9.5, 10.0))
    b.new_day(10.0)
    b.submit(-1, 0.5, at=1)
    f1 = b.match(bar(2, 10.5))[0]
    assert f1.qty == 4900 and b.trade is not None                       # 9900 的一半向下取整到一手
    b.mark(bar(2, 10.5, 11.0, 10.4, 10.8))
    b.submit(-1, 1.0, at=2)
    f2 = b.match(bar(3, 10.8))[0]
    assert f2.qty == 5000 and b.shares == 0
    t = b.trades[0]
    assert len(t.exits) == 2 and abs(t.pnl - (t.proceeds - t.cost)) < 1e-9
    assert abs(t.ret - t.pnl / t.cost) < 1e-12
    assert abs(t.mae - (9.5 / 10.0 - 1)) < 1e-12 and abs(t.mfe - (11.0 / 10.0 - 1)) < 1e-12


def test_liquidate_at_end():
    """数据结束：撤掉挂单，持仓按最后收盘价记作卖出（不受 T+1 限制），交易有结局。"""
    b = Broker(BacktestConfig(initial_cash=100000), '600036.SH')
    b.new_day(10.0)
    b.submit(1, 1.0, at=0)
    b.match(bar(1, 10.0))
    b.submit(1, 0.5, at=1)
    f = b.liquidate(bar(2, 10.2, 10.3, 10.1, 10.25))
    assert f is not None and f.tag == 'END' and f.price == 10.25 and b.shares == 0 and not b.orders
    assert b.trades and not b.trades[0].is_open


def test_engine_next_open_and_no_future():
    """引擎：策略在第 i 根收盘后看到的分析器正好有 i+1 根K线（没有未来）；第 i 根下的单在第 i+1 根开盘成交。"""
    df = minute_frame(4, seed=3)
    s = Script({300: ('buy', 1.0), 700: ('sell', 1.0)})
    run = Backtester(df, [s], ('1min', '5min'), symbol='600036.SH').run()
    assert all(n == i + 1 and a == b for i, n, a, b in s.seen)
    assert [f.at for f in s.fills] == [301, 701]
    assert abs(s.fills[0].price - (run.opens[301] + 0.01)) < 1e-9
    assert abs(s.fills[1].price - (run.opens[701] - 0.01)) < 1e-9
    res = run['script']
    assert len(res.equity) == len(df) and res.trades[0].bars == 400


def test_warmup_trade_from():
    """trade_from 之前是预热：下不了单（买入持有从这一根才买）。"""
    df = minute_frame(3, seed=4)
    run = Backtester(df, [BuyAndHold()], ('1min',), trade_from=241).run()
    assert run.trade_from == 241 and run['BH'].fills[0].at == 242


def test_ex_rights_gap_adjusted():
    """除权缺口：开盘价越过涨跌停范围（正常交易做不到）→ 以开盘价为除权参考价，此后价格乘上因子（后复权）。
    买入持有的收益与没有除权的同一条价格路径相同（只差一手取整与费用）。"""
    df = minute_frame(3, seed=8, p0=30.0)
    k0 = 482                                                             # 第三天的第一根
    gapped = df.copy()
    for c in ('open', 'high', 'low', 'close'):
        gapped.loc[k0:, c] = (gapped.loc[k0:, c] / 1.5).round(2)        # 10 送 5
    run_a = Backtester(df, [BuyAndHold()], ('1min',), symbol='600036.SH').run()
    run_b = Backtester(gapped, [BuyAndHold()], ('1min',), symbol='600036.SH').run()
    assert run_a.adjustments == [] and len(run_b.adjustments) == 1
    k, t, f, cum = run_b.adjustments[0]
    assert k == k0 and abs(f - df['close'][k0 - 1] / gapped['open'][k0]) < 1e-12
    assert run_b.opens[k0] == run_b.closes[k0 - 1]                       # 复权后开盘价 = 前收盘价
    ra, rb = run_a['BH'].equity[-1], run_b['BH'].equity[-1]
    assert abs(ra / rb - 1) < 0.01
    run_c = Backtester(gapped, [BuyAndHold()], ('1min',), symbol='600036.SH',
                       config=BacktestConfig(adjust_gaps=False)).run()
    assert run_c['BH'].equity[-1] < 0.8 * ra                            # 不复权：把除权当成了下跌


def test_prefix_consistency_no_future():
    """没有未来函数：只喂前 N 根K线时的成交，与喂完全部时前 N 根里的成交完全相同（最后的计价卖出除外）。"""
    code = '300308.SZ'
    path = local_data_path(code)
    if path is None:
        df = minute_frame(30, seed=11)
        code = '600036.SH'
    else:
        df = LocalCsvSource().get_bars(code, '1min').iloc[20000:36000].reset_index(drop=True)
    mk = lambda: [ChanProgram('1min', 'B3'), ChanProgram('1min', 'PB'), ChanProgram('5min', 'B3A'),
                  ChanProgram('5min', 'NEST'), SameLevelProgram('1min'), SameLevelProgram('5min')]
    full = Backtester(df, mk(), ('1min', '5min'), symbol=code).run()
    n = len(df) * 2 // 3
    part = Backtester(df.iloc[:n], mk(), ('1min', '5min'), symbol=code).run()
    total = 0
    for name in full.results:
        a = [(f.at, f.side, f.qty, f.price, f.tag) for f in full[name].fills if f.tag != 'END' and f.at < n]
        b = [(f.at, f.side, f.qty, f.price, f.tag) for f in part[name].fills if f.tag != 'END']
        assert a == b, name
        total += len(a)
    assert total > 0


# ============================================================================ 原文的操作程式（用假的结构对象检验每条规则）
class FakePoint:
    def __init__(self, index, kind, price, point_at, seg, status=BSStatus.ENDED, info=None, record=None):
        self.index, self.kind, self.price, self.point_at, self.seg = index, kind, price, point_at, seg
        self.status, self.info, self.record = status, info or {}, record
        self.pivot = SimpleNamespace(index=1)

    side = property(lambda self: self.kind.side)
    is_live = property(lambda self: self.status.live)

    def name(self):
        return '%s #%d' % (self.kind.short, self.index)

    def status_text(self):
        return self.status.label


class FakeSeg:
    def __init__(self, k, d, a, b, lo, hi, is_open=False):
        self.index, self.lo, self.hi, self.is_open = k, lo, hi, is_open
        self.direction = d
        self.start, self.end = SimpleNamespace(raw_index=a), SimpleNamespace(raw_index=b)
        self.low, self.high = lo, hi


def zigzag(n, open_last=True):
    """n 段首尾相接的线段：偶数序号向下、奇数向上，端点在操作级别第 10k 根K线。"""
    out = []
    for k in range(n):
        d = -1 if k % 2 == 0 else 1
        out.append(FakeSeg(k, d, 10 * k, 10 * (k + 1), 10.0 + k, 11.0 + k, open_last and k == n - 1))
    return out


class FakeML:
    def __init__(self, level='30min'):
        self.base = '1min'
        self.freqs = ('1min', level)
        self.an = SimpleNamespace(segments=[], div_macd=None, bsps=[])
        self.level = level
        self.chain = None

    def __getitem__(self, f):
        return self.an

    def extreme_base(self, lv, k, side, price):
        return k

    def bar_span(self, lv, k):
        return k, k

    def nest(self, top):
        return self.chain


def harness(strategy, level='30min'):
    """一个假的引擎：真的 Broker 与 StrategyContext，假的结构（FakeML）。"""
    ml = FakeML(level)
    eng = SimpleNamespace(ml=ml, trading=True, day_no=0)
    res = StrategyResult(strategy, Broker(BacktestConfig(initial_cash=1000000), '600036.SH'))
    ctx = StrategyContext(eng, res)
    return ml, res, ctx


def step(ctx, strategy, i, level, points=(), seg_changed=False, low=100.0, price=10.0):
    """第 i 根K线：level 这一级喂进了新K线；points：[(点, 旧状态, 新状态)]。先撮合挂单（开盘价 price），再调用策略。"""
    b = ctx.broker
    if b.orders:
        b.new_day(None)
        for f in b.match(bar(i, price)):
            ctx._set(i, bar(i, price), None)
            strategy.on_fill(ctx, f)
    r = SimpleNamespace(bsp=SimpleNamespace(changed=list(points)),
                        segment=SimpleNamespace(changes=seg_changed), raw=SimpleNamespace(low=low))
    up = SimpleNamespace(results={level: r})
    ctx._set(i, bar(i, price), up)
    b.mark(bar(i, price))
    strategy.on_bar(ctx)


def fake_assess(states):
    """把 library.assess_pair 换成按线段序号给结果的假函数：states = {k: DivState}。"""
    def f(segs, k, d, macd, layer, unit, lo):
        st = states.get(k)
        if st is None:
            return None
        return SimpleNamespace(state=st, force_text=lambda: '黄白线 c < b ✓')
    return f


def with_assess(states, fn):
    old = LIB.assess_pair
    LIB.assess_pair = fake_assess(states)
    try:
        fn()
    finally:
        LIB.assess_pair = old


def est(p):
    return (p, BSStatus.CANDIDATE, BSStatus.ENDED)


def test_fresh_points_and_find_down_end():
    """刚成立 = 这次更新里从候选变成已成立 / 已确认；终点在某根K线上的向下线段。"""
    a = FakePoint(0, BSKind.B3, 10.0, 30, 2)
    c = FakePoint(1, BSKind.S1, 12.0, 40, 3, status=BSStatus.FAILED)
    r = SimpleNamespace(bsp=SimpleNamespace(changed=[est(a), (c, BSStatus.CANDIDATE, BSStatus.ENDED),
                                                     (a, BSStatus.ENDED, BSStatus.CONFIRMED)]))
    assert fresh_points(r) == [a]
    assert fresh_points(None) == []
    segs = zigzag(6)
    assert find_down_end(segs, 30) == 2 and find_down_end(segs, 20) is None and find_down_end(segs, 25) is None


def test_entry_filters_B3_first_pivot_and_B2_not_past():
    """B3 只要第一个中枢的第三类买点（L79 第14段）；B3A 不论第几个；B2 不含跌破一买的（L86 第21段）；B1、PB 只认自己。"""
    b3_1 = FakePoint(0, BSKind.B3, 10.0, 30, 2, info={'order': 1})
    b3_2 = FakePoint(1, BSKind.B3, 10.0, 30, 2, info={'order': 2})
    b2_in = FakePoint(2, BSKind.B2, 10.0, 30, 2, info={'position': 'inside'})
    b2_past = FakePoint(3, BSKind.B2, 10.0, 30, 2, info={'position': 'past'})
    assert ChanProgram('30min', 'B3').accept(b3_1) and not ChanProgram('30min', 'B3').accept(b3_2)
    assert ChanProgram('30min', 'B3A').accept(b3_2)
    assert ChanProgram('30min', 'B2').accept(b2_in) and not ChanProgram('30min', 'B2').accept(b2_past)
    assert not ChanProgram('30min', 'B1').accept(b3_1)
    assert ChanProgram('30min', 'PB').accept(FakePoint(4, BSKind.PB, 10.0, 30, 2))


def test_b3_entry_then_E1_no_new_high():
    """B3 成立 → 下一根开盘买入；回试之后第一段向上（seg+1）没越过离开段的高点（WATCH）→ 全部卖出（L79 第12段）。"""
    s = ChanProgram('30min', 'B3')
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)                                           # #2 向下（回试）已结束，#3 向上在走
    p = FakePoint(0, BSKind.B3, 12.0, 30, 2, info={'order': 1, 'zg': 11.0})
    step(ctx, s, 1, '30min', [est(p)])
    assert ctx.has_pending(1) and res.notes[-1][2] == 'IN'
    meta = ctx.broker.orders[0].meta
    assert meta['kind'] == 'B3' and meta['price'] == 12.0 and meta['signal_base'] == 1
    step(ctx, s, 2, '30min')
    assert ctx.position > 0 and s.hold.filled
    ml.an.segments = zigzag(5)                                           # #3 结束
    with_assess({3: DivState.WATCH}, lambda: step(ctx, s, 3, '30min', seg_changed=True))
    o = ctx.broker.orders[0]
    assert o.side < 0 and o.tag == 'E1' and o.qty == ctx.position and 'L79 第12段' in o.reason
    step(ctx, s, 4, '30min')                                             # T+1 在假引擎里没有换日：再给一天
    ctx.broker.new_day(None)
    step(ctx, s, 5, '30min')
    assert ctx.position == 0 and s.hold is None and res.trades[0].exits[0].tag == 'E1'


def test_b3_E1_denied_holds_then_compares_next_up():
    """越过且不背驰（DENIED）→ 继续持有，下一次比较的是再下一段向上对这一段（L79 第13段的"一个次级别上去"）。"""
    s = ChanProgram('30min', 'B3')
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    p = FakePoint(0, BSKind.B3, 12.0, 30, 2, info={'order': 1})
    step(ctx, s, 1, '30min', [est(p)])
    step(ctx, s, 2, '30min')
    ml.an.segments = zigzag(5)
    with_assess({3: DivState.DENIED}, lambda: step(ctx, s, 3, '30min', seg_changed=True))
    assert not ctx.has_pending(-1) and s.hold.passed == 1
    ml.an.segments = zigzag(7)
    with_assess({3: DivState.DENIED, 5: DivState.CANDIDATE}, lambda: step(ctx, s, 4, '30min', seg_changed=True))
    o = ctx.broker.orders[0]
    assert o.tag == 'E1' and '盘整背驰' in o.reason


def test_b1_E1_starts_at_second_up_after_turn():
    """B1 / PB / NEST 的 E1 从转折后第二段向上起（比的是转折后第一段向上，L86 第21段）：seg+1 不比，seg+3 才比。"""
    s = ChanProgram('30min', 'B1')
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    p = FakePoint(0, BSKind.B1, 12.0, 30, 2)
    step(ctx, s, 1, '30min', [est(p)])
    step(ctx, s, 2, '30min')
    ml.an.segments = zigzag(6)                                           # #3 向上、#4 向下结束
    with_assess({3: DivState.WATCH}, lambda: step(ctx, s, 3, '30min', seg_changed=True))
    assert not ctx.has_pending(-1)                                       # 转折后第一段向上不比
    ml.an.segments = zigzag(7)
    with_assess({3: DivState.WATCH, 5: DivState.WATCH}, lambda: step(ctx, s, 4, '30min', seg_changed=True))
    assert ctx.broker.orders[0].tag == 'E1'


def test_E4_price_broken_for_turning_points():
    """一买、盘买、区间套：操作级别的K线跌破入场点 → 全部卖出（E4，实现约定）；B3 不用这一条。"""
    for entry, kind, expect in (('B1', BSKind.B1, True), ('PB', BSKind.PB, True), ('B3', BSKind.B3, False)):
        s = ChanProgram('30min', entry)
        ml, res, ctx = harness(s)
        ml.an.segments = zigzag(4)
        p = FakePoint(0, kind, 12.0, 30, 2, info={'order': 1})
        step(ctx, s, 1, '30min', [est(p)])
        step(ctx, s, 2, '30min', low=12.5)
        step(ctx, s, 3, '30min', low=11.9)
        assert ctx.has_pending(-1) == expect, entry
        if expect:
            assert ctx.broker.orders[0].tag == 'E4'


def test_E4_failed_point_and_cancel_before_fill():
    """入场依据失效 → 全部卖出；买单还没成交就出现出场信号 → 撤掉买单，放弃这次入场。"""
    s = ChanProgram('30min', 'B3')
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    p = FakePoint(0, BSKind.B3, 12.0, 30, 2, info={'order': 1})
    step(ctx, s, 1, '30min', [est(p)])
    p.status = BSStatus.FAILED
    ctx._set(1, bar(1, 10.0), SimpleNamespace(results={}))
    s.on_bar(ctx)                                                        # 还没成交
    assert not ctx.broker.orders and s.hold is None and res.notes[-1][2] == 'E4'
    q = FakePoint(1, BSKind.B3, 12.0, 30, 2, info={'order': 1})
    step(ctx, s, 2, '30min', [est(q)])
    step(ctx, s, 3, '30min')
    q.status = BSStatus.REVOKED
    step(ctx, s, 4, '30min')
    assert ctx.broker.orders[0].tag == 'E4' and ctx.broker.orders[0].qty == ctx.position


def test_E2_half_then_all_and_E3():
    """一卖 / 盘卖成立 → 先卖一半（L79 第13段），再出现 → 全部卖出；二卖、三卖成立 → 全部卖出（L49 第9段）；
    卖点的点位要在入场点之后。on_s1='all' 一次全卖（L49 第10段）。"""
    s = ChanProgram('30min', 'B3')
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    p = FakePoint(0, BSKind.B3, 12.0, 30, 2, info={'order': 1})
    step(ctx, s, 1, '30min', [est(p)])
    step(ctx, s, 2, '30min')
    shares = ctx.position
    old = FakePoint(1, BSKind.S1, 13.0, 25, 1)                           # 点位在入场点之前：不算
    step(ctx, s, 3, '30min', [est(old)])
    assert not ctx.has_pending(-1)
    s1 = FakePoint(2, BSKind.S1, 13.0, 45, 3)
    step(ctx, s, 4, '30min', [est(s1)])
    o = ctx.broker.orders[0]
    assert o.tag == 'E2' and o.qty == (shares // 2) // 100 * 100 and s.hold.half
    ctx.broker.new_day(None)
    step(ctx, s, 5, '30min')
    assert 0 < ctx.position < shares
    ps = FakePoint(3, BSKind.PS, 13.5, 55, 5)
    step(ctx, s, 6, '30min', [est(ps)])
    assert ctx.broker.orders[0].tag == 'E2' and ctx.broker.orders[0].qty == ctx.position
    s2 = ChanProgram('30min', 'B3')
    ml, res, ctx = harness(s2)
    ml.an.segments = zigzag(4)
    step(ctx, s2, 1, '30min', [est(FakePoint(0, BSKind.B3, 12.0, 30, 2, info={'order': 1}))])
    step(ctx, s2, 2, '30min')
    step(ctx, s2, 3, '30min', [est(FakePoint(1, BSKind.S3, 12.5, 45, 3))])
    assert ctx.broker.orders[0].tag == 'E3' and ctx.broker.orders[0].qty == ctx.position
    s3 = ChanProgram('30min', 'B3', on_s1='all')
    ml, res, ctx = harness(s3)
    ml.an.segments = zigzag(4)
    step(ctx, s3, 1, '30min', [est(FakePoint(0, BSKind.B3, 12.0, 30, 2, info={'order': 1}))])
    step(ctx, s3, 2, '30min')
    step(ctx, s3, 3, '30min', [est(FakePoint(1, BSKind.S1, 13.0, 45, 3))])
    assert ctx.broker.orders[0].qty == ctx.position


def test_nest_entry_requires_full_chain():
    """区间套：最小周期的一买 / 盘买成立，且从操作级别往下各级都是背驰段、最下面一级就是这个点的那次离开（L27 第5段）。"""
    s = ChanProgram('30min', 'NEST')
    ml, res, ctx = harness(s)
    rec = SimpleNamespace(direction=-1, c=SimpleNamespace(end=SimpleNamespace(raw_index=30)))
    rec0 = object()
    p = FakePoint(0, BSKind.PB, 9.5, 900, 7, record=rec0)
    node = lambda r, st: SimpleNamespace(record=r, is_candidate=st == 'candidate', level='x')
    ml.chain = SimpleNamespace(nodes=[node(rec, 'candidate'), node(rec0, 'denied')], text=lambda: '')
    step(ctx, s, 1, '1min', [est(p)])
    assert not ctx.has_pending(1)                                        # 有一层不是背驰段
    p2 = FakePoint(1, BSKind.PB, 9.5, 900, 7, record=rec0)
    ml.chain = SimpleNamespace(nodes=[node(rec, 'candidate'), node(rec0, 'candidate')], text=lambda: '')
    step(ctx, s, 2, '1min', [est(p2)])
    assert ctx.has_pending(1) and s.hold.anchor == 30 and s.hold.offset == 3


def test_b3n_entry_on_sub_level_point_L24_10():
    """B3N：操作级别第一个中枢的第三类买点还是候选时，小一级在同一个回试低点上成立一买 / 盘买 → 买入（L24 第10段"在次级别的
    第一类买点回补，刚好这反而构成该级别的第三类买点"）；价格对不上、不是第一个中枢的，不买；第三类买点失效 → 卖出。"""
    s = ChanProgram('30min', 'B3N')
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(3)
    q = FakePoint(5, BSKind.B3, 12.0, 30, 2, status=BSStatus.CANDIDATE, info={'order': 1, 'zg': 11.0})
    ml.an.bsps = [q]
    step(ctx, s, 1, '1min', [est(FakePoint(0, BSKind.PB, 12.1, 900, 7))])
    assert not ctx.has_pending(1)                                        # 价格对不上
    q2 = FakePoint(6, BSKind.B3, 12.1, 30, 2, status=BSStatus.CANDIDATE, info={'order': 2, 'zg': 11.0})
    ml.an.bsps = [q, q2]
    step(ctx, s, 2, '1min', [est(FakePoint(1, BSKind.PB, 12.1, 901, 7))])
    assert not ctx.has_pending(1)                                        # 不是第一个中枢
    p = FakePoint(2, BSKind.B1, 12.0, 902, 7)
    step(ctx, s, 3, '1min', [est(p)])
    h = s.hold
    assert ctx.has_pending(1) and h.extra is q and h.anchor == 30 and h.offset == 1 and h.turn
    assert ctx.broker.orders[0].meta['level'] == '1min' and 'L24 第10段' in ctx.broker.orders[0].reason
    step(ctx, s, 4, '30min')
    assert ctx.position > 0
    q.status = BSStatus.FAILED
    step(ctx, s, 5, '30min')
    assert ctx.broker.orders[0].tag == 'E4' and '三买 #5' in ctx.broker.orders[0].reason


def test_nested_exit_E1N():
    """E1N：要比较的那段向上线段还在走、高点没越过前一段向上的高点，小一级在这段里成立卖点 → 全部卖出（不等操作级别的线段
    结束）；卖点价格不低于前一段的高点、或这段已经越过前一段的高点，都不算；不加 nested_exit 的不做这一条。"""
    for nested, price, top, expect in ((True, 11.4, 11.5, True), (True, 12.5, 11.5, False), (True, 11.4, 12.6, False),
                                       (False, 11.4, 11.5, False)):
        s = ChanProgram('30min', 'B3', nested_exit=nested)
        ml, res, ctx = harness(s)
        segs = zigzag(4)
        segs[3].high = top                                               # 还在走的 #3 向上；前一段向上 #1 的高点 12
        ml.an.segments = segs
        step(ctx, s, 1, '30min', [est(FakePoint(0, BSKind.B3, 12.0, 30, 2, info={'order': 1}))])
        step(ctx, s, 2, '30min')
        step(ctx, s, 3, '1min', [est(FakePoint(1, BSKind.S2, price, 35, 3))])
        assert ctx.has_pending(-1) == expect, (nested, price, top)
        if expect:
            assert ctx.broker.orders[0].tag == 'E1N' and 'L79 第12段' in ctx.broker.orders[0].reason


def test_same_level_program_L38_8():
    """L38 第8段同级别分解程式的每一步：下跌背驰买入 → 向上第一段结束卖 → 向下第二段不破第一段低点买回 →
    向上超过且不背驰持有 → 不创新高卖出、转入向下段 → 向下第一段买回 → 向上第二段不升破卖出 → 向下没创新低买回、转入向上段。"""
    s = SameLevelProgram('30min')
    ml, res, ctx = harness(s)
    segs = zigzag(4)
    ml.an.segments = segs
    b1 = FakePoint(0, BSKind.B1, 12.0, 30, 2)
    step(ctx, s, 1, '30min', [est(b1)])
    assert ctx.has_pending(1) and s.phase == 'up' and s.stage == 'u1' and s.last == 30

    def advance(i, n, states=None, low=None):
        ml.an.segments = zigzag(n)
        if low is not None:
            ml.an.segments[n - 2].low = low
        with_assess(states or {}, lambda: step(ctx, s, i, '30min', seg_changed=True))
        ctx.broker.new_day(None)

    step(ctx, s, 2, '30min')
    assert ctx.position > 0
    advance(3, 5)                                                        # #3 向上第一段结束 → 卖
    assert ctx.broker.orders[0].tag == 'U1' and s.stage == 'd2'
    advance(4, 6, low=13.5)                                              # #4 低点 13.5 > #3 低点 13 → 买回
    assert s.stage == 'u' and res.notes[-1][2] == 'D2'
    advance(5, 7, {5: DivState.DENIED})                                  # #5 超过 #3、不背驰 → 持有
    assert res.notes[-1][2] == 'HOLD' and s.phase == 'up'
    advance(6, 9, {7: DivState.WATCH})                                   # #7 没超过 #5 → 卖，转入向下段
    assert s.phase == 'down' and s.stage == 'd1' and res.notes[-1][2] == 'UP'
    advance(7, 10)                                                       # #8 向下第一段 → 买回
    assert s.stage == 'u2' and res.notes[-1][2] == 'D1'
    segs = zigzag(11)
    segs[9].high = segs[8].high - 0.5                                    # #9 没升破 #8 的高点 → 卖
    ml.an.segments = segs
    step(ctx, s, 8, '30min', seg_changed=True)
    assert s.stage == 'd' and res.notes[-1][2] == 'U2'
    ctx.broker.new_day(None)
    advance(9, 12, {10: DivState.WATCH})                                 # #10 没跌破 #8 的低点 → 买回，转入向上段
    assert s.phase == 'up' and s.stage == 'u1' and res.notes[-1][2] == 'DN'
    codes = [n[2] for n in res.notes]
    assert codes == ['IN', 'U1', 'D2', 'HOLD', 'UP', 'D1', 'U2', 'DN']


def test_same_level_program_waits_after_broken_low():
    """向下第二段跌破第一段低点、又不与第一段之前的向下段盘整背驰 → 观望，等新的下跌背驰（L38 第8段第二种情况）。"""
    s = SameLevelProgram('30min')
    ml, res, ctx = harness(s)
    ml.an.segments = zigzag(4)
    step(ctx, s, 1, '30min', [est(FakePoint(0, BSKind.PB, 12.0, 30, 2))])
    step(ctx, s, 2, '30min')
    ml.an.segments = zigzag(5)
    step(ctx, s, 3, '30min', seg_changed=True)
    ctx.broker.new_day(None)
    segs = zigzag(6)
    segs[4].low = segs[3].low - 1.0
    ml.an.segments = segs
    with_assess({4: DivState.DENIED}, lambda: step(ctx, s, 4, '30min', seg_changed=True))
    assert s.phase == 'wait' and res.notes[-1][2] == 'WAIT'


# ============================================================================ 统计量、报告、真实数据
def test_max_drawdown_and_metrics():
    """最大回撤；买入持有的总收益、持仓占比 100%、一笔交易。"""
    assert abs(max_drawdown([100, 120, 90, 130, 117]) - (90 / 120 - 1)) < 1e-12
    assert max_drawdown([1, 2, 3]) == 0.0
    df = minute_frame(5, seed=9)
    run = Backtester(df, [BuyAndHold(), Script({}, 'idle')], ('1min',), symbol='600036.SH', trade_from=241).run()
    m = run['BH'].metrics(run)
    assert abs(m['total'] - (run['BH'].equity[-1] / 1e6 - 1)) < 1e-12
    assert m['trades'] == 1 and m['exposure'] > 0.99 and m['days'] == 4 and m['bench'] == m['total']
    z = run['idle'].metrics(run)
    assert z['total'] == 0.0 and z['trades'] == 0 and z['win'] is None and z['mdd'] == 0.0


def test_real_data_backtest_and_report():
    """真实数据：一只股票的一段，几种程式一起跑；现金、持股从不为负；每笔买入成交在信号的下一根K线或之后；报告有理由与出处。"""
    code = '000999.SZ'
    if local_data_path(code) is None:
        skip('没有本地数据 %s' % code)
    df = LocalCsvSource().get_bars(code, '1min').iloc[:30000]
    strats = [ChanProgram('1min', 'B3'), ChanProgram('5min', 'B3A'), ChanProgram('5min', 'PB'), SameLevelProgram('5min'),
              BuyAndHold()]
    run = Backtester(df, strats, ('1min', '5min'), symbol=code, trade_from=2000).run()
    n = 0
    for res in run:
        for f in res.fills:
            assert f.cash_after >= -1e-6 and f.shares_after >= 0
        for t in res.trades:
            meta = res.broker.order_of(t.entry).meta
            if 'signal_base' in meta:
                assert t.entry_at > meta['signal_base'] >= meta['point_base']
            n += 1
        assert min(res.equity) > 0
    assert n > 3
    txt = trade_report(run['B3@1min'], run)
    assert 'L79' in txt and '收益' in txt
    rows = trade_rows(run['B3@1min'], run)
    assert rows and {'ret', 'entry_gap', 'signal_lag', 'reason_in', 'exit_codes'} <= set(rows[0])


def test_standard_strategies_and_names():
    """统计用的策略组：每个级别 × 每种入场（最小周期没有区间套）+ 同级别分解 + 买入持有；名字不能重复。"""
    ss = standard_strategies(('1min', '5min'))
    names = [s.name for s in ss]
    assert 'NEST@1min' not in names and 'NEST@5min' in names and 'SL@1min' in names and names[-1] == 'BH'
    assert 'B3N@1min' not in names and 'B3N@5min' in names and 'B3+x@5min' in names and 'B3+x@1min' not in names
    assert len(names) == len(set(names))
    try:
        Backtester(minute_frame(1), [BuyAndHold(), BuyAndHold()])
        raise AssertionError('名字重复应该报错')
    except ValueError:
        pass


def test_replay_tab_data_and_template():
    """回放页 Step 10：BacktestReplay 记下程式的每个决定——那一刻操作级别的线段、中枢、买卖点（都不超过当下那根K线）、
    下的单与之后的成交（在当下之后）；模板里有这一页；程式名的写法。"""
    assert make_strategy('B3+x@30min').nested_exit and make_strategy('SL@5min').level == '5min'
    assert isinstance(make_strategy('BH'), BuyAndHold)
    for bad in ('XX@5min', 'B3', ''):
        try:
            make_strategy(bad)
            raise AssertionError('应该报错：%r' % bad)
        except ValueError:
            pass
    html = template_html()
    assert 'id="tab-step10"' in html and 'function renderBT' in html and "'#step10'" in html
    code = '300308.SZ'
    if local_data_path(code) is None:
        skip('没有本地数据 %s' % code)
    df = LocalCsvSource().get_bars(code, '1min').iloc[40000:60000].reset_index(drop=True)
    d = BacktestReplay(df, ('1min', '5min'), 'B3@1min', code, others=('SL@1min',), trade_from=1000).build()
    m = d['meta']                                              # 默认递归路线：'1min' 指 1 分钟级别
    assert m['strategy'] == 'B3@1min' and m['level'] == '1分钟' and m['route'] == 'recursive' and m['group'] == 1
    assert d['steps'] and len(d['others']) == 3
    dm = BacktestReplay(df, ('1min', '5min'), 'B3@5min', code, trade_from=1000, route='multi').build()
    assert dm['meta']['level'] == '5min' and dm['meta']['route'] == 'multi' and dm['meta']['freqs'] == ['1min', '5min']
    d5 = BacktestReplay(df, ('1min',), 'B3@5分钟', code, trade_from=1000).build()
    assert d5['meta']['group'] == 5 and all(len(r) == 7 and r[6] - r[0] < 5 for r in d5['bars'])
    for s in d5['steps']:                                      # 当下那一组只画到当下
        assert s['pg'] is None or (s['pg'][0] <= s['now'] == s['pg'][5])
        assert all(r[3] <= s['now'] for r in s['sg'])
    assert {s['c'] for s in d['steps']} >= {'IN', 'E1'}
    nfill = 0
    for s in d['steps']:
        now = s['now']
        assert all(r[3] <= now for r in s['sg']) and all(r[3] <= now for r in s['bp'])
        assert all(r[1] <= now for r in s['pv'])
        for o in s['od']:
            if o[4] is not None:
                assert o[4] > now                                       # 下一根K线开盘才成交
                nfill += 1
    assert nfill > 0 and all(r[0] <= max(s['now'] for s in d['steps']) for r in d['bars'])
    assert m['metrics']['trades'] == len(d['trades'])


if __name__ == '__main__':
    run_module(globals())
