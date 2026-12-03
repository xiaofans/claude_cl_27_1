# -*- coding: utf-8 -*-
"""
多级别K线图（仿 clfree/ESChartService4）的数据：把 RecursiveAnalyzer 递归出的各级别整理成一份紧凑的 JSON，
页面（templates/echarts_page.html）用 ECharts 画成和 ESChartService4 一样的图。

    model = build_model(df_1min, code='600188.SH', depth=4)      # 一遍递归，几秒到十几秒
    text = model_json(model)                                     # 嵌进页面；切换目标级别、MACD 周期都在浏览器里做

各级别画什么（颜色沿用 ESChartService4 的各层线段：lines 深红、lines_l1 蓝、lines_l2 黄、lines_l3 绿、lines_l4 橙）：

    ESChartService4（你的引擎）        这里（RecursiveAnalyzer，L63 第5段的递归）
    lines     1 分钟K线上的线段     →  线段：构成 1 分钟中枢（pro_a  ↔ 1分钟中枢）
    lines_l1  线段的线段（5min）    →  1分钟走势：1 分钟走势类型的连接，构成 5 分钟中枢（pro_a_l1 ↔ 5分钟中枢）
    lines_l2  （30min）             →  5分钟走势：构成 30 分钟中枢（pro_a_l2 ↔ 30分钟中枢）
    lines_l3  （day）               →  30分钟走势：构成日线中枢（pro_a_l3 ↔ 日线中枢）
    lines_l4                        →  日线走势：日线级别的走势类型（最高一级自己的走势类型）

每级的"走势"（lines[i]）就是构成第 i 级中枢的次级别走势：第 1 级是线段，往上是下一级的走势类型（core/recursion.py）。
所有横坐标都是K线序号（只有一张图，没有别的周期的K线）。

线段怎样划分由 segment_mode 定（SEGMENT_MODES；服务的 seg 参数）：默认是标准模式——按原文 L79、L81 的例题，分型成立线段
就结束，新的一段出生就是三笔（core/segment.py 的模块说明、docs/step04 第0节）。这时线段的终点可以不是段内的最高（最低）点
（L79 上图的 3-8 段），出生之后起点被越过的线段起点也不是极值（L78 第16段）；这些不在端点上的段内最高、最低点记在
lines[0]['marks'] 里，页面上画成小菱形，免得把"线段没画到最高点"当成画错了。往上各级用的是线段的实际高低点（L78 第22段），
不受影响。

紧凑编码（192000 根 1 分钟K线时页面约 5MB，不压缩是 15MB 以上）：
    · 时间：第一根的分钟数（把K线时间当作 UTC 的"本地时间"，没有时区换算）+ 逐根的分钟差；
    · 价格：按 price_decimals 换成整数（分），收盘价逐根差分，开、高、低记成与收盘价的差；
    · MACD 不传：页面按 core/macd.py 同样的算法（EMA 从第一根收盘价起算、柱子 = 2 × (DIF − DEA)）现算；
      级别对应周期的 MACD 只传分组（每组第一根K线的序号，逐组差分），页面在每组最后一根的收盘价上算。
decode_model() 是页面解码的 Python 版（测试用）。
"""
import json
import math
import time as _time
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import ChanConfig
from ..core.enums import StrokeMode
from ..data.base import normalize_frame
from ..data.start import date_start, extreme_start, parse_day
from ..recursive import RecursiveAnalyzer

LINE_COLORS = ('#880015', '#3F48CC', '#FFF200', '#085820', '#FB740E', '#8E44AD', '#000000')
"""第 0、1、2…… 层的颜色：前五个同 ESChartService4（lines、lines_l1、lines_l2、lines_l3、lines_l4）。"""

STATE = {'open': 0, 'ended': 1, 'confirmed': 2, 'extending': 0}

