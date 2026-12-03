# -*- coding: utf-8 -*-
"""检查 out/rec2 里逐时点记录是否完整：每只股票能完整解压，回测期内每个交易日都有收盘时点。

用法（在 clfree 目录）：python cl_strategy/b3_check.py
"""
import gzip
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
REC = os.path.join(HERE, 'out', 'rec2')
START_DAY, END_DAY = 20230103, 20261030


def check(code):
    p = os.path.join(REC, code + '.jsonl.gz')
    if not os.path.exists(p):
        return 'missing'
    try:
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            recs = [json.loads(x) for x in f]
    except Exception as e:
        return 'broken: %s' % e
    t = np.load(os.path.join(DATA, code + '.npz'))['t']
    days = np.unique(t // 10000)
    days = days[(days >= START_DAY) & (days <= END_DAY)]
    closes = sorted({r['T'] // 10000 for r in recs if r.get('k') == 'c'})
    if len(closes) != len(days) or not np.array_equal(np.array(closes), days):
        return 'incomplete: %d/%d days' % (len(closes), len(days))
    n_err = sum(1 for r in recs if 'err' in r)
    return 'ok %d points, %d errors, S1 %d' % (len(recs), n_err, sum(1 for r in recs if r.get('S1')))


if __name__ == '__main__':
    import pandas as pd
    codes = pd.read_csv(os.path.join(DATA, '_sample.csv'), dtype=str)['ts_code'].tolist()
    bad = 0
    for c in codes:
        if not os.path.exists(os.path.join(DATA, c + '.npz')):
            continue
        r = check(c)
        if not r.startswith('ok'):
            bad += 1
        if len(sys.argv) > 1 or not r.startswith('ok'):
            print(c, r)
    print('不完整的：%d 只' % bad)
