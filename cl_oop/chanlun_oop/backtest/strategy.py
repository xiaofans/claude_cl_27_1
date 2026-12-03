# -*- coding: utf-8 -*-
"""
策略接口（Step 10）。

    class MyStrategy(Strategy):
        name = 'my'
        def on_bar(self, ctx):                      # 每根基础K线收盘后调用
            an = ctx.ml['5分钟']                    # 各级的分析结果（只到当下，没有未来）
            if ctx.updated('5分钟') and ctx.flat and ...:
                ctx.buy(1.0, '理由（引用原文）')     # 下一根K线开盘成交
        def on_fill(self, ctx, fill): ...

策略只通过 StrategyContext 看结构、下单：ctx.ml 是 RecursiveAnalyzer（默认，递归出的各级别视图，接口同 ChanAnalyzer；
Step 9）或 MultiLevelAnalyzer（route='multi'，每个周期一个 ChanAnalyzer），ctx.up 是这根K线上的 RecUpdate / MultiUpdate
（各级的事件）。下的单最早下一根K线开盘成交（engine 的时间顺序），
所以策略写成什么样都用不到未来的价格。
"""
from typing import List, Optional

from .broker import Bar, Fill, Order


class Strategy:
    """策略基类。name 是结果里的名字（同一次回测里不能重复）。"""
    name = 'strategy'

    def on_start(self, ctx: 'StrategyContext') -> None:
        pass

    def on_bar(self, ctx: 'StrategyContext') -> None:
        pass

    def on_fill(self, ctx: 'StrategyContext', fill: Fill) -> None:
        pass

    def on_end(self, ctx: 'StrategyContext') -> None:
        pass

    def describe(self) -> str:
        return self.name


class StrategyContext:
    """策略看到的当下：第 i 根基础K线收盘之后。"""

    def __init__(self, engine, result):
        self._engine = engine
        self.result = result
        self.broker = result.broker
        self.strategy = result.strategy
        self.i = -1
        self.bar = None                # type: Optional[Bar]
        self.up = None                 # MultiUpdate

    def _set(self, i: int, bar: Bar, up) -> None:
        self.i, self.bar, self.up = i, bar, up

    # ------------------------------------------------------------------ 结构
    @property
    def ml(self):
        """结构分析器：ctx.ml['5分钟'] 是 5 分钟级别（递归路线；'5min' 也认），多周期联立时 ctx.ml['5min'] 是 5 分钟K线图。"""
        return self._engine.ml

    @property
    def base(self) -> str:
        return self._engine.ml.base

    def level(self, freq: str):
        return self._engine.ml[freq]

    def updated(self, freq: str) -> bool:
        """这根基础K线上，freq 这一级有没有更新：多周期联立是喂进了新K线（大周期的K线走完才喂）；递归路线是这一级的结构
        重新算过（下一级的走势变了；最基本的图每根都算）。"""
        if self.up is None:
            return False
        ml = self._engine.ml
        f = getattr(ml, 'name_of', None)
        if f is None:
            return freq in self.up.results
        nm = f(freq)
        r = self.up.results.get(nm)
        return r is not None and (nm == ml.base or r.segment is not None)

    @property
    def time(self):
        return self.bar.time if self.bar is not None else None

    @property
    def day(self) -> int:
        """第几个交易日（从 0 起）。"""
        return self._engine.day_no

    # ------------------------------------------------------------------ 账户
    @property
    def position(self) -> int:
        return self.broker.shares

    @property
    def sellable(self) -> int:
        return self.broker.sellable

    @property
    def cash(self) -> float:
        return self.broker.cash

    @property
    def equity(self) -> float:
        return self.broker.equity

    @property
    def pending(self) -> List[Order]:
        return list(self.broker.orders)

    def has_pending(self, side: int = 0) -> bool:
        return any(side == 0 or o.side == side for o in self.broker.orders)

    @property
    def flat(self) -> bool:
        """空仓且没有挂单。"""
        return self.broker.shares == 0 and not self.broker.orders

    @property
    def can_trade(self) -> bool:
        """过了预热期（Backtester 的 trade_from）才能下单。"""
        return self._engine.trading

    # ------------------------------------------------------------------ 下单
    def buy(self, weight: float = 1.0, reason: str = '', tag: str = '', meta: Optional[dict] = None) -> Optional[Order]:
        """用现金的 weight 买入（下一根K线开盘成交，一手的整数倍）。预热期内不下单，返回 None。"""
        if not self.can_trade:
            return None
        return self.broker.submit(1, weight, reason, tag, self.i, self.time, meta)

    def sell(self, fraction: float = 1.0, reason: str = '', tag: str = '', meta: Optional[dict] = None) -> Optional[Order]:
        """卖出持股的 fraction（≥1 清仓）。"""
        if self.broker.shares <= 0:
            return None
        return self.broker.submit(-1, fraction, reason, tag, self.i, self.time, meta)

    def cancel(self, tag: Optional[str] = None, side: int = 0, note: str = '') -> int:
        return self.broker.cancel(tag, side, self.i, note)

    def note(self, code: str, text: str) -> None:
        """记一条决策（不下单也可以记，报告与回放页会列出来）。"""
        self.result.notes.append((self.i, self.time, code, text))
