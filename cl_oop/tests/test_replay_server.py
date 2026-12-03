# -*- coding: utf-8 -*-
"""
本地回放服务（chanlun_oop/viz/server.py）与回放数据准备（chanlun_oop/viz/replay.py）的测试。

    · 股票代码的规整（600036 → 600036.SH）；窗口参数的三种写法（序号、负数、日期）与默认窗口；
    · make_player：任何数据源都能生成回放数据（含 Step 9 多级别联立、Step 10 回测，都可以不生成）；默认股票用文档里的窗口；
    · Step 11（同级别分解）的回放数据：按顺序还原后与分解器一致；
    · ReplayService：页面里有查询栏和数据、同样的参数取缓存、"重新取数"重算、出错时返回带说明的查询页；
    · HTTP：在系统分配的端口上启动，取页面、回放数据（JSON）、代码列表，错误码。

用随机游走的假数据源，不依赖本地数据和 tushare。
"""
import json
import threading
import urllib.error
import urllib.request

import pandas as pd

from _helpers import random_raws, run_module
from chanlun_oop.viz.replay import WINDOW, SEG_WINDOW, bar_index, make_player, normalize_code, resolve_window
from chanlun_oop.viz.server import ReplayService, make_server


def _minutes(n):
    """n 根 1 分钟K线的时刻（交易日 09:31–11:30、13:01–15:00）。"""
    out, d = [], pd.Timestamp('2025-01-02')
    while len(out) < n:
        if d.weekday() < 5:
            out.extend(d + pd.Timedelta(hours=9, minutes=30 + k) for k in range(1, 121))
            out.extend(d + pd.Timedelta(hours=13, minutes=k) for k in range(1, 121))
        d += pd.Timedelta(days=1)
    return out[:n]


class FakeSource:
    """随机游走的K线：任何代码、任何周期都有数据（同一代码同一周期每次相同）；000404.SZ 模拟"本地没有"。
    1 分钟线按交易时间排时刻（Step 9 要按时间合成 5、30 分钟K线），其它周期每根相隔 30 分钟。"""

    def __init__(self, n=3000):
        self.n, self.calls = n, 0

    def available_codes(self):
        return ['000001.SZ', '600000.SH']

    def get_bars(self, code, freq='30min', start=None, end=None):
        self.calls += 1
        if code == '000404.SZ':
            raise FileNotFoundError('本地没有 %s 的数据' % code)
        rs = random_raws(self.n, sum(map(ord, code + freq)))
        times = _minutes(self.n) if freq == '1min' else pd.date_range('2025-01-02 09:30', periods=self.n, freq='30min')
        return pd.DataFrame({'time': times,
                             'open': [r.open for r in rs], 'high': [r.high for r in rs], 'low': [r.low for r in rs],
                             'close': [r.close for r in rs], 'volume': 0.0})


class Bar:
    def __init__(self, t):
        self.time = t


# ============================================================================ 代码与窗口
def test_normalize_code():
    cases = {'600036': '600036.SH', 'sh600036': '600036.SH', 'SH.600036': '600036.SH', '600036.sh': '600036.SH',
             '000001': '000001.SZ', 'sz000001': '000001.SZ', '300750': '300750.SZ', '688981': '688981.SH',
             ' 510300 ': '510300.SH', '159915': '159915.SZ', '430047': '430047.BJ', '835174': '835174.BJ',
             '920001': '920001.BJ', '000001.SZ': '000001.SZ', 'aapl': 'AAPL', '': ''}
    for raw, want in cases.items():
        assert normalize_code(raw) == want, (raw, normalize_code(raw))


def test_window_specs():
    """窗口参数：序号；负数从最后一根往前数；日期——起点取这天及以后第一根，终点取这天及以前最后一根（包含这一天）。"""
    times = [t for d in pd.date_range('2025-01-02', periods=10, freq='B')
             for t in pd.date_range(d + pd.Timedelta(hours=10), periods=8, freq='30min')]
    bars = [Bar(t) for t in times]                       # 10 个交易日，每天 8 根
    n = len(bars)
    assert bar_index('5', bars) == 5 and bar_index(5, bars) == 5 and bar_index('-1', bars) == n - 1
    assert bar_index(None, bars) is None and bar_index('  ', bars) is None
    assert bar_index('2025-01-03', bars) == 8 and bar_index('20250103', bars) == 8          # 第二天的第一根
    assert bar_index('2025-01-03', bars, end=True) == 15                                    # 第二天的最后一根
    assert bar_index('2025-01-03 11:00', bars) == 10 and bar_index('2025-01-03 11:00', bars, end=True) == 10
    assert bar_index('2030-01-01', bars) == n - 1 and bar_index('2020-01-01', bars) == 0 and bar_index(999, bars) == n - 1
    try:
        bar_index('明天', bars)
        assert False, '应当报错'
    except ValueError as e:
        assert '看不懂' in str(e)
    assert resolve_window(bars, None, None, 20) == (n - 20, n - 1)
    assert resolve_window(bars, None, None, 20, (3, 9)) == (3, 9)
    assert resolve_window(bars, '10', None, 20) == (10, 29) and resolve_window(bars, None, '-11', 20) == (50, 69)
    assert resolve_window(bars, '2025-01-03', '2025-01-06', 20) == (8, 23)


