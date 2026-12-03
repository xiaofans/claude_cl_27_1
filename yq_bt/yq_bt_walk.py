# -*- coding: utf-8 -*-
"""
YQQJT2026_8 选股的逐日重放（回测用）。只读调用 clfree 里的原代码：
  analysis_zss -> analysis_pre_zss_V7 -> 同级别重构中枢，与实盘同一套函数；
  数据库、邮件、tushare、行情模块在本进程里换成空壳（不写库、不发邮件、不取数）。

数据：clfree/cl_testdata_long/<代码>.csv.gz（1 分钟K线 + 复权因子），读取时按 tushare 官方算法前复权
      （价格 x 当日因子 / 最后一个因子，保留两位小数）。
每个交易日 D：取 D 之前最近 192000 根 1 分钟K线（= analysis_zss 里 page=24；tushare 分钟线的 end_date 不含当天），
      调 analysis_zss(code, D, freq_l1='30min', type_l1='day_buy3')，记下 lastZS、30 分钟级别的中枢，
      以及 analysis_pre_zss_V7 每一条条件是否成立（诊断用）。
0–2 级用 ts_hx_finder_c1_cdb2_fast.buy_sell（与原版逐位一致，快 10 倍）。

输出：yq_bt/walk/<代码>.csv；进度：yq_bt/_walk_log.txt（最后一行 DONE）。已有结果的股票跳过，可以断点续跑。
用法：python yq_bt_walk.py [--codes 600188.SH,...] [--start 20200701] [--end 20261030] [--jobs N]
"""
import argparse
import contextlib
import csv
import io
import os
import sys
import time
import types
import warnings
from multiprocessing import Pool

warnings.filterwarnings('ignore')

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'cl_testdata_long')
OUT = os.path.join(HERE, 'walk')
LOG = os.path.join(HERE, '_walk_log.txt')
WINDOW = 24 * 8000


# ---------------------------------------------------------------- 空壳模块（必须在 import 原代码之前）
class _Any(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)

        def _f(*a, **k):
            return None
        return _f


def _mod(name, **attrs):
    m = _Any(name)
    m.__dict__.update(attrs)
    m.__all__ = list(attrs)
    sys.modules[name] = m
    return m


def install_stubs():
    noop = lambda *a, **k: None  # noqa: E731
    for name in ('db', 'db.basic', 'db.common', 'push', 'ocr'):
        _mod(name)
    _mod('db.basic.DayRecordModel', create_day_record=noop, get_day_record_freq_subtype=noop, get_day_record2=noop)
    _mod('db.basic.StockModel')
    _mod('db.basic.CLDayStockInfoModel', create_cl_day_stock_info=noop)
    for n in ('TransferUniverseModel', 'FilterKindStockModel', 'TwoLevelStockSignalModel', 'SignalStockUniverseModel2',
              'TwoLevelUniverseModel2', 'TwoLevelUniverseModel26'):
        _mod('db.basic.' + n)
    _mod('push.push_mail', send_qq_mail=noop)
    for n in ('ts_data_source', 'ts_hx_finder_c1', 'ts_hx_finder_c5', 'py_ts6', 'ESHangYe', 'py_ts_macd_area3',
              'YQQJTMacd', 'es_chart_fast'):
        _mod(n)
    sys.modules['es_chart_fast'].FastGrid = object


install_stubs()
sys.path.insert(0, ROOT)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import YQQJT2026_8 as Y  # noqa: E402
import ts_hx_finder_c1_cdb2_fast as FAST  # noqa: E402


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


