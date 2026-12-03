# -*- coding: utf-8 -*-
"""
Step 10 回测：独立的回测器——策略接口、没有未来函数的撮合、A 股交易规则，以及原文的操作程式。

    from chanlun_oop.backtest import Backtester, ChanProgram, SameLevelProgram, BuyAndHold

    bt = Backtester(df_1min, [ChanProgram('30min', 'B3'), SameLevelProgram('30min'), BuyAndHold()],
                    symbol='300308.SZ', trade_from='2025-03-18')
    run = bt.run()
    run['B3@30min'].metrics(run)          # 收益、回撤、胜率……
    print(run['B3@30min'].report(run))    # 每笔交易的理由（引用原文）

模块：config（交易规则与成本）、broker（撮合与账户）、strategy（策略接口）、engine（逐根驱动）、
library（原文的操作程式与基准）、metrics（统计量）、report（交易记录）。
Step 11：同级别分解的程式——SameLevelProgram(级别, unit='type')（L38@级别）、L39Program(级别)（L39@级别），
回测器自动为它们的级别打开 ChanConfig.same_level。
专题 2：L25Program（l25.py）——L25 第7段在 30 分钟级别上的策略（二买、第一个中枢的三买入场，区间套 / 背驰出场，
B 的三买回补），l25_strategies() 给出它和各项对照。
"""
from .broker import Bar, Broker, Fill, Order, Trade
from .config import BacktestConfig, limit_pct, limit_prices, round_price
from .engine import Backtester, BacktestRun, StrategyResult
from .library import (ENTRIES, EXITS, BuyAndHold, ChanProgram, L39Program, SameLevelProgram, find_down_end,
                      fresh_points, same_level_strategies, standard_strategies)
from .l25 import L25_EXITS, L25Program, half_hour_close, l25_strategies
from .metrics import compute_metrics, fmt_pct, max_drawdown, metrics_line
from .report import trade_report, trade_rows
from .strategy import Strategy, StrategyContext

__all__ = ['Bar', 'Broker', 'Fill', 'Order', 'Trade', 'BacktestConfig', 'limit_pct', 'limit_prices', 'round_price',
           'Backtester', 'BacktestRun', 'StrategyResult', 'ENTRIES', 'EXITS', 'BuyAndHold', 'ChanProgram',
           'SameLevelProgram', 'L39Program', 'find_down_end', 'fresh_points', 'standard_strategies',
           'same_level_strategies', 'compute_metrics', 'fmt_pct',
           'max_drawdown', 'metrics_line', 'trade_report', 'trade_rows', 'Strategy', 'StrategyContext',
           'L25Program', 'L25_EXITS', 'l25_strategies', 'half_hour_close']
