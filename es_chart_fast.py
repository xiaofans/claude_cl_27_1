# -*- coding: utf-8 -*-
"""
ESChartService4 用到的加速件和 tushare 取数工具（YQQJT2026_8 也在用）：

1. FastGrid：pyecharts Grid 的子类，用法完全一样，图表配置（option）的内容不变，只是
   - 第一次 add 时不再 deepcopy 9.6 万行的大数组（之后不会再被修改，直接共用同一份）；
   - 输出紧凑 JSON。原版 dump_options 用 indent=4，每个数字单独占一行（1 分钟 9.6 万根时页面 180MB+），
     而且 indent 模式下 simplejson 只能走纯 Python 编码；这里大数组整体交给 simplejson 的 C 编码器；
   - share_js_array()：同一个列表对象在配置里出现多次时（4 个 K 线系列用的都是 data["datas"]），
     改为引用页面里已经定义、内容完全相同的 JS 变量（barData），页面里只保留一份数据。
   浏览器拿到的 option 对象与原版逐值相同。

2. get_stock_info_freq：与 TSDataSource.getStockInfoFreq(code, start, end, freq, page=N) 返回同样的数据，全程单线程：
   - 所有 tushare 请求都通过 tsds.getStockInfoFreq 发出，一页一页按顺序取，本模块不开任何线程；
   - page <= 12：直接调用 getStockInfoFreq，与原来完全一样；
   - 分钟线 page > 12：tushare 同一个查询最多只能往回翻 10 万行（12 页 × 8000 = 9.6 万），超过 12 页时
     分段调用 getStockInfoFreq——每段最多 12 页，取完把这一段最早那天（可能只取到半天）去掉，下一段的
     end_date 设成那天的后一天，从那天整天开始继续往前取；最后按时间拼起来，截取最新的 page × 8000 根。
     结果就是没有 10 万行限制时应该拿到的那 page × 8000 根。只有 getStockInfoFreq 还是核对过的那一版
     （源码 SHA1 一致）才这样分段；你改过它（比如换成通达信）就把 page 原样交给改过的版本；
   - 同一进程内短时间缓存（TS_CACHE_SECONDS），同一只股票同一天切换 target 查看时不必重新下载
     （tushare 分钟线 end_date 当天不含，end_date 不晚于今天时都是已收盘的数据，不会变；
     end_date 在今天之后不缓存；current=1 的当日实时数据本来就在这之后另取，不走缓存）。

3. 分钟线前复权（TS_MINUTE_ADJ = 'qfq'）：getStockInfoFreq 取到的分钟线是不复权的，取完之后按 tushare 官方的
   复权算法换成前复权价，和 tushare SDK 自己的 pro_bar(adj='qfq') 算出来的一样（见 _qfq_minutes）：
       前复权价 = 未复权价 × 当日复权因子 / 最新复权因子，最新复权因子取 end_date 那天的（复权以 end_date 向前计算）
   复权因子用 adj_factor 接口一次取齐（多一个请求，仍是单线程）；page > 12 分段取的也是拼好之后统一复权，
   所有 K 线用同一个基准。成交量、成交额不变。TS_MINUTE_ADJ = None 就和以前一样不复权。

4. tushare 请求保护（TS_GUARD，见文件末尾）：import 本模块的进程（ESChartService4、YQQJT2026_8 的多进程筛选等），
   所有 tushare 请求在本机排队限频（合计每分钟不超过 TS_MAX_CALLS_PER_MIN 次），碰到“频率超限”就等一会儿再取，
   并修掉多进程同时读写 tushare token 文件（~/tk.csv）读到空文件的问题。不开线程。
"""
import datetime
import hashlib
import inspect
import os
import re
import tempfile
import threading
import time
from collections import OrderedDict

import numpy as np
import pandas as pd
import pyecharts
import simplejson
from pyecharts import options as opts
from pyecharts.charts import Grid
from pyecharts.charts.base import default as _pye_default
from pyecharts.commons import utils as _pye_utils
from pyecharts.render.engine import RenderEngine