# ---------------------------------------------------------------- 数据
class Feed:
    def __init__(self, code):
        df = pd.read_csv(os.path.join(DATA, code + '.csv.gz'))
        df = df.drop_duplicates('trade_time').sort_values('trade_time').reset_index(drop=True)
        f = pd.to_numeric(df['adj_factor'], errors='coerce').ffill().bfill()
        k = (f / float(f.iloc[-1])).to_numpy()
        self.code = code
        tt = df['trade_time'].astype(str)
        self.day = tt.str.slice(0, 10).str.replace('-', '', regex=False).to_numpy()
        cols = {c: np.round(pd.to_numeric(df[c], errors='coerce').to_numpy(dtype=np.float64) * k, 2)
                for c in ('open', 'close', 'high', 'low')}
        self.frame = pd.DataFrame({'trade_time': tt.to_numpy(), 'open': cols['open'], 'close': cols['close'],
                                   'high': cols['high'], 'low': cols['low']})
        self.days = sorted(set(self.day))

    def before(self, date, n=WINDOW):
        k = int(np.searchsorted(self.day, date, side='left'))
        out = self.frame.iloc[max(0, k - n):k].reset_index(drop=True)
        out['datetime'] = out.index
        return out


# ---------------------------------------------------------------- 原代码的入口（只换数据来源）
class _TS:
    def __init__(self, feed=None):
        self.feed = feed

    def getStartByEdate2(self, eDate, count=8000):
        return '19900101'

    def getStockInfoFreq(self, code, startDate, endDate, freq, page=1):   # is_stock_up_zg_and_huichou_bupo 用
        return self.feed.before(endDate, 8000 * page)


CAPTURE = {}


def _capturing(fn):
    def wrap(code, date, dft, freq, level, lines):
        out = fn(code=code, date=date, dft=dft, freq=freq, level=level, lines=lines)
        CAPTURE[level] = out
        return out
    return wrap


def analysis_asof(feed, date):
    data = feed.before(date)
    CAPTURE.clear()
    Y.TSDataSource = _TS
    Y.ESHangYe = lambda *a, **k: None
    Y.get_stock_info_freq = lambda tsds, code, s, e, freq, page=1: data.copy()
    Y.c1_buy_sell = _capturing(FAST.buy_sell)
    Y.buy_sell = _capturing(FAST.buy_sell)
    with contextlib.redirect_stdout(io.StringIO()):
        return Y.analysis_zss(code=feed.code, date=date, freq_l1='30min', type_l1='day_buy3', pre_trade_date='')


def up_bupo(feed, date, zs):
    """filter_up_zs_zg_and_huichou_bupo_stocks_by_date3 里用的 is_stock_up_zg_and_huichou_bupo（isReal=False）。"""
    Y.TSDataSource = lambda: _TS(feed)
    Y.ESHangYe = lambda *a, **k: None
    Y.c1_buy_sell = FAST.buy_sell
    with contextlib.redirect_stdout(io.StringIO()):
        return bool(Y.is_stock_up_zg_and_huichou_bupo(date=date, code=feed.code, lastZS1=zs, isReal=False))


def v7_flags(d):
    """analysis_pre_zss_V7 的条件逐条记下（与原函数同样的取线段方式）。"""
    try:
        l1 = CAPTURE[1][1]
        l2 = CAPTURE[2][1]
        l3 = CAPTURE[3][1]
    except KeyError:
        return ''
    if not (len(l2) > 10 and len(l3) > 3):
        return 'short'
    if len(Y.analysis_lines25('5min', l2[-1], l1)) <= 3:
        l2 = l2[:-1]
    a, b = l3[-2], l3[-1]
    g2 = Y.analysis_lines25e('30min', a, l2)
    g1 = Y.analysis_lines25e('30min', b, l2)
    L = l2
    c = [L[-6]['start_price'] < L[-6]['end_price'], L[-6]['end_price'] > L[-7]['start_price'],
         L[-5]['end_price'] > L[-7]['start_price'], L[-4]['end_price'] < L[-6]['end_price'],
         L[-2]['end_price'] < L[-6]['end_price'], L[-1]['end_price'] > L[-3]['end_price'],
         L[-5]['end_price'] > L[-3]['end_price'], L[-3]['end_price'] > L[-6]['start_price'],
         L[-5]['end_price'] > L[-6]['start_price'], L[-2]['end_price'] > L[-4]['start_price']]
    l3c = [a['start_price'] < a['end_price'], len(g2) == 3, len(g1) == 3,
           Y.str_to_date(a['start_time']) == Y.str_to_date(L[-6]['start_time'])]
    return ''.join('1' if x else '0' for x in c) + '|' + ''.join('1' if x else '0' for x in l3c) + \
        '|%d,%d' % (len(g2), len(g1))


