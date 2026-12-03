# -*- coding: utf-8 -*-
"""
划分从哪根K线开始（2026-11-28）。

L78 第8段：实际划分没必要从上市第一天开始，一般从图上近期的最高或最低点开始；但要对一波行情有明确的分析，就要从这波
行情的起点开始。数据一般是"最近 N 根"，第一根落在哪里是任意的：从它开始，开头划出的笔、线段、走势可能只是实际的一部分，
而且级别越高影响越久（603052.SH 上实测：从 2023-08-14 和从 2024-05-08 起算，线段两天后就一样，1 分钟走势要半年，5 分钟
走势要一年九个月，Step 9 文档第 4.5 节）。数据窗口每天往后挪一天，第一根也跟着挪，开头一截的划分就天天变。

extreme_start 在数据前段挑一个显著的高低点做起点（ChanConfig.start_at）：
    · 候选：前 head（默认 1/4）根K线里的最高点和最低点（同价取先出现的）；
    · 挑法：此后一直没被越过的那个——它是其后整波走势的起点；两个都没被越过（数据的最高、最低点都在前段），取先出现的；
      两个都被越过了，取更久才被越过的；同样久取先出现的。先被越过的常常只是半截：例如数据从一段下跌的半中间开始，前段的
      最低点在前段的末尾、跌势还没完，它很快就被跌破，而前段的最高点（第一根附近）此后一直没被越过，起点就留在开头；先跌后
      涨的，前段的最低点此后不再被跌破，起点就是那个最低点（603052.SH：2024-02-06 的 11.40，而不是 2024-01-04 的 27.01，
      后者 2024-10 就被越过了）。
    · 实现约定："前段"取 1/4：既要留够起点之后的数据（高级别要很长的一截才对齐），又要让起点落在一个够大的转折点上。
    问题（2026-11-30 实测）：窗口随日期挪，起点就会换。603228.SH 仿图表服务（截到当日的最近 19.2 万根）从 2026-06-18 到
    10-30 每 10 个交易日看一次，7-31 起点从 2023-06-02 换到 2024-02-05，那一下已确认的 1 分钟走势 167 段里变了 31 段、
    5 分钟走势 15 段里变了 12 段；起点不换的几次，已确认的一段都没变。

date_start（2026-12-01，图表服务给了开始日期时用它）：起点按开始日期固定——你给一个日期，划分从那天的最高点或最低点开始，换结束日期起点不变。
    · 那天的最高点和最低点里，取此前更久没出现过的那个：那天是新低（此前更久没有更低的价格）就从最低点开始，是新高就从
      最高点开始；一样久取当天先出现的。只看这天和它之前的K线，所以换结束日期、换数据窗口都不变（L78 第8段：要分析一波
      行情，就从这波行情的起点开始；作者举的也是具体某天的点位，"7月6日的3563点"）。
    · 那天不是交易日就用其后的第一个交易日；在数据最后一天之后返回 None。
    · "此前"往回看多少由数据决定：图表服务取数时从开始日期往前留 60 个交易日（START_LOOKBACK_DAYS），所以结果固定。
"""
from typing import NamedTuple, Optional, Tuple

import numpy as np
import pandas as pd

HEAD = 0.25     # 在数据的前多少（比例）里挑起点
START_LOOKBACK_DAYS = 60   # 按开始日期挑时，开始日期之前留多少个交易日（判断那天是新高还是新低、图上看前面的走势）


