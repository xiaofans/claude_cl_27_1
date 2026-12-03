# -*- coding: utf-8 -*-
"""
多级别K线图服务（仿 ESChartService4）的测试：chanlun_oop/viz/echarts_model.py、echarts_page.py、echarts_server.py。

    · 页面数据：各层"走势"就是 RecursiveAnalyzer 各级构成中枢的次级别走势（第 0 层线段，往上是下一级的走势类型，
      最后一层是最高一级的走势类型），颜色前五个同 ESChartService4；中枢、买卖点逐项对得上；
    · 紧凑编码：时间、开高低收、成交量解码后与原表相同；
    · MACD：页面的算法（Python 版 macd_series）与 core/macd.py 逐根相同——K线周期每根一组，级别对应周期在组上算；
    · 页面：数据、启动参数嵌得进去（'</' 转义），ECharts 先本地后 CDN；
    · 线段的划分方式（seg：标准模式 / 不并第三元素 / 旧做法 / chan_v3）：各用各的配置、各算各的缓存，meta 里记下；
      不在端点上的段内最高、最低点（标准模式下线段的终点可以不是段内极值）逐个对得上；
    · 服务：server4 的参数（code / date / freq / target / current / ccount）与新增参数的解析和报错；
      本地数据画到 date 当天收盘、前复权以 date 为准；根数上限；自动选数据源；同样的取数参数只算一次，
      切换目标级别不重算；输出管道断了（Windows 上 print 报 [Errno 22]）时 tushare 取数照常，报错页带出错的那一行；
    · HTTP：在系统分配的端口上启动，取页面、数据（JSON）、本地 ECharts，错误码。

用随机游走写成的 1 分钟 CSV（带复权因子），不依赖本地数据和 tushare。浏览器里的画法（JS）另用 Playwright 在
1 分钟真实数据上核对过（见 docs/viz_多级别K线图服务.md 第6节）。
"""
import json
import os
import shutil
import tempfile
import threading
import urllib.error
import urllib.request

import numpy as np
import pandas as pd

from _helpers import random_raws, run_module
from chanlun_oop import ChanConfig
from chanlun_oop.data import LocalCsvSource
from chanlun_oop.data.base import normalize_frame
from chanlun_oop.recursive import RecursiveAnalyzer
from chanlun_oop.viz.echarts_model import (LINE_COLORS, SEGMENT_MODES, build_model, decode_bars, default_zoom,
                                           macd_series, model_from, model_json, segment_mode_of)
from chanlun_oop.viz.echarts_page import ECHARTS_CDN, render_page
from chanlun_oop.viz.echarts_server import ChartError, ChartService, make_server

N = 24000                        # 100 个交易日的 1 分钟线：够递归出 5 分钟级别的中枢
SPLIT_DAY = '2025-03-03'         # 这一天起复权因子从 1.0 变成 1.25（模拟除权）


def _minutes(n, start='2025-01-02'):
    out, d = [], pd.Timestamp(start)
    while len(out) < n:
        if d.weekday() < 5:
            out.extend(d + pd.Timedelta(hours=9, minutes=30 + k) for k in range(1, 121))
            out.extend(d + pd.Timedelta(hours=13, minutes=k) for k in range(1, 121))
        d += pd.Timedelta(days=1)
    return out[:n]


def _frame(code='600001.SH', n=N, start='2025-01-02'):
    rs = random_raws(n, sum(map(ord, code)))
    t = _minutes(n, start)
    return pd.DataFrame({'trade_time': [x.strftime('%Y-%m-%d %H:%M:%S') for x in t],
                         'open': [r.open for r in rs], 'high': [r.high for r in rs], 'low': [r.low for r in rs],
                         'close': [r.close for r in rs], 'vol': [1000.0 + (i % 37) * 100 for i in range(n)],
                         'adj_factor': [1.0 if x < pd.Timestamp(SPLIT_DAY) else 1.25 for x in t]})


