# -*- coding: utf-8 -*-
"""
本地回放服务：在页面里直接输入股票代码，服务现取数据、现算，返回这只股票的算法回放页面。

    python examples/replay_server.py                        # http://127.0.0.1:8765/ ，自动打开浏览器
    python examples/replay_server.py --port 9000 --no-browser

只用标准库（http.server），不用另装 Flask；只监听本机（127.0.0.1），别的机器访问不到。
页面和静态回放页是同一个模板，顶部多一个查询栏：
    · 代码（600036、600036.SH、sh600036 都行；下拉框里是本地数据有的股票）、名称、数据源（本地 / tushare）、
      Step 1–4 的周期、Step 5（中枢）的周期、Step 9（级别递归）生成与否（要多算十几秒）、
      Step 10（回测）重放哪个程式（也要多算十几秒）；
    · "更多设置"：各页的窗口（序号、负数或日期，写法同 build_replay.py）、旧笔 / 新笔、取数范围、重新取数。
提交后服务计算，返回新的页面，停在原来那个标签页。

接口：
    GET /                       回放页面。参数：code name source freq piv_freq ml_freqs bt start end seg_start seg_end
                                piv_start piv_end ml_start ml_end mode data_from data_to refresh（都可以不给）
    GET /api/replay?code=...    同样的参数，返回回放数据（JSON，与页面里嵌入的 DATA 相同）
    GET /api/codes              本地数据里有的股票、tushare 是否可用

同样的参数算过一次就缓存起来（最多 16 份）。本地数据不过期；tushare 的结果 10 分钟后过期；勾选"重新取数"立即重算。
"""
import html
import json
import re
import sys
import threading
import time
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, Optional
from urllib.parse import parse_qs, urlencode, urlparse

from ..data import has_tushare_config
from .player import render_page, template_html
from .bt_player import make_strategy
from .replay import BT_OTHERS, DEFAULTS, FREQS, data_source, make_player, ml_freq_list, normalize_code

FIELDS = ('code', 'name', 'source', 'freq', 'piv_freq', 'start', 'end', 'seg_start', 'seg_end', 'piv_start',
          'piv_end', 'mode', 'data_from', 'data_to', 'ml_freqs', 'ml_start', 'ml_end', 'bt')
ADVANCED = ('start', 'end', 'seg_start', 'seg_end', 'piv_start', 'piv_end', 'data_from', 'data_to', 'ml_start', 'ml_end')
ML_DEFAULT = ','.join(DEFAULTS['ml_freqs'])
SOURCES = {'local': '本地数据', 'long': '本地长数据（2019 年起，前复权）', 'tushare': 'tushare 现取'}
TITLE = '缠论算法回放'