class StartPoint(NamedTuple):
    """划分的起点。index：K线序号（从 0 起）；kind：'top' 最高点 / 'bottom' 最低点；price：价格；
    held：此后多少根K线没被越过（broken 为 False 时一直到数据末尾都没被越过，held 就是到末尾的根数）；
    head：在前多少根里挑的（按开始日期挑时是那天的根数）；other：另一个候选 (序号, 价格, held, broken)；
    day：按开始日期挑的（date_start）是哪一天（'YYYY-MM-DD'，按数据前段挑的为 ''）；asked：你给的开始日期；
    since：此前多少根K线里没有更极端的价格（按开始日期挑时用）；other_since：另一个候选的。"""
    index: int
    kind: str
    price: float
    held: int
    broken: bool
    head: int
    other: tuple = ()
    day: str = ''
    asked: str = ''
    since: int = 0
    other_since: int = 0

    @property
    def is_top(self) -> bool:
        return self.kind == 'top'

    def describe(self, times=None, decimals: int = 2) -> str:
        """人读的说明（图表服务的说明行用）。times：K线时间序列（给了就写出时间）；decimals：价格写几位小数。"""
        at = ('%s 的' % _fmt_time(times[self.index])) if times is not None else '第 %d 根K线的' % self.index
        what = '最高点' if self.is_top else '最低点'
        keep = ('此后没有再%s' % ('越过' if self.is_top else '跌破')) if not self.broken else \
            ('此后 %s 根K线才被%s' % (format(self.held, ','), '越过' if self.is_top else '跌破'))
        if self.day:
            other = '最低点' if self.is_top else '最高点'
            if self.since != self.other_since:
                why = '此前 %s 根K线里没有更%s的，%s是 %s 根' % (format(self.since, ','), '高' if self.is_top else '低', other,
                                                       format(self.other_since, ','))
            else:
                why = '与%s一样此前 %s 根K线里都没有更极端的，取当天先出现的' % (other, format(self.since, ','))
            asked = '' if self.asked in ('', self.day) else '（%s 不是交易日，用其后的第一个交易日）' % self.asked
            return '划分从 %s%s %.*f 开始（开始日期 %s%s 那天的%s：%s；%s；之前的 %s 根K线不参与划分，L78 第8段）' % (
                at, what, decimals, self.price, self.day, asked, what, why, keep, format(self.index, ','))
        head = '1/4' if HEAD == 0.25 else '%d%%' % round(100 * HEAD)
        other_broken = self.other[3] if len(self.other) > 3 else True
        why = ('此后没被越过的那个' if other_broken else '此后都没被越过，取先出现的') if not self.broken else \
            '此后都被越过了，取更久才被越过的'
        return '划分从 %s%s %.*f 开始（数据前 %s 的最高点、最低点里%s，%s；之前的 %s 根K线不参与划分，L78 第8段）' % (
            at, what, decimals, self.price, head, why, keep, format(self.index, ','))


def _fmt_time(t) -> str:
    try:
        return t.strftime('%Y-%m-%d %H:%M')
    except AttributeError:
        return str(t)[:16]


def _held(arr: np.ndarray, i: int, up: bool) -> tuple:
    """第 i 根之后多少根没被越过：(根数, 被越过了没有)。up：最高点（越过 = 更高），否则最低点（越过 = 更低）。"""
    rest = arr[i + 1:]
    hit = np.flatnonzero(rest > arr[i]) if up else np.flatnonzero(rest < arr[i])
    if len(hit):
        return int(hit[0]) + 1, True
    return len(arr) - i, False


def extreme_start(df, head: float = HEAD, decimals: int = 2) -> Optional[StartPoint]:
    """在数据前段挑划分的起点（模块说明）。df：有 high、low 两列的K线表（normalize_frame 之后的表），或者
    (highs, lows) 两个序列；decimals：价格精度（与 ChanConfig.price_decimals 相同，比较前先四舍五入）。
    数据不足 3 根返回 None。"""
    if isinstance(df, tuple):
        hi, lo = (np.asarray(x, dtype=float) for x in df)
    else:
        hi, lo = df['high'].to_numpy(dtype=float), df['low'].to_numpy(dtype=float)
    hi, lo = np.round(hi, decimals), np.round(lo, decimals)
    n = len(hi)
    if n < 3:
        return None
    m = max(1, min(n, int(n * head)))
    h, l = int(np.argmax(hi[:m])), int(np.argmin(lo[:m]))          # 同价取先出现的
    (ht, hb), (lt, lb) = _held(hi, h, True), _held(lo, l, False)
    top = StartPoint(h, 'top', float(hi[h]), ht, hb, m, (l, float(lo[l]), lt, lb))
    bottom = StartPoint(l, 'bottom', float(lo[l]), lt, lb, m, (h, float(hi[h]), ht, hb))
    key = lambda p: (not p.broken, p.held if p.broken else 0, -p.index)      # noqa: E731  没被越过的优先，其次更久，其次更早
    return top if key(top) >= key(bottom) else bottom