class _Data:
    """临时目录里的两份 1 分钟数据：long（600001.SH）和 local（000002.SZ）。"""

    def __init__(self):
        self.root = tempfile.mkdtemp(prefix='cl_echarts_')
        self.long, self.local = os.path.join(self.root, 'long'), os.path.join(self.root, 'local')
        os.makedirs(self.long)
        os.makedirs(self.local)
        _frame('600001.SH').to_csv(os.path.join(self.long, '600001.SH.csv.gz'), index=False)
        _frame('000002.SZ').drop(columns=['adj_factor']).to_csv(os.path.join(self.local, '000002.SZ.csv.gz'), index=False)
        _frame('000003.SZ', 21600, '2025-10-01').drop(columns=['adj_factor']).to_csv(     # 跨年：2025-10 到 2026-02
            os.path.join(self.local, '000003.SZ.csv.gz'), index=False)

    def service(self, **kw):
        svc = ChartService(sources={'long': LocalCsvSource(self.long), 'local': LocalCsvSource(self.local)}, **kw)
        # 测试不碰真的 tushare：clfree 里有 ts_data_source.py 时，本地没有的代码也只报 404，不去联网取数
        svc.tushare_available = lambda: 'tushare' in svc._sources
        return svc

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


_DATA = None
_RA = None


def data():
    global _DATA
    if _DATA is None:
        _DATA = _Data()
    return _DATA


def analyzed():
    """(df, RecursiveAnalyzer, model)：同一份数据只算一次。"""
    global _RA
    if _RA is None:
        df = LocalCsvSource(data().long).get_bars('600001.SH', '1min')
        ra = RecursiveAnalyzer.from_dataframe(df, depth=3, symbol='600001.SH')
        _RA = (df, ra, model_from(ra, df, code='600001.SH'))
    return _RA


# ============================================================================ 页面数据
def test_lines_are_the_moves_of_each_level():
    """lines[0] 是线段（构成 1 分钟中枢），lines[k] 是第 k 级构成中枢的次级别走势（下一级的走势类型），
    最后一层是最高一级自己的走势类型；颜色前五个同 ESChartService4。"""
    df, ra, m = analyzed()
    F = list(ra.freqs)
    assert [ln['name'] for ln in m['lines']] == ['线段', '1分钟走势', '5分钟走势', '30分钟走势']
    assert [ln['of'] for ln in m['lines']] == F + ['']
    assert [ln['color'] for ln in m['lines']] == list(LINE_COLORS[:4])
    assert LINE_COLORS[:5] == ('#880015', '#3F48CC', '#FFF200', '#085820', '#FB740E')
    seg = ra.analyzer.segments
    assert [it[:4] for it in m['lines'][0]['items']] == [[s.start.raw_index, s.start.price, s.end.raw_index, s.end.price]
                                                        for s in seg]
    for k in range(1, len(F)):
        mv = ra[F[k]].segments
        assert len(mv) > 0
        assert [it[:4] for it in m['lines'][k]['items']] == [[x.start.raw_index, x.start.price, x.end.raw_index,
                                                               x.end.price] for x in mv]
    top = ra[F[-1]].trend_types
    assert [it[5] for it in m['lines'][-1]['items']] == [t.kind.sign for t in top]
    states = {it[4] for ln in m['lines'] for it in ln['items']}
    assert states <= {0, 1, 2} and 2 in states
    assert m['lines'][0]['items'][-1][4] in (0, 1)                # 最后一段线段还没确认
    for ln in m['lines'][1:]:                                     # 走势只有每层最后一段是进行中（页面上唯一的虚线）
        assert all(it[4] != 0 for it in ln['items'][:-1])


def test_pivots_and_bsps_per_level():
    df, ra, m = analyzed()
    assert [lv['name'] for lv in m['levels']] == list(ra.freqs)
    assert m['levels'][1]['pivots'], '100 天的随机游走应当有 5 分钟中枢'
    for lv, f in zip(m['levels'], ra.freqs):
        P = ra[f].pivots
        assert len(lv['pivots']) == len(P)
        for row, p in zip(lv['pivots'], P):
            assert row[:6] == [p.start.raw_index, p.end.raw_index, p.zd, p.zg, p.dd, p.gg]
            assert row[8] == p.index and row[9] == p.count and row[7] == int(p.upgraded)
        assert [b[:3] for b in lv['bsps']] == [[b.point_at, b.price, b.kind.value] for b in ra[f].bsps]
    assert m['meta']['reached'] == ra.reached()
    assert set(m['meta']['now']) >= set(ra.reached())