SEGMENT_MODES = {
    'std': ('标准模式', {}),
    'std0': ('标准模式（不并第三元素）', {'segment_third_inclusion': False}),
    'old': ('旧做法', {'segment_standard': False}),
    'v3': ('chan_v3 的做法', {'segment_extreme_endpoints': True}),
}
"""线段的划分方式：名称 → (页面上的叫法, 相对默认配置要改的 ChanConfig 字段)。
    std   标准模式（默认）：按原文 L79、L81 的例题——特征序列分型成立线段就结束，新的一段出生就是三笔
          （合并后的第二元素、中间一笔、第三元素），第三元素之后被它包含的元素并进去（L79 第26段）；
    std0  标准模式，但不做"第三元素之后的包含"（L71 第6段的字面，ChanConfig.segment_third_inclusion=False）；
    old   2026-11-13 之前的做法：分型成立后只是暂定结束，下一段按原始极值成立之前可以推翻（segment_standard=False）；
    v3    chan_v3 的做法：越过就回退，端点始终是段内极值（segment_extreme_endpoints=True）。"""


def segment_mode_of(cfg) -> str:
    """一份 ChanConfig 用的是哪种线段划分（SEGMENT_MODES 的键）。"""
    if cfg.segment_extreme_endpoints:
        return 'v3'
    if not getattr(cfg, 'segment_standard', True):
        return 'old'
    return 'std' if getattr(cfg, 'segment_third_inclusion', True) else 'std0'


def _state(x) -> int:
    """进行中 0 / 已结束 1 / 已确认 2（线段、次级别走势、走势类型、中枢通用）。"""
    st = getattr(x, 'status', None)
    v = getattr(st, 'value', st)
    if v in STATE:
        return STATE[v]
    if getattr(x, 'is_confirmed', False):
        return 2
    return 0 if getattr(x, 'is_open', False) else 1


def _line_items(moves) -> list:
    """[x0, y0, x1, y1, 状态, 中枢组按中枢分出的一组, 次级别以下的连接（不算一段走势，core/recursion.py）]"""
    return [[m.start.raw_index, m.start.price, m.end.raw_index, m.end.price, _state(m), int(bool(getattr(m, 'split', False))),
             int(bool(getattr(m, 'sub', False)))] for m in moves]


def _segment_marks(segments) -> list:
    """线段里不在端点上的段内最高、最低点：[x, 价格, 1 最高 / -1 最低, 0 终点一侧 / 1 起点一侧]。
    终点一侧：新的一段出生时合并成第一笔的那几笔里有比终点更极端的价格（标准模式，L79 上图的 4、L77 的破坏笔）；
    起点一侧：出生之后起点被越过、继续延伸的线段（L78 第16段"线段的开始点并不是最高点"）。"""
    out = []
    for g in segments:
        up = g.end.price > g.start.price
        hp, lp = g.high_point, g.low_point
        if hp is None or lp is None:
            continue
        if not g.end_is_extreme:
            pt = hp if up else lp
            out.append([pt.raw_index, pt.price, 1 if up else -1, 0])
        if not g.start_is_extreme:
            pt = lp if up else hp
            out.append([pt.raw_index, pt.price, -1 if up else 1, 1])
    return out


def _trend_items(trends) -> list:
    """[x0, y0, x1, y1, 状态, 种类（1 上涨 / -1 下跌 / 0 盘整）]"""
    return [[t.start.raw_index, t.start.price, t.end.raw_index, t.end.price, _state(t), t.kind.sign] for t in trends]


def _pivot_items(pivots) -> list:
    """[x0, x1, ZD, ZG, DD, GG, 状态, 9 段, 序号, 段数, 已离开（1 向上 / -1 向下 / 0 没有）]"""
    out = []
    for p in pivots:
        side = p.side if p.has_leave else 0
        out.append([p.start.raw_index, p.end.raw_index, p.zd, p.zg, p.dd, p.gg, _state(p), int(p.upgraded), p.index,
                    p.count, side or 0])
    return out


BSP_STATE = {'candidate': 0, 'ended': 1, 'confirmed': 2, 'failed': 3, 'revoked': 4}


def _bsp_items(bsps) -> list:
    """[x, 价格, 种类（B1…PS）, 状态（0 候选 / 1 成立 / 2 确认 / 3 失效 / 4 撤销）, 序号]"""
    return [[b.point_at, b.price, b.kind.value, BSP_STATE[b.status.value], b.index] for b in bsps]


def _delta(xs) -> list:
    out, prev = [], 0
    for x in xs:
        out.append(int(x) - prev)
        prev = int(x)
    return out