# ---------------------------------------------------------------- 可调参数
TS_PAGE_SIZE = 8000       # tushare 每页行数（与 getStockInfoFreq 相同）
TS_WINDOW_PAGES = 12      # 同一个查询最多翻到第 10 万行，一段最多取 12 页（9.6 万行），超过就分段
TS_CACHE_SECONDS = 600    # 历史 K 线在进程内缓存的秒数；0 = 不缓存
TS_CACHE_MAX_ITEMS = 8    # 最多缓存几份
TS_CACHE_MAX_ROWS = 400000  # 缓存总行数上限（9.6 万行 1 分钟线约占 25MB 内存）
TS_MINUTE_ADJ = 'qfq'     # 分钟线复权方式：'qfq' 前复权；None 不复权（和以前一样）
TS_GUARD = True           # tushare 请求保护（多进程合计限频 + 超限等待重取 + token 文件读写冲突），见文件末尾
TS_MAX_CALLS_PER_MIN = 450  # 本机所有 import 本模块的进程合计，每分钟最多发几个 tushare 请求（stk_mins 限 500 次/分钟）
TS_LIMIT_WAIT = 60        # 万一还是碰到“每分钟频率超限”：等几秒再取
TS_LIMIT_RETRY = 5        # 超限后最多等几轮，还不行才报错

# FastGrid 的改写是对着 pyecharts 1.9 的 Grid.add / dump_options / render_embed 核对的；
# 其它版本（比如 2.x）FastGrid 自动退回原样的 Grid 行为，结果不受影响，只是不提速。
_FAST_RENDER = pyecharts.__version__.split('.')[:2] == ['1', '9']

_PLACEHOLDER = '--x_x--0_0--'
_BIG = 1000               # 长度超过这个数的 data 数组走快速通道
_SCALAR_TYPES = {str, int, float, bool, type(None), np.float64, np.float32, np.int64, np.int32}
_SEQ_TYPES = (list, tuple)


# ================================================================ FastGrid
def _elem_types(lst):
    """返回 (顶层元素类型集合, 嵌套一层的元素类型集合)；只用 C 层的 map/type，9.6 万行几十毫秒。"""
    top = set(map(type, lst))
    inner = set()
    if list in top or tuple in top:
        upd = inner.update
        for v in lst:
            if type(v) in _SEQ_TYPES:
                upd(map(type, v))
    return top, inner


def _plain_array(lst, _memo):
    """只含标量、或由标量组成的 list/tuple：pyecharts 的 remove_key_with_none_value 对这种数组不做任何改动，
    可以跳过清理直接编码。"""
    key = id(lst)
    if key not in _memo:
        top, inner = _elem_types(lst)
        _memo[key] = (top - {list, tuple}) <= _SCALAR_TYPES and inner <= _SCALAR_TYPES
    return _memo[key]


def _js_literal_same(lst):
    """str(lst)（Python 写法，如 barData）当作 JS 字面量求值后，是否与 JSON 编码的结果逐值相同：
    元素只能是 int / float / numpy.float64（numpy 1.x 下其 repr 与 float 完全相同），或由它们组成的 list，
    且全部是有限数（Python 写法的 nan/inf 不是合法 JS）。"""
    if repr(np.float64(0.5)) != '0.5':      # numpy 2.x 的 repr 是 np.float64(0.5)，不是合法 JS，不共用
        return False
    ok = {int, float, np.float64}
    top, inner = _elem_types(lst)
    if not ((top - {list}) <= ok and inner <= ok):
        return False
    try:
        arr = np.asarray(lst, dtype=np.float64)
    except (ValueError, TypeError):          # 各行长度不一：逐个检查
        vals = [x for v in lst for x in (v if type(v) is list else (v,))]
        arr = np.asarray(vals, dtype=np.float64)
    return bool(np.isfinite(arr).all())


def _dumps(obj):
    return simplejson.dumps(obj, default=_pye_default, ignore_nan=True, separators=(',', ':'))