def test_compact_bars_roundtrip():
    """时间（分钟差分）、价格（分，收盘差分，开高低相对收盘）、成交量解码后与原表相同。"""
    df, ra, m = analyzed()
    d = decode_bars(m['bars'])
    assert d['t'] == df['time'].dt.strftime('%Y-%m-%d %H:%M').tolist()
    for k in ('open', 'high', 'low', 'close'):
        assert np.allclose(d[k[0]], df[k].round(2).to_numpy(), atol=1e-9)
    assert (d['v'] == df['volume'].round().astype(int).to_numpy()).all()
    assert np.percentile(np.abs(m['bars']['c'][1:]), 99) < 20   # 收盘逐根差分：小整数（除权那一根除外）
    s = model_json(m)
    assert len(s) < 75 * len(df), '紧凑编码：每根不到 75 字节'


def test_macd_matches_core_macd():
    """页面的 MACD 算法（macd_series，与 JS 相同）与 core/macd.py 逐根一致：K线周期每根一组；级别对应周期在组上算，
    组内各根取该组走完时的值。"""
    df, ra, m = analyzed()
    c = decode_bars(m['bars'])['c']
    mc = ra.analyzer.macd
    d, e, h = macd_series(c)
    assert np.abs(d - np.array(mc.dif)).max() < 1e-9 and np.abs(h - np.array(mc.hist)).max() < 1e-9
    assert m['levels'][0]['groups'] is None
    for k in range(1, len(ra.freqs)):
        mm = ra[ra.freqs[k]].macd
        assert m['levels'][k]['groups'] is not None and m['levels'][k]['period'] == mm.period
        d, e, h = macd_series(c, m['levels'][k]['groups'])
        g = np.array(mm.group)
        assert np.abs(d - np.array(mm.gdif)[g]).max() < 1e-9
        assert np.abs(e - np.array(mm.gdea)[g]).max() < 1e-9
        assert np.abs(h - np.array(mm.ghist)[g]).max() < 1e-9


def test_default_zoom():
    """默认视窗从目标级别倒数第二个中枢开始（往前留 4%）。"""
    df, ra, m = analyzed()
    n = len(df)
    P = m['levels'][0]['pivots']
    x0 = P[-2][0]
    z = default_zoom(m, 0)
    assert abs(z - 100.0 * (x0 - 0.04 * (n - x0)) / n) < 0.11 and 0 <= z < 100
    lv2 = dict(m, levels=[dict(m['levels'][0], pivots=[])])
    assert default_zoom(lv2, 0) <= 100.0 * m['lines'][0]['items'][-2][0] / n


def test_render_page():
    df, ra, m = analyzed()
    html = render_page(m, state={'target': '5min'}, params={'code': '600001.SH'}, codes=['600001.SH'], server=True,
                       echarts_local='static/echarts.min.js')
    assert html.startswith('<!doctype html>') and '<title>600001.SH 多级别K线图</title>' in html
    s = html.index('const MODEL = ') + len('const MODEL = ')
    got = json.loads(html[s:html.index(';\nconst BOOT')].replace('<\\/', '</'))
    assert got['meta']['code'] == '600001.SH' and got['bars']['t0'] == m['bars']['t0']
    boot = json.loads(html[html.index('const BOOT = ') + 13:html.index(';\n', html.index('const BOOT = '))])
    assert boot == {'server': True, 'params': {'code': '600001.SH'}, 'codes': ['600001.SH'], 'state': {'target': '5min'}}
    assert html.index('src="static/echarts.min.js"') < html.index(ECHARTS_CDN[0])     # 本地优先，取不到再 CDN
    body = render_page(dict(m, meta=dict(m['meta'], name='</script>x')), full=False)
    assert not body.startswith('<!doctype') and '</script>x' not in body.split('const MODEL = ')[1].split('\n')[0]


