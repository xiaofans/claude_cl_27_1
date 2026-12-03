# -*- coding: utf-8 -*-
"""
BacktestConfig —— 回测的交易规则与成本（A 股）。

原文不涉及这些，全部是实现约定，集中在一处，每一项写明取值的理由；改动任何一项都可能改变回测结果，
比较两次回测时先比较配置（与 ChanConfig 的做法相同）。
"""
import math
from dataclasses import asdict, dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class BacktestConfig:
    initial_cash: float = 1000000.0
    """初始资金（元）。"""
    lot: int = 100
    """买入必须是 100 股的整数倍；卖出时清仓可以带零股（交易所规则）。"""
    commission: float = 0.00025
    """佣金费率，买卖双向（万 2.5，常见水平）。"""
    min_commission: float = 5.0
    """每笔佣金最低 5 元。"""
    stamp_duty: float = 0.0005
    """印花税，只在卖出时收（2023-08-28 起减半为 0.05%）。"""
    transfer_fee: float = 0.00001
    """过户费，买卖双向（沪深都是成交金额的 0.001%）。"""
    tick: float = 0.01
    """最小变动价位（元）。"""
    slippage_ticks: int = 1
    """滑点：买入按开盘价加、卖出按开盘价减这么多个最小变动价位（不越过涨跌停价）。"""
    t_plus_one: bool = True
    """T+1：当天买入的股票下一个交易日才能卖。"""
    price_limit: bool = True
    """涨跌停：一字（整根K线最高 = 最低）停在涨停价买不进、停在跌停价卖不出，订单留到能成交为止；开盘价越过
    涨跌停价时按涨跌停价成交。涨跌幅按代码：创业板 300/301、科创板 688/689 为 20%，北交所 30%，其余 10%
    （数据里看不出 ST 的 5%）。涨跌停价 = 前收盘价 ×（1 ± 涨跌幅），四舍五入到分。"""
    adjust_gaps: bool = True
    """除权缺口自动复权：一天第一根K线的开盘价越过了按前一天收盘价算的涨跌停范围（正常交易做不到），只能是除权
    （送转股），以开盘价作为除权参考价，从这一根起把价格乘上因子 = 前收盘价 / 开盘价（后复权）。只用到当时已经出现的
    价格，没有未来函数；缠论分析与撮合用的都是复权后的价格。小额现金分红看不出来、不处理（持有期收益略微偏低，
    策略与基准一样）。数据本身已经复权（`LocalCsvSource.long()` 的前复权，表的 attrs['adjust']）时，回测器自动关掉
    这一项：复权价各自四舍五入，涨停开盘会比算出来的涨停价多 1 分钱，再找缺口会把真实的跳空当成除权抹掉。"""
    buy_ttl: int = 240
    """买单多少根基础K线还没成交就作废（1 分钟线 240 根 = 一个交易日）：一字涨停买不进时，几天后的价格已经不是
    信号的价格了。卖单不作废，一直等到卖出。"""
    skip_zero_volume: bool = True
    """成交量为 0 的K线（深市收盘集合竞价前的 14:58、14:59，或停牌）不撮合，订单留到下一根。"""
    close_at_end: bool = True
    """数据结束时按最后一根K线的收盘价把持仓记作卖出（含成本、不加滑点，不受 T+1、涨跌停限制），以便每笔交易都有结局。"""

    def to_dict(self) -> dict:
        return asdict(self)

    def describe(self) -> str:
        return ('初始资金 %s 元，%d 股一手；佣金 %.4f%%（最低 %s 元），印花税 %.3f%%（卖出），过户费 %.4f%%；'
                '下一根K线开盘价成交，滑点 %d 个最小价位；%s；%s；%s' % (
                    _num(self.initial_cash), self.lot, self.commission * 100, _num(self.min_commission),
                    self.stamp_duty * 100, self.transfer_fee * 100, self.slippage_ticks,
                    'T+1' if self.t_plus_one else 'T+0', '涨跌停' if self.price_limit else '不限涨跌停',
                    '除权缺口自动复权' if self.adjust_gaps else '不复权'))


def _num(x: float) -> str:
    return ('%d' % x) if float(x).is_integer() else ('%g' % x)


def limit_pct(symbol: str) -> float:
    """涨跌幅限制：创业板（300、301）、科创板（688、689）20%，北交所 30%，其余 10%。"""
    s = (symbol or '').upper()
    code = s.split('.')[0]
    if s.endswith('.BJ') or code.startswith(('92', '43', '83', '87')):
        return 0.30
    if code.startswith(('300', '301', '688', '689')):
        return 0.20
    return 0.10


def round_price(x: float, tick: float = 0.01) -> float:
    """四舍五入到最小变动价位（交易所计算涨跌停价的办法）。"""
    n = math.floor(x / tick + 0.5 + 1e-9)
    return round(n * tick, 6)


def limit_prices(prev_close: Optional[float], pct: float, tick: float = 0.01) -> Tuple[Optional[float], Optional[float]]:
    """(涨停价, 跌停价)；没有前收盘价时为 (None, None)。"""
    if prev_close is None or prev_close <= 0:
        return None, None
    return round_price(prev_close * (1 + pct), tick), round_price(prev_close * (1 - pct), tick)
