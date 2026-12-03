# -*- coding: utf-8 -*-
"""
多级别K线图服务（仿 clfree 的 server4 + ESChartService4，默认端口 5004）：

    python examples/echarts_server.py                       # http://127.0.0.1:5004/cl?code=600188.SH&target=30min
    http://127.0.0.1:5004/cl?date=20261030&code=600188.SH&freq=1min&target=30min

参数与 server4 相同：code / date / freq / target / current / ccount，另外：
    src      数据：auto（默认：本地长数据有就用，其次本地数据，都没有用 tushare）/ long / local / tushare
    bars     最多几根K线（默认 192000，同 ESChartService4 的 page=24）；all 全部
    depth    递归几级（默认 4：1 分钟、5 分钟、30 分钟、日线；5 再加周线）
    bi       old 旧笔（默认）/ new 新笔
    seg      线段的划分：std 标准模式（默认：按原文 L79、L81 的例题，分型成立线段就结束、新的一段出生就是三笔）/
             std0 标准模式但不并第三元素之后被它包含的元素 / old 2026-11-13 之前的做法（暂定结束、可推翻）/
             v3 chan_v3 的做法（端点始终是段内极值）。换一种划分要重算（各算各的缓存），方便对照
    start    划分从哪里开始（L78 第8段；之前的K线照画、不参与划分，data/start.py）：开始日期 YYYYMMDD——那天的最高点或
             最低点，取此前更久没出现过的那个（2026-12-01：换结束日期起点不变；取数从开始日期前 60 个交易日起，根数不再
             截）/ ext 数据前 1/4 的最高点、最低点里此后一直没被越过的那个（都没被越过取先出现的，都被越过取更久才被
             越过的；不给时的默认，2026-11-28；窗口随日期挪，起点会换）/ first 从第一根K线开始（2026-11-28 之前的做法）
    macd     bar K线周期的 MACD（默认，同 ESChartService4）/ level 目标级别对应周期的 MACD（L63 第6段）
    bsp      live 有效的买卖点（默认）/ all 含失效的 / none
    strokes  1 画笔；labels 0 不标价格；marks 0 不画段内极值（标准模式下线段的终点可以不是段内最高、最低点，
             那个点画成小菱形）；zoom 视窗起点（百分比，默认从目标级别倒数第二个中枢开始）
target 写 1min / 5min / 30min / D / W（或 1分钟、日线……）；数据不够、这一级还没有中枢时，页面退到有中枢的最高一级并注明。

date 的含义：本地数据画到 date 当天收盘为止（不给就到数据的最后一天），前复权以 date 为准；tushare 与 ESChartService4
相同——分钟线的 end_date 不含当天，current=1 时接上 ESHangYe 的当天实时K线（ccount 只取前几根）。

只用标准库（http.server）。同样的取数参数算过一次就缓存（最多 6 份；tushare 的 10 分钟后过期，current=1 的不缓存），
页面上切换目标级别、MACD 等不用重算。

接口：
    GET /cl?...                 页面
    GET /api/model?...          页面里的数据（JSON，见 echarts_model.py）
    GET /static/echarts.min.js  本地的 ECharts（启动时给了 --echarts，或 clfree/templates 里有 echarts.min.js）
"""
import datetime
import json
import math
import os
import sys
import threading
import time
import traceback
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, Optional, Tuple
from urllib.parse import parse_qs, urlencode, urlparse

import pandas as pd

from ..data import LocalCsvSource, TushareSource, has_tushare_config
from ..data.start import START_LOOKBACK_DAYS, day_range, lookback_start, parse_day
from ..data.base import clfree_dir, normalize_frame, qfq_frame
from ..data.resample import Resampler
from .echarts_model import SEGMENT_MODES, build_model, model_json
from .echarts_page import render_page
from .replay import normalize_code