# ============================================================================ 服务
def test_params_like_server4():
    p = ChartService.params({'code': ['600036'], 'date': ['2026-10-30'], 'target': ['D']})
    assert p['data'] == {'code': '600036.SH', 'date': '20261030', 'freq': '1min', 'src': 'auto', 'bars': '192000',
                         'depth': '4', 'bi': 'old', 'seg': 'std', 'start': 'ext', 'current': '0', 'ccount': '-1'}
    assert p['view'] == {'target': 'D'}
    p = ChartService.params({'code': 'sz000423', 'strokes': '1', 'labels': '0', 'macd': 'level', 'bars': 'all',
                             'seg': 'old', 'marks': '0'})
    assert p['data']['code'] == '000423.SZ' and p['data']['bars'] == 'all' and p['data']['seg'] == 'old'
    assert p['view'] == {'target': '30min', 'strokes': True, 'labels': False, 'macd': 'level', 'marks': False}
    for q, word in (({'freq': '2min'}, '周期'), ({'date': '2026'}, 'YYYYMMDD'), ({'bars': 'x'}, '根数'),
                    ({'depth': '9'}, '级别数'), ({'bi': 'x'}, '笔'), ({'seg': 'x'}, '线段'), ({'start': 'x'}, '划分起点')):
        try:
            ChartService.params(q)
            raise AssertionError('应当报错：%r' % q)
        except ChartError as e:
            assert word in str(e) and e.status == 400


def test_local_date_and_qfq_by_date():
    """本地数据画到 date 当天收盘；前复权以 date 为准（date 在除权之前时价格不缩放），与 es_chart_fast 的 qfq 相同。"""
    D = data()
    svc = D.service()
    raw = _frame('600001.SH')
    _, meta, _ = svc.model({'code': '600001.SH', 'date': '20250228'})
    assert meta['last'] == '2025-02-28 15:00' and meta['src'] == 'long'
    df, _, _ = svc.load_bars(dict(svc.params({'code': '600001.SH', 'date': '20250228'})['data'], src='long'))
    first = raw.iloc[0]
    assert df['close'].iloc[0] == round(first['close'], 2)            # 除权之前的 date：复权因子 / 最后因子 = 1
    df2, _, _ = svc.load_bars(dict(svc.params({'code': '600001.SH'})['data'], src='long'))
    assert df2['close'].iloc[0] == round(first['close'] * 1.0 / 1.25, 2)  # 到最后：除权前的价格按 1/1.25 缩放
    assert str(df2['time'].iloc[-1]) == raw['trade_time'].iloc[-1]


def test_bars_limit_and_auto_source():
    D = data()
    svc = D.service()
    _, meta, _ = svc.model({'code': '600001.SH', 'bars': '5000'})
    assert meta['bars'] == 5000 and meta['last'] == _frame('600001.SH')['trade_time'].iloc[-1][:16]
    assert svc.resolve_source('600001.SH', 'auto') == 'long'
    assert svc.resolve_source('000002.SZ', 'auto') == 'local'
    svc._sources['tushare'] = None                                 # 假装有 tushare
    assert svc.resolve_source('300999.SZ', 'auto') == 'tushare'
    del svc._sources['tushare']
    try:
        svc.load_bars(dict(svc.params({'code': '000002.SZ'})['data'], src='long'))
        raise AssertionError('long 里没有 000002.SZ')
    except ChartError as e:
        assert e.status == 404 and '没有' in str(e)


class _PrintingTushare:
    """像 clfree 的 ts_data_source / es_chart_fast 那样边取数边打印的 tushare 数据源（不联网）。"""

    def __init__(self, fail=None):
        self.fail = fail

    def get_bars(self, code, freq, start=None, end=None):
        print('LAST DATE:', end)                                   # TSDataSource.getStockInfoFreq 的打印
        if self.fail is not None:
            raise self.fail
        return normalize_frame(_frame(code, 4000))


class _BrokenPipeOut:
    """接在已经断了的管道上的 stdout：Windows 上写进去报 OSError: [Errno 22] Invalid argument。"""

    def write(self, s):
        raise OSError(22, 'Invalid argument')

    def flush(self):
        raise OSError(22, 'Invalid argument')


