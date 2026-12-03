# -*- coding: utf-8 -*-
"""
Step 1：K线包含处理（L62、L65）。

    KLineMerger.update(raw)  逐根处理原始K线，返回一个 MergeEvent 说明做了什么。

算法（顺序原则，L65 第4段）：
    拿新原始K线与"最后一根合并K线"比较——
      · 无包含：新K线成为一根新的合并K线；它相对前一根的方向此时确定（高低点同升为向上，同降为向下）；
      · 有包含：按方向并入最后一根合并K线。方向按 L65 第6段的严格定义：
            设第 n 根（最后一根合并K线）与第 n+1 根（新K线）有包含、第 n 根与第 n-1 根无包含，
            若 gn >= g(n-1) 为向上，若 dn <= d(n-1) 为向下。
        向上取 [max(d), max(g)]，向下取 [min(d), min(g)]。
    合并后的新K线继续与下一根原始K线比较（包含不满足传递律，所以必须这样一根一根顺序处理）。

复杂度 O(n)：每根原始K线只与最后一根合并K线比较一次。
"""
from typing import Iterable, List, NamedTuple, Optional, Tuple

from .bar import MergedBar, RawBar
from .enums import Direction, Inclusion, MergeAction
from .stage import Stage


class MergeEvent(NamedTuple):
    """一次包含处理的结果（给上一级的分型检测器用，也给可视化回放用）。

    action     NEW：生成了新合并K线；MERGE：并入了最后一根合并K线
    raw        本次处理的原始K线
    bar        新生成的 / 被并入的那根合并K线（对象引用；最后一根以后还可能继续变化）
    direction  NEW：新K线相对前一根的方向（第一根为 None）；MERGE：合并所用的方向
    inclusion  新K线与最后一根合并K线的包含关系
    after      本次处理之后那根合并K线的 (high, low)（当时的快照，不随以后的合并改变）
    before     MERGE 时，合并前那根合并K线的 (high, low)；NEW 时，前一根合并K线的 (high, low)（第一根为 None）
    basis      MERGE 时判定方向所比较的两个高点 (g(n), g(n-1))（L65 第6段）；
               序列起点没有第 n-1 根、按 first_merge_direction 约定时为 None
    """
    action: MergeAction
    raw: RawBar
    bar: MergedBar
    direction: Optional[Direction]
    inclusion: Inclusion
    after: Tuple[float, float]
    before: Optional[Tuple[float, float]] = None
    basis: Optional[Tuple[float, float]] = None

    def explain(self) -> str:
        """人读的说明（文档、回放页面、调试用）。"""
        r = self.raw
        if self.action is MergeAction.NEW:
            if self.direction is None:
                return '第 %d 根原始K线 [%s, %s]：序列第一根，成为合并K线 #0' % (r.index, r.low, r.high)
            same = '同升' if self.direction is Direction.UP else '同降'
            return '第 %d 根原始K线 [%s, %s]：与合并K线 #%d [%s, %s] 无包含，高低点%s，成为合并K线 #%d，方向%s' % (
                r.index, r.low, r.high, self.bar.index - 1, self.before[1], self.before[0], same,
                self.bar.index, self.direction.label)
        if self.basis is None:
            why = '序列起点没有第 n-1 根，按约定 first_merge_direction=%s' % self.direction.label
        elif self.direction is Direction.UP:
            why = 'g(n)=%s ≥ g(n-1)=%s，向上' % self.basis
        else:
            why = 'g(n)=%s < g(n-1)=%s，即 d(n) ≤ d(n-1)，向下' % self.basis
        rule = '[max(d), max(g)]' if self.direction is Direction.UP else '[min(d), min(g)]'
        return '第 %d 根原始K线 [%s, %s]：%s，并入合并K线 #%d [%s, %s]；%s；取 %s → [%s, %s]' % (
            r.index, r.low, r.high, self.inclusion.label, self.bar.index, self.before[1], self.before[0], why, rule,
            self.after[1], self.after[0])


class KLineMerger(Stage):
    """K线包含处理器。输出序列 bars（= items）中，除最后一根外都已定型（final=True）。"""
    name = 'merger'

    @property
    def bars(self) -> List[MergedBar]:
        return self._items

    @property
    def last(self) -> Optional[MergedBar]:
        return self._items[-1] if self._items else None

    def update(self, raw: RawBar) -> MergeEvent:
        bars = self._items
        if not bars:                                             # 第一根
            bar = MergedBar(0, raw, None)
            bars.append(bar)
            return MergeEvent(MergeAction.NEW, raw, bar, None, Inclusion.NONE, (raw.high, raw.low))

        last = bars[-1]
        inc = last.inclusion_with(raw)
        if inc is not Inclusion.NONE:                            # 有包含：顺序合并（L65 第4段）
            d, basis = self._merge_direction()
            before = (last.high, last.low)
            last.absorb(raw, d)
            return MergeEvent(MergeAction.MERGE, raw, last, d, inc, (last.high, last.low), before, basis)

        # 无包含：高低点必然同升或同降（等高、等低都会构成包含），方向在此确定
        d = Direction.UP if raw.high > last.high else Direction.DOWN
        last.final = True                                        # 前一根从此定型
        bar = MergedBar(len(bars), raw, d)
        bars.append(bar)
        return MergeEvent(MergeAction.NEW, raw, bar, d, Inclusion.NONE, (raw.high, raw.low), (last.high, last.low))

    def _merge_direction(self) -> Tuple[Direction, Optional[Tuple[float, float]]]:
        """L65 第6段：设第 n 根与第 n+1 根有包含、第 n 根与第 n-1 根无包含，
        gn >= g(n-1) 称为向上，dn <= d(n-1) 称为向下（两者不可能同时成立）。
        返回 (方向, 比较的两个高点)。序列起点没有第 n-1 根，按 config.first_merge_direction 约定。"""
        bars = self._items
        if len(bars) < 2:
            return self.config.first_merge_direction, None
        n, n_1 = bars[-1], bars[-2]
        return (Direction.UP if n.high >= n_1.high else Direction.DOWN), (n.high, n_1.high)

    # ------------------------------------------------------------------ 批量
    def process(self, raws: Iterable[RawBar]) -> List[MergedBar]:
        """一次处理一串原始K线（等价于逐根 update）。返回合并K线序列。"""
        for raw in raws:
            self.update(raw)
        return self._items


def merge_bars(raws: Iterable[RawBar], config=None) -> List[MergedBar]:
    """便捷函数：对一串原始K线做包含处理。"""
    return KLineMerger(config).process(raws)
