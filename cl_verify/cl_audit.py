# -*- coding: utf-8 -*-
"""
缠论引擎定义检查（对新旧引擎通用）。

用法：
    import ts_hx_finder_c1_cdb2 as old, chan_engine_v2 as new
    m = audit(new, bars_df)            # bars_df: trade_time, open, high, low, close
    m = audit(old, bars_df, make_fenxing=fast_fx)   # 旧引擎可传入等价的快速分型函数

返回的 dict 里每个计数都是“违反定义”的次数，越小越好；*_n 为样本总数。
"""
import io
import contextlib
import numpy as np


def _run(engine, fx, level, lines):
    with contextlib.redirect_stdout(io.StringIO()):
        r = engine.buy_sell('X', 'd', fx.copy(), '1min', level, lines)
    return r


def _bi_vertices(engine, P):
    v = list(engine.od_list)
    od = P['od'].values
    return [x for x in v if od[x] != 0]


def _extreme_dev(lo, hi, s, e, sp, ep, up):
    seg_lo, seg_hi = lo[s:e + 1].min(), hi[s:e + 1].max()
    if up:
        return max((sp - seg_lo) / sp, (seg_hi - ep) / ep) * 100
    return max((seg_hi - sp) / sp, (ep - seg_lo) / ep) * 100


def _premature(sub_idx, sub_px, seg):
    """线段在 e 处结束后，是否在反向笔突破 e 后第一笔端点之前就又出现了超过 e 的新极值（=提前结束）。"""
    s, e, up = seg
    try:
        k = sub_idx.index(e)
    except ValueError:
        return None
    if k + 1 >= len(sub_px):
        return None
    L1 = sub_px[k + 1]
    for q in range(k + 2, len(sub_px), 2):
        if (up and sub_px[q] > sub_px[k]) or ((not up) and sub_px[q] < sub_px[k]):
            return True
        if q + 1 < len(sub_px) and ((up and sub_px[q + 1] < L1) or ((not up) and sub_px[q + 1] > L1)):
            return False
    return None


def _audit_lines(L, sub_idx, sub_px, lo, hi, prefix, m):
    done = L[:-2] if len(L) > 2 else []          # 最后两条可能是未完成段/尾段
    m[prefix + '_n'] = len(done)
    ext_raw = ext_v = few = invalid = prem = prem_n = 0
    devs = []
    sv = sorted(set(sub_idx))
    pos = {x: i for i, x in enumerate(sub_idx)}
    for l in done:
        s, e = l['start_index'], l['end_index']
        up = l['end_price'] > l['start_price']
        d = _extreme_dev(lo, hi, s, e, l['start_price'], l['end_price'], up)
        if d > 1e-9:
            ext_raw += 1; devs.append(d)
        if s in pos and e in pos:
            a, b = pos[s], pos[e]
            inner = sub_px[a:b + 1]
            if up and (max(inner) > l['end_price'] + 1e-9 or min(inner) < l['start_price'] - 1e-9):
                ext_v += 1
            if (not up) and (min(inner) < l['end_price'] - 1e-9 or max(inner) > l['start_price'] + 1e-9):
                ext_v += 1
            if b - a < 3:
                few += 1
            if b - a >= 3:
                p = sub_px
                ok = (p[a + 2] > p[a] and p[a + 3] > p[a + 1]) if up else (p[a + 2] < p[a] and p[a + 3] < p[a + 1])
                if not ok:
                    invalid += 1
            r = _premature(sub_idx, sub_px, (s, e, up))
            if r is not None:
                prem_n += 1; prem += int(r)
    m[prefix + '_endpoint_not_extreme_raw'] = ext_raw
    m[prefix + '_endpoint_not_extreme_vs_sub'] = ext_v
    m[prefix + '_lt3_sub'] = few
    m[prefix + '_invalid_start'] = invalid
    m[prefix + '_premature_end'] = prem
    m[prefix + '_premature_n'] = prem_n
    m[prefix + '_dev_median'] = float(np.median(devs)) if devs else 0.0
    m[prefix + '_dev_gt2pct'] = int(sum(1 for x in devs if x > 2))
    m[prefix + '_discontinuity'] = sum(1 for a, b in zip(L, L[1:]) if a['end_index'] != b['start_index'])


