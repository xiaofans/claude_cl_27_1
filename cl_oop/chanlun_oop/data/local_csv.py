# -*- coding: utf-8 -*-
"""
LocalCsvSource —— 读本地 1 分钟K线（clfree/cl_testdata/<代码>.csv.gz），其它周期由 Resampler 合成。

cl_testdata 是 cl_fetch_testdata.py 从 tushare 抽样下载的 301 只股票，每只 96000 根 1 分钟K线
（2025-02-18 至 2026-10-09，不复权）。离线开发、单元测试、可视化都用它，结果可复现。

cl_testdata_long 是 cl_fetch_longdata.py 下载的 98 只股票，2019-01-02 至 2026-10-30 的 1 分钟K线（不复权，另带每个交易日的
复权因子 adj_factor）：LocalCsvSource.long() 读它，默认按 tushare 的官方算法前复权（adjust='qfq'；adjust=None 不复权）。
"""
import os
from typing import List, Optional

import pandas as pd

from .base import DataSource, default_testdata_dir, list_codes, long_testdata_dir, normalize_frame, qfq_frame, slice_frame
from .resample import Resampler


class LocalCsvSource(DataSource):

    def __init__(self, root: Optional[str] = None, adjust: Optional[str] = 'qfq'):
        self.root = root or default_testdata_dir()
        self.adjust = adjust

    @classmethod
    def long(cls, adjust: Optional[str] = 'qfq') -> 'LocalCsvSource':
        """2019 年至今的长数据（cl_testdata_long，专题 2）。"""
        return cls(long_testdata_dir(), adjust)

    def path_of(self, code: str) -> str:
        for ext in ('.csv.gz', '.csv'):
            p = os.path.join(self.root, code + ext)
            if os.path.exists(p):
                return p
        raise FileNotFoundError('本地没有 %s 的数据（目录 %s）' % (code, self.root))

    def available_codes(self) -> List[str]:
        return list_codes(self.root)

    def get_bars(self, code: str, freq: str = '1min', start=None, end=None) -> pd.DataFrame:
        raw = pd.read_csv(self.path_of(code))
        adjusted = self.adjust == 'qfq' and 'adj_factor' in raw.columns
        if adjusted:
            raw = qfq_frame(raw)
        df = normalize_frame(raw)
        df = slice_frame(df, start, end)
        out = Resampler.resample(df, freq)
        if adjusted:
            out.attrs['adjust'] = 'qfq'        # 回测器据此不再找除权缺口（Backtester）
        return out
