# -*- coding: utf-8 -*-
"""
在你自己的电脑上核对：加速版 ts_hx_finder_c1_cdb2_fast 和原版 ts_hx_finder_c1_cdb2 结果是否逐位一致；
再离线跑一遍新版 ESChartService4，看各段耗时。

只读 cl_testdata/<代码>.csv.gz，不连 tushare，不写数据库（买卖点记录改为记在内存里比较）。
在 clfree 目录下运行：

    python cl_verify/es4_fast_verify.py                        # 001317.SZ 最近 3 万根（原版要跑一会儿）
    python cl_verify/es4_fast_verify.py 600036.SH 300308.SZ    # 指定股票
    python cl_verify/es4_fast_verify.py --full 001317.SZ       # 全部 9.6 万根，原版分型那一步要几分钟
    python cl_verify/es4_fast_verify.py --chart 001317.SZ      # 只跑新版 ESChartService4 整条流程，看耗时
    python cl_verify/es4_fast_verify.py --fetch 001317.SZ 20   # 连 tushare 核对 page>12 分段取数（会发几十次请求）
    python cl_verify/es4_fast_verify.py --qfq 600036.SH 36     # 连 tushare 核对分钟线前复权（约 90 次请求；最后的 36 可省）

逐项比较：make_fenxing 的结果表（值、类型、索引）；四个级别 buy_sell 返回的线段、中枢、尾段、买卖点；
原模块全局变量 df1 / od_list；写库参数；控制台打印。

--fetch 核对的是：分段取到的 page×8000 根里，最新的 9.6 万根和原版 page=12 取到的完全一样；时间严格递增、没有重复；
段与段接缝的那几天，和单独按天取的那一天完全一样（不缺不重）。

--qfq 核对的是：es_chart_fast 前复权后的 9.6 万根分钟线，开高低收和 tushare SDK 自己的 pro_bar(adj='qfq') 逐根完全一样；
时间、成交量等其它列和不复权时一样；列出这段时间的除权除息日，对比复权前后那天开盘的跳空；
带第二个数字（比如 36）时再取 page=36，看分段取数复权后最新 9.6 万根是否和 page=12 一样（各段用同一个复权基准）。
"""
import contextlib
import io
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import ts_hx_finder_c1_cdb2 as O          # noqa: E402
import ts_hx_finder_c1_cdb2_fast as F     # noqa: E402

DB_WRITES = []
O.create_day_record = lambda **kw: DB_WRITES.append(kw)   # 不写库（加速版也是通过原模块的这个函数写库）


def load(code, n_last=0, end_date=None):
    m = pd.read_csv(os.path.join(ROOT, 'cl_testdata', code + '.csv.gz'))
    m = m.sort_values('trade_time').reset_index(drop=True)
    if end_date:                       # 与 tushare 分钟线一样：end_date 当天不含
        e = '%s-%s-%s 00:00:00' % (end_date[:4], end_date[4:6], end_date[6:8])
        m = m[m['trade_time'] < e].reset_index(drop=True)
    if n_last:
        m = m.iloc[-n_last:].reset_index(drop=True)
    # 与 TSDataSource.getStockInfoFreq 返回的表结构一致（时间正序、RangeIndex、datetime 列）
    d = pd.DataFrame({'ts_code': code, 'trade_time': m['trade_time'].astype(str).values,
                      'close': m['close'].values, 'open': m['open'].values, 'high': m['high'].values,
                      'low': m['low'].values, 'vol': m['vol'].astype(float).values,
                      'amount': (m['vol'] * m['close']).values})
    d['trade_date'] = d['trade_time'].map(lambda x: x.replace('-', '')[0:8])
    d['datetime'] = d.index
    return d