def _audit_pivots(engine, L, prefix, m):
    lines = engine.restore_lines(L)
    with contextlib.redirect_stdout(io.StringIO()):
        piv, _ = engine.get_pivot(lines)
    start_of = {sg[0][0]: k for k, sg in enumerate(lines)}
    core_uses_leave = ddgg_bad = core_bad = 0
    for p in piv:
        k = start_of.get(p.start_index)
        if k is None:
            continue
        # 离开段 = 起点为 end_index 的那段；组成段 = 中枢起点到离开段之前
        kl = start_of.get(p.end_index, None)
        cons = lines[k:kl] if kl is not None else lines[k:]
        first3 = lines[k:k + 3]
        zg = min(max(a[1], b[1]) for a, b in first3); zd = max(min(a[1], b[1]) for a, b in first3)
        if p.level == 1 and (abs(zg - p.zg) > 1e-9 or abs(zd - p.zd) > 1e-9):
            core_bad += 1
        if kl is not None and kl - k < 3 and p.finished == 1:
            core_uses_leave += 1
        if cons and p.finished == 1:
            dd = min(min(a[1], b[1]) for a, b in cons); gg = max(max(a[1], b[1]) for a, b in cons)
            if abs(dd - p.dd) > 1e-9 or abs(gg - p.gg) > 1e-9:
                ddgg_bad += 1
    m[prefix + '_pivots'] = len(piv)
    m[prefix + '_pivot_core_wrong'] = core_bad
    m[prefix + '_pivot_core_uses_leave'] = core_uses_leave
    m[prefix + '_pivot_ddgg_mismatch'] = ddgg_bad


def audit(engine, bars, make_fenxing=None, levels=3):
    w = bars[['trade_time', 'open', 'close', 'low', 'high']].reset_index(drop=True).copy()
    w['datetime'] = w.index
    mf = make_fenxing or engine.make_fenxing
    with contextlib.redirect_stdout(io.StringIO()):
        fx = mf('X', 'd', w, '1min')
    P = fx.reset_index(drop=True)
    lo, hi, od, tt = P['low'].values, P['high'].values, P['od'].values, P['trade_time'].values
    m = {'bars': len(w), 'bars_merged': len(P)}
    out = {}
    lines = []
    for lv in range(levels):
        r = _run(engine, fx, lv, lines)
        if r is None:
            break
        lines = r[1]
        out[lv] = lines
        if lv == 0:
            v = _bi_vertices(engine, P)
            m['bi_n'] = max(len(v) - 1, 0)
            types = [int(od[x]) for x in v]
            m['bi_not_alternating'] = sum(1 for a, b in zip(types, types[1:]) if a == b)
            m['bi_gap_lt4'] = sum(1 for a, b in zip(v, v[1:]) if b - a < 4)
            bad = bad_s = bad_e = 0
            for a, b in zip(v[:-2], v[1:-1]):
                if b <= a:
                    continue
                if od[a] == -1:
                    s_bad, e_bad = lo[a] > lo[a:b + 1].min(), hi[b] < hi[a:b + 1].max()
                else:
                    s_bad, e_bad = hi[a] < hi[a:b + 1].max(), lo[b] > lo[a:b + 1].min()
                bad += int(s_bad or e_bad); bad_s += int(s_bad); bad_e += int(e_bad)
            # 最后一笔未确认，不计入
            m['bi_endpoint_not_extreme'] = bad
            m['bi_start_not_extreme'] = bad_s
            m['bi_end_not_extreme'] = bad_e
            out['bi_v'] = v
            sub_idx = v
            sub_px = [float(hi[x]) if od[x] == 1 else float(lo[x]) for x in v]
        else:
            prev = out[lv - 1]
            sub_idx = [prev[0]['start_index']] + [l['end_index'] for l in prev]
            sub_px = [float(prev[0]['start_price'])] + [float(l['end_price']) for l in prev]
        _audit_lines(lines, sub_idx, sub_px, lo, hi, f'L{lv}', m)
        if lv <= 2:
            _audit_pivots(engine, lines, f'L{lv}', m)
    return m, out, P