DEFAULT_PORT = 5014
DEFAULT_BARS = 192000                       # ESChartService4：get_stock_info_freq(..., page=24)，每页 8000 根
DEFAULT_TARGET = '30min'
START_MODES = {'ext': '从数据前段的显著高低点开始', 'first': '从第一根K线开始'}   # 另外可以给开始日期 YYYYMMDD
FREQS = ('1min', '5min', '15min', '30min', '60min')
PER_DAY = {'1min': 240, '5min': 48, '15min': 16, '30min': 8, '60min': 4}
VIEW_KEYS = ('target', 'macd', 'bsp', 'strokes', 'labels', 'marks', 'zoom')


def start_day(p: dict) -> str:
    """参数里的开始日期（YYYYMMDD）；起点是 ext / first 时为 ''。"""
    v = p.get('start') or ''
    return v if v not in START_MODES and len(v) == 8 and v.isdigit() else ''


class ChartError(Exception):
    """请求参数或数据的问题（页面上提示，HTTP 400 / 404）。"""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def describe_error(e: BaseException) -> str:
    """'类型: 信息（出错的文件 第几行 函数 ← 调用它的那一行）'：报错页上就能看出是哪一行出的错。"""
    frames = traceback.extract_tb(e.__traceback__) if e.__traceback__ is not None else []
    where = ' ← '.join('%s 第 %d 行 %s' % (os.path.basename(f.filename), f.lineno, f.name) for f in frames[:-3:-1])
    return '%s: %s%s' % (type(e).__name__, e, '（%s）' % where if where else '')


class _QuietOutput:
    """stdout / stderr 的外壳：写不进去就丢掉。

    服务的输出若接在一根管道上（被别的程序在后台启动），那个程序一退出、管道就断了，此后 Windows 上任何 print 都报
    OSError: [Errno 22] Invalid argument（Linux 上是 BrokenPipeError）。本地数据画图时页面发出去之前不打印，不受影响；
    tushare 取数一路都在打印（clfree 的 ts_data_source、es_chart_fast，tushare 包自己），取数就失败了。服务的输出只是
    日志，丢了不要紧，不能让它把取数弄失败。"""

    def __init__(self, stream):
        self.stream = stream

    def write(self, s):
        try:
            return self.stream.write(s)
        except (OSError, ValueError, AttributeError):        # 管道断了、已关闭、pythonw 下是 None
            return len(s)

    def flush(self):
        try:
            self.stream.flush()
        except (OSError, ValueError, AttributeError):
            pass

    def __getattr__(self, name):
        return getattr(self.stream, name)


def _print_exc() -> None:
    """把当前异常的 traceback 打到 stderr；stderr 写不进去也不再抛（报错页照样出来）。"""
    try:
        traceback.print_exc()
    except Exception:
        pass


def guard_output() -> None:
    """把 sys.stdout / sys.stderr 换成写不进去就丢掉的外壳（服务进程启动时调用，见 serve）。"""
    for name in ('stdout', 'stderr'):
        s = getattr(sys, name)
        if not isinstance(s, _QuietOutput):
            setattr(sys, name, _QuietOutput(s))


def echarts_local_file() -> Optional[str]:
    """本地的 echarts.min.js：环境变量 CL_ECHARTS_JS，或 clfree/templates/echarts.min.js（pyecharts 离线时放的位置）。"""
    for p in (os.environ.get('CL_ECHARTS_JS'), os.path.join(clfree_dir(), 'templates', 'echarts.min.js')):
        if p and os.path.isfile(p):
            return p
    return None