def test_tushare_with_broken_output():
    """服务被别的程序在后台启动、输出管道断了以后，Windows 上任何 print 都报 [Errno 22] Invalid argument：本地数据画图时
    页面发出去之前不打印，照常；tushare 取数一路在打印，原来就失败了（"tushare 取数失败：[Errno 22] Invalid argument"）。
    serve() 启动时 guard_output()：写不进去就丢掉，取数照常。报错页上带异常的类型和出错的那一行。"""
    import sys
    from chanlun_oop.viz import echarts_server as es
    svc = data().service()
    svc._sources['tushare'] = _PrintingTushare()
    p = dict(svc.params({'code': '300999.SZ', 'src': 'tushare', 'bars': '4000'})['data'])
    old = sys.stdout, sys.stderr
    try:
        sys.stdout = sys.stderr = _BrokenPipeOut()
        try:
            svc.load_bars(p)
            raise AssertionError('没有保护时应当失败')
        except ChartError as e:
            assert e.status == 502 and '[Errno 22] Invalid argument' in str(e) and 'OSError' in str(e)
            assert 'test_echarts_service.py' in str(e) and 'get_bars' in str(e)   # 出错的文件、函数
        es.guard_output()
        df, notes, src = svc.load_bars(p)
        assert src == 'tushare' and len(df) == 4000
        print('写不进去也不报错')
        es.guard_output()                                          # 重复调用不再套一层
        assert not isinstance(sys.stdout.stream, es._QuietOutput)
    finally:
        sys.stdout, sys.stderr = old
    svc._sources['tushare'] = _PrintingTushare(fail=RuntimeError('取复权因子失败'))
    try:
        svc.load_bars(p)
        raise AssertionError('取数出错应当报 502')
    except ChartError as e:
        assert e.status == 502 and str(e).startswith('tushare 取数失败：RuntimeError: 取复权因子失败（')


def test_start_date():
    """给开始日期（start=YYYYMMDD，2026-12-01）：从那天的最高点或最低点开始划分，换结束日期起点是同一根K线、同一个价格；
    取数从开始日期前 60 个交易日起，根数（bars）不再截；开始日期写错、在结束日期之后、在数据之后都报 400。
    不给开始日期照旧用显著高低点（ext）。"""
    svc = data().service()
    raw = normalize_frame(_frame('000003.SZ', 21600, '2025-10-01').drop(columns=['adj_factor']))
    p = svc.params({'code': '000003.SZ', 'start': '2025-11-03', 'bars': '5000'})['data']
    assert p['start'] == '20251103'
    df, _, _ = svc.load_bars(dict(p, src='local'))
    assert len(df) == len(raw) and df['time'].iloc[0] == raw['time'].iloc[0]       # 前面不到 60 个交易日：整个留下
    df, _, _ = svc.load_bars(dict(p, start='20260202', src='local'))
    days = raw['time'].dt.normalize()
    kept = df['time'].dt.normalize()
    assert kept[kept < '2026-02-02'].nunique() == 60 and len(days.unique()) > 61     # 前面留 60 个交易日
    assert df['time'].iloc[0] == raw['time'][days == kept.iloc[0]].iloc[0]          # 从那天的第一根起
    assert df['time'].iloc[-1] == raw['time'].iloc[-1]
    a = int((raw['time'] >= '2025-11-03').to_numpy().argmax())
    starts = []
    for date in ('20260112', '20260205', '20260227'):
        _, meta, _ = svc.model({'code': '000003.SZ', 'date': date, 'start': '20251103', 'bars': '5000'})
        assert meta['start_mode'] == 'date' and a <= meta['start'][0] < a + 240        # 那一天里
        assert any('开始日期 2025-11-03 那天的' in n for n in meta['notes'])
        starts.append(meta['start'][:3])
    assert starts[0] == starts[1] == starts[2]                                      # 换结束日期：同一根、同一个价格
    for q, word in (({'start': '2025-13-40'}, '开始日期'), ({'start': '20260301', 'date': '20260210'}, '之后')):
        try:
            svc.params(q)
            raise AssertionError('应当报错：%r' % q)
        except ChartError as e:
            assert word in str(e) and e.status == 400
    try:
        svc.model({'code': '000003.SZ', 'start': '20261231'})
        raise AssertionError('开始日期在数据之后应当报错')
    except ChartError as e:
        assert '最后一天' in str(e)
    _, meta, _ = svc.model({'code': '000003.SZ', 'bars': '5000'})                  # 不给：照旧
    assert meta['start_mode'] in ('ext', 'first')


