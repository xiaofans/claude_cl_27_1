# -*- coding: utf-8 -*-
"""
K线对象：原始K线 RawBar（值对象，不可变）与合并K线 MergedBar（包含处理的结果）。

L62 第3段："图中的小线段代表的是K线，这里不分阳线阴线，只看K线高低点。"
所以形态学只用 high / low；open / close / volume 留给动力学（MACD、分型力度 L82）和展示。
"""
from dataclasses import dataclass
from typing import Any, Optional

from .enums import Direction, Inclusion


# ============================================================================ 原始K线
@dataclass(frozen=True)
class RawBar:
    """一根已经走完的原始K线（值对象，创建后不可修改）。

    index：在原始序列中的序号（从 0 开始，连续）；引擎内部一律用序号定位，时间只用于展示和跨周期对齐。
    time ：K线时间标签。约定为这根K线的结束时刻（tushare 分钟线即如此；日线约定为当日 15:00）。
    """
    index: int
    time: Any
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    def __post_init__(self):
        if self.high < self.low:
            raise ValueError('K线最高价低于最低价: index=%s high=%s low=%s' % (self.index, self.high, self.low))

    @property
    def is_flat(self) -> bool:
        """一字线（最高 = 最低）。按原文定义照常参与包含处理，不做特殊对待。"""
        return self.high == self.low


def make_raw_bar(index: int, time: Any, open_: float, high: float, low: float, close: float,
                 volume: float = 0.0, decimals: int = 2) -> RawBar:
    """按价格精度约定（ChanConfig.price_decimals，L59）规整价格后创建 RawBar。"""
    r = lambda x: round(float(x), decimals)
    return RawBar(index, time, r(open_), r(high), r(low), r(close), float(volume or 0.0))


def inclusion_of(high: float, low: float, new_high: float, new_low: float) -> Inclusion:
    """判断新K线 [new_low, new_high] 与已有K线 [low, high] 的包含关系（L62 第7段、L65）。

    包含 = 一根K线的高低点全在另一根的范围里，边界相等也算（等价于"不严格地落在里面"）。
    两根区间完全相同时，按"新K线被包含"处理（两种说法合并结果一样）。
    """
    if new_high <= high and new_low >= low:
        return Inclusion.NEW_INSIDE
    if new_high >= high and new_low <= low:
        return Inclusion.NEW_COVERS
    return Inclusion.NONE


# ============================================================================ 合并K线
class MergedBar:
    """包含处理后的K线（L62、L65）。

    一根 MergedBar 对应原始序列中连续的一段 [raw_start, raw_end]（没有发生包含时就是一根）。

    direction       本K线相对前一根合并K线的方向。包含处理后相邻K线没有包含关系，高点、低点必然
                    同升（UP）或同降（DOWN）——L62 图7 的"上升K线 / 下降K线"。第一根为 None。
                    方向在本K线生成时就确定，之后吸收再多原始K线也不会改变（见 docs/step01 推论2）。
    merge_direction 发生过合并时使用的方向（L65 的"向上 / 向下"），没合并过为 None。
    high_raw/low_raw 最高价、最低价来自哪根原始K线（同价取先出现的）。分型的"顶""底"落在哪根
                    原始K线上，就看它们；新笔的K线计数（L81 答疑）也要用到。
    final           是否已定型：只有最后一根合并K线可能继续吸收原始K线，其余都已定型（当下性，L65）。
    """
    __slots__ = ('index', 'high', 'low', 'open', 'close', 'volume',
                 'raw_start', 'raw_end', 'high_raw', 'low_raw',
                 'start_time', 'end_time', 'high_time', 'low_time',
                 'direction', 'merge_direction', 'final')

    def __init__(self, index: int, raw: RawBar, direction: Optional[Direction]):
        self.index = index
        self.high = raw.high
        self.low = raw.low
        self.open = raw.open
        self.close = raw.close
        self.volume = raw.volume
        self.raw_start = self.raw_end = raw.index
        self.high_raw = self.low_raw = raw.index
        self.start_time = self.end_time = raw.time
        self.high_time = self.low_time = raw.time
        self.direction = direction
        self.merge_direction = None          # type: Optional[Direction]
        self.final = False

    # ------------------------------------------------------------------ 合并
    def absorb(self, raw: RawBar, direction: Direction) -> None:
        """把一根与本K线有包含关系的原始K线并进来（L62 第7段、L65 第3段）。

        向上（高高）：高点取两者较高者，低点取两者较高者 —— 即 [max(d), max(g)]
        向下（低低）：高点取两者较低者，低点取两者较低者 —— 即 [min(d), min(g)]
        价格相同时保留先出现的那根原始K线作为极值来源。
        """
        if direction is Direction.UP:
            if raw.high > self.high:
                self.high, self.high_raw, self.high_time = raw.high, raw.index, raw.time
            if raw.low > self.low:
                self.low, self.low_raw, self.low_time = raw.low, raw.index, raw.time
        else:
            if raw.high < self.high:
                self.high, self.high_raw, self.high_time = raw.high, raw.index, raw.time
            if raw.low < self.low:
                self.low, self.low_raw, self.low_time = raw.low, raw.index, raw.time
        self.raw_end = raw.index
        self.end_time = raw.time
        self.close = raw.close
        self.volume += raw.volume
        self.merge_direction = direction

    # ------------------------------------------------------------------ 查询
    def inclusion_with(self, raw: RawBar) -> Inclusion:
        return inclusion_of(self.high, self.low, raw.high, raw.low)

    @property
    def raw_count(self) -> int:
        """本合并K线包含几根原始K线。"""
        return self.raw_end - self.raw_start + 1

    @property
    def is_merged(self) -> bool:
        return self.raw_end > self.raw_start

    def to_dict(self) -> dict:
        return {
            'index': self.index, 'high': self.high, 'low': self.low, 'open': self.open, 'close': self.close,
            'raw_start': self.raw_start, 'raw_end': self.raw_end,
            'high_raw': self.high_raw, 'low_raw': self.low_raw,
            'direction': None if self.direction is None else int(self.direction),
            'merge_direction': None if self.merge_direction is None else int(self.merge_direction),
            'final': self.final,
        }

    def __repr__(self) -> str:
        d = '-' if self.direction is None else ('↑' if self.direction is Direction.UP else '↓')
        m = '' if self.merge_direction is None else (' 合并%s' % self.merge_direction.label)
        return 'MergedBar#%d[%s %s~%s raw %d-%d%s%s]' % (
            self.index, d, self.low, self.high, self.raw_start, self.raw_end, m, '' if self.final else ' 未定型')