def _undelta(ds) -> list:
    out, acc = [], 0
    for d in ds:
        acc += d
        out.append(acc)
    return out


def _now_lines(ra) -> Dict[str, str]:
    """RecursiveAnalyzer.describe_now() 按级别拆开；'区间套' 单独一项。"""
    out = {}
    for line in ra.describe_now().split('\n'):
        head, _, rest = line.partition('：')
        if rest:
            out[head] = rest
    return out


def build_model(df, code: str = '', name: str = '', freq: str = '1min', depth: int = 4,
                config: Optional[ChanConfig] = None, stroke_mode: str = 'old', strokes: bool = True,
                src: str = '', notes=(), segment_mode: Optional[str] = None, start=None) -> dict:
    """df：K线表（time/open/high/low/close/volume，或 tushare 的 trade_time/vol）；freq：这张图的周期（最基本的图，
    级别从它往上递归）；depth：递归几级（4：1 分钟、5 分钟、30 分钟、日线）；stroke_mode：'old' 旧笔、'new' 新笔；
    segment_mode：线段的划分方式（SEGMENT_MODES 的键；不给就按 config，默认配置是 'std' 标准模式）；
    strokes：带上笔（页面默认不显示，勾选才画）；
    start：划分从哪根K线开始（ChanConfig.start_at，L78 第8段）——None / 'first' 从第一根（或按 config）；开始日期
    （'YYYYMMDD' 或 'YYYY-MM-DD'）：那天的最高点或最低点，取此前更久没出现过的那个，换结束日期不变（data.start.date_start，
    2026-12-01；那天在数据最后一天之后报错）；'ext' 数据前段的最高点、最低点里此后一直没被越过的那个（都没被越过取先
    出现的，都被越过取更久才被越过的；data.start.extreme_start，图表服务不给开始日期时的默认）；整数：那一根。
    meta['start'] = [序号, 价格, 1 最高点 / -1 最低点 / 0 指定的, 此后多少根没被越过, 被越过了没有]（从第一根时为 None），
    meta['start_mode'] = 'first' / 'date' / 'ext' / 'bar'。"""
    from dataclasses import replace
    t0 = _time.time()
    df = normalize_frame(df)
    if len(df) == 0:
        raise ValueError('没有K线数据')
    cfg = config if config is not None else ChanConfig()
    sp, notes = None, list(notes)
    if isinstance(start, str) and start not in ('ext', 'first') and parse_day(start) is not None:
        sp = date_start(df, start, decimals=cfg.price_decimals)
        if sp is None:
            raise ValueError('开始日期 %s 在数据的最后一天（%s）之后' % (start, str(df['time'].iloc[-1])[:10]))
        cfg = replace(cfg, start_at=sp.index)                     # 那天就是数据的第一天也算选定的起点（进入段）
        notes.append(sp.describe(pd.to_datetime(df['time']), cfg.price_decimals))
    elif start == 'ext':
        sp = extreme_start(df, decimals=cfg.price_decimals)
        if sp is not None and sp.index > 0:
            cfg = replace(cfg, start_at=sp.index)
            notes.append(sp.describe(pd.to_datetime(df['time']), cfg.price_decimals))
        else:
            sp = None
    elif isinstance(start, (int, np.integer)) and not isinstance(start, bool) and 0 < int(start) < len(df):
        cfg = replace(cfg, start_at=int(start))
        notes.append('划分从第 %s 根K线开始（%s），之前的K线不参与划分（L78 第8段）' % (
            format(int(start), ','), pd.to_datetime(df['time']).iloc[int(start)].strftime('%Y-%m-%d %H:%M')))
    elif start not in (None, 'first'):
        raise ValueError('划分起点 start 只能是 None、\'first\'、\'ext\'、开始日期（YYYYMMDD）或K线序号：%r' % (start,))
    if stroke_mode == 'new':
        cfg = replace(cfg, stroke_mode=StrokeMode.NEW)
    if segment_mode is not None:
        if segment_mode not in SEGMENT_MODES:
            raise ValueError('线段的划分方式 %r 不认识（可选 %s）' % (segment_mode, '、'.join(SEGMENT_MODES)))
        fields = {'segment_standard': True, 'segment_third_inclusion': True, 'segment_extreme_endpoints': False}
        fields.update(SEGMENT_MODES[segment_mode][1])
        cfg = replace(cfg, **fields)
    ra = RecursiveAnalyzer.from_dataframe(df, depth=depth, config=cfg, symbol=code, base=freq)
    model = model_from(ra, df, code=code, name=name, freq=freq, strokes=strokes, src=src, notes=notes)
    model['meta']['seconds'] = round(_time.time() - t0, 1)
    model['meta']['stroke_mode'] = cfg.stroke_mode.value
    at = cfg.start_at
    if sp is not None:
        model['meta']['start'] = [sp.index, sp.price, 1 if sp.is_top else -1, sp.held, int(sp.broken)]
        model['meta']['start_mode'] = 'date' if sp.day else 'ext'
    elif at:
        model['meta']['start'] = [at, None, 0, 0, 0]
        model['meta']['start_mode'] = 'bar'
    else:
        model['meta']['start'] = None
        model['meta']['start_mode'] = 'first'
    return model