class ReplayService:
    """按请求参数生成回放页面和数据（带缓存）。sources 可以注入数据源（测试用），默认按需创建。"""

    def __init__(self, sources: Optional[Dict[str, object]] = None, cache_size: int = 16, ttl: float = 600.0):
        self._sources = dict(sources or {})
        self._cache = OrderedDict()          # key -> (算好的时刻, 数据, ReplayInfo, 用时)
        self._lock = threading.Lock()
        self.cache_size = cache_size
        self.ttl = ttl

    # ------------------------------------------------------------------ 数据源
    def source(self, name: str):
        if name not in SOURCES:
            raise ValueError('数据源只能是 local、long 或 tushare')
        if name not in self._sources:
            self._sources[name] = data_source(name)
        return self._sources[name]

    def local_codes(self) -> list:
        try:
            src = self.source('local')
            return list(src.available_codes()) if hasattr(src, 'available_codes') else []
        except Exception:
            return []

    def tushare_available(self) -> bool:
        return 'tushare' in self._sources or has_tushare_config()

    # ------------------------------------------------------------------ 参数
    def params(self, query: dict) -> dict:
        """查询参数（parse_qs 的结果或普通 dict）→ 规整后的参数；不合法时抛 ValueError。"""
        def get(k):
            v = query.get(k, '')
            if isinstance(v, (list, tuple)):
                v = v[0] if v else ''
            return str(v).strip()
        p = {k: get(k) for k in FIELDS}
        p['code'] = normalize_code(p['code']) or DEFAULTS['code']
        p['source'] = p['source'] or 'local'
        p['freq'] = p['freq'] or DEFAULTS['freq']
        if 'piv_freq' not in query:                       # 没给用默认；给了空值表示不生成 Step 5
            p['piv_freq'] = DEFAULTS['piv_freq']
        if 'ml_freqs' not in query:                       # 同上：空值表示不生成 Step 9
            p['ml_freqs'] = ML_DEFAULT
        if 'bt' not in query:                             # 同上：空值表示不生成 Step 10
            p['bt'] = DEFAULTS['bt']
        p['mode'] = p['mode'] or 'old'
        p['refresh'] = get('refresh') not in ('', '0')
        if p['source'] not in SOURCES:
            raise ValueError('数据源只能是 local、long 或 tushare')
        if p['freq'] not in FREQS or (p['piv_freq'] and p['piv_freq'] not in FREQS):
            raise ValueError('周期只能是 %s' % ' '.join(FREQS))
        if p['ml_freqs']:
            ml_freq_list(p['ml_freqs'])                   # 不合法时抛 ValueError
        if p['bt']:
            make_strategy(p['bt'])                        # 不合法时抛 ValueError
        if p['mode'] not in ('old', 'new'):
            raise ValueError('笔的标准只能是 old（旧笔）或 new（新笔）')
        if not re.fullmatch(r'[0-9A-Z.]{2,16}', p['code']):
            raise ValueError('看不懂的股票代码 %r' % p['code'])
        return p

    # ------------------------------------------------------------------ 计算（带缓存）
    def compute(self, p: dict):
        """返回 (回放数据, ReplayInfo, 用时秒数, 是否来自缓存)。"""
        key = tuple(p[k] for k in FIELDS)
        now = time.time()
        with self._lock:
            hit = self._cache.get(key)
            if hit is not None and not p.get('refresh'):
                at, data, info, secs = hit
                if p['source'] in ('local', 'long') or now - at < self.ttl:
                    self._cache.move_to_end(key)
                    return data, info, secs, True
        t0 = time.time()
        player, info = make_player(p['code'], p['freq'], p['start'] or None, p['end'] or None, p['name'] or None,
                                   self.source(p['source']), p['mode'], p['seg_start'] or None, p['seg_end'] or None,
                                   p['piv_freq'], p['piv_start'] or None, p['piv_end'] or None,
                                   p['data_from'] or None, p['data_to'] or None, p['ml_freqs'],
                                   p['ml_start'] or None, p['ml_end'] or None, bt=p['bt'])
        data = player.build_data()
        secs = time.time() - t0
        with self._lock:
            self._cache[key] = (time.time(), data, info, secs)
            self._cache.move_to_end(key)
            while len(self._cache) > self.cache_size:
                self._cache.popitem(last=False)
        return data, info, secs, False

    def data(self, query: dict) -> dict:
        return self.compute(self.params(query))[0]

    # ------------------------------------------------------------------ 页面
    def page(self, query: dict) -> str:
        """回放页面（出错时返回带错误说明的查询页，HTTP 状态仍是 200）。"""
        try:
            p = self.params(query)
        except ValueError as e:
            return self.error_page(dict(query_values(query), code=normalize_code(query_values(query).get('code'))),
                                   str(e))
        try:
            data, info, secs, cached = self.compute(p)
        except Exception as e:                              # 取数失败、窗口不对……都在页面上说明
            return self.error_page(p, _error_text(e, p))
        status = '%s%s · %s · Step 1–4 %s · Step 5 %s · Step 9 %s · Step 10 %s · %s' % (
            info.code, (' ' + info.name) if info.name else '', SOURCES[p['source']], info.freq,
            info.piv_freq or '不生成', ('从 %s 线段递归' % p['ml_freqs'].split(',')[0]) if info.ml_window else '不生成',
            info.bt or '不生成', ('取自缓存（当初计算 %.1f 秒）' if cached else '计算 %.1f 秒') % secs)
        controls = self.controls(p, info=info.lines, status=status)
        return render_page(data, '%s · %s' % (TITLE, info.code), True, controls)

    def error_page(self, p: dict, message: str) -> str:
        style = _template_head()
        controls = self.controls(p, error=message)
        return ('<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                + style.replace('__TITLE__', TITLE) + '</head>\n<body>\n<div class="wrap">' + controls
                + '<header><p class="eyebrow">chanlun_oop · 代码可视化</p><h1>' + TITLE + '</h1></header>'
                '<section class="card"><h2>没有生成</h2><p class="note">原因见上面的红字。本地数据只有 clfree/cl_testdata'
                ' 里的股票（代码框的下拉列表里能选到的）；其它股票把数据源换成 tushare。窗口可以写原始K线序号、'
                '负数（从最后一根往前数）或日期。</p></section>'
                '</div>\n</body>\n</html>\n')

    def controls(self, p: dict, info=(), status: str = '', error: str = '') -> str:
        """页面顶部的查询栏（表单 + 计算中的遮罩 + 提交时保留当前标签页的脚本）。"""
        e = lambda s: html.escape(str(s or ''), quote=True)      # noqa: E731
        ts_ok = self.tushare_available()

        def options(values, current, labels=None, disabled=()):
            out = []
            for v in values:
                lab = (labels or {}).get(v, v)
                out.append('<option value="%s"%s%s>%s</option>' % (
                    e(v), ' selected' if v == current else '', ' disabled' if v in disabled else '', e(lab)))
            return ''.join(out)

        src_labels = dict(SOURCES)
        if not ts_ok:
            src_labels['tushare'] = 'tushare（未找到配置）'
        piv_vals = list(FREQS) + ['']
        piv_labels = {'': '不生成'}
        ml_vals = [ML_DEFAULT, '5min,30min,D', '']
        if p.get('ml_freqs') and p.get('ml_freqs') not in ml_vals:
            ml_vals.insert(0, p.get('ml_freqs'))
        ml_labels = {'': '不生成', ML_DEFAULT: '1 分钟线段递归', '5min,30min,D': '5 分钟线段递归'}
        bt_vals = list(dict.fromkeys([DEFAULTS['bt']] + list(BT_OTHERS) + ['L25@30分钟'])) + ['']   # L25：专题 2
        if p.get('bt') and p.get('bt') not in bt_vals:
            bt_vals.insert(0, p.get('bt'))
        adv_open = any(p.get(k) for k in ADVANCED) or p.get('mode') == 'new'
        codes = ''.join('<option value="%s">' % e(c) for c in self.local_codes())

        def pair(label, a, b, ph_a, ph_b):
            return ('<label>%s<span class="pair"><input name="%s" value="%s" placeholder="%s"> – '
                    '<input name="%s" value="%s" placeholder="%s"></span></label>' % (
                        label, a, e(p.get(a)), ph_a, b, e(p.get(b)), ph_b))

        info_html = ('<p class="q-info">%s</p>' % '<br>'.join(e(x) for x in info)) if info else ''
        status_html = '<p class="q-status">%s</p>' % e(status) if status else ''
        error_html = '<p class="q-err">没有生成：%s</p>' % e(error) if error else ''
        return (
            '<form class="query" id="query" method="get" action="/" autocomplete="off">'
            '<div class="q-row">'
            '<label>代码<input name="code" value="%s" list="q-codes" placeholder="如 600036 或 600036.SH" required></label>'
            '<label>名称<input name="name" value="%s" placeholder="可不填" class="q-name"></label>'
            '<label>数据源<select name="source">%s</select></label>'
            '<label>Step 1–4 周期<select name="freq">%s</select></label>'
            '<label>Step 5 中枢周期<select name="piv_freq">%s</select></label>'
            '<label>Step 9 递归<select name="ml_freqs">%s</select></label>'
            '<label>Step 10 程式<select name="bt">%s</select></label>'
            '<button type="submit">生成</button>'
            '</div>'
            '<details class="q-more"%s><summary>更多设置：窗口、笔、取数范围</summary><div class="q-grid">%s%s%s%s%s'
            '<label>笔<select name="mode">%s</select></label>'
            '<label class="chk"><input type="checkbox" name="refresh" value="1"> 重新取数（不用缓存）</label>'
            '</div><p class="q-hint">窗口可以写原始K线序号、负数（从最后一根往前数，-1 是最后一根）或日期（2026-09-01）；'
            '不填时取最近的一段：Step 1–3 171 根，Step 4 1051 根，Step 5 全部，Step 9 全部 1 分钟K线；'
            'Step 10 用全部 1 分钟数据回测；Step 6–8、11 与 Step 5 同一份数据。'
            '取数范围不填时用数据源的默认范围。</p>'
            '</details>%s%s%s'
            '<datalist id="q-codes">%s</datalist>'
            '</form>'
            '<div class="busy" id="busy" hidden><div><b>正在计算……</b>'
            '<span>取数、逐根处理K线、记下每一步；生成 Step 9、Step 10 时要把 1 分钟数据逐根跑几遍，二三十秒；'
            'tushare 取数会久一些</span></div></div>'
            '<script>(function () {'
            "var f = document.getElementById('query'), busy = document.getElementById('busy');"
            "f.elements.code.addEventListener('input', function () { f.elements.name.value = ''; });"  # 换了代码，名称作废
            "f.addEventListener('submit', function (ev) {"
            ' ev.preventDefault();'
            ' var q = new URLSearchParams();'
            " new FormData(f).forEach(function (v, k) { v = String(v).trim(); if (v !== '' || k === 'piv_freq' || k === 'ml_freqs' || k === 'bt') q.set(k, v); });"
            " var tab = (typeof S !== 'undefined' && S.tab) ? S.tab : location.hash.slice(1);"
            " busy.querySelector('b').textContent = '正在计算 ' + f.elements.code.value.trim() + ' ……';"
            ' busy.hidden = false;'
            " location.href = '/?' + q.toString() + (tab ? '#' + tab : '');"
            '});'
            "window.addEventListener('pageshow', function () { busy.hidden = true; });"
            '})();</script>'
        ) % (e(p.get('code')), e(p.get('name')),
             options(list(SOURCES), p.get('source'), src_labels, () if ts_ok else ('tushare',)),
             options(FREQS, p.get('freq')), options(piv_vals, p.get('piv_freq'), piv_labels),
             options(ml_vals, p.get('ml_freqs'), ml_labels),
             options(bt_vals, p.get('bt'), {'': '不生成'}),
             ' open' if adv_open or error else '',
             pair('Step 1–3 窗口', 'start', 'end', '起：序号 / -170 / 日期', '止'),
             pair('Step 4 窗口', 'seg_start', 'seg_end', '起', '止'),
             pair('Step 5 窗口', 'piv_start', 'piv_end', '起', '止'),
             pair('Step 9 窗口', 'ml_start', 'ml_end', '起（1 分钟K线）', '止'),
             pair('取数范围', 'data_from', 'data_to', 'YYYY-MM-DD', 'YYYY-MM-DD'),
             options(['old', 'new'], p.get('mode') or 'old', {'old': '旧笔', 'new': '新笔'}),
             status_html, error_html, info_html, codes)


