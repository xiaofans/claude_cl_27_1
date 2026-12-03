# -*- coding: utf-8 -*-
"""
Backtester —— 独立的回测器（Step 10）：一份最小周期的K线，一个结构分析器，多个策略各用自己的账户，一遍跑完。

    bt = Backtester(df_1min, [ChanProgram('5分钟', 'B3'), BuyAndHold()], symbol='300308.SZ')
    run = bt.run()
    res = run['B3@5分钟']
    res.metrics(run)            # 收益、回撤、胜率……
    print(res.report(run))      # 成交与理由（引用原文）

每根基础K线的顺序（没有未来函数）：

    ① 开盘：各账户撮合之前挂的单（先卖后买；开盘价 ± 滑点；T+1、涨跌停、一手）
    ② 这根K线喂给结构分析器，各级更新到这根K线收盘。route='recursive'（默认，2026-11-01）：RecursiveAnalyzer，只在 1 分钟
       图上画线段，各级别由走势类型递归得到（Step 9，L63 第5段）；route='multi'：MultiLevelAnalyzer，每个周期各画各的
       线段，大周期的K线走完才喂（多周期联立，对照）
    ③ 收盘：各账户按收盘价计价，记下权益
    ④ 各策略看到这根K线收盘后的结构，下单 → 最早下一根K线开盘成交

所以一个信号在第 k 根K线收盘时出现，成交在第 k+1 根开盘；策略里用到的只能是第 k 根收盘及以前的结构。
"""
from dataclasses import replace
from array import array
from collections import OrderedDict
from typing import Dict, List, Optional, Sequence

from ..config import ChanConfig
from ..core.bar import RawBar
from ..data.base import normalize_frame, to_timestamp
from ..multilevel import MultiLevelAnalyzer
from ..recursive import RecursiveAnalyzer
from .broker import Bar, Broker
from .config import BacktestConfig, limit_pct, limit_prices
from .strategy import Strategy, StrategyContext


class StrategyResult:
    """一个策略的结果：broker（成交、交易）、equity（每根基础K线收盘后的权益）、notes（决策记录）。"""

    def __init__(self, strategy: Strategy, broker: Broker):
        self.strategy = strategy
        self.name = strategy.name
        self.broker = broker
        self.equity = array('d')
        self.held = 0                  # 收盘时有持仓的K线根数
        self.notes = []                # type: List[tuple]   (基础K线序号, 时间, 代码, 说明)

    @property
    def fills(self):
        return self.broker.fills

    @property
    def trades(self):
        return self.broker.trades

    def metrics(self, run: 'BacktestRun') -> dict:
        from .metrics import compute_metrics
        return compute_metrics(self, run)

    def report(self, run: 'BacktestRun', limit: int = 0) -> str:
        from .report import trade_report
        return trade_report(self, run, limit)

    def __repr__(self) -> str:
        return 'StrategyResult(%s, %d 笔成交, %d 笔交易)' % (self.name, len(self.fills), len(self.trades))