def _replace_placeholder(s):
    # 与 pyecharts utils.replace_placeholder 相同；字符串里没有占位符时 re.sub 本来就原样返回
    if _PLACEHOLDER not in s:
        return s
    return _pye_utils.replace_placeholder(s)


class FastGrid(Grid):

    def __init__(self, init_opts=opts.InitOpts()):
        super().__init__(init_opts=init_opts)
        self._shared_js = []

    def share_js_array(self, pylist, js_name):
        """配置里凡是"就是 pylist 这个对象"的 data，输出时写成 JS 变量名 js_name。
        调用方保证该变量已用 add_js_funcs("var js_name = {}".format(pylist)) 定义；
        输出前会检查 pylist 只含有限的数字，否则不引用、照常输出。"""
        self._shared_js.append((pylist, js_name))
        return self

    def add(self, chart, grid_opts, *, grid_index=0, is_control_axis_index=False):
        if self.options is not None or not _FAST_RENDER:
            return super().add(chart, grid_opts, grid_index=grid_index,
                               is_control_axis_index=is_control_axis_index)
        # 第一次 add：父类会 copy.deepcopy(chart.options)。先把大数组摘下来，复制完再原样挂回去（两边共用）。
        stash = []
        for key in ('series', 'xAxis', 'yAxis'):
            items = chart.options.get(key)
            if not isinstance(items, list):
                continue
            for pos, item in enumerate(items):
                if isinstance(item, dict) and isinstance(item.get('data'), list) and len(item['data']) >= _BIG:
                    stash.append((key, pos, item['data']))
                    item['data'] = None
        try:
            ret = super().add(chart, grid_opts, grid_index=grid_index, is_control_axis_index=is_control_axis_index)
        finally:
            for key, pos, value in stash:
                chart.options[key][pos]['data'] = value
                if self.options is not None:
                    self.options[key][pos]['data'] = value
        return ret

    def _big_arrays(self):
        """(key, 序号, 数组) —— series / xAxis / yAxis 里长度 >= _BIG 的 data 数组"""
        out = []
        for key in ('series', 'xAxis', 'yAxis'):
            items = self.options.get(key)
            if not isinstance(items, list):
                continue
            for pos, item in enumerate(items):
                data = item.get('data') if isinstance(item, dict) else None
                if isinstance(data, list) and len(data) >= _BIG:
                    out.append((key, pos, data))
        return out

    def dump_options(self):
        if not _FAST_RENDER:
            return super().dump_options()
        memo = {}
        big = [(k, p, d) for k, p, d in self._big_arrays() if _plain_array(d, memo)]
        shared = {}
        for lst, name in self._shared_js:
            if _js_literal_same(lst):
                shared[id(lst)] = name
        # 同一个数组对象出现多次（如 3 个 x 轴共用的时间轴）：定义一次 JS 变量，各处引用
        count = {}
        for _, _, d in big:
            count[id(d)] = count.get(id(d), 0) + 1
        n_var = 0
        for _, _, d in big:
            if count[id(d)] > 1 and id(d) not in shared:
                name = 'es4Shared%d' % n_var
                n_var += 1
                self.js_functions.add('var %s = %s;' % (name, _dumps(d)))
                shared[id(d)] = name

        pieces = {}
        skeleton = dict(self.options)
        for key in ('series', 'xAxis', 'yAxis'):
            if isinstance(skeleton.get(key), list):
                skeleton[key] = list(skeleton[key])
        for key, pos, d in big:
            token = '__es4_big_%d__' % len(pieces)
            pieces[token] = shared[id(d)] if id(d) in shared else _dumps(d)
            item = dict(skeleton[key][pos])
            item['data'] = token
            skeleton[key][pos] = item
        # 骨架（不含大数组）走 pyecharts 原来的清理 + 占位符替换，再把大数组按原位置拼回去
        text = _replace_placeholder(_dumps(_pye_utils.remove_key_with_none_value(skeleton)))
        if not pieces:
            return text
        parts = re.split(r'"(__es4_big_\d+__)"', text)
        for i in range(1, len(parts), 2):
            parts[i] = pieces[parts[i]]
        return ''.join(parts)

    def render_embed(self, template_name="simple_chart.html", env=None, **kwargs):
        # 与 pyecharts 的 render_embed -> RenderEngine.render_chart_to_template 相同，
        # 只是整页没有占位符时跳过那一遍全文正则替换
        if not _FAST_RENDER:
            return super().render_embed(template_name, env, **kwargs)
        self._prepare_render()
        engine = RenderEngine(env)
        tpl = engine.env.get_template(template_name)
        return _replace_placeholder(tpl.render(chart=engine.generate_js_link(self), **kwargs))


