# -*- coding: utf-8 -*-
"""
Broker —— 模拟撮合与账户（每个策略一个，互不影响）。

时间顺序（由 engine 驱动，没有未来函数）：

    新的一天第一根K线之前：昨天买的股票变成可卖（T+1）；按昨收盘价算今天的涨跌停价
    第 k 根基础K线：① 开盘：撮合之前挂的单（先卖后买，开盘价 ± 滑点）
                   ② 这根K线喂给分析器（各级的结构更新到第 k 根收盘）
                   ③ 收盘：按收盘价计价
                   ④ 策略看到第 k 根收盘后的结构、下单 → 最早第 k+1 根开盘成交

买单的数量在成交时按"当时现金 × 比例"算、向下取整到一手；卖单的数量在下单时按"当时持股 × 比例"定（清仓可带零股），
可卖的不够（T+1）就先卖能卖的、其余留到下一天。一笔交易（Trade）= 从空仓到再次空仓，中间可以分几次卖出。
"""
from typing import List, NamedTuple, Optional, Tuple

from .config import BacktestConfig, limit_pct, limit_prices


class Bar(NamedTuple):
    """撮合用的一根基础K线（价格已复权、已规整到最小价位）。"""
    i: int
    time: object
    open: float
    high: float
    low: float
    close: float
    volume: float


class Order:
    """一张订单。side：1 买、-1 卖；size：买单是现金的比例，卖单是持股的比例；qty：卖单下单时定下的股数
    （买单成交时才定）。status：'pending' 挂着 / 'filled' 成交 / 'cancelled' 撤销 / 'expired' 过期 / 'rejected' 拒绝。"""
    __slots__ = ('id', 'side', 'size', 'qty', 'filled', 'reason', 'tag', 'placed_at', 'placed_time', 'status', 'note',
                 'closed_at', 'meta')

    def __init__(self, oid: int, side: int, size: float, reason: str, tag: str, at: int, time, qty: Optional[int] = None,
                 meta: Optional[dict] = None):
        self.id = oid
        self.side = side
        self.size = size
        self.qty = qty
        self.filled = 0
        self.reason = reason
        self.tag = tag
        self.placed_at = at
        self.placed_time = time
        self.status = 'pending'
        self.note = ''
        self.closed_at = None          # type: Optional[int]
        self.meta = meta or {}         # 策略附带的信息（例如入场依据的买点），报告、统计用

    @property
    def is_pending(self) -> bool:
        return self.status == 'pending'

    @property
    def remaining(self) -> int:
        return (self.qty or 0) - self.filled

    def __repr__(self) -> str:
        return 'Order(#%d %s %s %s %s)' % (self.id, '买' if self.side > 0 else '卖', self.size, self.status, self.tag)


class Fill(NamedTuple):
    """一笔成交。at：成交的基础K线序号（开盘成交）；cash_after / shares_after：成交后的现金与持股。"""
    index: int
    order: int
    side: int
    qty: int
    price: float
    at: int
    time: object
    commission: float
    stamp: float
    transfer: float
    cash_after: float
    shares_after: int
    reason: str
    tag: str

    @property
    def amount(self) -> float:
        return self.qty * self.price

    @property
    def fees(self) -> float:
        return self.commission + self.stamp + self.transfer


class Trade:
    """一笔交易：从空仓买入到再次空仓。legs：各次成交；cost = 买入金额 + 买入费用；proceeds = 卖出金额 - 卖出费用。
    low / high：持有期间（从买入那根K线起）的最低、最高价，算 MAE / MFE 用。"""
    __slots__ = ('index', 'legs', 'qty', 'cost', 'proceeds', 'bought', 'sold', 'buy_amount', 'sell_amount', 'low',
                 'high', 'is_open')

    def __init__(self, index: int, fill: Fill):
        self.index = index
        self.legs = []                 # type: List[Fill]
        self.qty = 0
        self.cost = 0.0
        self.proceeds = 0.0
        self.bought = 0
        self.sold = 0
        self.buy_amount = 0.0
        self.sell_amount = 0.0
        self.low = fill.price
        self.high = fill.price
        self.is_open = True
        self.add(fill)

    def add(self, f: Fill) -> None:
        self.legs.append(f)
        if f.side > 0:
            self.bought += f.qty
            self.buy_amount += f.amount
            self.cost += f.amount + f.fees
            self.qty = max(self.qty, f.shares_after)
        else:
            self.sold += f.qty
            self.sell_amount += f.amount
            self.proceeds += f.amount - f.fees

    def watch(self, low: float, high: float) -> None:
        if low < self.low:
            self.low = low
        if high > self.high:
            self.high = high

    # ------------------------------------------------------------------ 结果
    @property
    def entry(self) -> Fill:
        return self.legs[0]

    @property
    def exit(self) -> Optional[Fill]:
        sells = [f for f in self.legs if f.side < 0]
        return sells[-1] if sells else None

    @property
    def entry_at(self) -> int:
        return self.legs[0].at

    @property
    def exit_at(self) -> Optional[int]:
        x = self.exit
        return x.at if x is not None and not self.is_open else None

    @property
    def entry_price(self) -> float:
        return self.buy_amount / self.bought if self.bought else 0.0

    @property
    def exit_price(self) -> Optional[float]:
        return self.sell_amount / self.sold if self.sold else None

    @property
    def pnl(self) -> float:
        return self.proceeds - self.cost

    @property
    def ret(self) -> float:
        return self.pnl / self.cost if self.cost else 0.0

    @property
    def bars(self) -> Optional[int]:
        e = self.exit_at
        return e - self.entry_at if e is not None else None

    @property
    def mae(self) -> float:
        p = self.entry_price
        return self.low / p - 1 if p else 0.0

    @property
    def mfe(self) -> float:
        p = self.entry_price
        return self.high / p - 1 if p else 0.0

    @property
    def reason_in(self) -> str:
        return self.legs[0].reason

    @property
    def tag_in(self) -> str:
        return self.legs[0].tag

    @property
    def exits(self) -> List[Fill]:
        return [f for f in self.legs if f.side < 0]

    def __repr__(self) -> str:
        return 'Trade(#%d %s→%s %.2f%%)' % (self.index, self.entry_at, self.exit_at, self.ret * 100)