def test_make_player_any_source():
    """任何数据源都能生成回放数据；非默认股票取最近的一段；Step 5、Step 9、Step 10 可以不生成；Step 9 的窗口可以自己给。"""
    src = FakeSource()
    player, info = make_player('000001', '30min', source=src, piv_freq='5min')
    n = src.n
    assert info.code == '000001.SZ' and info.window == (n - WINDOW, n - 1) and info.seg_window == (n - SEG_WINDOW, n - 1)
    assert info.piv_window == (0, n - 1) and not info.doc and len(info.lines) == 6
    assert info.lines[4] == 'Step 10 ：不生成（1min 的K线太少）' and info.bt == ''
    assert info.lines[5].startswith('Step 11 ：')
    data = player.build_data()
    assert data['meta']['symbol'] == '000001.SZ' and data['seg'] and data['piv'] and data['events']
    rc = data['rc']                                            # Step 9：级别递归（2026-11-01 起）
    assert rc and rc['steps'] and info.ml_window == (rc['meta']['start'], rc['meta']['end'])
    assert info.ml_top in ('1分钟', '5分钟', '30分钟', '日线') and data['ml'] is None
    assert info.lines[3].startswith('Step 9  ：只在 1min K线上画线段') and rc['meta']['levels'][:3] == ['1分钟', '5分钟', '30分钟']
    p2, i2 = make_player('600000', '30min', start='-100', source=src, piv_freq='', seg_end='0', ml_freqs='')
    d2 = p2.build_data()
    assert i2.window == (n - 100, n - 1) and i2.seg_window is None and d2['seg'] is None and d2['piv'] is None
    assert d2['rc'] is None and i2.ml_window is None and i2.lines[3] == 'Step 9  ：不生成'
    assert d2['bt'] is None and i2.lines[4] == 'Step 10 ：不生成（没有联立的周期）'
    assert d2['sl'] is None and i2.lines[5] == 'Step 11 ：不生成'
    p3, i3 = make_player('600000', '30min', source=src, piv_freq='', ml_start='-1000')
    assert i3.ml_window == (n - 1000, n - 1) and p3.build_data()['rc']['meta']['start'] == n - 1000
    big = FakeSource(12000)                                   # 够长：Step 10 生成（随机游走上 1 分钟的三买）
    p4, i4 = make_player('000001', '30min', source=big, piv_freq='', ml_freqs='1min,5min', ml_start='-600', bt='B3@1min')
    d4 = p4.build_data()['bt']
    assert i4.bt == 'B3@1min' and d4['meta']['strategy'] == 'B3@1min' and d4['steps'] and i4.lines[4].startswith(
        'Step 10 ：B3@1min，')
    p5, i5 = make_player('000001', '30min', source=big, piv_freq='', ml_freqs='1min,5min', ml_start='-600', bt='')
    assert p5.build_data()['bt'] is None and i5.lines[4] == 'Step 10 ：不生成'
    for bad, words in ((dict(freq='2min'), '周期只能是'), (dict(piv_freq='7min'), '周期只能是'),
                       (dict(ml_freqs='1min'), '至少要两个周期'), (dict(ml_freqs='2min,5min'), '周期只能是')):
        try:
            make_player('000001', source=src, **bad)
            assert False, bad
        except ValueError as e:
            assert words in str(e), (bad, e)


def test_step11_replay_data():
    """Step 11（同级别分解）的回放数据：每一步只记尾部的变化，按顺序还原后，已结束的段与分解器的结果一致；推翻的一步
    带着原来的结束点，继续的那段结束得更晚或还在进行；打开时停的那一步有效；页面里有这一页。"""
    p, info = make_player('000001', '30min', source=FakeSource(8000), piv_freq='5min', ml_freqs='', bt='')
    d = p.build_data()['sl']
    S, m = d['steps'], d['meta']
    assert S and m['labels']['watch'] == '不创新高' and 0 <= m['start'] < len(S)
    assert info.lines[5].startswith('Step 11 ：5min 同级别分解') and '%d 步' % len(S) in info.lines[5]
    ul, sg, at, seen = [], [], -1, set()
    for st in S:
        assert st['i'] >= at and st['s11'] and st['a11'] in ('end', 'over', 'removed', 'open', 'confirm')
        at = st['i']
        seen.add(st['a11'])
        k, tail = st['ul']
        ul = ul[:k] + tail
        k, tail = st['sg']
        sg = sg[:k] + tail
        assert [r[0] for r in ul] == list(range(len(ul)))                   # 段的序号就是位置
        assert all(r[3] >= 0 for r in ul[:-1])                               # 只有最后一段可以进行中
        for r in ul:
            assert r[2] <= (r[3] if r[3] >= 0 else len(sg) - 1) < len(sg) and r[8] in 'udr' and r[10] in 'oec'
            assert (r[9] == '') == (r[3] < 0)                                 # 结束了才有原因
        if st['a11'] == 'over':
            f = ul[st['f11']]
            assert st['o11'] and (f[3] < 0 or f[3] > st['o11'][0])
        if st['cmp'] is not None:
            assert len(st['cmp']) == 13 and st['cmp'][8] in (0, 1, 2)
    assert {'end', 'over', 'open'} <= seen
    done = [u for u in p.an5.same_level_tracker.units if u.spec.end is not None]
    assert [(r[0], r[2], r[3], r[9]) for r in ul if r[3] >= 0] == [
        (u.index, u.first, u.spec.end, u.reason.value) for u in done]
    assert m['units'] == len(done) and sum(m['reasons'].values()) == len(done)
    html = p.render()
    assert 'id="tab-step11"' in html and 'function render11' in html and '"sl":{' in html