def query_values(query: dict) -> dict:
    return {k: (v[0] if isinstance(v, (list, tuple)) and v else v) for k, v in query.items()}


def _error_text(e: Exception, p: dict) -> str:
    msg = str(e) or e.__class__.__name__
    if isinstance(e, FileNotFoundError) and p.get('source') in ('local', 'long'):
        msg += '。可以把数据源换成 tushare 现取'
    elif p.get('source') == 'tushare' and not isinstance(e, ValueError):
        msg = 'tushare 取数失败（%s: %s）。看看 clfree/ts_data_source.py 能不能单独取到这只股票' % (
            e.__class__.__name__, msg)
    return msg


def _template_head() -> str:
    """模板里 <div class="wrap"> 之前的部分（title、字体、样式），出错页面借用。"""
    t = template_html()
    return t[:t.index('<div class="wrap">')]


# ============================================================================ HTTP
class _Handler(BaseHTTPRequestHandler):
    service = None                       # type: ReplayService
    quiet = False                        # True：不打印每个请求
    server_version = 'chanlun-replay/1.0'

    def do_GET(self):
        t0 = time.time()
        url = urlparse(self.path)
        q = parse_qs(url.query, keep_blank_values=True)
        code = 200
        try:
            if url.path in ('/', '/index.html'):
                self._send(200, self.service.page(q), 'text/html; charset=utf-8')
            elif url.path == '/api/replay':
                try:
                    body = json.dumps(self.service.data(q), ensure_ascii=False, separators=(',', ':'))
                except Exception as e:
                    code = 400
                    body = json.dumps({'error': _error_text(e, query_values(q))}, ensure_ascii=False)
                self._send(code, body, 'application/json; charset=utf-8')
            elif url.path == '/api/codes':
                body = json.dumps({'local': self.service.local_codes(), 'tushare': self.service.tushare_available()},
                                  ensure_ascii=False)
                self._send(200, body, 'application/json; charset=utf-8')
            elif url.path == '/favicon.ico':
                self._send(204, '', 'text/plain')
                return
            else:
                code = 404
                self._send(404, '没有这个地址：%s' % url.path, 'text/plain; charset=utf-8')
        except (BrokenPipeError, ConnectionResetError):
            return
        if self.quiet:
            return
        sys.stdout.write('%s  %s  %d  %.1f 秒\n' % (time.strftime('%H:%M:%S'), self.path, code, time.time() - t0))
        sys.stdout.flush()

    def _send(self, code: int, body: str, ctype: str) -> None:
        raw = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        if raw:
            self.wfile.write(raw)

    def log_message(self, fmt, *args):  # 每个请求自己打印一行，不要 http.server 默认的日志
        pass