def same(x, y):
    """严格相等：类型也要一样（numpy 标量与 Python 数不算相同）。"""
    if type(x) is not type(y):
        return False
    if isinstance(x, pd.DataFrame):
        if list(x.columns) != list(y.columns) or type(x.index) is not type(y.index) or not x.index.equals(y.index):
            return False
        for c in x.columns:
            a, b = x[c].to_numpy(), y[c].to_numpy()
            if a.dtype != b.dtype:
                return False
            if a.dtype.kind == 'f':
                if not np.array_equal(a, b, equal_nan=True):
                    return False
            elif a.tolist() != b.tolist():
                return False
        return True
    if isinstance(x, (list, tuple)):
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
    if isinstance(x, dict):
        return list(x) == list(y) and all(same(x[k], y[k]) for k in x)
    if isinstance(x, float) and x != x:
        return y != y
    return x == y


def run(mod, code, dft):
    DB_WRITES.clear()
    out = io.StringIO()
    res = []
    with contextlib.redirect_stdout(out):
        t0 = time.time()
        fx = mod.make_fenxing(code=code, date='20261012', dft=dft, freq='1min')
        t1 = time.time()
        lines = []
        for level in range(4):
            try:
                r = mod.buy_sell(code=code, date='20261012', dft=fx.copy(), freq='1min', level=level, lines=lines)
            except Exception as e:  # 线段太少时原版也会抛异常，异常类型一并比较
                res.append(('异常', type(e).__name__))
                break
            if r is None:
                res.append(None)
                break
            lines = r[1]
            res.append(tuple(r) + (O.df1, list(O.od_list)))
        t2 = time.time()
    return dict(fx=fx, res=res, db=list(DB_WRITES), stdout=out.getvalue(), t_fx=t1 - t0, t_bs=t2 - t1)


def check_engine(codes, n_last):
    ok_all = True
    for code in codes:
        dft = load(code, n_last)
        a = run(O, code, dft)
        b = run(F, code, dft)
        checks = [('make_fenxing', same(a['fx'], b['fx'])),
                  ('各级别结果', same(a['res'], b['res'])),
                  ('写库参数', same(a['db'], b['db'])),
                  ('控制台输出', a['stdout'] == b['stdout'])]
        ok = all(c for _, c in checks)
        ok_all &= ok
        lv = [len(r[1]) if isinstance(r, tuple) and not isinstance(r[0], str) else r for r in a['res']]
        print('%s  %d 根 -> 去包含后 %d 根，各级线段数 %s' % (code, len(dft), len(a['fx']), lv))
        print('    原版   make_fenxing %6.2fs  buy_sell %6.2fs' % (a['t_fx'], a['t_bs']))
        print('    加速版 make_fenxing %6.2fs  buy_sell %6.2fs' % (b['t_fx'], b['t_bs']))
        print('    ' + '  '.join('%s:%s' % (n, '一致' if c else '不一致') for n, c in checks))
    print('全部一致' if ok_all else '有不一致，请把上面的输出发给我')
    return ok_all


def run_chart(code, date='20261012', target='30min'):
    """新版 ESChartService4 整条流程（取数换成读本地文件），打印各段耗时。"""
    import ESChartService4 as M
    M.get_stock_info_freq = lambda tsds, c, s, e, freq, page=1: load(c, end_date=e)
    from pyecharts.globals import CurrentConfig
    from jinja2 import Environment, FileSystemLoader
    CurrentConfig.GLOBAL_ENV = Environment(loader=FileSystemLoader(os.path.join(ROOT, 'templates')))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        t0 = time.time()
        chart = M.ESChartService4(code=code, date=date, freq='1min', current='0', current_count='-1', target=target)
        t1 = time.time()
        g = chart.draw_chart(chart.data)
        t2 = time.time()
        html = g.render_embed()
        t3 = time.time()
    print('%s target=%s  %d 根K线：计算 %.2fs  画图 %.2fs  生成页面 %.2fs  合计 %.2fs（不含 tushare 取数），页面 %.1f MB'
          % (code, target, len(chart.data['times']), t1 - t0, t2 - t1, t3 - t2, t3 - t0, len(html.encode('utf-8')) / 1e6))


