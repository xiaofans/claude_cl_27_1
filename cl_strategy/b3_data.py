# -*- coding: utf-8 -*-
"""
日线三买 + 次级别一买策略回测：下载数据（只读 tushare，不写数据库）。

- 标的：沪深主板（60xxxx 沪市主板、000/001/002/003 深市主板），不含创业板（300/301）、科创板（688/689）、北交所；
  2017 年以前上市、名称不含 ST/退；固定随机种子分层抽样 100 只（沪、深按数量比例），可复现。
- 每只取 2026-10-30 收盘前最新的 528000 根 1 分钟线（约 2017-03 起），前复权（es_chart_fast 的官方算法），
  够回测期 2023-01 至今每个时点都往前看 28.8 万根（和 YQQJT2026_8 的 page=36 一样）。
- 存成 cl_strategy/data/<代码>.npz（时间 yyyymmddHHMM、开高低收、量），已存在的跳过，可断点续传；
  另存沪深300、上证指数日线做基准。进度写 cl_strategy/data/_log.txt。
- 所有 tushare 请求都经过 es_chart_fast 的保护：单线程、本机合计每分钟不超过 450 次。
"""
import io
import contextlib
import os
import random
import sys
import time
import traceback

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import es_chart_fast as E                     # noqa: E402  （import 时装好 tushare 限频保护）
from ts_data_source import TSDataSource       # noqa: E402

DATA = os.path.join(HERE, 'data')
END_DATE = '20261031'          # 分钟线 end_date 当天不含：取到 2026-10-30 收盘
START_DATE = '20170101'
PAGES = 66                     # 66 × 8000 = 528000 根
N_STOCKS = 100
SEED = 20261102
LISTED_BEFORE = '20161231'


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + msg
    print(line)
    with open(os.path.join(DATA, '_log.txt'), 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def main_board(code):
    return code.startswith(('600', '601', '603', '605')) or code.startswith(('000', '001', '002', '003'))


def build_sample(tsds):
    path = os.path.join(DATA, '_sample.csv')
    if os.path.exists(path):
        return pd.read_csv(path, dtype=str)
    basic = tsds.pro.stock_basic(exchange='', list_status='L', fields='ts_code,name,list_date,industry')
    basic = basic[basic['ts_code'].map(main_board)]
    basic = basic[(basic['list_date'] <= LISTED_BEFORE) & (~basic['name'].str.contains('ST|退'))]
    basic = basic.sort_values('ts_code').reset_index(drop=True)
    sh = basic[basic['ts_code'].str.endswith('.SH')]
    sz = basic[basic['ts_code'].str.endswith('.SZ')]
    n_sh = round(N_STOCKS * len(sh) / len(basic))
    rng = random.Random(SEED)
    pick = rng.sample(list(sh.index), n_sh) + rng.sample(list(sz.index), N_STOCKS - n_sh)
    sample = basic.loc[sorted(pick)].reset_index(drop=True)
    sample.to_csv(path, index=False, encoding='utf-8-sig')
    log('样本：沪市主板 %d 只、深市主板 %d 只（候选 %d 只）' % (n_sh, N_STOCKS - n_sh, len(basic)))
    return sample


def to_arrays(df):
    t = df['trade_time'].astype(str).str.replace(r'[-: ]', '', regex=True).str.slice(0, 12).astype(np.int64).to_numpy()
    return dict(t=t, o=df['open'].to_numpy(np.float64), h=df['high'].to_numpy(np.float64),
                l=df['low'].to_numpy(np.float64), c=df['close'].to_numpy(np.float64),
                v=df['vol'].to_numpy(np.float64))


def fetch_one(tsds, code):
    out = os.path.join(DATA, code + '.npz')
    if os.path.exists(out):
        return 'skip'
    for attempt in range(3):
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                df = E.get_stock_info_freq(tsds, code, START_DATE, END_DATE, '1min', page=PAGES)
            if df is None or len(df) == 0:
                return 'empty'
            a = to_arrays(df)
            if not (np.diff(a['t']) > 0).all():
                raise ValueError('时间不是严格递增')
            np.savez_compressed(out + '.tmp.npz', **a)
            os.replace(out + '.tmp.npz', out)
            note = [l for l in buf.getvalue().splitlines() if l.startswith('分钟线前复权')]
            return 'ok %d 根 %d ~ %d %s' % (len(df), a['t'][0], a['t'][-1], note[0][:40] if note else '')
        except Exception:
            log('%s 第 %d 次失败：%s' % (code, attempt + 1, traceback.format_exc().splitlines()[-1]))
            time.sleep(5)
    return 'failed'


def main():
    os.makedirs(DATA, exist_ok=True)
    E.TS_CACHE_SECONDS = 0
    with contextlib.redirect_stdout(io.StringIO()):
        tsds = TSDataSource()
    log('开始下载；本机 CPU 线程数 %s' % os.cpu_count())
    sample = build_sample(tsds)
    for name, code in (('沪深300', '000300.SH'), ('上证指数', '000001.SH')):
        p = os.path.join(DATA, '_index_%s.csv' % code)
        if not os.path.exists(p):
            d = tsds.pro.index_daily(ts_code=code, start_date='20221201', end_date=END_DATE)
            d.sort_values('trade_date').to_csv(p, index=False)
            log('%s 日线 %d 天' % (name, len(d)))
    t0 = time.time()
    for i, code in enumerate(sample['ts_code']):
        r = fetch_one(tsds, code)
        log('[%d/%d] %s %s（累计 %.1f 分钟）' % (i + 1, len(sample), code, r, (time.time() - t0) / 60))
    done = sum(os.path.exists(os.path.join(DATA, c + '.npz')) for c in sample['ts_code'])
    log('下载结束：%d/%d 只有数据' % (done, len(sample)))


if __name__ == '__main__':
    main()
