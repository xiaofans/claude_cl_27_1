# -*- coding: utf-8 -*-
"""
下载更长的 A 股 1 分钟数据，给 30 分钟级别的递归分析用（cl_oop 专题 2）。只读 tushare，不写数据库。

- 股票：cl_oop 文档用的 26 只 + cl_testdata/_sample.csv 里按原顺序、分板块取的、2019 年底以前上市的（科创板 2020 年底
  以前）：沪市主板 24、深市主板 24、创业板 16、科创板 10，共 100 只；
- tushare 的 offset 不能超过 10 万，所以按自然年分段取，每段一年（约 5.8 万根）；
- 区间：2019-01-01 起到 END_DATE（不含当天）；1 分钟K线不复权，另存 tushare 的复权因子 adj_factor（每个交易日一个），
  前复权按 tushare 的官方算法在读取时计算：价格 × 当日因子 / 最后一个因子；
- 单线程，一只一只取（tushare 的请求不并发）；已存在的跳过，可断点续传；
- 保存到 cl_testdata_long/<代码>.csv.gz，列 trade_time, open, high, low, close, vol, amount, adj_factor；
- 进度写在 cl_testdata_long/_fetch_log.txt。
"""
import os
import time
import traceback

import pandas as pd

from ts_data_source import TSDataSource

OUT_DIR = 'cl_testdata_long'
START_DATE = '20190101'
END_DATE = '20261031'      # 分钟数据的 end_date 不含当天，所以实际到 10-30 收盘
PAGES_PER_YEAR = 12        # 每页 8000 根；一年约 5.8 万根，8 页就够，offset 不超过 10 万
QUOTA = [('SH_MAIN', 24), ('SZ_MAIN', 24), ('CHINEXT', 16), ('STAR', 10)]
DOC_CODES = ['000012.SZ', '000066.SZ', '000999.SZ', '001317.SZ', '002008.SZ', '002294.SZ', '002440.SZ', '002466.SZ',
             '300006.SZ', '300274.SZ', '300308.SZ', '300418.SZ', '301377.SZ', '600036.SH', '600078.SH', '600155.SH',
             '600188.SH', '600345.SH', '601318.SH', '603066.SH', '603683.SH', '688009.SH', '688019.SH', '688105.SH',
             '688248.SH', '688800.SH']


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + msg
    print(line, flush=True)
    with open(os.path.join(OUT_DIR, '_fetch_log.txt'), 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def board(code):
    if code.startswith(('600', '601', '603', '605')):
        return 'SH_MAIN'
    if code.startswith(('000', '001', '002', '003')):
        return 'SZ_MAIN'
    if code.startswith(('300', '301')):
        return 'CHINEXT'
    if code.startswith(('688', '689')):
        return 'STAR'
    return None


def build_list(tsds):
    path = os.path.join(OUT_DIR, '_codes_v2.csv')
    if os.path.exists(path):
        return pd.read_csv(path)['ts_code'].tolist()
    basic = tsds.pro.stock_basic(exchange='', list_status='L', fields='ts_code,name,list_date')
    listed = dict(zip(basic['ts_code'], basic['list_date']))
    sample = pd.read_csv(os.path.join('cl_testdata', '_sample.csv'))['ts_code'].tolist()
    codes = list(DOC_CODES)
    for b, n in QUOTA:
        k = 0
        for c in sample:
            if k >= n:
                break
            if c in codes or c not in listed or board(c) != b:
                continue
            limit = '20201231' if b == 'STAR' else '20191231'
            if str(listed[c]) <= limit:
                codes.append(c)
                k += 1
    pd.DataFrame({'ts_code': codes}).to_csv(path, index=False)
    return codes


def fetch_one(tsds, code):
    out = os.path.join(OUT_DIR, code + '.csv.gz')
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        return 'skip'
    for attempt in range(3):
        try:
            parts = []
            for y in range(int(START_DATE[:4]), int(END_DATE[:4]) + 1):
                s0 = max(START_DATE, '%d0101' % y)
                s1 = min(END_DATE, '%d0101' % (y + 1))
                if s0 >= s1:
                    continue
                d = tsds.getStockInfoFreq(code, s0, s1, '1min', page=PAGES_PER_YEAR)
                if d is not None and len(d):
                    parts.append(d[['trade_time', 'open', 'high', 'low', 'close', 'vol', 'amount']])
            if not parts:
                return 'empty'
            df = pd.concat(parts, ignore_index=True)
            df = df.drop_duplicates('trade_time').sort_values('trade_time').reset_index(drop=True)
            fac = tsds.pro.adj_factor(ts_code=code, start_date=START_DATE, end_date=END_DATE)
            fac = fac[['trade_date', 'adj_factor']].drop_duplicates('trade_date')
            day = pd.to_datetime(df['trade_time']).dt.strftime('%Y%m%d')
            df['adj_factor'] = day.map(dict(zip(fac['trade_date'].astype(str), fac['adj_factor'])))
            df['adj_factor'] = df['adj_factor'].ffill().bfill()
            df.to_csv(out + '.tmp', index=False, compression='gzip')
            os.replace(out + '.tmp', out)
            return 'ok %d %s -> %s' % (len(df), df.trade_time.iloc[0], df.trade_time.iloc[-1])
        except Exception as e:
            log('%s attempt %d failed: %r' % (code, attempt + 1, e))
            time.sleep(15 * (attempt + 1))
    return 'failed'


if __name__ == '__main__':
    os.makedirs(OUT_DIR, exist_ok=True)
    tsds = TSDataSource()
    codes = build_list(tsds)
    log('START %d codes, %s -> %s' % (len(codes), START_DATE, END_DATE))
    for i, code in enumerate(codes, 1):
        t0 = time.time()
        try:
            r = fetch_one(tsds, code)
        except Exception:
            r = 'error ' + traceback.format_exc().splitlines()[-1]
        log('[%d/%d] %s %s (%.1fs)' % (i, len(codes), code, r, time.time() - t0))
    log('DONE')
