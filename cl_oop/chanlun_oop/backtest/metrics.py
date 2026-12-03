# -*- coding: utf-8 -*-
"""
回测的统计量（Step 10）。区间从可以下单的那根K线（trade_from）到数据结束；年化按每年 242 个交易日。

    total       总收益率              ann        年化收益率             mdd       最大回撤（逐根K线的权益）
    sharpe      夏普比率（日收益，无风险利率取 0）                     days      交易日数
    trades      交易笔数（从空仓到空仓）  win        胜率                   avg / median   每笔收益率的均值 / 中位数
    pf          盈亏比（盈利合计 / 亏损合计）                           avg_bars / avg_days   平均持有的基础K线根数 / 交易日数
    exposure    持仓时间占比          fees       费用合计（元）         mae / mfe  每笔持有期间最大浮亏 / 最大浮盈的均值
    bench       同一区间买入持有的总收益率（有 BuyAndHold 时取它的结果，否则按收盘价算）
    exits       各出场规则的次数（E1–E4、END，一笔交易分几次卖出时每次都算）
"""
import math
from collections import Counter
from statistics import mean, median, pstdev
from typing import List, Optional

TRADING_DAYS = 242


def max_drawdown(values, start: int = 0) -> float:
    """最大回撤（负数，例如 -0.25 表示 25%）。"""
    peak = None
    mdd = 0.0
    for v in values[start:] if start else values:
        if peak is None or v > peak:
            peak = v
        elif peak > 0:
            dd = v / peak - 1
            if dd < mdd:
                mdd = dd
    return mdd


def daily_returns(res, run) -> List[float]:
    init = run.config.initial_cash
    ends = [i for i in run.day_ends if i >= run.trade_from]
    out = []
    prev = init
    for i in ends:
        v = res.equity[i]
        out.append(v / prev - 1 if prev else 0.0)
        prev = v
    return out


def benchmark_return(run) -> Optional[float]:
    b = run.benchmark()
    if b is not None:
        return b.equity[-1] / run.config.initial_cash - 1 if len(b.equity) else None
    t0 = run.trade_from
    if t0 + 1 >= run.n:
        return None
    return run.closes[-1] / run.opens[t0 + 1] - 1


def compute_metrics(res, run) -> dict:
    init = run.config.initial_cash
    eq = res.equity
    n = len(eq)
    t0 = run.trade_from
    total = eq[-1] / init - 1 if n else 0.0
    rets = daily_returns(res, run)
    days = len(rets)
    ann = (1 + total) ** (TRADING_DAYS / days) - 1 if days and total > -1 else None
    sd = pstdev(rets) if len(rets) > 1 else 0.0
    sharpe = mean(rets) / sd * math.sqrt(TRADING_DAYS) if sd > 0 else None
    trades = [t for t in res.trades if not t.is_open]
    tr = [t.ret for t in trades]
    gain = sum(t.pnl for t in trades if t.pnl > 0)
    loss = -sum(t.pnl for t in trades if t.pnl < 0)
    bars = [t.bars for t in trades if t.bars is not None]
    tdays = [run.day_of(t.exit_at) - run.day_of(t.entry_at) for t in trades if t.exit_at is not None]
    exits = Counter(f.tag for f in res.fills if f.side < 0)
    span = max(1, n - t0)
    return {
        'name': res.name,
        'total': total,
        'ann': ann,
        'mdd': max_drawdown(eq, t0),
        'sharpe': sharpe,
        'days': days,
        'trades': len(trades),
        'win': (sum(1 for x in tr if x > 0) / len(tr)) if tr else None,
        'avg': mean(tr) if tr else None,
        'median': median(tr) if tr else None,
        'pf': (gain / loss) if loss > 0 else (None if gain == 0 else float('inf')),
        'avg_bars': mean(bars) if bars else None,
        'avg_days': mean(tdays) if tdays else None,
        'exposure': res.held / span,
        'fees': res.broker.fees,
        'mae': mean(t.mae for t in trades) if trades else None,
        'mfe': mean(t.mfe for t in trades) if trades else None,
        'bench': benchmark_return(run),
        'exits': dict(exits),
    }


def fmt_pct(x, digits: int = 1) -> str:
    if x is None:
        return '—'
    if isinstance(x, float) and math.isinf(x):
        return '∞'
    return ('%.' + str(digits) + 'f%%') % (x * 100)


def metrics_line(m: dict) -> str:
    """一行文字：总收益、年化、回撤、笔数、胜率、每笔均值、持仓占比、基准。"""
    return '%s：总收益 %s（年化 %s），最大回撤 %s，%d 笔，胜率 %s，每笔 %s（中位 %s），持仓 %s；买入持有 %s' % (
        m['name'], fmt_pct(m['total']), fmt_pct(m['ann']), fmt_pct(m['mdd']), m['trades'], fmt_pct(m['win'], 0),
        fmt_pct(m['avg'], 2), fmt_pct(m['median'], 2), fmt_pct(m['exposure'], 0), fmt_pct(m['bench']))
