# -*- coding: utf-8 -*-
"""
下载缠论引擎验证用的 A 股 1 分钟样本数据（只读 tushare，不写数据库）。

- 分层抽样：沪市主板 / 深市主板 / 创业板 / 科创板，固定随机种子，可复现
- 每只 12 页（约 96000 根，约 400 个交易日）1 分钟 K 线，不复权（与现有流程一致）
- 保存到 cl_testdata/<代码>.csv.gz；已存在的跳过，可断点续传
- 进度写在 cl_testdata/_fetch_log.txt
"""
import os
import random
import time
import traceback

import pandas as pd

from ts_data_source import TSDataSource

OUT_DIR = 'cl_testdata'
END_DATE = '20261012'      # 分钟数据的 end_date 不含当天，所以实际到 10-09 收盘
PAGES = 12
SEED = 20261012
QUOTA = [('SH_MAIN', 120), ('SZ_MAIN', 90), ('CHINEXT', 60), ('STAR', 30)]
MUST = ['001317.SZ']


def board(code):
    if code.endswith('.BJ'):
        return None
    if code.startswith(('600', '601', '603', '605')):
        return 'SH_MAIN'
    if code.startswith(('000', '001', '002', '003')):
        return 'SZ_MAIN'
    if code.startswith(('300', '301')):
        return 'CHINEXT'
    if code.startswith(('688', '689')):
        return 'STAR'
    return None


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + msg
    print(line)
    with open(os.path.join(OUT_DIR, '_fetch_log.txt'), 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def build_sample(tsds):
    path = os.path.join(OUT_DIR, '_sample.csv')
    if os.path.exists(path):
        return pd.read_csv(path)['ts_code'].tolist()
    basic = tsds.pro.stock_basic(exchange='', list_status='L', fields='ts_code,name,list_date')
    basic = basic[(basic['list_date'] <= '20250101') & (~basic['name'].str.contains('ST'))]
    basic['board'] = basic['ts_code'].map(board)
    rng = random.Random(SEED)
    codes = list(MUST)
    for b, n in QUOTA:
        pool = sorted(basic.loc[basic['board'] == b, 'ts_code'].tolist())
        rng.shuffle(pool)
        codes += [c for c in pool if c not in codes][:n]
    pd.DataFrame({'ts_code': codes}).to_csv(path, index=False)
    return codes


def fetch_one(tsds, code):
    out = os.path.join(OUT_DIR, code + '.csv.gz')
    if os.path.exists(out):
        return 'skip'
    start = tsds.getStartByEdate2(END_DATE, 15360)
    for attempt in range(3):
        try:
            df = tsds.getStockInfoFreq(code, start, END_DATE, '1min', page=PAGES)
            if df is None or len(df) == 0:
                return 'empty'
            df = df[['trade_time', 'open', 'high', 'low', 'close', 'vol']]
            df = df.drop_duplicates('trade_time').sort_values('trade_time')
            df.to_csv(out + '.tmp', index=False, compression='gzip')
            os.replace(out + '.tmp', out)
            return f'ok {len(df)} {df.trade_time.iloc[0]} -> {df.trade_time.iloc[-1]}'
        except Exception as e:
            log(f'{code} attempt {attempt + 1} failed: {e!r}')
            time.sleep(10 * (attempt + 1))
    return 'failed'


if __name__ == '__main__':
    os.makedirs(OUT_DIR, exist_ok=True)
    tsds = TSDataSource()
    codes = build_sample(tsds)
    log(f'START sample={len(codes)}')
    for i, code in enumerate(codes, 1):
        t0 = time.time()
        try:
            r = fetch_one(tsds, code)
        except Exception:
            r = 'error ' + traceback.format_exc().splitlines()[-1]
        log(f'[{i}/{len(codes)}] {code} {r} ({time.time() - t0:.1f}s)')
    log('DONE')
