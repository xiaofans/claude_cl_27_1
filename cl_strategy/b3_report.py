# -*- coding: utf-8 -*-
"""
日线三买 + 次级别一买：跑 b3_sim 的各组规则，把统计、净值曲线、每笔交易的 K 线和当时的缠论结构整理成 JSON，
再套进 b3_report_template.html，生成一个单文件网页报告 out/b3_report.html（浏览器直接打开）。

用法（在 clfree 目录）：python cl_strategy/b3_report.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b3_sim as M          # noqa: E402

MAIN = ('S1', 'A')
# 报告对照表里列出的组（按顺序）；逐笔交易可以切换看的组
REPORT_COMBOS = [('S1', 'A'), ('S1', 'A1'), ('S1', 'M'), ('S1', 'E'), ('S1', 'C2'), ('S', 'A'), ('S1e', 'A'),
                 ('B3', 'A'), ('B3e', 'A'), ('B3e', 'C2'),
                 ('Q1', 'A'), ('Q1', 'A1'), ('Q2', 'A1'), ('Q0', 'A'), ('Q0', 'A1'), ('Q0', 'M'), ('Q0', 'C2')]
TRADE_COMBOS = [('S1', 'A'), ('Q1', 'A'), ('Q0', 'A1'), ('Q0', 'A'), ('S1', 'A1')]
GROUPS = {'S': '按筛选信号', 'B': '按筛选信号', 'Q': '回抽中直接找'}
BUCKETS = np.array([1000, 1030, 1100, 1130, 1330, 1400, 1430, 1500])


def _sample_names():
    p = os.path.join(M.DATA, '_sample.csv')
    if not os.path.exists(p):
        return {}
    d = pd.read_csv(p, dtype=str)
    return dict(zip(d['ts_code'], d['name']))


def _bars(px, i0, i1, freq):
    """px 的 [i0, i1) 根 1 分钟线合成日线或 30 分钟线：[[标签, 开, 收, 低, 高], ...]、每根的结束时间（1 分钟时间）。"""
    t, o, h, l, c = px.t[i0:i1], px.o[i0:i1], px.h[i0:i1], px.l[i0:i1], px.c[i0:i1]
    if freq == 'D':
        key = t // 10000
    else:
        hm = t % 10000
        b = BUCKETS[np.minimum(np.searchsorted(BUCKETS, hm, side='left'), len(BUCKETS) - 1)]
        key = (t // 10000) * 10000 + b
    cut = np.flatnonzero(np.diff(key)) + 1
    st = np.concatenate(([0], cut))
    en = np.concatenate((cut, [len(key)]))
    out, ends = [], []
    for a, z in zip(st.tolist(), en.tolist()):
        k = int(key[a])
        lab = '%d-%02d-%02d' % (k // 10000, k // 100 % 100, k % 100) if freq == 'D' else \
            '%02d-%02d %02d:%02d' % (k // 1000000 % 100, k // 10000 % 100, k // 100 % 100, k % 100)
        out.append([lab, round(float(o[a]), 2), round(float(c[z - 1]), 2), round(float(l[a:z].min()), 2),
                    round(float(h[a:z].max()), 2)])
        ends.append(int(t[z - 1]))
    return out, ends


def _pos(ends, T):
    """1 分钟时间 T 落在第几根合成 K 线上。"""
    k = int(np.searchsorted(np.array(ends), T, side='left'))
    return min(max(k, 0), len(ends) - 1)


def _seg_points(lines, ends, t_from):
    """线段端点 → [[第几根 K 线, 价格], ...]；图的起点以前的端点不画（不把它挤到第一根上）。"""
    pts = []
    for st, sp, et, ep in lines or []:
        if et < t_from:
            continue
        if st >= t_from and (not pts or pts[-1][0] != _pos(ends, st)):
            pts.append([_pos(ends, st), sp])
        pts.append([_pos(ends, et), ep])
    return pts


def trade_chart(tr, px):
    """一笔交易的两张图：日线概览（三买结构）与 30 分钟（回抽段里的次级别一买、区间套）。"""
    e_i, x_i = tr['ei'], tr['exit_i']
    s = tr['setup']
    snap = tr['snap']
    # 日线：从离开段起点（或日线中枢开始）前 20 天到出场后 15 天，最多 500 根
    d_e = int(np.searchsorted(px.days, tr['entry_day']))
    d_x = int(np.searchsorted(px.days, px.day[x_i]))
    z_d = int(np.searchsorted(px.days, s['zst'] // 10000))
    l_d = int(np.searchsorted(px.days, (s.get('lst') or s['zst']) // 10000))
    d0 = max(0, min(max(z_d, l_d - 60) - 20, l_d - 20, d_e - 120), d_x + 15 - 500)
    d1 = min(len(px.days), d_x + 16)
    i0, i1 = int(px.day_start[d0]), int(px.day_end[d1 - 1])
    dbars, dends = _bars(px, i0, i1, 'D')
    l3 = snap['l3']
    daily = {
        'k': dbars,
        'z3': [_pos(dends, max(s['zst'], int(px.t[i0]))), _pos(dends, s['zet']), s['zg'], s['zd']],
        'H': s['H'],
        'l3': _seg_points((l3.get('lines') or []) + [[l3['tail']['st'], l3['tail']['sp'], l3['tail']['et'],
                                                      l3['tail']['ep']]], dends, int(px.t[i0])),
        'entry': [_pos(dends, tr['entry_T']), tr['entry_px']],
        'exit': [_pos(dends, tr['exit_T']), tr['exit_px']],
    }
    # 30 分钟：从回抽段起点前 40 根到出场后 24 根，最多 400 根
    p_i = max(0, px.idx(s['pull_st']))
    i0 = max(0, p_i - 40 * 30)
    i1 = min(len(px.t), x_i + 24 * 30)
    if (i1 - i0) > 400 * 30:
        i1 = max(e_i + 60 * 30, i0 + 400 * 30)
        i1 = min(i1, len(px.t))
    mbars, mends = _bars(px, i0, i1, '30')
    l2, l1 = snap['l2'], snap['l1']
    t0 = int(px.t[i0])
    piv2 = [[_pos(mends, max(p['st'], t0)), _pos(mends, p['et']), p['zg'], p['zd']] for p in (l2.get('piv') or [])
            if p['et'] >= t0]
    dv2 = tr['sig']['l2']
    m30 = {
        'k': mbars,
        'zg': s['zg'], 'H': s['H'], 'stop': tr['stop'],
        'l2': _seg_points((l2.get('lines') or []) + [[l2['tail']['st'], l2['tail']['sp'], l2['tail']['et'],
                                                      l2['tail']['ep']]], mends, t0),
        'l1': _seg_points((l1.get('lines') or []) + [[l1['tail']['st'], l1['tail']['sp'], l1['tail']['et'],
                                                      l1['tail']['ep']]], mends, t0),
        'piv2': piv2,
        'b': [[_pos(mends, dv2['b'][0]), dv2['b'][1]], [_pos(mends, dv2['b'][2]), dv2['b'][3]]] if dv2.get('b') else None,
        'c': [[_pos(mends, dv2['c'][0]), dv2['c'][1]], [_pos(mends, dv2['c'][2]), dv2['c'][3]]] if dv2.get('c') else None,
        'entry': [_pos(mends, tr['entry_T']), tr['entry_px']],
        'exit': [_pos(mends, tr['exit_T']), tr['exit_px']] if tr['exit_T'] <= int(px.t[i1 - 1]) else None,
    }
    return {'daily': daily, 'm30': m30}


def _fmt_t(T):
    s = '%012d' % T
    return '%s-%s-%s %s:%s' % (s[0:4], s[4:6], s[6:8], s[8:10], s[10:12])


def _trade_rows(taken, pxs, names):
    rows = []
    for tr in sorted(taken, key=lambda t: t['entry_T']):
        dv2, dv1 = tr['sig']['l2'], tr['sig']['l1']
        rows.append({
            'code': tr['code'], 'name': names.get(tr['code'], ''),
            'entry': _fmt_t(tr['entry_T']), 'exit': _fmt_t(tr['exit_T']),
            'entry_px': round(tr['entry_px'], 2), 'exit_px': round(tr['exit_px'], 2),
            'ret': tr['ret'], 'mfe': tr['mfe'], 'mae': tr['mae'], 'hold': tr['hold_days'], 'reason': tr['reason'],
            'zg': tr['setup']['zg'], 'zd': tr['setup']['zd'], 'H': tr['setup']['H'], 'stop': tr['stop'],
            'kind2': dv2['kind'], 'npiv2': dv2.get('npiv'), 'kind1': dv1['kind'],
            'f2': [dv2.get('fb'), dv2.get('fc')], 'f1': [dv1.get('fb'), dv1.get('fc')],
            'np3': tr['setup'].get('np3'),
            'chart': trade_chart(tr, pxs[tr['code']])})
    return rows


def build(res, pxs, cal, verdict_html=None, funnel_note=None, notice=None):
    names = _sample_names()
    bm = M.benchmarks(cal, pxs)
    combos = []
    for key in REPORT_COMBOS:
        if key not in res:
            continue
        scr, v = key
        x = res[key]
        combos.append({'id': scr + '-' + v, 'screen': scr, 'entry': v, 'group': GROUPS[scr[0]],
                       'screen_desc': M.SCREENS[scr], 'entry_desc': M.ENTRIES[v], 'stats': dict(x['stats']),
                       'curve': [round(c[1] / M.INIT_CASH, 5) for c in x['curve']],
                       'npos': [c[2] for c in x['curve']]})
    trade_sets = {}
    for key in TRADE_COMBOS:
        if key in res and res[key]['taken'] and len(res[key]['taken']) <= 150:
            trade_sets[key[0] + '-' + key[1]] = _trade_rows(res[key]['taken'], pxs, names)

    def n_set(k):
        return res[k]['stats']['n_setups'] if k in res else None

    def n_sig(k):
        return res[k]['stats']['n_signals'] if k in res else None

    funnel = {
        'flag': [['引擎标出日线三买、回抽进行中', n_set(('B3e', 'A'))],
                 ['回抽实际最低价一直高于 ZG（不算中枢扩张）', n_set(('B3', 'A'))],
                 ['再加次级别两个依次抬高的中枢（YQQJT2026_8 筛选成立）', n_set(('S1', 'A'))],
                 ['之后出现次级别一买（主策略入场信号）', n_sig(('S1', 'A'))]],
        'early': [['日线离开段之后的回抽（不等引擎标三买），回抽不破 ZG', n_set(('Q0', 'A'))],
                  ['离开段里次级别两个依次抬高的中枢', n_set(('Q1', 'A'))],
                  ['回抽里出现次级别一买（L2+L1 背驰、L0 掉头）', n_sig(('Q1', 'A'))]],
    }
    main = res[MAIN]
    skipped = [t for t in main['trades'] if t.get('skipped')]
    data = {
        'generated': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M'),
        'period': ['%d' % cal[0], '%d' % cal[-1]],
        'n_stocks': len(pxs), 'codes': sorted(pxs), 'main': MAIN[0] + '-' + MAIN[1],
        'dates': ['%d-%02d-%02d' % (d // 10000, d // 100 % 100, d % 100) for d in cal],
        'bench': {k: [round(x, 5) for x in v] for k, v in bm.items()},
        'combos': combos, 'trade_sets': trade_sets, 'trades': trade_sets.get(MAIN[0] + '-' + MAIN[1], []),
        'funnel': funnel, 'n_skipped': len(skipped),
        'verdict_html': verdict_html, 'funnel_note': funnel_note, 'notice': notice,
        'params': {'cost_buy': M.COST_BUY, 'cost_sell': M.COST_SELL, 'max_pos': M.MAX_POS,
                   'init_cash': M.INIT_CASH, 'max_entries': M.MAX_ENTRIES_PER_SETUP},
    }
    return data


def _p(x, d=1):
    return '–' if x is None else ('%.' + str(d) + 'f%%') % (x * 100)


def auto_text(res, n_stocks, years):
    """按结果生成报告开头的结论和漏斗说明（纯数字拼接，不做主观判断）。"""
    m = res[MAIN]['stats']
    v = ('按你给的规则（%s：日线三买 + 次级别两个依次抬高的中枢，回抽里的次级别一买入场，不考虑中枢扩张），'
         '%d 只股票、%.1f 年里一共出现 <b>%d</b> 次入场信号' % (MAIN[0] + '-' + MAIN[1], n_stocks, years, m['n_signals']))
    if m['n_trades']:
        v += '，成交 %d 笔，胜率 %s，平均每笔 %s，组合年化 <b>%s</b>' % (m['n_trades'], _p(m['win_rate']),
                                                              _p(m['avg_ret'], 2), _p(m['cagr'], 2))
    v += '。'
    if m['n_trades'] < 30:
        v += '笔数太少，年化数字本身没有统计意义，更值得看的是下面的漏斗：三买和一买为什么很少同时出现。'
    alt = [k for k in (('Q0', 'A'), ('Q0', 'A1'), ('Q0', 'M')) if k in res and res[k]['stats']['n_trades']]
    if alt:
        best = alt[0]                    # 同样的入场规则，只是不等引擎标三买（不按结果挑最好的那组）
        b = res[best]['stats']
        v += ('<br>对照：不等引擎标三买、在回抽中直接找一买（%s）有 %d 笔，胜率 %s，平均每笔 %s，组合年化 %s'
              '（每笔只用 1/10 仓位，平均持仓 %.1f 只）。' % (best[0] + '-' + best[1], b['n_trades'], _p(b['win_rate']),
                                                   _p(b['avg_ret'], 2), _p(b['cagr'], 2), b['exposure'] * MAX_POS_))
    f = ('引擎要等回抽走出足够的次级别结构、把日线级别当前段改成向下，才会标出三买；这时回抽的低点（次级别一买）往往已经过去，'
         '之后只剩更高的低点（二买、三买），所以按筛选信号触发后，能等到的一买很少。另外，引擎判断三买用的是回抽段当前端点，'
         '不是回抽的实际最低价，有一部分三买其实已经跌回中枢（第二行少掉的那些）。')
    return v, f


MAX_POS_ = M.MAX_POS


def main():
    res, pxs, cal = M.run(combos=sorted(set(REPORT_COMBOS) | set(TRADE_COMBOS), key=REPORT_COMBOS.index))
    verdict, fnote = auto_text(res, len(pxs), res[MAIN]['stats']['years'])
    data = build(res, pxs, cal, verdict_html=verdict, funnel_note=fnote)
    out_json = os.path.join(M.OUT, 'b3_report_data.json')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    tpl = os.path.join(HERE, 'b3_report_template.html')
    if os.path.exists(tpl):
        html = open(tpl, encoding='utf-8').read().replace('/*__DATA__*/null', json.dumps(data, ensure_ascii=False,
                                                                                         separators=(',', ':')))
        head = ('<!doctype html>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
        with open(os.path.join(M.OUT, 'b3_report.html'), 'w', encoding='utf-8') as f:
            f.write(head + html)
    print('写好了：', out_json)


if __name__ == '__main__':
    main()