# ============================================================================ 服务
def _service():
    return ReplayService({'local': FakeSource(), 'tushare': FakeSource()})


def test_service_pages_cache_and_errors():
    svc = _service()
    local = svc.source('local')
    page = svc.page({'code': ['000001']})
    assert 'form class="query"' in page and 'value="000001.SZ"' in page and '"piv":{' in page
    assert '缠论算法回放 · 000001.SZ' in page and '计算' in page and 'class="q-err"' not in page
    calls = local.calls
    again = svc.page({'code': ['000001.SZ']})                 # 同样的参数（代码规整后相同）：取缓存
    assert local.calls == calls and '取自缓存' in again
    svc.page({'code': ['000001'], 'refresh': ['1']})        # 重新取数
    assert local.calls > calls
    no5 = svc.page({'code': ['000001'], 'piv_freq': ['']})   # 给了空的 Step 5 周期：不生成
    assert '"piv":null' in no5 and '<option value="" selected>不生成</option>' in no5
    assert '"rc":{' in no5 and 'Step 9 从 1min 线段递归' in no5          # Step 9 默认生成
    no9 = svc.page({'code': ['000001'], 'ml_freqs': ['']})   # 给了空的 Step 9 周期：不生成
    assert '"rc":null' in no9 and 'Step 9 不生成' in no9
    assert 'Step 10 不生成' in no9 and 'name="bt"' in no9 and '"bt":null' in no9   # 数据太短 / 没有联立：不生成
    assert '"piv":{' in svc.page({'code': ['000001']})       # 不给：默认 5 分钟
    for q, words in (({'code': ['000404']}, '本地没有'), ({'code': ['000001'], 'freq': ['2min']}, '周期只能是'),
                     ({'code': ['000001'], 'start': ['abc']}, '看不懂的窗口参数'),
                     ({'code': ['000001'], 'source': ['ftp']}, '数据源只能是'),
                     ({'code': ['000001'], 'bt': ['XX@5min']}, '入场方式只能是'),
                     ({'code': ['000001'], 'bt': ['B3']}, '看不懂的程式名'),
                     ({'code': ['<script>']}, '看不懂的股票代码')):
        err = svc.page(q)
        assert 'class="q-err"' in err and words in err and '没有生成' in err, (q, err[-800:])
    assert 'value="&lt;SCRIPT&gt;"' in svc.page({'code': ['<script>']})      # 用户输入都转义后再放进页面
    assert '本地没有 000404.SZ 的数据。可以把数据源换成 tushare 现取' in svc.page({'code': ['000404']})
    assert svc.tushare_available() and svc.local_codes() == ['000001.SZ', '600000.SH']


def test_http_roundtrip():
    svc = _service()
    httpd = make_server('127.0.0.1', 0, svc, quiet=True)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % httpd.server_address[1]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))       # 不走代理

    def get(path):
        try:
            with opener.open(base + path, timeout=60) as r:
                return r.status, r.headers.get('Content-Type'), r.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get('Content-Type'), e.read().decode('utf-8')
    try:
        code, ctype, body = get('/?code=600000')
        assert code == 200 and ctype.startswith('text/html') and 'value="600000.SH"' in body and 'tab-step5' in body
        code, ctype, body = get('/api/replay?code=600000&freq=30min&piv_freq=')
        data = json.loads(body)
        assert code == 200 and ctype.startswith('application/json') and data['meta']['symbol'] == '600000.SH'
        assert data['piv'] is None and data['seg']['steps']
        code, _, body = get('/api/replay?code=000404')
        assert code == 400 and '本地没有' in json.loads(body)['error']
        code, _, body = get('/api/codes')
        assert code == 200 and json.loads(body) == {'local': ['000001.SZ', '600000.SH'], 'tushare': True}
        assert get('/nothing')[0] == 404 and get('/favicon.ico')[0] == 204
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == '__main__':
    import sys
    sys.exit(0 if run_module(dict(globals())) else 1)
