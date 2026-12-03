# -*- coding: utf-8 -*-
"""
回放页面的数据准备：按股票代码、周期、窗口取数、计算，得到 AlgorithmPlayer。
命令行（examples/build_replay.py）和本地服务（viz/server.py）共用这一套。

    player, info = make_player('600036.SH', freq='30min', source='local')
    player.save('回放.html')
    print('\\n'.join(info.lines))          # 各页实际用的窗口

窗口参数（start / end、seg_start / seg_end、piv_start / piv_end、ml_start / ml_end）有三种写法：
    · 原始K线序号，例如 230；
    · 负数，从最后一根往前数，-1 是最后一根；
    · 日期 YYYY-MM-DD 或 YYYYMMDD（也可以带时分 "2026-09-01 10:30"）：起点取这个时刻及以后的第一根，
      终点取这个时刻及以前的最后一根（只给日期时包含这一天）。
只给起点时终点往后数一个默认长度，只给终点时起点往前数；都不给时取最近的一段：
Step 1–3（包含处理、分型、笔）171 根，Step 4（线段）1051 根，Step 5（中枢）piv_freq 周期的全部数据，
Step 9（级别递归）：ml_freqs 第一个周期（1 分钟）的全部K线，只在它上面画线段，往上递归 4 级（见 viz/rec_player.py）。
Step 10（回测）：同一份 1 分钟数据、同样递归出的级别，跑一遍 bt 指定的程式（默认 B3@5分钟，见 viz/bt_player.py），另跑几个程式对照。
Step 11（同级别分解）：Step 9 那一遍里递归出的 5 分钟级别（单位是 1 分钟走势类型的连接）。
默认股票（002440.SZ 30 分钟、本地数据、不限取数范围）用文档里的窗口 #230–#400 和 #100–#1150。
"""
import re
from typing import NamedTuple, Optional, Tuple

import pandas as pd

from ..analyzer import ChanAnalyzer
from ..config import ChanConfig
from ..data import LocalCsvSource, TushareSource
from .bt_player import BacktestReplay
from .player import AlgorithmPlayer
from .rec_player import RecursiveReplay

DEFAULTS = dict(code='002440.SZ', freq='30min', start=230, end=400, seg_start=100, seg_end=1150, piv_freq='5min',
                ml_freqs=('1min', '5min', '30min'), bt='B3@5分钟')
BT_OTHERS = ('B3@5分钟', 'B3N@5分钟', 'NEST@5分钟', 'PB@5分钟', 'SL@5分钟', 'L38@5分钟', 'L39@5分钟', 'B3@1分钟',
             'B3@30分钟', 'B3+x@30分钟')   # Step 10 页上对照的程式（L38、L39：Step 11 同级别分解的程式）
REC_DEPTH = 4                                  # Step 9 递归几级
NAMES = {'002440.SZ': '闰土股份'}           # 页面标题里的股票名称；其它股票由调用者给
WINDOW, SEG_WINDOW = 171, 1051               # 默认窗口长度（原始K线根数）
FREQS = ('1min', '5min', '15min', '30min', '60min', 'D', 'W', 'M')


def default_name(code: str) -> str:
    return NAMES.get(code, '')


def _exchange(code: str) -> str:
    """6 位代码 → 交易所：6、5、9 开头上交所（92 开头是北交所的新代码），4、8 开头北交所，其余深交所。"""
    if code.startswith('92'):
        return 'BJ'
    if code[0] in '569':
        return 'SH'
    if code[0] in '48':
        return 'BJ'
    return 'SZ'


def normalize_code(text) -> str:
    """'600036'、'sh600036'、'600036.sh'、'SH.600036' → '600036.SH'；认不出的原样（去空格、大写）返回。"""
    s = str(text or '').strip().upper().replace(' ', '')
    m = re.fullmatch(r'(SH|SZ|BJ)\.?(\d{6})', s)
    if m:
        return '%s.%s' % (m.group(2), m.group(1))
    m = re.fullmatch(r'(\d{6})(?:\.(SH|SZ|BJ))?', s)
    if m:
        return '%s.%s' % (m.group(1), m.group(2) or _exchange(m.group(1)))
    return s