class ChartService:
    """按参数取数、递归、生成页面数据（带缓存）。sources 可以注入数据源（测试用）。"""

    def __init__(self, sources: Optional[Dict[str, object]] = None, cache_size: int = 6, ttl: float = 600.0,
                 echarts_file: Optional[str] = None):
        self._sources = dict(sources or {})
        self._cache = OrderedDict()          # key -> (时刻, 页面数据 JSON 文本, 模型 meta)
        self._locks = {}                     # key -> Lock：同样的参数同时来两个请求只算一次
        self._lock = threading.Lock()
        self.cache_size = cache_size
        self.ttl = ttl
        self.echarts_file = echarts_file or echarts_local_file()
        self.computed = 0                    # 实际计算的次数（测试用）

    # ------------------------------------------------------------------ 数据源
    def source(self, name: str):
        if name not in self._sources:
            if name == 'long':
                self._sources[name] = LocalCsvSource.long()
            elif name == 'local':
                self._sources[name] = LocalCsvSource()
            elif name == 'tushare':
                self._sources[name] = None   # 按需求的页数现建（见 load_bars）
            else:
                raise ChartError('不认识的数据源 %r（可选 auto、long、local、tushare）' % name)
        return self._sources[name]

    def codes(self, name: str) -> list:
        try:
            src = self.source(name)
            return list(src.available_codes()) if src is not None and hasattr(src, 'available_codes') else []
        except Exception:
            return []

    def all_codes(self) -> list:
        return sorted(set(self.codes('long')) | set(self.codes('local')))

    def tushare_available(self) -> bool:
        return 'tushare' in self._sources or has_tushare_config()

    def resolve_source(self, code: str, src: str) -> str:
        if src and src != 'auto':
            return src
        for name in ('long', 'local'):
            if code in self.codes(name):
                return name
        if self.tushare_available():
            return 'tushare'
        raise ChartError('本地没有 %s 的数据，也没有 tushare（clfree/ts_data_source.py）' % code, 404)

    def default_code(self) -> str:
        for name in ('long', 'local'):
            cs = self.codes(name)
            if cs:
                return '600188.SH' if '600188.SH' in cs else cs[0]
        return '600188.SH'

    # ------------------------------------------------------------------ 参数
    @staticmethod
    def params(query: dict) -> dict:
        def get(k, default=''):
            v = query.get(k)
            if isinstance(v, list):
                v = v[-1] if v else None
            v = '' if v is None else str(v).strip()
            return v if v != '' else default

        p = {'code': normalize_code(get('code')) if get('code') else '', 'date': get('date').replace('-', ''),
             'freq': get('freq', '1min'), 'src': get('src', 'auto'), 'bars': get('bars', str(DEFAULT_BARS)),
             'depth': get('depth', '4'), 'bi': get('bi', 'old'), 'seg': get('seg', 'std'),
             'start': get('start', 'ext'), 'current': get('current', '0'), 'ccount': get('ccount', '-1')}
        if p['freq'] not in FREQS:
            raise ChartError('周期 %r 不支持（可选 %s）' % (p['freq'], '、'.join(FREQS)))
        if p['date'] and not (len(p['date']) == 8 and p['date'].isdigit()):
            raise ChartError('日期写成 YYYYMMDD，例如 20261030')
        if p['bars'] != 'all':
            try:
                p['bars'] = str(max(1000, int(float(p['bars']))))
            except ValueError:
                raise ChartError('根数要是整数（或 all）')
        if p['depth'] not in ('2', '3', '4', '5', '6'):
            raise ChartError('级别数要在 2–6 之间')
        if p['bi'] not in ('old', 'new'):
            raise ChartError('笔要是 old（旧笔）或 new（新笔）')
        if p['seg'] not in SEGMENT_MODES:
            raise ChartError('线段的划分要是 %s' % '、'.join('%s（%s）' % (k, v[0]) for k, v in SEGMENT_MODES.items()))
        if p['start'] not in START_MODES:
            day = parse_day(p['start'])
            if day is None:
                raise ChartError('划分起点要是开始日期（YYYYMMDD，例如 20240205）或 %s' %
                                 '、'.join('%s（%s）' % kv for kv in START_MODES.items()))
            p['start'] = day.strftime('%Y%m%d')
            if p['date'] and p['start'] > p['date']:
                raise ChartError('开始日期 %s 在结束日期 %s 之后' % (p['start'], p['date']))
        view = {k: get(k) for k in VIEW_KEYS if get(k)}
        view.setdefault('target', DEFAULT_TARGET)
        for k in ('strokes', 'labels', 'marks'):
            if k in view:
                view[k] = view[k] not in ('0', 'false', 'no', '')
        return {'data': p, 'view': view}

    # ------------------------------------------------------------------ 取数
    def load_bars(self, p: dict) -> Tuple[pd.DataFrame, list, str]:
        """→ (K线表, 说明, 实际用的数据源)。"""
        code, date, freq = p['code'], p['date'], p['freq']
        src = self.resolve_source(code, p['src'])
        bars = None if p['bars'] == 'all' else int(p['bars'])
        notes = []
        if src in ('long', 'local'):
            source = self.source(src)
            if code not in self.codes(src):
                raise ChartError('%s 里没有 %s' % ({'long': '本地长数据', 'local': '本地数据'}[src], code), 404)
            df = self._local(source, code, freq, date)
        else:
            df = self._tushare(code, freq, date, bars, start_day(p))
            if p['current'] == '1':
                df, n = self._append_today(df, code, freq, p['ccount'])
                notes.append('接上当天实时K线 %d 根' % n if n else '当天实时K线没有取到')
        if len(df) == 0:
            raise ChartError('%s 在 %s 之前没有K线数据' % (code, date or '今天'), 404)
        day = start_day(p)
        if day:                                         # 给了开始日期：从它前面 60 个交易日起，根数不再截
            rng = day_range(df, day)
            if rng is None:
                raise ChartError('开始日期 %s 在数据的最后一天（%s）之后' % (day, str(df['time'].iloc[-1])[:10]))
            first = pd.Timestamp(df['time'].iloc[0]).normalize()
            if first > pd.Timestamp(day):
                notes.append('数据从 %s 开始，开始日期 %s 之前没有数据，用数据的第一个交易日' % (
                    first.strftime('%Y-%m-%d'), pd.Timestamp(day).strftime('%Y-%m-%d')))
            df = df.iloc[lookback_start(df, day):].reset_index(drop=True)
        elif bars is not None and len(df) > bars:
            df = df.iloc[-bars:].reset_index(drop=True)
        return df, notes, src

    @staticmethod
    def _local(source, code: str, freq: str, date: str) -> pd.DataFrame:
        """本地 1 分钟数据：截到 date 当天收盘，前复权以 date 为准（与 es_chart_fast 的 qfq 相同：复权以 end_date 向前计算），
        其它周期由 1 分钟合成。"""
        raw = pd.read_csv(source.path_of(code))
        if date:
            tcol = 'trade_time' if 'trade_time' in raw.columns else 'time'
            end = '%s-%s-%s 23:59:59' % (date[:4], date[4:6], date[6:8])
            raw = raw[raw[tcol].astype(str) <= end]
        if getattr(source, 'adjust', None) == 'qfq' and 'adj_factor' in raw.columns and len(raw):
            raw = qfq_frame(raw)
        df = normalize_frame(raw)
        return Resampler.resample(df, freq) if freq != '1min' else df

    def _tushare(self, code: str, freq: str, date: str, bars: Optional[int], day: str = '') -> pd.DataFrame:
        """tushare：与 ESChartService4 相同，用 es_chart_fast.get_stock_info_freq（单线程、分段、前复权）。
        day：开始日期（YYYYMMDD）——取数从它前面 60 个交易日（约 100 个自然日）起，页数按这段长度取够，不看 bars。"""
        n = bars or DEFAULT_BARS
        end = date or datetime.date.today().strftime('%Y%m%d')
        days = int(n / PER_DAY.get(freq, 240) * 1.5) + 30
        if day:
            days = (pd.Timestamp(end) - pd.Timestamp(day)).days + int(START_LOOKBACK_DAYS * 365 / 250) + 15
            n = int(days * 250 / 365 * PER_DAY.get(freq, 240) * 1.1) + 8000
        start = (pd.Timestamp(end) - pd.Timedelta(days=days)).strftime('%Y%m%d')
        src = self._sources.get('tushare') or TushareSource(pages=max(1, math.ceil(n / 8000)), fast=True)
        try:
            return src.get_bars(code, freq, start=start, end=end)
        except Exception as e:
            _print_exc()
            raise ChartError('tushare 取数失败：%s' % describe_error(e), 502)

    @staticmethod
    def _append_today(df: pd.DataFrame, code: str, freq: str, ccount: str) -> Tuple[pd.DataFrame, int]:
        """current=1：接上 ESHangYe 的当天实时K线（同 ESChartService4）。取不到不报错，返回 0 根。"""
        try:
            root = clfree_dir()
            if root not in sys.path:
                sys.path.insert(0, root)
            from ESHangYe import ESHangYe              # clfree 根目录下的现有文件
            today = ESHangYe().get_code_k_line(code, freq)
            if ccount not in ('', '-1'):
                today = today.head(int(ccount))
            today = normalize_frame(today)
        except Exception as e:
            print('当天实时K线没有取到：%s' % e)
            return df, 0
        out = pd.concat([df, today], ignore_index=True)
        out = out.drop_duplicates('time', keep='last').sort_values('time').reset_index(drop=True)
        return out, len(today)

    # ------------------------------------------------------------------ 计算（带缓存）
    def model(self, query: dict) -> Tuple[str, dict, dict]:
        """→ (页面数据 JSON 文本, meta, 解析后的参数)。"""
        pp = self.params(query)
        p = pp['data']
        if not p['code']:
            p['code'] = self.default_code()
        src = self.resolve_source(p['code'], p['src'])
        key = (p['code'], p['date'], p['freq'], src, p['bars'], p['depth'], p['bi'], p['seg'], p['start'],
               p['current'], p['ccount'])
        cacheable = p['current'] != '1'
        with self._lock:
            hit = self._cache.get(key)
            if hit is not None and (src != 'tushare' or time.time() - hit[0] < self.ttl) and cacheable:
                self._cache.move_to_end(key)
                return hit[1], hit[2], pp
            lock = self._locks.setdefault(key, threading.Lock())
        with lock:
            with self._lock:                                       # 等锁的时候别人可能已经算好了
                hit = self._cache.get(key)
                if hit is not None and cacheable and (src != 'tushare' or time.time() - hit[0] < self.ttl):
                    return hit[1], hit[2], pp
            q = dict(p, src=src)
            df, notes, src = self.load_bars(q)
            model = build_model(df, code=p['code'], freq=p['freq'], depth=int(p['depth']), stroke_mode=p['bi'],
                                segment_mode=p['seg'], src=src, notes=notes, start=p['start'])
            text = model_json(model)
            meta = model['meta']
            self.computed += 1
            with self._lock:
                if cacheable:
                    self._cache[key] = (time.time(), text, meta)
                    while len(self._cache) > self.cache_size:
                        self._cache.popitem(last=False)
                self._locks.pop(key, None)
        return text, meta, pp

    def page(self, query: dict) -> str:
        text, meta, pp = self.model(query)
        model = json.loads(text)
        params = dict(pp['data'], code=meta['code'], date=pp['data']['date'] or meta['date'])
        return render_page(model, state=pp['view'], params=params, codes=self.all_codes(), server=True,
                           echarts_local='static/echarts.min.js' if self.echarts_file else None)

    def error_page(self, query: dict, message: str) -> str:
        q = {k: (v[-1] if isinstance(v, list) else v) for k, v in query.items()}
        esc = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')  # noqa: E731
        fields = ''.join('<label>%s <input name="%s" value="%s"></label> ' % (lab, k, esc(q.get(k, d)))
                         for k, lab, d in (('code', '代码', ''), ('date', '日期', ''), ('freq', '周期', '1min'),
                                           ('target', '目标级别', DEFAULT_TARGET), ('src', '数据', 'auto'),
                                           ('bars', '根数', DEFAULT_BARS)))
        return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>多级别K线图</title>'
                '<style>body{margin:0;background:#e4e4e4;color:#1f2329;font:14px/1.6 "Microsoft YaHei",system-ui,sans-serif;'
                'padding:24px max(16px,env(safe-area-inset-left,0px))}input{font:inherit;width:8em}'
                'p.err{color:#b3261e}</style></head><body>'
                '<h3>多级别K线图</h3><p class="err">%s</p><form action="cl" method="get">%s'
                '<button>载入</button></form><p>本地有数据的股票：%s</p></body></html>'
                % (esc(message), fields, esc('、'.join(self.all_codes()) or '没有')))