# ================================================================ tushare 取数（单线程）
_cache = OrderedDict()
_cache_lock = threading.Lock()   # 只防 Flask 同时处理两个请求时缓存读写冲突；本模块不开任何线程

_BARS_PER_DAY = {'1min': 241, '5min': 48, '15min': 16, '30min': 8, '60min': 4}

# 分段取数和分钟线前复权都是照着下面这一版 TSDataSource.getStockInfoFreq 写的（2026-10-15 的 tushare 分页版，
# 分钟线不复权，源码 SHA1）。你以后改了 getStockInfoFreq（比如换成通达信数据，或者自己加了复权），源码对不上，
# 就不再分段、也不再复权（免得复权两次），page 原样交给改过的版本。
_VERIFIED_FETCH_SHA1 = 'c3f14359ea349bcdf257bc7c942e9805b4f30ace'
_verified_memo = {}


def _fetch_is_verified(tsds):
    fn = getattr(type(tsds), 'getStockInfoFreq', None)
    if fn not in _verified_memo:
        try:
            src = inspect.getsource(fn)
            ok = hashlib.sha1(src.encode('utf-8')).hexdigest() == _VERIFIED_FETCH_SHA1
        except (OSError, TypeError):
            ok = False
        if not ok:
            print('es_chart_fast: TSDataSource.getStockInfoFreq 已改动，分钟线不再做前复权，page 原样交给它，不分段')
        _verified_memo[fn] = ok
    return _verified_memo[fn]


def _cacheable(endDate, adj=None):
    """end_date 当天的分钟线不含在结果里，end_date 不晚于今天时取到的都是已收盘的历史数据，不会再变；
    end_date 在今天之后（可能含当天盘中数据）不缓存。
    前复权时 end_date 是今天、还不到 9:30 也不缓存：当天的复权因子盘前 9:15~9:20 才入库，复权基准可能还会变。"""
    e = str(endDate).replace('-', '')[:8]
    today = time.strftime('%Y%m%d')
    if e > today:
        return False
    if adj and e == today and time.strftime('%H%M') < '0930':
        return False
    return True


def _print_first_last(df):
    # 与 getStockInfoFreq 里的两行打印内容相同（df.values[-1][1] 要把整张表转成二维数组，这里直接取那一格）
    print('LAST DATE:', df.iloc[-1, 1])
    print('FIRST DATE:', df.iloc[0, 1])