def bar_index(spec, bars, end: bool = False) -> Optional[int]:
    """窗口参数 → 原始K线序号（没给返回 None）：整数；负数从最后一根往前数；日期（起点取以后第一根，终点取以前最后一根）。"""
    if spec is None or (isinstance(spec, str) and not spec.strip()):
        return None
    n = len(bars)
    s = str(spec).strip()
    if re.fullmatch(r'-?\d{1,7}', s):                     # 8 位数字按日期 YYYYMMDD 理解
        k = int(s)
        k = k + n if k < 0 else k
    else:
        try:
            t = pd.Timestamp(s)
        except (ValueError, TypeError):
            raise ValueError('看不懂的窗口参数 %r：要写序号、负数或日期（如 2026-09-01）' % s)
        if end and len(s) <= 10:                          # 只给了日期：包含这一天
            t = t + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
        times = pd.to_datetime(pd.Series([b.time for b in bars]))
        k = int(times.searchsorted(t, side='right')) - 1 if end else int(times.searchsorted(t, side='left'))
    return max(0, min(k, n - 1))


def resolve_window(bars, start, end, length: int, default=None) -> Tuple[int, int]:
    """(起点, 终点) 原始K线序号。都没给时用 default（序号对）或最近的 length 根。"""
    n = len(bars)
    a, b = bar_index(start, bars), bar_index(end, bars, end=True)
    if a is None and b is None:
        a, b = default if default is not None else (n - length, n - 1)
    elif a is None:
        a = b - length + 1
    elif b is None:
        b = a + length - 1
    return max(0, min(a, n - 1)), max(0, min(b, n - 1))


def span_text(bars, a: int, b: int, freq: str) -> str:
    return '%s 原始K线 #%d–#%d（%s → %s），%d 根' % (freq, a, b, str(bars[a].time)[:16], str(bars[b].time)[:16],
                                                   b - a + 1)


def data_source(source):
    """'local' → LocalCsvSource（clfree/cl_testdata）；'long' → cl_testdata_long（2019 年起，前复权，专题 2）；
    'tushare' → TushareSource；也可以直接给一个 DataSource。"""
    if not isinstance(source, str):
        return source
    if source == 'local':
        return LocalCsvSource()
    if source == 'long':
        return LocalCsvSource.long()
    if source == 'tushare':
        return TushareSource()
    raise ValueError('数据源只能是 local、long 或 tushare，不是 %r' % source)


class ReplayInfo(NamedTuple):
    """make_player 实际用的设置（窗口都是原始K线序号）。"""
    code: str
    name: str
    freq: str
    piv_freq: str
    window: Tuple[int, int]
    seg_window: Optional[Tuple[int, int]]
    piv_window: Optional[Tuple[int, int]]
    doc: bool                   # 全部是默认设置：就是文档用的那一份
    lines: Tuple[str, ...]      # 人读的窗口说明
    ml_window: Optional[Tuple[int, int]] = None     # Step 9 的窗口（最小周期K线序号），不生成为 None
    ml_top: str = ''                                # Step 9 递归到的最高一级（有中枢的）
    bt: str = ''                                    # Step 10 重放的程式，不生成为空


def ml_freq_list(spec) -> Tuple[str, ...]:
    """'1min,5min,30min' 或序列 → 周期元组；空表示不生成 Step 9。"""
    if not spec:
        return ()
    fs = tuple(x.strip() for x in spec.split(',') if x.strip()) if isinstance(spec, str) else tuple(spec)
    for f in fs:
        if f not in FREQS:
            raise ValueError('Step 9 的周期只能是 %s' % ' '.join(FREQS))
    if len(fs) < 2:
        raise ValueError('Step 9 至少要两个周期，例如 1min,5min,30min')
    return fs


class _T(NamedTuple):
    time: object