class _Handler(BaseHTTPRequestHandler):
    service = None              # type: ChartService
    quiet = False

    def do_GET(self):
        t0 = time.time()
        url = urlparse(self.path)
        q = parse_qs(url.query, keep_blank_values=True)
        code = 200
        try:
            if url.path in ('/', '/index.html'):
                code = 302
                self.send_response(302)
                self.send_header('Location', '/cl' + ('?' + url.query if url.query else ''))
                self.end_headers()
            elif url.path == '/cl':
                try:
                    body = self.service.page(q)
                except ChartError as e:
                    code, body = e.status, self.service.error_page(q, str(e))
                except Exception as e:
                    _print_exc()
                    code, body = 500, self.service.error_page(q, '出错：%s' % describe_error(e))
                self._send(code, body, 'text/html; charset=utf-8')
            elif url.path == '/api/model':
                try:
                    body = self.service.model(q)[0]
                except ChartError as e:
                    code, body = e.status, json.dumps({'error': str(e)}, ensure_ascii=False)
                except Exception as e:
                    _print_exc()
                    code, body = 500, json.dumps({'error': describe_error(e)}, ensure_ascii=False)
                self._send(code, body, 'application/json; charset=utf-8')
            elif url.path == '/static/echarts.min.js' and self.service.echarts_file:
                with open(self.service.echarts_file, 'rb') as fh:
                    raw = fh.read()
                self.send_response(200)
                self.send_header('Content-Type', 'application/javascript')
                self.send_header('Content-Length', str(len(raw)))
                self.send_header('Cache-Control', 'max-age=86400')
                self.end_headers()
                self.wfile.write(raw)
            elif url.path == '/favicon.ico':
                code = 204
                self._send(204, '', 'text/plain')
            else:
                code = 404
                self._send(404, '没有这个地址：%s（用 /cl?code=600188.SH&target=30min）' % url.path,
                           'text/plain; charset=utf-8')
        except (BrokenPipeError, ConnectionResetError):
            return
        if not self.quiet:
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

    def log_message(self, fmt, *args):
        pass


