# -*- coding: utf-8 -*-
"""
BarAggregator —— 逐根把小周期K线合成大周期K线（Resampler 的增量版本，Step 9 多级别联立用）。

为什么要增量：多级别联立（L81 第25段"构成一个类似联立方程的东西"、L91 第12–17段的笔状态矩阵）要求各周期
在同一个"当下"对齐——喂到第 i 根 1 分钟K线时，5 分钟、30 分钟图只能看到在此之前已经走完的K线。
批量的 Resampler 一次合成整张表，不知道"哪根大周期K线在什么时候走完"；这里逐根合成，走完一根就交出一根。

分组与 Resampler 完全相同（同一个 Resampler.period_key），所以把全部K线喂完、再 flush() 出最后一根，
结果与 Resampler.resample 逐根相同（测试检查）。

什么时候算"走完"：
    · 分钟周期、日线：这一组的结束时刻是已知的（5 分钟 09:35 … 15:00，30 分钟 10:00 … 15:00，日线 15:00），
      喂进来的K线时刻等于结束时刻就交出；
    · 周线、月线：哪一天是这一周（月）最后一个交易日事先不知道（节假日），等下一周（月）的第一根K线到来时才交出
      上一根——晚到一个周末，但只用到已经走完的数据，没有未来函数；
    · 任何周期：来了一根属于新一组的K线，而上一组还没交出（缺了最后几分钟的数据），先交出上一组。
交出的K线标在这一组的结束时刻，与 Resampler 相同：分钟周期是组的结束时刻，日线当天 15:00，
周线、月线是组里最后一个交易日的 15:00。
"""
from typing import Any, List, Optional

import pandas as pd

from .resample import DAY_FREQS, MINUTE_FREQS, Resampler


def _ts(t) -> pd.Timestamp:
    return t if isinstance(t, pd.Timestamp) else pd.Timestamp(t)


def bucket_end(t, freq: str) -> Optional[pd.Timestamp]:
    """时刻 t 的K线所属的 freq 组的结束时刻；周线、月线事先不知道，返回 None。"""
    t = _ts(t)
    if freq in MINUTE_FREQS:
        end = Resampler.period_key(t, freq)[3]
        clock = 9 * 60 + 30 + end if end <= 120 else 13 * 60 + (end - 120)
        return t.normalize() + pd.Timedelta(minutes=clock)
    if freq == 'D':
        return t.normalize() + pd.Timedelta(hours=15)
    return None


class AggBar:
    """合成中的一根大周期K线（交出时转成 dict，与 ChanAnalyzer.feed 接受的格式相同）。"""
    __slots__ = ('key', 'time', 'open', 'high', 'low', 'close', 'volume', 'first', 'last', 'count', 'last_day')

    def __init__(self, key, bar, index: int):
        self.key = key
        self.open, self.high, self.low, self.close = bar.open, bar.high, bar.low, bar.close
        self.volume = float(getattr(bar, 'volume', 0.0) or 0.0)
        self.first = self.last = index
        self.count = 1
        self.last_day = _ts(bar.time).normalize()
        self.time = None

    def add(self, bar, index: int) -> None:
        self.high = max(self.high, bar.high)
        self.low = min(self.low, bar.low)
        self.close = bar.close
        self.volume += float(getattr(bar, 'volume', 0.0) or 0.0)
        self.last = index
        self.count += 1
        self.last_day = max(self.last_day, _ts(bar.time).normalize())

    def to_dict(self) -> dict:
        return {'time': self.time, 'open': self.open, 'high': self.high, 'low': self.low, 'close': self.close,
                'volume': self.volume}


class BarAggregator:
    """逐根合成 freq 周期的K线。update(bar, index) 返回这一根之后交出的大周期K线（0 根、1 根，缺数据时可能 2 根），
    每根是 (dict, 第一根小周期K线的序号, 最后一根的序号)。bar 要有 time / open / high / low / close（RawBar 即可），
    time 是这根小周期K线的结束时刻。"""

    def __init__(self, freq: str):
        if freq not in MINUTE_FREQS and freq not in DAY_FREQS:
            raise ValueError('不支持的周期 %r，可选：%s' % (freq, Resampler.supported()))
        self.freq = freq
        self.cur = None                   # type: Optional[AggBar]
        self.count = 0                    # 已交出的根数
        self._end = None                  # 当前这一组的结束时刻（周线、月线为 None）

    def _close(self) -> tuple:
        b = self.cur
        end = bucket_end(b.last_day, self.freq) if self.freq not in MINUTE_FREQS else None
        if self.freq in MINUTE_FREQS:
            y, m, d, e = b.key
            clock = 9 * 60 + 30 + e if e <= 120 else 13 * 60 + (e - 120)
            end = pd.Timestamp(year=y, month=m, day=d) + pd.Timedelta(minutes=clock)
        elif end is None:                                     # 周线、月线：组里最后一个交易日的 15:00
            end = b.last_day + pd.Timedelta(hours=15)
        b.time = end
        self.cur = None
        self.count += 1
        return b.to_dict(), b.first, b.last

    def update(self, bar: Any, index: int) -> List[tuple]:
        t = _ts(bar.time)
        key = Resampler.period_key(t, self.freq)
        out = []
        if self.cur is not None and key != self.cur.key:      # 新的一组开始：上一组先交出（缺了最后几根的情形）
            out.append(self._close())
        if self.cur is None:
            self.cur = AggBar(key, bar, index)
            self._end = bucket_end(t, self.freq)
        else:
            self.cur.add(bar, index)
        if self._end is not None and t >= self._end:          # 到了组的结束时刻：交出
            out.append(self._close())
        return out

    @property
    def pending(self) -> Optional[AggBar]:
        """还没走完的那一根（当下的大周期K线），没有为 None。"""
        return self.cur

    def flush(self) -> List[tuple]:
        """数据结束时交出还没走完的那一根（只用于与 Resampler 对照；实时分析不应把没走完的K线当成走完的）。"""
        return [self._close()] if self.cur is not None else []


def aggregate_frame(df: pd.DataFrame, freq: str, flush: bool = True) -> pd.DataFrame:
    """用 BarAggregator 合成整张表（测试与对照用；结果应与 Resampler.resample 相同）。"""
    from .base import STANDARD_COLUMNS
    agg = BarAggregator(freq)
    rows = []
    for i, r in enumerate(df.itertuples(index=False)):
        rows.extend(x[0] for x in agg.update(r, i))
    if flush:
        rows.extend(x[0] for x in agg.flush())
    return pd.DataFrame(rows, columns=STANDARD_COLUMNS)