def _times(df) -> pd.Series:
    return pd.to_datetime(df['time'] if 'time' in df else df['trade_time']).reset_index(drop=True)


def parse_day(day) -> Optional[pd.Timestamp]:
    """开始日期：'YYYYMMDD'、'YYYY-MM-DD' 或 Timestamp → 那天 0 点；写得不对返回 None。"""
    try:
        s = str(day).strip().replace('-', '').replace('/', '')
        if isinstance(day, str) and not (len(s) == 8 and s.isdigit()):
            return None
        return pd.Timestamp(s if isinstance(day, str) else day).normalize()
    except (ValueError, TypeError):
        return None


def day_range(df, day) -> Optional[Tuple[int, int]]:
    """开始日期 day 在数据里的那个交易日：(第一根, 最后一根之后) 的序号；那天不是交易日就是其后第一个交易日；
    在数据最后一天之后（或日期写得不对）返回 None。"""
    d = parse_day(day)
    if d is None:
        return None
    t = _times(df)
    days = t.dt.normalize().to_numpy()
    a = int(np.searchsorted(days, np.datetime64(d), side='left'))
    if a >= len(days):
        return None
    b = int(np.searchsorted(days, days[a], side='right'))
    return a, b


def lookback_start(df, day, days: int = START_LOOKBACK_DAYS) -> Optional[int]:
    """开始日期之前留 days 个交易日：保留部分的第一根K线的序号（那个交易日的第一根；之前不够 days 个交易日时为 0）。
    按交易日数，不按根数，各周期、缺几根K线的日子都一样。开始日期在数据最后一天之后（或写得不对）返回 None。"""
    rng = day_range(df, day)
    if rng is None:
        return None
    d = _times(df).dt.normalize().to_numpy()
    before = np.unique(d[:rng[0]])
    if len(before) <= days:
        return 0
    return int(np.searchsorted(d, before[-days], side='left'))


def _since(arr: np.ndarray, i: int, up: bool) -> int:
    """第 i 根之前多少根里没有更极端的价格：往回数到更高（up）/ 更低的那一根为止，没有就是 i（到数据开头）。"""
    prev = arr[:i]
    hit = np.flatnonzero(prev > arr[i]) if up else np.flatnonzero(prev < arr[i])
    return i - int(hit[-1]) - 1 if len(hit) else i


def date_start(df, day, decimals: int = 2) -> Optional[StartPoint]:
    """开始日期那天的最高点或最低点做划分的起点（模块说明）：取此前更久没出现过的那个，一样久取当天先出现的。
    df：有 time（或 trade_time）、high、low 列的K线表；day：'YYYYMMDD'、'YYYY-MM-DD' 或 Timestamp；
    decimals：价格精度（同 extreme_start）。那天在数据最后一天之后返回 None。"""
    rng = day_range(df, day)
    if rng is None:
        return None
    a, b = rng
    hi = np.round(df['high'].to_numpy(dtype=float), decimals)
    lo = np.round(df['low'].to_numpy(dtype=float), decimals)
    h = a + int(np.argmax(hi[a:b]))                                  # 同价取先出现的
    l = a + int(np.argmin(lo[a:b]))
    sh, sl = _since(hi, h, True), _since(lo, l, False)
    (ht, hb), (lt, lb) = _held(hi, h, True), _held(lo, l, False)
    name = _times(df).iloc[a].strftime('%Y-%m-%d')
    asked = parse_day(day).strftime('%Y-%m-%d')
    top = StartPoint(h, 'top', float(hi[h]), ht, hb, b - a, (l, float(lo[l]), lt, lb), name, asked, sh, sl)
    bottom = StartPoint(l, 'bottom', float(lo[l]), lt, lb, b - a, (h, float(hi[h]), ht, hb), name, asked, sl, sh)
    if sh != sl:
        return top if sh > sl else bottom
    return top if h <= l else bottom