def check_fetch(code, page, date=None):
    """连 tushare：page>12 分段取数的结果是否正确（见文件开头说明）。"""
    import re
    import datetime
    import es_chart_fast as E
    from ts_data_source import TSDataSource
    tsds = TSDataSource()
    date = date or time.strftime('%Y%m%d')
    start = tsds.getStartByEdate2(date, 250 * 2 * 2)          # 与 ESChartService4 的 default_count 相同
    E.TS_CACHE_SECONDS = 0
    cols = ['trade_time', 'open', 'close', 'high', 'low', 'vol']
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        t0 = time.time()
        big = E.get_stock_info_freq(tsds, code, start, date, '1min', page)
        t1 = time.time()
        ref = tsds.getStockInfoFreq(code, start, date, '1min', page=12)
    seams = re.findall(r'下一段从 (\d{8}) 整天往前取', out.getvalue())
    tt = big['trade_time'].astype(str).values
    print('%s page=%d：取到 %d 根（%s ~ %s），分 %d 段，用时 %.1fs' % (code, page, len(big), tt[0], tt[-1], len(seams) + 1, t1 - t0))
    tail = big.tail(len(ref)).reset_index(drop=True)
    ok1 = tail[cols].equals(ref[cols].reset_index(drop=True))
    ok2 = bool((tt[1:] > tt[:-1]).all())
    ok3 = list(big['datetime']) == list(range(len(big)))
    print('    最新 %d 根与原版 page=12 完全一致：%s；时间严格递增无重复：%s；datetime 从 0 连续编号：%s'
          % (len(ref), '是' if ok1 else '否', '是' if ok2 else '否', '是' if ok3 else '否'))
    ok_all = ok1 and ok2 and ok3
    for d in seams:                                            # 接缝那天，以及它后面一个交易日
        nxt = (datetime.datetime.strptime(d, '%Y%m%d') + datetime.timedelta(days=12)).strftime('%Y%m%d')
        with contextlib.redirect_stdout(io.StringIO()):
            one = tsds.getStockInfoFreq(code, d, nxt, '1min', page=1)
        days = sorted(set(one['trade_date'].astype(str)))[:2]
        for day in days:
            a = one[one['trade_date'].astype(str) == day]
            a = a[a['trade_time'].astype(str) >= tt[0]][cols].reset_index(drop=True)   # 结果最早那根之前的不算
            b = big[big['trade_date'].astype(str) == day][cols].reset_index(drop=True)
            same = a.equals(b)
            ok_all &= same
            print('    接缝 %s：%s 这天分段结果 %d 根，单独取 %d 根，一致：%s' % (d, day, len(b), len(a), '是' if same else '否'))
    print('分段取数正确' if ok_all else '分段取数有问题，请把上面的输出发给我')
    return ok_all