def make_server(host: str = '127.0.0.1', port: int = 8765, service: Optional[ReplayService] = None,
                quiet: bool = False):
    """创建（不启动）HTTP 服务；port=0 时由系统分配端口（测试用）；quiet 不打印每个请求。"""
    handler = type('ReplayHandler', (_Handler,), {'service': service or ReplayService(), 'quiet': quiet})
    return ThreadingHTTPServer((host, port), handler)


def serve(host: str = '127.0.0.1', port: int = 8765, open_browser: bool = True,
          service: Optional[ReplayService] = None, code: str = '') -> None:
    """启动服务，阻塞到 Ctrl+C。code：打开浏览器时直接显示这只股票。"""
    from .echarts_server import guard_output
    guard_output()                       # 控制台、管道断了也不让 print 弄坏取数（见 echarts_server._QuietOutput）
    httpd = make_server(host, port, service)
    shown = '127.0.0.1' if host in ('', '0.0.0.0') else host
    url = 'http://%s:%d/' % (shown, httpd.server_address[1])
    if code:
        url += '?' + urlencode({'code': code})
    print('回放服务已启动：%s' % url)
    print('在页面顶部输入股票代码，点"生成"。按 Ctrl+C 退出。')
    if open_browser:
        threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n已退出')
    finally:
        httpd.server_close()
