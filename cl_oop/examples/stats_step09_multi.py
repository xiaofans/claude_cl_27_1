# -*- coding: utf-8 -*-
"""
Step 9 的对照统计：多周期联立（1 / 5 / 30 分钟各画线段，同一份 1 分钟数据；2026-11-01 起 Step 9 改为递归，见 stats_step09.py）。

    python examples/stats_step09_multi.py                              # cl_testdata 里全部股票
    python examples/stats_step09_multi.py --codes 300308.SZ
    python examples/stats_step09_multi.py --out docs/data/step09_stats_multi.csv --chains docs/data/step09_chains_multi.csv

每只股票一行（--out），每个大一级的背驰点一行（--chains），打印合计与比例。统计的内容（相邻两级：5/1、30/5）：
    · L91 第13段：大一级每次 (d,1)→(d,0)，那根大一级K线里小一级到过反向 / 只到过同向分型构造 / 都没有；
    · L102 第11段：大一级每次转为反向笔，从刚才的极值到转向，小一级有没有先转为反向；
    · L91 第14段：大一级 (d,1) 期间小一级的 (d,0)：失败（回到 (d,1)，其中只在一根大一级K线里的）/ 确认（转为反向）；
      大一级每一笔转向前最后的阶段（L91 第15段"欲病向已病发展"）；相邻两级组合的时间占比（L91 第16段的等级）；
    · 区间套（L27 第5段）：大一级每个成立过的背驰点（第一类、盘整背驰点），往下逐级有没有同一个极值上的背驰点；
      各级成立的时刻（从极值算起的 1 分钟K线根数）；有、没有对应的小一级背驰点时，大一级点的结局；
    · 买卖点级别（L35 第13段）：大一级成立过的点，极值是不是小一级线段的端点、有没有小一级的买卖点；
      L17 第15段：大一级的第二类，同一个极值上有没有小一级的第一类（或盘整背驰点）；
    · L44 第4段：大一级的离开 c 含 B 的第三类买卖点、中枢这一层不是背驰段、其后回到 B——小一级 c 里最后一个中枢
      在回到 B 之前有没有反向的第三类买卖点（必要条件）。
"""
import argparse
import os
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop.core.multilevel import STAGE_LABEL, diagnose  # noqa: E402
from chanlun_oop.data import LocalCsvSource  # noqa: E402
from chanlun_oop.multilevel import MultiLevelAnalyzer  # noqa: E402

FREQS = ('1min', '5min', '30min')
STAGES = tuple(STAGE_LABEL)


def stage_time(ml, hi, lo):
    """相邻两级组合（阶段、等级）各占多少根 1 分钟K线。"""
    M = ml.matrix
    ev = sorted([(c.at, lv, c.to) for lv in (hi, lo) for c in M.by_level[lv]], key=lambda x: x[0])
    st = {hi: None, lo: None}
    out, grade = Counter(), Counter()
    prev = None
    n = len(ml.raw_bars)
    for k, (at, lv, s) in enumerate(ev):
        if prev is not None and at > prev:
            p = diagnose(hi, lo, st[hi], st[lo])
            if p is not None:
                out[p.stage] += at - prev
                if p.grade is not None:
                    grade['%s%d' % ('d' if p.d < 0 else 'u', p.grade)] += at - prev
        st[lv] = s
        prev = at
    if prev is not None:
        p = diagnose(hi, lo, st[hi], st[lo])
        if p is not None:
            out[p.stage] += n - prev
            if p.grade is not None:
                grade['%s%d' % ('d' if p.d < 0 else 'u', p.grade)] += n - prev
    return out, grade


def seg_endpoints(ml, lv, moves=None):
    """小一级线段（或笔）端点的（极值所在的 1 分钟K线, 价格）。"""
    out = set()
    for s in (ml[lv].segments if moves is None else moves):
        for pt, side in ((s.start, 1 if s.end.price > s.start.price else -1), (s.end, -1 if s.end.price > s.start.price else 1)):
            out.add((ml.extreme_base(lv, pt.raw_index, side, pt.price), round(pt.price, 6)))
    return out


