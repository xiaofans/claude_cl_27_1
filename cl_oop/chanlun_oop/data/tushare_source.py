# -*- coding: utf-8 -*-
"""
TushareSource —— 适配器（Adapter）：把 clfree 现有的 ts_data_source.TSDataSource 接成 DataSource 接口。

为什么不重写取数：clfree 里已经有带会员 token、分页（每页 8000 行）的 TSDataSource，
还有并发、分段取数的 es_chart_fast.get_stock_info_freq。这里只做"接口转换 + 格式统一"，
token 和取数细节仍由原文件负责（新代码里不出现 token）。

    src = TushareSource()                       # 自动导入 clfree/ts_data_source.py
    df = src.get_bars('002440.SZ', '30min', start='20250101', end='20261016')
    df = src.get_bars('002440.SZ', 'D', start='20200101')

约定（与 clfree 现有流程一致）：
    · 分钟线不复权（tushare 分钟线 end_date 不含当天）；
    · 日线前复权（qfq），周线、月线由前复权日线合成（Resampler），保证与日线一致。
"""
import datetime
import os
import sys
from typing import Optional

import pandas as pd

from .base import DataSource, clfree_dir, normalize_frame, slice_frame, to_timestamp
from .resample import MINUTE_FREQS, Resampler

TUSHARE_MINUTE = ('1min', '5min', '15min', '30min', '60min')
_DEFAULT_SPAN_DAYS = {'1min': 60, '5min': 300, '15min': 700, '30min': 1400, '60min': 2800,
                      'D': 365 * 5, 'W': 365 * 12, 'M': 365 * 25}


class TushareSource(DataSource):

    def __init__(self, ts_ds=None, pages: int = 12, fast: bool = False, clfree_root: Optional[str] = None):
        """ts_ds：已有的 TSDataSource 实例（不给则自动导入并创建）；
        pages：分钟线取多少页（每页 8000 根；12 页约 400 个交易日的 1 分钟线）；
        fast：用 es_chart_fast.get_stock_info_freq 并发取数（分钟线可超过 12 页）。"""
        self._ts = ts_ds
        self.pages = pages
        self.fast = fast
        self.clfree_root = clfree_root or clfree_dir()

    @property
    def ts(self):
        if self._ts is None:
            if self.clfree_root not in sys.path:
                sys.path.insert(0, self.clfree_root)
            from ts_data_source import TSDataSource          # clfree 根目录下的现有文件
            self._ts = TSDataSource()
        return self._ts

    def get_bars(self, code: str, freq: str = 'D', start=None, end=None) -> pd.DataFrame:
        end_ts = to_timestamp(end) if end else pd.Timestamp(datetime.date.today())
        start_ts = to_timestamp(start) if start else end_ts - pd.Timedelta(days=_DEFAULT_SPAN_DAYS.get(freq, 365))
        s, e = start_ts.strftime('%Y%m%d'), end_ts.strftime('%Y%m%d')

        if freq in TUSHARE_MINUTE:
            df = self._fetch(code, s, e, freq, self.pages)
        elif freq == 'D':
            df = self._fetch(code, s, e, 'D', 1 + (end_ts - start_ts).days // 8000)
        elif freq in ('W', 'M'):
            df = Resampler.resample(self._fetch(code, s, e, 'D', 1 + (end_ts - start_ts).days // 8000), freq)
        elif freq in MINUTE_FREQS:                       # 120min 等 tushare 不直接提供的：由 1 分钟合成
            df = Resampler.resample(self._fetch(code, s, e, '1min', self.pages), freq)
        else:
            raise ValueError('不支持的周期 %r' % freq)
        return slice_frame(normalize_frame(df), start, end)

    def _fetch(self, code, s, e, freq, pages):
        if self.fast:
            if self.clfree_root not in sys.path:
                sys.path.insert(0, self.clfree_root)
            from es_chart_fast import get_stock_info_freq
            return get_stock_info_freq(self.ts, code, s, e, freq, page=pages)
        return self.ts.getStockInfoFreq(code, s, e, freq, page=pages)


def has_tushare_config() -> bool:
    """clfree 根目录下有 ts_data_source.py（即可以用 TushareSource）。"""
    return os.path.exists(os.path.join(clfree_dir(), 'ts_data_source.py'))
