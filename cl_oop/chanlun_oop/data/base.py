# -*- coding: utf-8 -*-
"""
数据层的公共部分：DataSource 抽象接口、K线表的统一格式。

所有数据源（tushare、本地 CSV、以后的通达信……）都输出同一种 DataFrame：

    time  open  high  low  close  volume        按 time 升序、无重复、RangeIndex

time 约定为这根K线的结束时刻：分钟线沿用 tushare 的标注（09:31 表示 09:30–09:31 这一分钟）；
日线、周线、月线标在最后一个交易日的 15:00。这样不同周期的K线可以直接按时间对齐（区间套要用）。
"""
import os
from abc import ABC, abstractmethod
from typing import List, Optional

import pandas as pd

STANDARD_COLUMNS = ['time', 'open', 'high', 'low', 'close', 'volume']
_TIME_CANDIDATES = ('time', 'trade_time', 'trade_date', 'date', 'datetime')


class DataSource(ABC):
    """K线数据源接口（依赖倒置：分析器只依赖这个抽象，不依赖 tushare 等具体实现）。"""

    @abstractmethod
    def get_bars(self, code: str, freq: str = 'D', start=None, end=None) -> pd.DataFrame:
        """返回统一格式的K线表。freq：'1min' '5min' '15min' '30min' '60min' 'D' 'W' 'M'。
        start / end：'YYYYMMDD'、'YYYY-MM-DD' 或 datetime；end 只给日期时包含当天。"""


# ============================================================================ 统一格式
def _pick_time_column(df: pd.DataFrame) -> str:
    for c in _TIME_CANDIDATES:
        if c not in df.columns:
            continue
        s = df[c]
        # TSDataSource 会加一列 'datetime' = 行号（整数），不是时间，要跳过
        if c == 'datetime' and pd.api.types.is_integer_dtype(s):
            continue
        return c
    raise KeyError('找不到时间列，候选：%s，实际列：%s' % (_TIME_CANDIDATES, list(df.columns)))


def _parse_time(s: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(s):
        return pd.to_datetime(s)
    text = s.astype(str).str.strip()
    if len(text) and text.str.match(r'^\d{8}$').all():          # tushare 日线 trade_date：YYYYMMDD
        return pd.to_datetime(text, format='%Y%m%d')
    return pd.to_datetime(text)


def normalize_frame(df: pd.DataFrame) -> pd.DataFrame:
    """把各种来源的K线表整理成统一格式（见模块说明）。已是统一格式的表原样返回一个副本。"""
    if df is None or len(df) == 0:
        return pd.DataFrame(columns=STANDARD_COLUMNS)
    tcol = _pick_time_column(df)
    out = pd.DataFrame({'time': _parse_time(df[tcol]).values})
    for c in ('open', 'high', 'low', 'close'):
        out[c] = pd.to_numeric(df[c], errors='coerce').values
    vcol = 'volume' if 'volume' in df.columns else ('vol' if 'vol' in df.columns else None)
    out['volume'] = pd.to_numeric(df[vcol], errors='coerce').fillna(0.0).values if vcol else 0.0

    # 只有日期、没有时刻的（日线等）：标到当天 15:00，即这根K线的结束时刻
    t = out['time']
    if len(t) and ((t.dt.hour == 0) & (t.dt.minute == 0) & (t.dt.second == 0)).all():
        out['time'] = t + pd.Timedelta(hours=15)

    out = out.dropna(subset=['high', 'low'])
    out = out.sort_values('time', kind='mergesort').drop_duplicates('time', keep='last')
    return out.reset_index(drop=True)[STANDARD_COLUMNS]


def to_timestamp(x, is_end: bool = False) -> Optional[pd.Timestamp]:
    """'YYYYMMDD' / 'YYYY-MM-DD' / datetime → Timestamp。is_end 且只给了日期时，取当天 23:59:59.999。"""
    if x is None or x == '':
        return None
    s = str(x).strip()
    date_only = len(s) in (8, 10) and ':' not in s
    ts = pd.to_datetime(s, format='%Y%m%d') if (len(s) == 8 and s.isdigit()) else pd.to_datetime(s)
    if is_end and date_only:
        ts = ts + pd.Timedelta(days=1) - pd.Timedelta(milliseconds=1)
    return ts


def slice_frame(df: pd.DataFrame, start=None, end=None) -> pd.DataFrame:
    """按时间截取（闭区间；end 只给日期时包含当天）。"""
    s, e = to_timestamp(start), to_timestamp(end, is_end=True)
    mask = pd.Series(True, index=df.index)
    if s is not None:
        mask &= df['time'] >= s
    if e is not None:
        mask &= df['time'] <= e
    return df[mask].reset_index(drop=True)


# ============================================================================ 路径
def package_dir() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # .../cl_oop/chanlun_oop


def project_dir() -> str:
    return os.path.dirname(package_dir())                                  # .../cl_oop


def clfree_dir() -> str:
    """clfree 根目录：环境变量 CLFREE_ROOT 优先，否则取 cl_oop 的上一级。"""
    return os.environ.get('CLFREE_ROOT') or os.path.dirname(project_dir())


def default_testdata_dir() -> str:
    """1 分钟测试数据目录：环境变量 CL_TESTDATA 优先，否则 clfree/cl_testdata。"""
    return os.environ.get('CL_TESTDATA') or os.path.join(clfree_dir(), 'cl_testdata')


def long_testdata_dir() -> str:
    """更长的 1 分钟数据目录（专题 2，2019 年至今，带复权因子）：环境变量 CL_TESTDATA_LONG 优先，否则 clfree/cl_testdata_long。"""
    return os.environ.get('CL_TESTDATA_LONG') or os.path.join(clfree_dir(), 'cl_testdata_long')


def qfq_frame(df: pd.DataFrame) -> pd.DataFrame:
    """tushare 的前复权（官方算法）：价格 × 当日复权因子 / 最后一个复权因子，保留两位小数；成交量不动。
    表里没有 adj_factor 列时原样返回。前复权以数据的最后一天为准，换了终点，之前的价格会整体缩放（收益率不变）。"""
    if 'adj_factor' not in df.columns:
        return df
    f = pd.to_numeric(df['adj_factor'], errors='coerce').ffill().bfill()
    if not len(f) or not f.notna().all():
        return df
    k = f / float(f.iloc[-1])
    out = df.copy()
    for c in ('open', 'high', 'low', 'close'):
        out[c] = (pd.to_numeric(df[c], errors='coerce') * k).round(2)
    return out


def list_codes(root: Optional[str] = None) -> List[str]:
    root = root or default_testdata_dir()
    if not os.path.isdir(root):
        return []
    names = [n for n in os.listdir(root) if n.endswith('.csv.gz') or n.endswith('.csv')]
    return sorted({n.split('.csv')[0] for n in names if not n.startswith('_')})