def test_cache_same_data_once():
    """同样的取数参数只算一次；只换目标级别、MACD 这些显示设置不重算；换根数重算。"""
    svc = data().service()
    q = {'code': '000002.SZ', 'bars': '8000'}
    a = svc.model(q)
    b = svc.model(dict(q, target='5min', macd='level'))
    assert svc.computed == 1 and a[0] is b[0]
    svc.model(dict(q, bars='9000'))
    assert svc.computed == 2
    c = svc.model(dict(q, seg='old'))                               # 换线段的划分方式：重算，各有各的缓存
    assert svc.computed == 3 and c[1]['segment_mode'] == 'old' and a[1]['segment_mode'] == 'std'
    assert svc.model(dict(q, seg='old', marks='0'))[0] is c[0] and svc.model(q)[0] is a[0] and svc.computed == 3


def test_http():
    D = data()
    js = os.path.join(D.root, 'echarts.min.js')
    with open(js, 'w') as fh:
        fh.write('window.echarts = {};')
    svc = D.service(echarts_file=js)
    httpd = make_server('127.0.0.1', 0, svc, quiet=True)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None

    opener = urllib.request.build_opener(NoRedirect)

    def get(path):
        try:
            with opener.open('http://127.0.0.1:%d%s' % (port, path), timeout=120) as r:
                return r.status, r.headers.get('Content-Type', ''), r.read().decode('utf-8'), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get('Content-Type', ''), e.read().decode('utf-8'), e.headers

    try:
        code, ctype, body, _ = get('/cl?code=000002&date=20250228&freq=1min&target=5min&current=0')
        assert code == 200 and ctype.startswith('text/html') and 'const MODEL = ' in body
        assert '"target":"5min"' in body and 'src="static/echarts.min.js"' in body
        code, ctype, body, _ = get('/api/model?code=000002.SZ&date=20250228')
        m = json.loads(body)
        assert code == 200 and ctype.startswith('application/json') and m['meta']['code'] == '000002.SZ'
        assert svc.computed == 1                                    # 和上面的页面同一份数据
        code, _, body, _ = get('/cl?code=000404')
        assert code == 404 and '没有' in body and '<form' in body
        code, _, body, _ = get('/api/model?code=000002&freq=2min')
        assert code == 400 and '周期' in json.loads(body)['error']
        code, _, body, _ = get('/api/model?code=000002.SZ&date=20250228&seg=old')
        assert code == 200 and json.loads(body)['meta']['segment_label'] == '旧做法' and svc.computed == 2
        code, _, body, _ = get('/cl?code=000002&seg=nope')
        assert code == 400 and '线段' in body
        code, _, _, h = get('/?code=000002')
        assert code == 302 and h.get('Location') == '/cl?code=000002'
        code, ctype, body, _ = get('/static/echarts.min.js')
        assert code == 200 and body == 'window.echarts = {};'
        assert get('/nothing')[0] == 404 and get('/favicon.ico')[0] == 204
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_segment_modes():
    """seg：线段的划分方式。默认是标准模式（按原文 L79、L81 的例题）；每种方式对应一份配置，画出来的线段就是那份配置下
    RecursiveAnalyzer 的线段；meta 里记下方式、段数、终点 / 起点不是段内极值的段数。"""
    assert list(SEGMENT_MODES) == ['std', 'std0', 'old', 'v3']
    assert segment_mode_of(ChanConfig()) == 'std'
    df = LocalCsvSource(data().local).get_bars('000002.SZ', '1min').iloc[:12000]
    got = {}
    for mode, (label, fields) in SEGMENT_MODES.items():
        cfg = ChanConfig(**fields)
        assert segment_mode_of(cfg) == mode
        m = build_model(df, code='000002.SZ', depth=2, segment_mode=mode)
        ra = RecursiveAnalyzer.from_dataframe(df, depth=2, config=cfg, symbol='000002.SZ')
        segs = ra.analyzer.segments
        assert [it[:4] for it in m['lines'][0]['items']] == [[g.start.raw_index, g.start.price, g.end.raw_index, g.end.price]
                                                            for g in segs]
        assert (m['meta']['segment_mode'], m['meta']['segment_label']) == (mode, label)
        assert m['meta']['segments'] == [len(segs), sum(not g.end_is_extreme for g in segs),
                                         sum(not g.start_is_extreme for g in segs)]
        got[mode] = m
    # 不给 segment_mode 就按配置；默认配置就是标准模式
    assert build_model(df, code='000002.SZ', depth=2)['lines'][0] == got['std']['lines'][0]
    assert build_model(df, depth=2, config=ChanConfig(segment_standard=False))['meta']['segment_mode'] == 'old'
    assert got['std']['lines'][0]['items'] != got['old']['lines'][0]['items']        # 新旧做法的划分确实不同
    assert got['v3']['meta']['segments'][1:] == [0, 0] and got['v3']['lines'][0]['marks'] == []   # chan_v3：端点都是极值
    try:
        build_model(df, segment_mode='x')
        raise AssertionError('应当报错')
    except ValueError as e:
        assert '线段' in str(e)


