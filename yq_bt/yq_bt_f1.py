# -*- coding: utf-8 -*-
"""
补充变体 F1（不是你的原样规则）：analysis_pre_zss_V7 只保留 30 分钟级别那 10 条，去掉日线级别 4 条
（倒数第二段日线向上、两段日线各含 3 段 30 分钟、起点与 ⑥ 对齐）；其余与原样相同：
从 ④ 的起点重构同级别中枢、恰好 1 个、主板、is_stock_up_zg_and_huichou_bupo 今天真/前一交易日假。

只在 walk/<代码>.csv 里 v7 前 10 位全是 1 的交易日上重算（这些日子 yq_bt_walk.py 已经逐日跑过）。
输出 out/f1_signals.csv。用法：python yq_bt_f1.py [--jobs N]
"""
import argparse
import contextlib
import csv
import io
import os
from multiprocessing import Pool

import yq_bt_walk as W   # 先装空壳、再导入你的原代码（不写库、不发邮件、不取数）

Y = W.Y
OUT = os.path.join(W.HERE, 'out')


def growed_one_pivot(lines_l2, start_time, fx):
    """与 analysis_zss 中 line_start_date 之后的几行相同：从 start_time 那段起重构同级别中枢。"""
    growed, _ = Y.cal_growed_lines_V2(Y.str_to_date(start_time), lines_l2)
    re_lines = Y.restore_lines(growed[::-1])
    arr, _ = Y.get_pivot(re_lines)
    zs = Y.zs_arr_str(Y.process_pivot(arr), fx)
    return len(zs) == 1, (eval(zs[-1]) if zs else None)


def one(code):
    import pandas as pd
    w = pd.read_csv(os.path.join(W.OUT, code + '.csv'), dtype=str)
    days = w[w['v7'].fillna('').str[:10] == '1' * 10]['date'].tolist()
    if not days:
        return []
    feed = W.Feed(code)
    prev = {d: feed.days[i - 1] for i, d in enumerate(feed.days) if i > 0}
    rows = []
    for d in days:
        W.analysis_asof(feed, d)
        l1, l2, fx = W.CAPTURE[1][1], W.CAPTURE[2][1], W.CAPTURE[3][0]
        with contextlib.redirect_stdout(io.StringIO()):
            if len(Y.analysis_lines25('5min', l2[-1], l1)) <= 3:
                l2 = l2[:-1]
            ok, z = growed_one_pivot(l2, l2[-4]['start_time'], fx)
        r = {'code': code, 'date': d, 'one_pivot': ok}
        if ok:
            zs = {'zg': z['zg'], 'end_time': z['end_time'], 'start_time': z['start_time'], 'size': z['size']}
            a = W.up_bupo(feed, d, zs)
            b = W.up_bupo(feed, prev.get(d, d), zs) if a else None
            r.update(zg=z['zg'], zd=z['zd'], gg=z['gg'], dd=z['dd'], zs_start=z['start_time'], zs_end=z['end_time'],
                     zs_size=z['size'], up_today=a, up_prev=b, buy=bool(a) and b is False)
        rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=0)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    codes = sorted(n[:-4] for n in os.listdir(W.OUT) if n.endswith('.csv'))
    keys = ['code', 'date', 'one_pivot', 'zg', 'zd', 'gg', 'dd', 'zs_start', 'zs_end', 'zs_size', 'up_today', 'up_prev', 'buy']
    jobs = a.jobs or max(1, min(16, (os.cpu_count() or 4) - 2))
    with Pool(jobs, maxtasksperchild=1) as p, open(os.path.join(OUT, 'f1_signals.csv'), 'w', newline='', encoding='utf-8') as fh:
        wr = csv.DictWriter(fh, keys)
        wr.writeheader()
        for rows in p.imap_unordered(one, codes):
            for r in rows:
                wr.writerow({k: r.get(k, '') for k in keys})
            if rows:
                print(rows[0]['code'], len(rows), sum(1 for r in rows if r.get('buy')), flush=True)


if __name__ == '__main__':
    main()
