# -*- coding: utf-8 -*-
"""
Resampler —— A 股K线周期合成：1 分钟 → 5 / 15 / 30 / 60 / 120 分钟、日、周、月。

为什么要自己合成：多级别分析（L63 显微镜、L81 多级别联立）需要同一只股票、同一份数据的多个周期，
从同一份 1 分钟数据合成，各周期之间严格一致，不会因为数据源不同出现错价（L78 提醒过分钟数据的错价）。

分钟周期按交易时段对齐（与通达信、tushare 的分钟线一致）：
    上午 09:30–11:30、下午 13:00–15:00，共 240 个交易分钟；
    K线标在结束时刻：5 分钟 09:35、09:40 … 11:30、13:05 … 15:00（每天 48 根）；
    30 分钟 10:00、10:30、11:00、11:30、13:30、14:00、14:30、15:00（每天 8 根）；
    09:30 那一根（集合竞价）并入第一根。
日线标在当天 15:00；周线、月线标在该周（月）最后一个交易日的 15:00。
"""
import numpy as np
import pandas as pd

from .base import STANDARD_COLUMNS, normalize_frame

MINUTE_FREQS = {'1min': 1, '5min': 5, '15min': 15, '30min': 30, '60min': 60, '120min': 120}
DAY_FREQS = ('D', 'W', 'M')
_AGG = {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}


class Resampler:
    """把分钟线合成为更大周期。输入、输出都是统一格式的K线表（见 data.base）。"""

    @staticmethod
    def supported() -> list:
        return list(MINUTE_FREQS) + list(DAY_FREQS)

    @classmethod
    def resample(cls, df: pd.DataFrame, freq: str) -> pd.DataFrame:
        df = normalize_frame(df)
        if freq == '1min' or len(df) == 0:
            return df
        if freq in MINUTE_FREQS:
            labels = cls._minute_labels(df['time'], MINUTE_FREQS[freq])
        elif freq in DAY_FREQS:
            labels = cls._day_labels(df['time'], freq)
        else:
            raise ValueError('不支持的周期 %r，可选：%s' % (freq, cls.supported()))
        out = df.groupby(labels.values, sort=True).agg(_AGG)
        out.index.name = 'time'
        return out.reset_index()[STANDARD_COLUMNS]

    @staticmethod
    def _minute_labels(t: pd.Series, n: int) -> pd.Series:
        """每根分钟K线 → 它所属的 n 分钟K线的结束时刻。"""
        hm = (t.dt.hour * 60 + t.dt.minute).values
        am = hm <= 11 * 60 + 30
        m = np.where(am, hm - (9 * 60 + 30), 120 + hm - 13 * 60)      # 第几个交易分钟（09:31 = 1 … 15:00 = 240）
        m = np.clip(m, 0, 240)
        end = np.minimum(np.maximum(1, np.ceil(m / n)).astype(int) * n, 240)
        clock = np.where(end <= 120, 9 * 60 + 30 + end, 13 * 60 + (end - 120))
        day = t.dt.normalize()
        return day + pd.to_timedelta(clock, unit='m')

    @staticmethod
    def period_key(t, freq: str):
        """一根K线（时间 t = 它的结束时刻）属于哪一根 freq 周期的K线，返回那根K线的键（可比较相等的元组）。
        与 resample 的分组完全一致；逐根处理（例如逐根计算大周期的 MACD）时用，避免每根都构造 DataFrame。"""
        if freq in MINUTE_FREQS:
            n = MINUTE_FREQS[freq]
            hm = t.hour * 60 + t.minute
            m = hm - (9 * 60 + 30) if hm <= 11 * 60 + 30 else 120 + hm - 13 * 60
            m = min(max(m, 0), 240)
            end = min(max(1, -(-m // n)) * n, 240)
            return t.year, t.month, t.day, end
        if freq == 'D':
            return t.year, t.month, t.day
        if freq == 'W':
            iso = t.isocalendar()
            return iso[0], iso[1]
        if freq == 'M':
            return t.year, t.month
        raise ValueError('不支持的周期 %r，可选：%s' % (freq, Resampler.supported()))

    @staticmethod
    def _day_labels(t: pd.Series, freq: str) -> pd.Series:
        day = t.dt.normalize()
        if freq == 'D':
            key = day
        elif freq == 'W':
            iso = day.dt.isocalendar() if hasattr(day.dt, 'isocalendar') else None
            if iso is not None:
                key = iso['year'].astype(int) * 100 + iso['week'].astype(int)
            else:                                                      # 老版本 pandas
                key = day.dt.year * 100 + day.dt.week
        else:
            key = day.dt.year * 100 + day.dt.month
        last_day = day.groupby(key.values).transform('max')           # 该周期最后一个交易日
        return last_day + pd.Timedelta(hours=15)