def make_server(host: str = '127.0.0.1', port: int = DEFAULT_PORT, service: Optional[ChartService] = None,
                quiet: bool = False):
    """创建（不启动）HTTP 服务；port=0 时由系统分配端口（测试用）。"""
    handler = type('ChartHandler', (_Handler,), {'service': service or ChartService(), 'quiet': quiet})
    return ThreadingHTTPServer((host, port), handler)


def serve(host: str = '127.0.0.1', port: int = DEFAULT_PORT, open_browser: bool = True,
          service: Optional[ChartService] = None, code: str = '', target: str = DEFAULT_TARGET) -> None:
    """启动服务，阻塞到 Ctrl+C。"""
    guard_output()                       # 控制台、管道断了也不让 print 弄坏取数（_QuietOutput）
    service = service or ChartService()
    httpd = make_server(host, port, service)
    shown = '127.0.0.1' if host in ('', '0.0.0.0') else host
    url = 'http://%s:%d/cl?%s' % (shown, httpd.server_address[1],
                                  urlencode({'code': code or service.default_code(), 'target': target}))
    print('多级别K线图服务已启动：%s' % url)
    print('参数同 server4：code / date / freq / target / current，另有 src / bars / depth / bi / seg。按 Ctrl+C 退出。')
    print('线段的划分 seg：%s' % '、'.join('%s %s' % (k, v[0]) for k, v in SEGMENT_MODES.items()))
    print('ECharts：%s' % (service.echarts_file or '从 CDN 取（没网时把 echarts.min.js 放进 clfree/templates）'))
    if open_browser:
        threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n已退出')
    finally:
        httpd.server_close()