class BacktestRun:
    """一次回测的全部结果。opens / highs / lows / closes：撮合用的价格（复权后）；day_ends：每个交易日最后一根K线的序号；
    adjustments：[(序号, 时间, 因子, 累计因子)] 除权缺口；trade_from：从第几根K线起可以下单（之前是预热）。"""

    def __init__(self, symbol: str, freqs: Sequence[str], config: BacktestConfig, chan_config: ChanConfig, ml,
                 results: 'OrderedDict[str, StrategyResult]', times: list, opens, highs, lows, closes, day_ends: List[int],
                 adjustments: list, trade_from: int):
        self.symbol = symbol
        self.freqs = tuple(freqs)
        self.config = config
        self.chan_config = chan_config
        self.ml = ml
        self.results = results
        self.times = times
        self.opens, self.highs, self.lows, self.closes = opens, highs, lows, closes
        self.day_ends = day_ends
        self.adjustments = adjustments
        self.trade_from = trade_from

    def __getitem__(self, name: str) -> StrategyResult:
        return self.results[name]

    def __iter__(self):
        return iter(self.results.values())

    @property
    def n(self) -> int:
        return len(self.times)

    def day_of(self, i: int) -> int:
        """第 i 根基础K线是第几个交易日（从 0 起）。"""
        from bisect import bisect_left
        return bisect_left(self.day_ends, i)

    def benchmark(self) -> Optional[StrategyResult]:
        """买入持有（BuyAndHold）的结果，没有则为 None。"""
        from .library import BuyAndHold
        for r in self.results.values():
            if isinstance(r.strategy, BuyAndHold):
                return r
        return None

    def summary(self) -> 'OrderedDict[str, dict]':
        return OrderedDict((k, r.metrics(self)) for k, r in self.results.items())

    def __repr__(self) -> str:
        return 'BacktestRun(%s, %d 根K线, %s)' % (self.symbol, self.n, ', '.join(self.results))