class Broker:
    """一个策略的账户与撮合。"""

    def __init__(self, config: Optional[BacktestConfig] = None, symbol: str = ''):
        self.cfg = config if config is not None else BacktestConfig()
        self.pct = limit_pct(symbol)
        self.cash = float(self.cfg.initial_cash)
        self.shares = 0
        self.sellable = 0
        self.orders = []               # type: List[Order]   挂着的单
        self.history = []              # type: List[Order]   全部订单
        self.fills = []                # type: List[Fill]
        self.trades = []               # type: List[Trade]   已结束的交易
        self.trade = None              # type: Optional[Trade]
        self.up_limit = None           # type: Optional[float]
        self.down_limit = None         # type: Optional[float]
        self.equity = self.cash
        self.fees = 0.0
        self._oid = 0

    # ------------------------------------------------------------------ 下单
    def submit(self, side: int, size: float, reason: str = '', tag: str = '', at: int = -1, time=None,
               meta: Optional[dict] = None) -> Order:
        """side：1 买（size = 现金比例）、-1 卖（size = 持股比例，≥1 为清仓）。"""
        size = float(size)
        if not 0 < size:
            raise ValueError('比例要大于 0：%r' % size)
        o = Order(self._oid, 1 if side > 0 else -1, min(size, 1.0), reason, tag, at, time, meta=meta)
        self._oid += 1
        self.history.append(o)
        if o.side < 0:
            if size >= 1 - 1e-9:
                q = self.shares
            else:
                q = int(self.shares * size / self.cfg.lot) * self.cfg.lot
            if q <= 0:
                self._close(o, 'rejected', at, '没有可卖的股票' if self.shares <= 0 else '不足一手')
                return o
            o.qty = q
        self.orders.append(o)
        return o

    def cancel(self, tag: Optional[str] = None, side: int = 0, at: int = -1, note: str = '') -> int:
        """撤掉挂着的单：tag 为 None 撤全部，side 为 1 / -1 只撤买单 / 卖单。返回撤掉的张数。"""
        n = 0
        for o in list(self.orders):
            if (tag is None or o.tag == tag) and (side == 0 or o.side == side):
                self._close(o, 'cancelled', at, note)
                n += 1
        return n

    def _close(self, o: Order, status: str, at: int, note: str = '') -> None:
        o.status = status
        o.closed_at = at
        if note:
            o.note = note
        if o in self.orders:
            self.orders.remove(o)

    # ------------------------------------------------------------------ 每天、每根
    def new_day(self, prev_close: Optional[float]) -> None:
        """新的一天：T+1 解冻；按昨收盘价算涨跌停价。"""
        if self.cfg.t_plus_one:
            self.sellable = self.shares
        self.up_limit, self.down_limit = limit_prices(prev_close, self.pct, self.cfg.tick)

    def fees_of(self, side: int, qty: int, price: float) -> Tuple[float, float, float]:
        """(佣金, 印花税, 过户费)。"""
        cfg = self.cfg
        amt = qty * price
        if amt <= 0:
            return 0.0, 0.0, 0.0
        com = round(max(cfg.min_commission, amt * cfg.commission), 2)
        stamp = round(amt * cfg.stamp_duty, 2) if side < 0 else 0.0
        tr = round(amt * cfg.transfer_fee, 2)
        return com, stamp, tr

    def affordable(self, price: float, size: float) -> int:
        """按现金 × size 能买多少股（一手的整数倍，含费用）。"""
        cfg = self.cfg
        budget = self.cash * min(size, 1.0)
        q = int(budget / (price * (1 + cfg.commission + cfg.transfer_fee)) / cfg.lot) * cfg.lot
        while q > 0 and q * price + sum(self.fees_of(1, q, price)) > self.cash + 1e-6:
            q -= cfg.lot
        return max(q, 0)

    def match(self, bar: Bar) -> List[Fill]:
        """第 bar.i 根K线开盘：撮合挂着的单（先卖后买）。"""
        out = []
        if not self.orders:
            return out
        cfg = self.cfg
        if cfg.buy_ttl:
            for o in list(self.orders):
                if o.side > 0 and bar.i - o.placed_at > cfg.buy_ttl:
                    self._close(o, 'expired', bar.i, '%d 根K线没有成交' % cfg.buy_ttl)
        if cfg.skip_zero_volume and bar.volume <= 0:
            return out
        tick = cfg.tick
        slip = tick * cfg.slippage_ticks
        one = bar.high - bar.low < tick * 0.5              # 一字：整根K线只有一个价格
        up, dn = (self.up_limit, self.down_limit) if cfg.price_limit else (None, None)
        for o in [x for x in self.orders if x.side < 0]:
            if dn is not None and one and bar.low <= dn + tick * 1.5:
                continue                                    # 一字跌停：卖不出
            can = self.sellable if cfg.t_plus_one else self.shares
            q = min(o.remaining, can)
            if q <= 0:
                continue                                    # T+1：今天买的还不能卖
            px = bar.open - slip
            if dn is not None and bar.open >= dn - tick * 0.5:
                px = max(px, dn)
            out.append(self._fill(o, -1, q, round(max(px, tick), 6), bar))
        for o in [x for x in self.orders if x.side > 0]:
            if up is not None and one and bar.high >= up - tick * 1.5:
                continue                                    # 一字涨停：买不进
            px = bar.open + slip
            if up is not None and bar.open <= up + tick * 0.5:
                px = min(px, up)
            px = round(px, 6)
            q = self.affordable(px, o.size)
            if q <= 0:
                self._close(o, 'rejected', bar.i, '现金不足一手')
                continue
            out.append(self._fill(o, 1, q, px, bar))
        return out

    def _fill(self, o: Order, side: int, q: int, px: float, bar: Bar) -> Fill:
        com, stamp, tr = self.fees_of(side, q, px)
        fee = com + stamp + tr
        amt = q * px
        if side > 0:
            self.cash -= amt + fee
            self.shares += q
            if not self.cfg.t_plus_one:
                self.sellable += q
            o.qty = q
            o.filled = q
        else:
            self.cash += amt - fee
            self.shares -= q
            self.sellable = max(0, self.sellable - q) if self.cfg.t_plus_one else self.shares
            o.filled += q
        self.fees += fee
        if side > 0 or o.filled >= (o.qty or 0):
            self._close(o, 'filled', bar.i)
        f = Fill(len(self.fills), o.id, side, q, px, bar.i, bar.time, com, stamp, tr, self.cash, self.shares,
                 o.reason, o.tag)
        self.fills.append(f)
        if side > 0:
            if self.trade is None:
                self.trade = Trade(len(self.trades), f)
            else:
                self.trade.add(f)
        else:
            if self.trade is not None:
                self.trade.add(f)
                if self.shares == 0:
                    self.trade.is_open = False
                    self.trades.append(self.trade)
                    self.trade = None
        return f

    def mark(self, bar: Bar) -> float:
        """收盘计价。"""
        self.equity = self.cash + self.shares * bar.close
        if self.trade is not None:
            self.trade.watch(bar.low, bar.high)
        return self.equity

    def liquidate(self, bar: Bar, reason: str = '数据结束：按最后一根K线的收盘价计价') -> Optional[Fill]:
        """数据结束：撤掉挂着的单，持仓按收盘价记作卖出（含成本，不加滑点、不受 T+1 与涨跌停限制）。"""
        self.cancel(at=bar.i, note='数据结束')
        f = None
        if self.shares > 0:
            o = Order(self._oid, -1, 1.0, reason, 'END', bar.i, bar.time, self.shares)
            self._oid += 1
            self.history.append(o)
            self.orders.append(o)
            if self.cfg.t_plus_one:
                self.sellable = self.shares
            f = self._fill(o, -1, self.shares, bar.close, bar)
        self.mark(bar)
        return f

    def order_of(self, f: Fill) -> Order:
        """一笔成交对应的订单。"""
        return self.history[f.order]

    @property
    def open_trade(self) -> Optional[Trade]:
        return self.trade

    def __repr__(self) -> str:
        return 'Broker(现金 %.2f, 持股 %d, 权益 %.2f)' % (self.cash, self.shares, self.equity)