def metrics(ml, code, chains):
    row = {'code': code, 'bars': len(ml.raw_bars)}
    for f in FREQS:
        row['%s_changes' % f] = len(ml.matrix.by_level[f])
    for hi, lo in ml.adjacent():
        tag = '%s_%s' % (hi, lo)
        tc = ml.turn_checks(hi, lo)
        for k, v in Counter(t.verdict for t in tc if t.kind == 'top').items():
            row['%s_top_%s' % (tag, k)] = v
        for k, v in Counter(t.verdict for t in tc if t.kind == 'turn').items():
            row['%s_turn_%s' % (tag, k)] = v
        eps, lives = ml.sweep(hi, lo)
        for k, v in Counter(e.outcome for e in eps).items():
            row['%s_ep_%s' % (tag, k)] = v
        row['%s_ep_onebar' % tag] = sum(1 for e in eps if e.one_bar)
        ended = [x for x in lives if x.end is not None]
        row['%s_lives' % tag] = len(ended)
        for k, v in Counter(x.last for x in ended).items():
            row['%s_last_%s' % (tag, k)] = v
        for s in STAGES:
            row['%s_visit_%s' % (tag, s)] = sum(1 for x in ended if s in x.stages)
        st, gr = stage_time(ml, hi, lo)
        for k, v in st.items():
            row['%s_time_%s' % (tag, k)] = v
        for k, v in gr.items():
            row['%s_grade_%s' % (tag, k)] = v
        # 买卖点级别（L35、L17 第15段）
        ends = seg_endpoints(ml, lo)
        sends = seg_endpoints(ml, lo, ml[lo].strokes)
        for L in ml.links(hi, lo):
            p = L.hp
            if not p.was_ended:
                continue
            c = p.kind.cls
            row['%s_c%d_n' % (tag, c)] = row.get('%s_c%d_n' % (tag, c), 0) + 1
            x = (ml.extreme_base(hi, p.point_at, p.side, p.price), round(p.price, 6))
            if x in ends:
                row['%s_c%d_segend' % (tag, c)] = row.get('%s_c%d_segend' % (tag, c), 0) + 1
            if x in sends:
                row['%s_c%d_strokeend' % (tag, c)] = row.get('%s_c%d_strokeend' % (tag, c), 0) + 1
            if L.lps:
                row['%s_c%d_anybsp' % (tag, c)] = row.get('%s_c%d_anybsp' % (tag, c), 0) + 1
            cls = L.classes()
            if 0 in cls or 1 in cls:
                row['%s_c%d_div' % (tag, c)] = row.get('%s_c%d_div' % (tag, c), 0) + 1
            if 1 in cls:
                row['%s_c%d_first' % (tag, c)] = row.get('%s_c%d_first' % (tag, c), 0) + 1
        # L44
        s2l = ml.small_to_large(hi, lo)
        row['%s_l44_n' % tag] = len(s2l)
        row['%s_l44_nopivot' % tag] = sum(1 for x in s2l if x.pivot is None)
        row['%s_l44_ok' % tag] = sum(1 for x in s2l if x.ok)
        row['%s_l44_around' % tag] = sum(1 for x in s2l if x.ok_around)
        row['%s_l44_early' % tag] = sum(1 for x in s2l if x.early)
    # 区间套：每个成立过的背驰点往下
    for f in FREQS[1:]:
        for p in ml[f].bsps:
            if p.kind.cls not in (0, 1) or not p.was_ended:
                continue
            ch = ml.chain(f, p)
            r = {'code': code, 'level': f, 'index': p.index, 'kind': p.kind.value, 'cls': p.kind.cls, 'side': p.side,
                 'price': p.price, 'time': str(p.time), 'status': p.status.value, 'reason': p.reason,
                 'outcome': p.outcome, 'final': p.final, 'depth': len(ch), 'extreme': ch[0].extreme}
            for n in ch:
                r['lag_%s' % n.level] = n.lag
                r['kind_%s' % n.level] = n.point.kind.value
                r['status_%s' % n.level] = n.point.status.value
            chains.append(r)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--out', default='')
    ap.add_argument('--chains', default='')
    a = ap.parse_args()
    src = LocalCsvSource()
    codes = [c for c in a.codes.split(',') if c] or src.available_codes()
    rows, chains = [], []
    for i, code in enumerate(codes, 1):
        t0 = time.time()
        ml = MultiLevelAnalyzer.from_dataframe(src.get_bars(code, '1min'), FREQS, symbol=code)
        row = metrics(ml, code, chains)
        row['seconds'] = round(time.time() - t0, 1)
        rows.append(row)
        print('[%d/%d] %s %.1fs' % (i, len(codes), code, row['seconds']), flush=True)
    out = pd.DataFrame(rows).fillna(0)
    ch = pd.DataFrame(chains)
    for path, frame in ((a.out, out), (a.chains, ch)):
        if path:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            frame.to_csv(path, index=False, float_format='%.6g')
    s = out.drop(columns=['code']).sum()
    pd.set_option('display.width', 200)
    print('\n合计（%d 只股票）：' % len(out))
    print(s.to_string())
    print('\n比例：')
    for hi, lo in (('5min', '1min'), ('30min', '5min')):
        tag = '%s_%s' % (hi, lo)
        g = lambda k: s.get('%s_%s' % (tag, k), 0)
        top = g('top_reversed') + g('top_topping') + g('top_none')
        turn = g('turn_led') + g('turn_lagged')
        print('== %s 对 %s' % (hi, lo))
        if top:
            print('  L91 第13段：大一级 (d,1)→(d,0) %d 次，小一级到过反向 %.3f、只到过同向分型 %.3f、都没有 %.3f' % (
                top, g('top_reversed') / top, g('top_topping') / top, g('top_none') / top))
        if turn:
            print('  L102 第11段：大一级转向 %d 次，小一级先转向 %.4f（没有先转向的 %d 次）' % (turn, g('turn_led') / turn,
                                                                         g('turn_lagged')))
        ep = g('ep_failed') + g('ep_confirmed') + g('ep_higher')
        if ep:
            print('  L91 第14段：小警告 %d 次：失败 %.3f（其中只在一根大一级K线里 %.3f）、确认 %.3f、大一级先变 %.3f' % (
                ep, g('ep_failed') / ep, g('ep_onebar') / max(1, g('ep_failed')), g('ep_confirmed') / ep,
                g('ep_higher') / ep))
        lv = g('lives')
        if lv:
            print('  大一级转向 %d 次，转向前最后的阶段：%s' % (lv, '、'.join(
                '%s %.3f' % (k, g('last_%s' % k) / lv) for k in STAGES if g('last_%s' % k))))
            print('  一笔里到过的阶段：%s' % '、'.join('%s %.3f' % (k, g('visit_%s' % k) / lv) for k in STAGES))
        tt = sum(g('time_%s' % k) for k in STAGES)
        if tt:
            print('  时间占比：%s' % '、'.join('%s %.3f' % (k, g('time_%s' % k) / tt) for k in STAGES))
        for c, name in ((1, '第一类'), (2, '第二类'), (3, '第三类'), (0, '盘整背驰点')):
            n = g('c%d_n' % c)
            if n:
                print('  %s %d：极值是小一级线段端点 %.3f、笔端点 %.3f、有小一级买卖点 %.3f、有小一级背驰点 %.3f、有小一级第一类 %d' % (
                    name, n, g('c%d_segend' % c) / n, g('c%d_strokeend' % c) / n, g('c%d_anybsp' % c) / n,
                    g('c%d_div' % c) / n, g('c%d_first' % c)))
        n44 = g('l44_n')
        if n44:
            m44 = n44 - g('l44_nopivot')
            print('  L44：%d 个情形（小一级 c 里没有中枢的 %d 个不满足前提）；其余 %d 个：c′ 自己出现反向第三类买卖点 %.3f、'
                  '围绕 c′ 的震荡里出现 %.3f（其中点位在回到 B 之前 %d）' % (
                      n44, g('l44_nopivot'), m44, g('l44_ok') / max(1, m44), g('l44_around') / max(1, m44),
                      g('l44_early')))
    if len(ch):
        print('\n区间套（成立过的背驰点，往下同一个极值上的背驰点）：')
        for f in ('30min', '5min'):
            q = ch[ch.level == f]
            if not len(q):
                continue
            print('== %s：%d 个；深度分布 %s' % (f, len(q), dict(Counter(q.depth))))
            for lv in ('30min', '5min', '1min'):
                col = 'lag_%s' % lv
                if col in q and q[col].notna().any():
                    print('  %s 成立的 lag 中位数 %.0f 根 1 分钟K线（%d 个）' % (lv, q[col].median(), q[col].notna().sum()))
            deep = q[q.depth >= 2]
            if len(deep):
                lv1 = FREQS[FREQS.index(f) - 1]
                saved = (deep['lag_%s' % f] - deep['lag_%s' % lv1]).median()
                print('  有小一级背驰点的 %d 个：小一级比大一级早成立，中位数 %.0f 根 1 分钟K线' % (len(deep), saved))
            for dep, part in q.groupby(q.depth >= 2):
                oc = Counter(part.outcome.fillna('pending'))
                st = Counter(part.status)
                print('  %s：%d 个，结局 %s，状态 %s' % ('有小一级背驰点' if dep else '没有', len(part), dict(oc), dict(st)))


if __name__ == '__main__':
    main()