class Backtester:
    """data：最小周期的K线表（列 time/open/high/low/close/volume，与 LocalCsvSource 的输出相同）；
    strategies：策略列表（名字不能重复）；freqs：第一个是 data 的周期（最基本的图）；route='multi' 时是联立的各个周期，
    route='recursive'（默认）时只用第一个，级别由递归得到（depth 级：1 分钟、5 分钟、30 分钟、日线……）；
    trade_from：从哪里起可以下单（'YYYY-MM-DD'、K线序号或 None），之前的K线只用来让各级结构成形（预热）。"""

    def __init__(self, data, strategies: Sequence[Strategy], freqs: Sequence[str] = ('1min', '5min', '30min'),
                 symbol: str = '', config: Optional[BacktestConfig] = None, chan_config: Optional[ChanConfig] = None,
                 configs: Optional[Dict[str, ChanConfig]] = None, trade_from=None, track_nest: bool = False,
                 route: str = 'recursive', depth: int = 4):
        if route not in ('recursive', 'multi'):
            raise ValueError("route 只能是 'recursive'（递归，默认）或 'multi'（多周期联立）")
        self.route = route
        self.depth = depth
        names = [s.name for s in strategies]
        if len(set(names)) != len(names):
            raise ValueError('策略名字重复：%s' % names)
        if not strategies:
            raise ValueError('至少要一个策略')
        self.data = data
        self.strategies = list(strategies)
        self.freqs = tuple(freqs)
        self.symbol = symbol
        self.config = config if config is not None else BacktestConfig()
        if getattr(data, 'attrs', {}).get('adjust') in ('qfq', 'hfq') and self.config.adjust_gaps:
            # 已复权的数据没有除权缺口可补；复权价各自四舍五入，涨跌停开盘会比按前收盘算的涨跌停价多出 1 分钱，
            # 再找缺口反而会把真实的跳空当成除权抹掉（专题 2）
            self.config = replace(self.config, adjust_gaps=False)
        self.chan_config = chan_config if chan_config is not None else ChanConfig()
        self.configs = configs
        self.trade_from = trade_from
        self.track_nest = track_nest
        self.ml = None                 # RecursiveAnalyzer 或 MultiLevelAnalyzer
        self.trading = False
        self.day_no = -1

    def _start_index(self, times: list) -> int:
        tf = self.trade_from
        if tf is None or tf == '':
            return 0
        if isinstance(tf, int):
            return max(0, tf)
        ts = to_timestamp(tf)
        for k, t in enumerate(times):
            if t >= ts:
                return k
        return len(times)

    def run(self, progress=None, every: int = 20000) -> BacktestRun:
        """跑一遍。progress(k, n)：每 every 根K线回调一次（可选）。"""
        cfg, cc = self.config, self.chan_config
        df = normalize_frame(self.data)
        n = len(df)
        times = df['time'].tolist()
        O, H, L, C = (df[c].tolist() for c in ('open', 'high', 'low', 'close'))
        V = [float(x) for x in df['volume'].tolist()]
        dec = cc.price_decimals
        tick = cfg.tick
        pct = limit_pct(self.symbol)
        configs = dict(self.configs or {})                 # 用到同级别分解的级别（Step 11）打开 ChanConfig.same_level
        for s in self.strategies:
            for lv in getattr(s, 'same_level_levels', ()):
                base = configs.get(lv, cc)
                if not base.same_level:
                    configs[lv] = replace(base, same_level=True)
        if self.route == 'recursive':
            ml = RecursiveAnalyzer(cc, self.symbol, self.depth, self.freqs[0], configs or None)
        else:
            ml = MultiLevelAnalyzer(self.freqs, cc, self.symbol, configs=configs or None, track_nest=self.track_nest)
        self.ml = ml
        results = OrderedDict((s.name, StrategyResult(s, Broker(cfg, self.symbol))) for s in self.strategies)
        ctxs = [StrategyContext(self, r) for r in results.values()]
        rlist = list(results.values())
        t0 = self._start_index(times)
        aO, aH, aL, aC = array('d'), array('d'), array('d'), array('d')
        factor = 1.0
        adjustments = []
        day_ends = []
        day = None
        prev_close = None
        self.trading = False
        self.day_no = -1
        for c in ctxs:
            c.strategy.on_start(c)
        bar = None
        for k in range(n):
            t = times[k]
            d = t.date() if hasattr(t, 'date') else t
            if d != day:                                           # 新的一天
                if day is not None:
                    day_ends.append(k - 1)
                day = d
                self.day_no += 1
                if cfg.adjust_gaps and prev_close is not None:
                    up_, dn_ = limit_prices(prev_close, pct, tick)
                    o0 = round(O[k] * factor, dec)
                    if o0 > up_ + tick * 0.5 or o0 < dn_ - tick * 0.5:   # 开盘越过涨跌停价：除权
                        f = prev_close / o0
                        factor *= f
                        adjustments.append((k, t, f, factor))
                for r in rlist:
                    r.broker.new_day(prev_close)
            if factor != 1.0:
                o, h, l, cl = (round(x * factor, dec) for x in (O[k], H[k], L[k], C[k]))
            else:
                o, h, l, cl = round(O[k], dec), round(H[k], dec), round(L[k], dec), round(C[k], dec)
            aO.append(o)
            aH.append(h)
            aL.append(l)
            aC.append(cl)
            bar = Bar(k, t, o, h, l, cl, V[k])
            for r, c in zip(rlist, ctxs):                          # ① 开盘撮合
                if r.broker.orders:
                    for f in r.broker.match(bar):
                        c._set(k, bar, None)
                        c.strategy.on_fill(c, f)
            up = ml.feed(RawBar(k, t, o, h, l, cl, V[k]))         # ② 结构更新到这根收盘
            for r in rlist:                                        # ③ 收盘计价
                r.equity.append(r.broker.mark(bar))
                if r.broker.shares > 0:
                    r.held += 1
            self.trading = k >= t0
            for c in ctxs:                                         # ④ 策略
                c._set(k, bar, up)
                c.strategy.on_bar(c)
            prev_close = cl
            if progress is not None and every and (k + 1) % every == 0:
                progress(k + 1, n)
        if n:
            day_ends.append(n - 1)
        for c in ctxs:
            c.strategy.on_end(c)
        if cfg.close_at_end and bar is not None:
            for r in rlist:
                f = r.broker.liquidate(bar)
                if f is not None:
                    r.equity[-1] = r.broker.equity
        run = BacktestRun(self.symbol, ml.freqs, cfg, cc, ml, results, times, aO, aH, aL, aC, day_ends,
                          adjustments, t0)
        run.route = self.route
        return run