def _windowed_fetch(tsds, code, startDate, endDate, freq, page):
    """分钟线 page > 12：分段调用 getStockInfoFreq，取 [startDate, endDate] 内最新的 page × 8000 根，
    返回时间正序、datetime 从 0 编号的表（与 getStockInfoFreq 的返回格式相同）。

    第 1 段就是原来的那次请求（同样的 start/end），只是最多 12 页；一段取满了说明更早还有数据：
    去掉这段最早那天（可能只取到半天），下一段 end_date 设成那天的后一天，那天会在下一段里整天重新取到。
    下一段只保留早于已保留部分第一根的行，所以不管 tushare 把 end_date 当天算不算在内，
    段与段之间都不会重复、也不会缺。各段依次取，一次只有一个请求。
    """
    want = page * TS_PAGE_SIZE
    margin = 2 * _BARS_PER_DAY.get(freq, 241)      # 去掉的半天 + 可能重叠的一天
    parts = []                                      # 新的在前
    kept = 0
    end = endDate
    cut_time = None                                 # 已保留部分最早那根的时间
    n_window = 0
    while kept < want:
        n_window += 1
        pages = TS_WINDOW_PAGES if n_window == 1 else \
            min(TS_WINDOW_PAGES, -(-(want - kept + margin) // TS_PAGE_SIZE))
        w = tsds.getStockInfoFreq(code, startDate, end, freq, page=pages)
        if w is None or len(w) == 0:
            break
        full = len(w) >= pages * TS_PAGE_SIZE       # 这一段取满了：更早可能还有
        if cut_time is not None:
            w = w[w['trade_time'].astype(str) < cut_time]
        if len(w) == 0:
            break
        if not full:
            parts.append(w)
            kept += len(w)
            break
        first_day = str(w['trade_date'].iloc[0])
        rest = w[w['trade_date'].astype(str) != first_day]
        if len(rest) == 0:                          # 一段只有一天（不会发生），防死循环
            parts.append(w)
            kept += len(w)
            break
        parts.append(rest)
        kept += len(rest)
        cut_time = str(rest['trade_time'].iloc[0])
        next_end = (datetime.datetime.strptime(first_day[:8], '%Y%m%d') + datetime.timedelta(days=1)).strftime('%Y%m%d')
        print('tushare 分段取数：第 %d 段 end_date=%s 取到 %d 行%s' % (
            n_window, end, len(w), '，下一段从 %s 整天往前取' % first_day if kept < want else ''))
        if next_end >= str(end).replace('-', '')[:8]:   # 没有往前推进（不会发生），防死循环
            break
        end = next_end
    if not parts:
        return None
    df = pd.concat(parts[::-1], ignore_index=True)
    if len(df) > want:
        df = df.iloc[len(df) - want:]
    df = df.reset_index(drop=True)
    df['datetime'] = df.index
    return df


# ================================================================ 分钟线前复权（tushare 官方算法）
# tushare 复权说明（https://tushare.pro/document/2?doc_id=146）：
#     前复权 = 当日价格 × 当日复权因子 / 最新复权因子；复权以用户设定的 end_date 向前计算
# 下面的做法与 tushare SDK 的 pro_bar(adj='qfq')（tushare/pro/data_pro.py）逐步相同：
#   - 复权因子：adj_factor(ts_code, start_date, end_date)，“最新复权因子”是其中最新那天的，也就是 end_date 当天
#     （当天没有就是它之前最近的交易日）；
#   - 每根 K 线按它所在交易日（trade_date）配当日因子；某天没有因子就用前一个交易日的（pro_bar 倒序 bfill）；
#   - open/close/high/low = 价格 × 当日因子 / 最新因子，再保留两位小数（pro_bar 的 '%.2f'）；vol、amount 不动。
# 和 pro_bar 不同的只有两点：因子只取一次（pro_bar 每翻一页都取一遍），分段取到的数据拼好之后统一复权；
# 保留 trade_date / pre_close / change / pct_chg 几列（pro_bar 复权分钟线会删掉 trade_date、pre_close），
# 并按复权后的收盘价重算 pre_close（上一根收盘）、change、pct_chg，算法同 pro_bar 不复权时。
_ADJ_RETRY = 3                                # adj_factor 请求出错时最多试几次（pro_bar 的 retry_count 也是 3）
_PRICE_COLS = ('open', 'close', 'high', 'low')


def _tushare_format(x):
    return '%.2f' % x                         # pro_bar 的 FORMAT


def _round2(values):
    """与 pro_bar 的 data[col].map(FORMAT).astype(float)（'%.2f' 再转回 float）结果逐位相同，向量化算。
    rint(x*100)/100 和 '%.2f' 只可能在 x*100 的小数部分非常接近 0.5 时舍入方向不同，那几格单独用 '%.2f' 算。"""
    a = np.array(values, dtype=np.float64)
    r = a * 100.0
    out = np.rint(r) / 100.0
    with np.errstate(invalid='ignore'):
        safe = (np.abs(r - np.floor(r) - 0.5) > 1e-6) & (np.abs(a) < 1e6)
    for i in np.flatnonzero(~safe):           # NaN、恰好在 .xx5 附近的、特别大的数
        out[i] = float(_tushare_format(a[i]))
    return out


def _adj_factors(tsds, code, start, end):
    pro = getattr(tsds, 'pro', None)
    if pro is None:
        import tushare as ts
        pro = ts.pro_api()
    err = None
    for i in range(_ADJ_RETRY):
        try:
            return pro.adj_factor(ts_code=code, start_date=start, end_date=end)
        except Exception as e:                # 网络等问题：和 pro_bar 一样重试
            err = e
            print('es_chart_fast: 取 %s 复权因子出错（第 %d 次）：%r' % (code, i + 1, e))
            if i + 1 < _ADJ_RETRY:
                time.sleep(1)
    # 取不到因子就报错，不悄悄画不复权的图（tushare pro_bar 复权失败也是不给数据）
    raise RuntimeError('%s 取复权因子失败（%s ~ %s），分钟线无法前复权：%r' % (code, start, end, err))


def _qfq_minutes(tsds, code, df, endDate):
    """把 getStockInfoFreq 返回的不复权分钟线（时间正序）换成前复权价，原地修改并返回 df。"""
    t0 = time.time()
    if 'trade_date' in df.columns:
        days = df['trade_date'].astype(str).str.slice(0, 8)
    else:
        days = df['trade_time'].astype(str).str.replace('-', '', regex=False).str.slice(0, 8)
    end = str(endDate).replace('-', '')[:8]
    fcts = _adj_factors(tsds, code, days.min(), end)      # 从数据最早那天取到 end_date，一次请求
    if fcts is None or len(fcts) == 0:
        print('es_chart_fast: %s 在 %s ~ %s 没有复权因子（指数、ETF 等没有），分钟线保持不复权' % (code, days.min(), end))
        return df
    f = fcts[['trade_date', 'adj_factor']].dropna()
    f = f.assign(trade_date=f['trade_date'].astype(str)) \
        .sort_values('trade_date', ascending=False, kind='mergesort').drop_duplicates('trade_date')
    base_day = f['trade_date'].iloc[0]
    base = float(f['adj_factor'].iloc[0])                 # 最新复权因子（pro_bar 的 fcts['adj_factor'][0]）
    fac = days.map(pd.Series(f['adj_factor'].astype(float).values, index=f['trade_date'].values))
    n_missing = int(fac.isna().sum())
    fac = fac.ffill().bfill().to_numpy(dtype=np.float64)  # 正序 ffill = pro_bar 倒序 bfill：用前一个交易日的因子
    if np.isnan(fac).any():                               # 一天都对不上（不会发生），宁可不复权也不画出 NaN
        print('es_chart_fast: %s 复权因子和K线日期对不上，分钟线保持不复权' % code)
        return df
    for col in _PRICE_COLS:
        if col in df.columns:
            df[col] = _round2(df[col].to_numpy(dtype=np.float64) * fac / base)
    if 'pre_close' in df.columns or 'change' in df.columns or 'pct_chg' in df.columns:
        close = df['close'].to_numpy(dtype=np.float64)
        pre = np.concatenate(([np.nan], close[:-1]))      # 上一根的收盘价
        if 'pre_close' in df.columns:
            df['pre_close'] = pre
        if 'change' in df.columns:
            df['change'] = close - pre
        if 'pct_chg' in df.columns:
            with np.errstate(divide='ignore', invalid='ignore'):
                df['pct_chg'] = _round2((close - pre) / pre * 100)
    moved = fac != base
    print('分钟线前复权：以 %s 的复权因子 %s 为基准，%d 根K线（%d 个交易日）按因子比例调整%s，用时 %.2fs' % (
        base_day, base, int(moved.sum()), int(days[moved].nunique()),
        '（其中 %d 根当天没有因子，用了相邻交易日的）' % n_missing if n_missing else '', time.time() - t0))
    return df


def _cache_put(key, df):
    with _cache_lock:
        _cache[key] = (time.time(), df)
        _cache.move_to_end(key)
        while len(_cache) > 1 and (len(_cache) > TS_CACHE_MAX_ITEMS or
                                   sum(len(v[1]) for v in _cache.values()) > TS_CACHE_MAX_ROWS):
            _cache.popitem(last=False)


def get_stock_info_freq(tsds, code, startDate, endDate, freq, page=1):
    """等价于 tsds.getStockInfoFreq(code, startDate, endDate, freq, page=page)，分钟线另外换成前复权价（TS_MINUTE_ADJ）；
    单线程；分钟线 page 可以大于 12。"""
    adj = TS_MINUTE_ADJ if 'min' in freq else None      # 日线 getStockInfoFreq 本来就是前复权，不动
    if adj not in (None, 'qfq'):
        raise ValueError("TS_MINUTE_ADJ 只能是 'qfq' 或 None：%r" % (adj,))
    use_cache = TS_CACHE_SECONDS > 0 and _cacheable(endDate, adj)
    key = (code, startDate, endDate, freq, page, adj)
    if use_cache:
        with _cache_lock:
            hit = _cache.get(key)
            if hit is not None and time.time() - hit[0] > TS_CACHE_SECONDS:
                hit = None
            if hit is not None:
                _cache.move_to_end(key)
        if hit is not None:
            print('K线缓存命中:', key)
            _print_first_last(hit[1])
            return hit[1].copy()

    t0 = time.time()
    if page > TS_WINDOW_PAGES and 'min' in freq and _fetch_is_verified(tsds):
        df = _windowed_fetch(tsds, code, startDate, endDate, freq, page)
        if df is None:                  # 一页数据都没有：与原来一样返回空表
            return pd.DataFrame()
        _print_first_last(df)
    else:
        df = tsds.getStockInfoFreq(code, startDate, endDate, freq, page=page)
    if df is None or len(df) == 0:
        return df
    print('取数 %d 行，用时 %.2fs' % (len(df), time.time() - t0))
    if adj == 'qfq' and _fetch_is_verified(tsds):
        df = _qfq_minutes(tsds, code, df, endDate)
    if use_cache:
        _cache_put(key, df)
        return df.copy()                # 缓存里那份不交给调用方，免得被改
    return df


# ================================================================ tushare 请求保护（多进程）
# YQQJT2026_8.filter_stocks_multiprocess 开 9 个进程同时分析，每只股票 page=36 要发 36 次 stk_mins，
# 9 个进程合起来每分钟九百多次，超过 tushare 的 500 次/分钟，于是报“频率超限”，pro_bar 连试 3 次后抛 IOError，
# 这只股票就分析失败了。另外 TSDataSource() 每次都 ts.set_token() 重写 ~/tk.csv，pro_bar 每次又去读它，
# 多个进程同时读写会读到空文件（pandas EmptyDataError: No columns to parse from file），也是整只股票失败。
# 这里在 tushare 发请求的唯一出口 DataApi.query 上加保护，import 本模块时装好，只影响 tushare：
#   1. 限频：本机所有装了保护的进程排队，相邻两个请求至少隔 60/TS_MAX_CALLS_PER_MIN 秒
#      （用临时目录里的一个锁文件协调，进程之间合计不超过 TS_MAX_CALLS_PER_MIN 次/分钟）；
#   2. 万一还是超限（比如别的程序也在用同一个 token）：等 TS_LIMIT_WAIT 秒再发同一个请求，不让它失败；
#   3. token：进程里记一份，读文件时碰到空文件就稍等重读；文件里已经是这个 token 就不再重写。
_LOCK_PATH = os.path.join(tempfile.gettempdir(), 'es_chart_fast_tushare_rate.lock')
_guard = {'installed': False, 'fh': None, 'last': 0.0}


def _rate_file():
    if _guard['fh'] is None:
        try:
            if not os.path.exists(_LOCK_PATH):
                open(_LOCK_PATH, 'ab').close()
            _guard['fh'] = open(_LOCK_PATH, 'r+b')
        except OSError:
            _guard['fh'] = False                  # 临时目录写不了：只在本进程内限频
    return _guard['fh']


def _lock(fh):
    if os.name == 'nt':
        import msvcrt
        while True:
            fh.seek(0)
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError:                       # 别的进程正拿着锁（最多拿 60/TS_MAX_CALLS_PER_MIN 秒）
                time.sleep(0.005)
    else:
        import fcntl
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)


def _unlock(fh):
    if os.name == 'nt':
        import msvcrt
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _throttle():
    """发请求前调用：离本机上一个 tushare 请求不到 60/TS_MAX_CALLS_PER_MIN 秒就等一等。"""
    gap = 60.0 / TS_MAX_CALLS_PER_MIN if TS_MAX_CALLS_PER_MIN else 0.0
    if gap <= 0:
        return
    fh = _rate_file()
    if not fh:
        wait = _guard['last'] + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _guard['last'] = time.time()
        return
    _lock(fh)
    try:
        fh.seek(0)
        try:
            last = float(fh.read(32).decode('ascii').strip() or 0)
        except ValueError:
            last = 0.0
        now = time.time()
        wait = min(last + gap - now, gap)         # 文件里的时间不对（比如改过系统时间）时最多等一个间隔
        if wait > 0:
            time.sleep(wait)
            now = time.time()
        fh.seek(0)
        fh.write(('%20.6f' % now).encode('ascii'))
        fh.flush()
    finally:
        _unlock(fh)


def _is_minute_limit(msg):
    # 抱歉，您访问接口(stk_mins)频率超限(500次/分钟)…… / 抱歉，您每分钟最多访问该接口500次……
    return ('频率超限' in msg or '最多访问' in msg) and '分钟' in msg


def _install_tushare_guard():
    if _guard['installed']:
        return
    try:
        import tushare as ts
        from tushare.pro import client as ts_client
        from tushare.util import upass as ts_upass
        orig_query = ts_client.DataApi.query
        orig_get, orig_set = ts_upass.get_token, ts_upass.set_token
    except Exception:                             # 不是官方 tushare 包（比如离线测试用的替身）：不装
        return
    _guard['installed'] = True
    if getattr(orig_query, '_es_guard', False):  # 已经装过（模块被重新 import）
        return

    def query(self, api_name, fields='', **kwargs):
        for i in range(TS_LIMIT_RETRY + 1):
            _throttle()
            try:
                return orig_query(self, api_name, fields, **kwargs)
            except Exception as e:
                if i < TS_LIMIT_RETRY and _is_minute_limit(str(e)):
                    print('es_chart_fast: tushare %s 每分钟次数超限，%d 秒后重取（第 %d 次）：%s'
                          % (api_name, TS_LIMIT_WAIT, i + 1, e))
                    time.sleep(TS_LIMIT_WAIT)
                    continue
                raise

    token = {}

    def get_token():
        if token.get('t'):
            return token['t']
        for i in range(20):
            try:
                t = orig_get()
                if t:
                    token['t'] = t
                return t
            except Exception:                     # 别的进程正在重写 tk.csv，读到空文件：稍等再读
                if i == 19:
                    raise
                time.sleep(0.05)

    def set_token(t):
        if t and token.get('t') == t:
            return
        try:
            same = orig_get() == t
        except Exception:
            same = False
        if not same:                              # 文件里不是这个 token 才重写
            orig_set(t)
        token['t'] = t

    query._es_guard = get_token._es_guard = set_token._es_guard = True
    ts_client.DataApi.query = query
    ts_upass.get_token = get_token
    ts_upass.set_token = set_token
    ts.get_token = get_token
    ts.set_token = set_token


if TS_GUARD:
    _install_tushare_guard()
