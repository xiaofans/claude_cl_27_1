# -*- coding: utf-8 -*-
"""
Move —— "一段走势"的共同接口：笔、线段、各级别走势类型都是 Move（架构文档 4.2）。

为什么要这个接口：L17 中枢的定义是"三段连续次级别走势的重叠"，它不关心这三段是线段还是走势类型；
L84 的递归 f2 也只要求"次级别走势"。所以中枢检测、走势类型构造只认 Move，
喂线段得到最低级别中枢（L63），喂 1 分钟走势类型得到 5 分钟中枢（L35）——递归不需要任何特殊代码。

端点是转折点：笔的端点是分型（Fractal），线段、走势类型的端点也是笔的端点，所以同样是分型。
"""
from abc import ABC, abstractmethod
from typing import Tuple

from .enums import Direction


class Move(ABC):
    """一段走势。子类必须给出 start、end、is_confirmed；其余由端点推出，子类可以覆盖。"""
    __slots__ = ()

    @property
    @abstractmethod
    def start(self):
        """起点（转折点，带 price / index / raw_index / time）。"""

    @property
    @abstractmethod
    def end(self):
        """终点。"""

    @property
    @abstractmethod
    def is_confirmed(self) -> bool:
        """是否已确认（以后不会再变）。最后一段永远是暂定的（L65、L69 当下性）。"""

    # ------------------------------------------------------------------ 由端点推出
    @property
    def direction(self) -> Direction:
        return Direction.UP if self.end.price > self.start.price else Direction.DOWN

    @property
    def high(self) -> float:
        """段内最高价。笔、线段的端点就是段内极值，所以就是两端中较高的那个。"""
        return max(self.start.price, self.end.price)

    @property
    def low(self) -> float:
        return min(self.start.price, self.end.price)

    @property
    def span(self) -> Tuple[int, int]:
        """覆盖的合并K线序号（起点分型中间K线 → 终点分型中间K线）。"""
        return self.start.index, self.end.index

    @property
    def raw_span(self) -> Tuple[int, int]:
        """覆盖的原始K线序号（起点极值所在K线 → 终点极值所在K线）。"""
        return self.start.raw_index, self.end.raw_index

    def overlaps(self, other: 'Move') -> bool:
        """两段走势的价格区间是否有重叠（中枢、线段前三笔重叠都要用）。"""
        return max(self.low, other.low) <= min(self.high, other.high)
