# -*- coding: utf-8 -*-
"""
Stage —— 流水线处理组件的公共基类。

整套计算是一条流水线：原始K线 → 合并K线 → 分型 → 笔 → 线段 → 中枢 → 走势类型 → 背驰 → 买卖点。
每一级是一个 Stage：

    · 持有自己的输出序列 items（合并K线、分型、笔……）；
    · update(...) 消化下一级的一次变化，更新自己的输出，并把"自己哪里变了"返回给上一级；
    · 当下性（L65、L69）：输出序列只有尾部可能变化（暂定），前面的已经确认、永不再改。
      各级用不同的方式标记这一点（合并K线的 final、分型一经出现即确认、笔的最后一笔暂定……）。

基类只规定公共的访问方式（len / 下标 / 迭代 / reset），具体 update 的参数由各级自己决定，
因为每一级"消化的变化"不同：合并器吃一根原始K线，分型检测器吃一次合并事件，以此类推。
"""
from abc import ABC, abstractmethod
from typing import Generic, Iterator, List, TypeVar

T = TypeVar('T')


class Stage(ABC, Generic[T]):
    name = 'stage'

    def __init__(self, config=None):
        from ..config import ChanConfig
        self.config = config if config is not None else ChanConfig()
        self._items = []  # type: List[T]

    @property
    def items(self) -> List[T]:
        """本级的输出序列（只读使用；修改请走 update）。"""
        return self._items

    def reset(self) -> None:
        self._items.clear()

    @abstractmethod
    def update(self, *args, **kwargs):
        """消化下一级的一次变化。返回值描述本级的变化（具体类型见子类）。"""

    def __len__(self) -> int:
        return len(self._items)

    def __getitem__(self, i):
        return self._items[i]

    def __iter__(self) -> Iterator[T]:
        return iter(self._items)
