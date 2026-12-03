# -*- coding: utf-8 -*-
"""
回测报告：每笔交易的买卖时刻、价格、理由（引用原文）与结果。

    print(trade_report(run['B3@30min'], run))
"""
from .library import EXITS
from .l25 import L25_EXITS
from .metrics import fmt_pct, metrics_line


def _t(x) -> str:
    s = str(x)
    return s[:16] if len(s) >= 16 else s


def _p(x: float) -> str:
    return ('%.3f' % x).rstrip('0').rstrip('.')


def trade_rows(res, run) -> list:
    """每笔交易一行（dict），给统计、CSV 用。"""
    out = []
    for t in res.trades:
        ex = t.exits
        meta = res.broker.order_of(t.entry).meta
        pp = meta.get('price')
        out.append({
            'strategy': res.name, 'trade': t.index, 'entry_at': t.entry_at, 'entry_time': t.entry.time,
            'entry_price': t.entry_price, 'qty': t.qty, 'exit_at': t.exit_at,
            'exit_time': ex[-1].time if ex else None, 'exit_price': t.exit_price,
            'ret': t.ret, 'pnl': t.pnl, 'bars': t.bars,
            'days': (run.day_of(t.exit_at) - run.day_of(t.entry_at)) if t.exit_at is not None else None,
            'mae': t.mae, 'mfe': t.mfe, 'exit_codes': '+'.join(f.tag for f in ex), 'exit_last': ex[-1].tag if ex else '',
            'point_kind': meta.get('kind', ''), 'point_level': meta.get('level', ''), 'point_price': pp,
            'point_base': meta.get('point_base'), 'signal_base': meta.get('signal_base'),
            'entry_gap': (t.entry_price / pp - 1) if pp else None,
            'signal_lag': (meta['signal_base'] - meta['point_base']) if 'point_base' in meta else None,
            'reason_in': t.reason_in, 'reason_out': ' | '.join(f.reason for f in ex),
            'entry': meta.get('entry', meta.get('kind', '')),
        })
    return out


def trade_report(res, run, limit: int = 0) -> str:
    m = res.metrics(run)
    lines = ['%s %s：%s' % (run.symbol, res.name, res.strategy.describe()), metrics_line(m),
             '出场：' + ('，'.join('%s %s %d 次' % (k, EXITS.get(k, L25_EXITS.get(k, (k,)))[0], v) for k, v in sorted(m['exits'].items()))
                       or '没有')]
    if run.adjustments:
        lines.append('除权缺口（自动复权）：' + '；'.join('%s 因子 %.4f' % (_t(t), f) for _, t, f, _c in run.adjustments))
    trades = res.trades if not limit else res.trades[:limit]
    for t in trades:
        e = t.entry
        lines.append('#%d 买 %s %d 股 @ %s —— %s' % (t.index, _t(e.time), e.qty, _p(e.price), e.reason))
        for f in t.exits:
            lines.append('    卖 %s %d 股 @ %s [%s] %s' % (_t(f.time), f.qty, _p(f.price), f.tag, f.reason))
        d = (run.day_of(t.exit_at) - run.day_of(t.entry_at)) if t.exit_at is not None else None
        lines.append('    收益 %s，持有 %s 个交易日，最大浮亏 %s，最大浮盈 %s' % (
            fmt_pct(t.ret, 2), d if d is not None else '—', fmt_pct(t.mae), fmt_pct(t.mfe)))
    if limit and len(res.trades) > limit:
        lines.append('……（共 %d 笔）' % len(res.trades))
    return '\n'.join(lines)