def make_ml_data(src, code, name, cfg, freqs, ml_start=None, ml_end=None, ml_top=None, data_from=None, data_to=None):
    """Step 9（级别递归）与 Step 11 的数据：(数据 {'rc', 'sl'}, 窗口, 递归到的最高一级)。数据太少返回 (None, None, '')。
    freqs 只用第一个（最基本的图）；ml_top 不再使用（区间套从有中枢的最高一级开始）。"""
    df = src.get_bars(code, freqs[0], start=data_from, end=data_to)
    if len(df) < 600:
        return None, None, ''
    window = None
    if ml_start is not None or ml_end is not None:
        bars = [_T(t) for t in df['time'].tolist()]
        window = resolve_window(bars, ml_start, ml_end, 24000)
    sl_level = '5分钟' if freqs[0] == '1min' else ''
    rep = RecursiveReplay(df, REC_DEPTH, cfg, code, name or '', window=window, sl_level=sl_level)
    data = rep.build()
    return data, rep.window, rep.ra.top()


def make_bt_data(src, code, name, cfg, freqs, strategy, data_from=None, data_to=None):
    """Step 10 的数据：一个程式在全部 1 分钟数据上的回测（BacktestReplay）。数据太少返回 None。"""
    df = src.get_bars(code, freqs[0], start=data_from, end=data_to)
    if len(df) < 6000:
        return None
    data = BacktestReplay(df, freqs, strategy, code, name or '', others=list(BT_OTHERS), chan_config=cfg,
                          depth=REC_DEPTH).build()
    return data if data['steps'] else {}


def sl_line(player, freq: str) -> str:
    """Step 11 的说明：分出几段、几次结束被推翻。"""
    if player.sl_override is not None:
        if not player.sl_override:
            return '不生成（递归出的 5分钟级别还分不出同级别的走势类型）'
        t = player.sl_override['meta']
        over = sum(1 for st in player.sl_override['steps'] if st['a11'] == 'over')
        return '递归出的 %s级别的同级别分解（单位是次级别走势），%d 段走势类型（趋势 %d），%d 步、%d 次推翻' % (
            t['level'], t['units'], t['trends'], len(player.sl_override['steps']), over)
    if player.an5 is None:
        return '不生成'
    if not player.sl_steps:
        return '不生成（%s 的线段太少，分不出同级别的走势类型）' % freq
    tr = player.an5.same_level_tracker
    done = [u for u in tr.units if u.spec.end is not None]
    over = sum(1 for st in player.sl_steps if st['a11'] == 'over')
    return '%s 同级别分解（数据同 Step 5），%d 段走势类型（趋势 %d），窗口里 %d 步、%d 次推翻' % (
        freq, len(done), sum(1 for u in done if u.is_trend), len(player.sl_steps), over)