def model_from(ra: RecursiveAnalyzer, df, code: str = '', name: str = '', freq: str = '1min', strokes: bool = True,
               src: str = '', notes=()) -> dict:
    """已经算好的 RecursiveAnalyzer → 页面数据（见模块说明）。df 必须就是喂给 ra 的那张表。"""
    df = normalize_frame(df)
    dec = ra.analyzer.config.price_decimals
    scale = 10 ** dec
    F = list(ra.freqs)
    n = len(df)
    # ---------------------------------------------------------------- K线（紧凑编码）
    t = pd.to_datetime(df['time'])
    minutes = ((t - pd.Timestamp('1970-01-01')) // pd.Timedelta(minutes=1)).astype('int64').to_numpy()
    raw = ra.analyzer.raw_bars
    c = np.array([b.close for b in raw], dtype=float)
    o = np.array([b.open for b in raw], dtype=float)
    h = np.array([b.high for b in raw], dtype=float)
    lo = np.array([b.low for b in raw], dtype=float)
    ci = np.rint(c * scale).astype(np.int64)
    oi = np.rint(o * scale).astype(np.int64) - ci
    hi = np.rint(h * scale).astype(np.int64) - ci
    li = np.rint(lo * scale).astype(np.int64) - ci
    vol = np.rint(np.nan_to_num(df['volume'].astype(float).to_numpy())).astype(np.int64)
    bars = {'t0': int(minutes[0]), 'dt': np.diff(minutes, prepend=minutes[0]).tolist(), 'dec': dec,
            'c': np.diff(ci, prepend=0).tolist(), 'o': oi.tolist(), 'h': hi.tolist(), 'l': li.tolist(),
            'v': vol.tolist()}
    # ---------------------------------------------------------------- 各级别
    segs = ra.analyzer.segments
    lines = [{'name': '线段', 'level': F[0], 'of': F[0], 'kind': 'segment', 'items': _line_items(segs),
              'marks': _segment_marks(segs)}]
    for k in range(1, len(F)):
        lines.append({'name': '%s走势' % F[k - 1], 'level': F[k - 1], 'of': F[k], 'kind': 'move',
                      'items': _line_items(ra[F[k]].segments)})
    top = ra[F[-1]]
    lines.append({'name': '%s走势' % F[-1], 'level': F[-1], 'of': '', 'kind': 'trend',
                  'items': _trend_items(top.trend_types)})
    for k, ln in enumerate(lines):
        ln['color'] = LINE_COLORS[k % len(LINE_COLORS)]
    levels = []
    for k, f in enumerate(F):
        lv = ra[f]
        m = lv.div_macd if k == 0 else lv.macd
        if m.period is None:
            groups = None                       # K线本周期：每根一组
        else:
            groups = _delta(m.gfirst)
        levels.append({'name': f, 'period': getattr(m, 'period', None) or freq, 'macd': m.label, 'groups': groups,
                       'pivots': _pivot_items(lv.pivots), 'bsps': _bsp_items(lv.bsps),
                       'trends': len(lv.trend_types), 'moves': len(lv.segments)})
    stroke_items = _line_items(ra.analyzer.strokes) if strokes else []
    t_first, t_last = pd.Timestamp(t.iloc[0]), pd.Timestamp(t.iloc[-1])
    mode = segment_mode_of(ra.analyzer.config)
    meta = {'code': code, 'name': name, 'freq': freq, 'src': src, 'bars': n, 'depth': len(F),
            'first': t_first.strftime('%Y-%m-%d %H:%M'), 'last': t_last.strftime('%Y-%m-%d %H:%M'),
            'date': t_last.strftime('%Y%m%d'), 'reached': ra.reached(), 'now': _now_lines(ra),
            'notes': list(notes),
            # 线段的划分方式、叫法，[线段数, 终点不是段内极值的, 起点不是段内极值的]
            'segment_mode': mode, 'segment_label': SEGMENT_MODES[mode][0],
            'segments': [len(segs), sum(1 for g in segs if not g.end_is_extreme),
                         sum(1 for g in segs if not g.start_is_extreme)]}
    return {'meta': meta, 'bars': bars, 'levels': levels, 'lines': lines, 'strokes': stroke_items}


def model_json(model: dict) -> str:
    """紧凑 JSON（页面里直接当 JS 字面量用，'</' 已转义）。"""
    s = json.dumps(model, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return s.replace('</', '<\\/')


# ============================================================================ 解码（页面的 Python 版，测试用）
def decode_bars(bars: dict) -> dict:
    """紧凑编码 → 逐根的时间（'YYYY-MM-DD HH:MM'）、开高低收、成交量。"""
    scale = 10 ** bars['dec']
    mins = np.array(_undelta([bars['t0']] + bars['dt'][1:]), dtype=np.int64)
    times = pd.to_datetime(mins, unit='m').strftime('%Y-%m-%d %H:%M').tolist()
    ci = np.array(_undelta(bars['c']), dtype=np.int64)
    r = lambda a: np.round(a / scale, bars['dec'])  # noqa: E731
    return {'t': times, 'c': r(ci), 'o': r(ci + np.array(bars['o'])), 'h': r(ci + np.array(bars['h'])),
            'l': r(ci + np.array(bars['l'])), 'v': np.array(bars['v'])}


def macd_series(close, groups: Optional[List[int]] = None, fast: int = 12, slow: int = 26, signal: int = 9):
    """与 core/macd.py 相同的算法：EMA 从第一组的收盘价起算（DIF₀ = DEA₀ = 0），柱子 = 2 × (DIF − DEA)。
    groups（逐组差分的第一根序号）给出时，在每组最后一根的收盘价上算，组内各根都用该组的值（走完的大周期K线）。
    返回逐根的 (dif, dea, hist)。页面里的 JS 是同一个算法。"""
    close = np.asarray(close, dtype=float)
    n = len(close)
    if groups is None:
        first = np.arange(n)
    else:
        first = np.array(_undelta(groups), dtype=np.int64)
    last = np.append(first[1:] - 1, n - 1)
    gc = close[last]
    af, as_, ag = 2.0 / (fast + 1), 2.0 / (slow + 1), 2.0 / (signal + 1)
    G = len(gc)
    gd, ge, gh = np.zeros(G), np.zeros(G), np.zeros(G)
    ef = es = gc[0]
    eg = 0.0
    for g in range(1, G):
        x = gc[g]
        ef += af * (x - ef)
        es += as_ * (x - es)
        d = ef - es
        eg += ag * (d - eg)
        gd[g], ge[g] = d, eg
    gh = 2.0 * (gd - ge)
    idx = np.repeat(np.arange(G), np.diff(np.append(first, n)))
    return gd[idx], ge[idx], gh[idx]


def default_zoom(model: dict, target: int) -> float:
    """默认视窗的起点（百分比）：目标级别倒数第二个中枢（只有一个就是它）开始的地方，往前留一点；没有中枢就看最后两段。
    页面里的 JS 是同一个规则。"""
    n = model['meta']['bars']
    P = model['levels'][target]['pivots']
    if len(P) >= 2:
        x0 = P[-2][0]
    elif P:
        x0 = P[-1][0]
    else:
        items = model['lines'][target]['items']
        x0 = items[-2][0] if len(items) >= 2 else 0
    margin = 0.04 * (n - x0)
    return max(0.0, math.floor(1000.0 * (x0 - margin) / max(n, 1)) / 10.0)