def test_segment_marks_are_the_extremes_off_the_endpoints():
    """标准模式下线段的终点可以不是段内的最高（最低）点（新的一段出生时合并成第一笔的那几笔里有更极端的价格，L79 上图），
    出生后起点被越过的线段起点也不是（L78 第16段）。这些点记在 lines[0]['marks']：[x, 价格, 1 最高 / -1 最低,
    0 终点一侧 / 1 起点一侧]，页面上画成小菱形。"""
    df, ra, m = analyzed()
    segs = ra.analyzer.segments
    marks = m['lines'][0]['marks']
    want = []
    for g in segs:
        up = g.end.price > g.start.price
        if not g.end_is_extreme:
            pt = g.high_point if up else g.low_point
            want.append([pt.raw_index, pt.price, 1 if up else -1, 0])
        if not g.start_is_extreme:
            pt = g.low_point if up else g.high_point
            want.append([pt.raw_index, pt.price, -1 if up else 1, 1])
    assert marks == want and len(marks) == sum(m['meta']['segments'][1:]) and any(k[3] == 0 for k in marks)
    bars = decode_bars(m['bars'])
    for x, price, side, at_start in marks:
        g = next(s for s in segs if s.start.raw_index < x < s.end.raw_index)          # 在线段内部，不在端点上
        assert price == (g.high if side > 0 else g.low)
        assert price == (bars['h'][x] if side > 0 else bars['l'][x])                  # 就是那根K线的最高（最低）价
        assert (price > max(g.start.price, g.end.price)) if side > 0 else (price < min(g.start.price, g.end.price))
    assert all('marks' not in ln for ln in m['lines'][1:])                           # 只有线段这一层有
    html = render_page(m, state={'marks': False})
    assert 'id="f-seg"' in html and 'id="v-marks"' in html and '"marks":false' in html


def test_build_model_new_strokes():
    """bi=new 用新笔（2007-09-18 博文），meta 里记下。"""
    df = LocalCsvSource(data().local).get_bars('000002.SZ', '1min').iloc[:6000]
    m = build_model(df, code='000002.SZ', depth=2, stroke_mode='new')
    assert m['meta']['stroke_mode'] == 'new' and m['meta']['bars'] == 6000 and len(m['levels']) == 2
    assert m['strokes'] and len(m['lines']) == 3


def teardown_module():
    if _DATA is not None:
        _DATA.close()


if __name__ == '__main__':
    import sys
    try:
        ok = run_module(dict(globals()))
    finally:
        teardown_module()
    sys.exit(0 if ok else 1)