def make_player(code=DEFAULTS['code'], freq=DEFAULTS['freq'], start=None, end=None, name=None, source='local',
                mode='old', seg_start=None, seg_end=None, piv_freq=DEFAULTS['piv_freq'], piv_start=None,
                piv_end=None, data_from=None, data_to=None, ml_freqs=DEFAULTS['ml_freqs'], ml_start=None, ml_end=None,
                ml_top=None, bt=DEFAULTS['bt']):
    """取数、计算，返回 (AlgorithmPlayer, ReplayInfo)。数据不够、窗口不对时抛 ValueError；本地没有这只股票时
    抛 FileNotFoundError（数据源的异常原样抛出）。Step 9、Step 10 取不到最小周期的数据时不生成这一页，原因写在说明里。
    bt：Step 10 重放的程式（'B3@5min'、'B3+x@30min'、'SL@5min'、'L38@5min'、'L39@5min'……），'' 不生成。"""
    code = normalize_code(code)
    if freq not in FREQS or (piv_freq and piv_freq not in FREQS):
        raise ValueError('周期只能是 %s' % ' '.join(FREQS))
    src = data_source(source)
    cfg = ChanConfig(stroke_mode=mode)
    an = ChanAnalyzer.from_dataframe(src.get_bars(code, freq, start=data_from, end=data_to), cfg, symbol=code,
                                     freq=freq)
    bars = an.raw_bars
    if len(bars) < 10:
        raise ValueError('%s %s 只有 %d 根K线，太少了' % (code, freq, len(bars)))
    std = (code == DEFAULTS['code'] and freq == DEFAULTS['freq'] and isinstance(src, LocalCsvSource)
           and not (data_from or data_to))
    a, b = resolve_window(bars, start, end, WINDOW, (DEFAULTS['start'], DEFAULTS['end']) if std else None)
    if b - a < 5:
        raise ValueError('Step 1–3 的窗口太短：#%d–#%d；%s 的数据范围是 %s' % (
            a, b, code, span_text(bars, 0, len(bars) - 1, freq)))
    sa, sb = resolve_window(bars, seg_start, seg_end, SEG_WINDOW,
                            (DEFAULTS['seg_start'], DEFAULTS['seg_end']) if std else None)
    seg = (sa, sb) if sb > sa else None
    piv, pw = None, None
    if piv_freq:
        piv = ChanAnalyzer.from_dataframe(src.get_bars(code, piv_freq, start=data_from, end=data_to), cfg,
                                          symbol=code, freq=piv_freq)
        if len(piv.raw_bars) < 10:
            piv = None
        else:
            pw = resolve_window(piv.raw_bars, piv_start, piv_end, len(piv.raw_bars), (0, len(piv.raw_bars) - 1))
    name = default_name(code) if name is None else name
    mfs = ml_freq_list(ml_freqs)
    rc_data, sl_data, mw, mtop, ml_line = None, None, None, '', '不生成'
    if mfs:
        try:
            got, mw, mtop = make_ml_data(src, code, name, cfg, mfs, ml_start, ml_end, ml_top, data_from, data_to)
            if got is None:
                ml_line = '不生成（%s 的K线太少）' % mfs[0]
            else:
                rc_data, sl_data = got['rc'], (got['sl'] or {})
                m = rc_data['meta']
                ml_line = '只在 %s K线上画线段，递归出 %s；K线 #%d–#%d（%s → %s），%d 根；到 %s 有中枢，%d 步' % (
                    mfs[0], '/'.join(m['levels']), mw[0], mw[1], m['from'], m['to'], mw[1] - mw[0] + 1, mtop,
                    len(rc_data['steps']))
        except Exception as e:                    # 取不到 1 分钟数据（例如 tushare 没有分钟线权限）不影响其它标签页
            ml_line = '不生成（%s：%s）' % (e.__class__.__name__, e)
    bt_data, bt_line = None, '不生成'
    if bt and mfs:
        try:
            bt_data = make_bt_data(src, code, name, cfg, mfs, bt, data_from, data_to)
            if bt_data is None:
                bt_line = '不生成（%s 的K线太少）' % mfs[0]
            elif not bt_data:
                bt_data, bt_line = None, '不生成（%s 在这段数据上没有任何决定）' % bt
            else:
                g = bt_data['meta']
                bt_line = '%s，%d 个决定、%d 笔交易，总收益 %.1f%%（买入持有 %.1f%%）' % (
                    g['strategy'], len(bt_data['steps']), g['metrics']['trades'], g['metrics']['total'] * 100,
                    (g['metrics']['bench'] or 0) * 100)
        except Exception as e:
            bt_line = '不生成（%s：%s）' % (e.__class__.__name__, e)
    elif bt:
        bt_line = '不生成（没有联立的周期）'
    player = AlgorithmPlayer(an, a, b, name=name, seg_window=seg, pivot_analyzer=piv, piv_window=pw,
                             bt_data=bt_data, rc_data=rc_data, sl_data=sl_data)
    long_note = '（窗口较长，K线会很细；150–200 根比较合适）' if b - a + 1 > 400 else ''
    lines = ('Step 1–3：' + span_text(bars, a, b, freq) + long_note,
             'Step 4  ：' + (span_text(bars, sa, sb, freq) if seg else '不生成'),
             'Step 5  ：' + (span_text(piv.raw_bars, pw[0], pw[1], piv_freq) if piv is not None else '不生成'),
             'Step 9  ：' + ml_line,
             'Step 10 ：' + bt_line,
             'Step 11 ：' + sl_line(player, piv_freq))
    doc = (std and mode == 'old' and piv_freq == DEFAULTS['piv_freq'] and mfs == tuple(DEFAULTS['ml_freqs'])
           and ml_start is None and ml_end is None and not ml_top and bt == DEFAULTS['bt'])
    return player, ReplayInfo(code, name, freq, piv_freq if piv is not None else '', (a, b), seg,
                              pw if piv is not None else None, doc, lines, mw, mtop, bt if bt_data is not None else '')