FIELDS = ['date', 'zg', 'zd', 'gg', 'dd', 'zs_start', 'zs_end', 'zs_size', 'signal', 'lastZSSize', 'up_today',
          'up_prev', 'n_l2_lines', 'n_l2_pivots', 'l2_pivots', 'l2_last', 'v7', 'err']


def walk_one(args):
    code, start, end = args
    path = os.path.join(OUT, code + '.csv')
    if os.path.exists(path):
        return code, 'skip', 0, 0
    t0 = time.time()
    feed = Feed(code)
    days = [d for d in feed.days if start <= d <= end]
    prev = {d: feed.days[i - 1] for i, d in enumerate(feed.days) if i > 0}
    rows, hits = [], 0
    for d in days:
        row = {'date': d, 'err': ''}
        try:
            r = analysis_asof(feed, d)
            l2 = CAPTURE.get(2)
            piv = [eval(x) for x in (l2[2][-3:] if l2 else [])]
            lines = l2[1] if l2 else []
            row.update(n_l2_lines=len(lines), n_l2_pivots=len(l2[2]) if l2 else 0,
                       l2_pivots=repr([(p['start_time'], p['end_time'], p['zg'], p['zd'], p['gg'], p['dd'], p['size'])
                                       for p in piv]),
                       l2_last=repr((lines[-1]['start_time'], lines[-1]['start_price'], lines[-1]['end_time'],
                                     lines[-1]['end_price']) if lines else None),
                       v7=v7_flags(d))
            z = r[19]
            if z:
                hits += 1
                row.update(zg=z.get('zg'), zd=z.get('zd'), gg=z.get('gg'), dd=z.get('dd'), zs_start=z.get('start_time'),
                           zs_end=z.get('end_time'), zs_size=z.get('size'), signal=r[22], lastZSSize=r[23])
                zs = {'zg': z.get('zg'), 'end_time': z.get('end_time'), 'start_time': z.get('start_time'),
                      'size': z.get('size')}
                a = up_bupo(feed, d, zs)
                row['up_today'] = a
                if a:
                    row['up_prev'] = up_bupo(feed, prev.get(d, d), zs)
        except Exception as e:
            row['err'] = repr(e)[:120]
        rows.append(row)
    with open(path + '.tmp', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        for x in rows:
            w.writerow({k: x.get(k, '') for k in FIELDS})
    os.replace(path + '.tmp', path)
    return code, len(days), hits, round(time.time() - t0, 1)


MAIN_BOARD_EXCLUDE = ('300', '301', '688', '689')   # analysis_zss 里 con3：创业板、科创板不选


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--start', default='20200701')
    ap.add_argument('--end', default='20261030')
    ap.add_argument('--jobs', type=int, default=0)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.codes:
        codes = [c for c in a.codes.split(',') if c]
    else:
        codes = sorted(n[:-7] for n in os.listdir(DATA) if n.endswith('.csv.gz') and not n.startswith('_'))
        codes = [c for c in codes if not c.startswith(MAIN_BOARD_EXCLUDE)]
    jobs = a.jobs or max(1, min(16, (os.cpu_count() or 4) - 2))
    log('START %d codes %s-%s jobs=%d python=%s pandas=%s' % (len(codes), a.start, a.end, jobs,
                                                                 sys.version.split()[0], pd.__version__))
    t0 = time.time()
    with Pool(jobs, maxtasksperchild=1) as p:
        for k, r in enumerate(p.imap_unordered(walk_one, [(c, a.start, a.end) for c in codes]), 1):
            log('[%d/%d] %s days=%s hits=%s %ss' % (k, len(codes), *r))
    log('DONE %.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