def check_qfq(code, also_page=0, date=None):
    """连 tushare：分钟线前复权与 tushare SDK 的 pro_bar(adj='qfq') 逐根对比（见文件开头说明）。"""
    import tushare as ts
    import es_chart_fast as E
    from ts_data_source import TSDataSource
    tsds = TSDataSource()
    date = date or time.strftime('%Y%m%d')
    start = tsds.getStartByEdate2(date, 250 * 2 ** 7)         # 与 ESChartService4 现在的 default_count 相同
    E.TS_CACHE_SECONDS = 0
    E.TS_MINUTE_ADJ = 'qfq'
    px = ['open', 'high', 'low', 'close']
    yes = lambda ok: '是' if ok else '否'
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        t0 = time.time()
        q = E.get_stock_info_freq(tsds, code, start, date, '1min', 12)          # 新：前复权
        t1 = time.time()
        raw = tsds.getStockInfoFreq(code, start, date, '1min', page=12)        # 原来：不复权
        ref = []
        for p in range(12):                                                    # tushare 官方：pro_bar(adj='qfq')
            d = ts.pro_bar(ts_code=code, adj='qfq', start_date=start, end_date=date, freq='1min',
                           offset=p * 8000, limit=8000)
            if d is None or len(d) == 0:
                break
            ref.append(d)
        fcts = tsds.pro.adj_factor(ts_code=code, start_date=start, end_date=date)
        big = E.get_stock_info_freq(tsds, code, start, date, '1min', also_page) if also_page else None
    notes = [l for l in out.getvalue().splitlines() if l.startswith('分钟线前复权') or 'es_chart_fast' in l]
    print('%s end_date=%s：%d 根（%s ~ %s），取数+前复权用时 %.1fs' % (
        code, date, len(q), q['trade_time'].iloc[0], q['trade_time'].iloc[-1], t1 - t0))
    for l in notes:
        print('    ' + l)
    keep = [c for c in raw.columns if c not in px + ['pre_close', 'change', 'pct_chg']]
    ok1 = list(q.columns) == list(raw.columns) and q[keep].equals(raw[keep])
    print('    时间、成交量、成交额等其它列与不复权的数据完全相同：%s' % yes(ok1))
    ref = pd.concat(ref, ignore_index=True)[::-1].reset_index(drop=True) if ref else pd.DataFrame()
    a = q.tail(len(ref)).reset_index(drop=True)
    ok_t = len(ref) > 0 and list(a['trade_time'].astype(str)) == list(ref['trade_time'].astype(str))
    n_bad = sum(int((a[c].to_numpy() != ref[c].to_numpy()).sum()) for c in px) if ok_t else -1
    ok2 = ok_t and n_bad == 0
    print("    与 tushare 官方 pro_bar(adj='qfq') 逐根对比 %d 根：时间一致 %s，开高低收完全一致 %s%s" % (
        len(ref), yes(ok_t), yes(ok2), '' if ok2 or n_bad < 0 else '（%d 格不同）' % n_bad))
    f = fcts[['trade_date', 'adj_factor']].astype({'trade_date': str}).sort_values('trade_date')
    ex_days = f.loc[f['adj_factor'].diff().fillna(0) != 0, 'trade_date'].tolist()   # 因子和前一天不同 = 除权除息日
    days = q['trade_date'].astype(str).to_numpy()
    shown = 0
    for d in ex_days:
        hit = np.flatnonzero(days == d)
        if len(hit) == 0 or hit[0] == 0:
            continue
        i = int(hit[0])                                                        # 除权日第一根，和前一根比
        r0, r1, a0, a1 = raw['close'].iloc[i - 1], raw['open'].iloc[i], q['close'].iloc[i - 1], q['open'].iloc[i]
        print('    除权除息日 %s：不复权 前一根收 %.2f → 开 %.2f（%+.2f%%）；前复权 %.2f → %.2f（%+.2f%%）' % (
            d, r0, r1, (r1 / r0 - 1) * 100, a0, a1, (a1 / a0 - 1) * 100))
        shown += 1
    if shown == 0:
        print('    这段时间里没有除权除息日（复权前后价格一样），换一只分过红的股票看得更清楚，比如 600036.SH')
    ok_all = ok1 and ok2
    if big is not None:
        b = big.tail(len(q)).reset_index(drop=True)
        ok3 = list(b['trade_time']) == list(q['trade_time']) and \
            all(np.array_equal(b[c].to_numpy(), q[c].to_numpy()) for c in px)
        print('    page=%d：取到 %d 根，最新 %d 根的开高低收与 page=12 完全一致（各段用同一个复权基准）：%s' % (
            also_page, len(big), len(q), yes(ok3)))
        ok_all &= ok3
    print('前复权正确' if ok_all else '前复权有问题，请把上面的输出发给我')
    return ok_all


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--qfq' in sys.argv:
        check_qfq(args[0] if args else '600036.SH', int(args[1]) if len(args) > 1 else 0,
                  args[2] if len(args) > 2 else None)
        return
    if '--fetch' in sys.argv:
        code = args[0] if args else '001317.SZ'
        page = int(args[1]) if len(args) > 1 else 20
        check_fetch(code, page, args[2] if len(args) > 2 else None)
        return
    codes = args or ['001317.SZ']
    if '--chart' in sys.argv:
        for code in codes:
            run_chart(code)
        return
    check_engine(codes, 0 if '--full' in sys.argv else 30000)


if __name__ == '__main__':
    main()
