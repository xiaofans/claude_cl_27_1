# -*- coding: utf-8 -*-
"""
Step 2：分型（L62、L77、L82）。

定义（L62 第4段）：
    顶分型：第二根K线的高点是相邻三根K线高点中最高的，低点也是相邻三根K线低点中最高的；
    底分型：第二根K线的低点是相邻三根K线低点中最低的，高点也是相邻三根K线高点中最低的。
    顶分型的最高点叫"顶"，底分型的最低点叫"底"（L62 第5段）。

在合并K线上，这个定义有一个更简洁的等价形式（L62 第8段、图7 的完全分类）：
    包含处理之后，相邻两根K线只有"向上""向下"两种关系，三根相邻K线只有四种组合——
    上升K线（↑↑）、顶分型（↑↓）、下降K线（↓↓）、底分型（↓↑）。
    所以：  第 k 根是顶分型的中间K线  ⇔  第 k 根方向向上，第 k+1 根方向向下；
            第 k 根是底分型的中间K线  ⇔  第 k 根方向向下，第 k+1 根方向向上。
    分型就是方向的转折点。推论：顶分型、底分型必然交替出现（方向序列的转折只能上下交替）。

当下性：第 k+1 根合并K线一出现（与第 k 根无包含），第 k 根的分型就已确定，之后不会消失、价格也不会变
    （第 k+1 根之后再吸收原始K线，只会让它更低 / 更高，见 docs/step02 推论）。

分型之间能否共用K线（L77 第9段"结合律"）是笔的条件，在 Step 3 处理；本级保留全部分型。
"""
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence

from .bar import MergedBar
from .enums import Direction, FractalStrength, FractalType, MergeAction
from .merger import MergeEvent
from .stage import Stage


@dataclass(frozen=True, eq=False)
class Fractal:
    """一个分型：由相邻三根合并K线 left、middle、right 构成，中间那根是 middle（序号 index）。

    price      顶分型取 middle 的最高价（"顶"），底分型取最低价（"底"）。
    raw_index  这个极值所在的原始K线序号；time 是它的时间。
               顶分型的中间K线一定是"向上合并"的（它比前一根高），合并取高高，所以顶价就是这几根
               原始K线里真实的最高价；底分型同理。见 docs/step02 推论3。
    right 那根合并K线可能还没定型（还会吸收原始K线）；这不影响分型本身，只影响 strength 等参考信息。
    """
    type: FractalType
    left: MergedBar
    middle: MergedBar
    right: MergedBar

    # ------------------------------------------------------------------ 位置与价格
    @property
    def index(self) -> int:
        """中间那根合并K线的序号。"""
        return self.middle.index

    @property
    def is_top(self) -> bool:
        return self.type is FractalType.TOP

    @property
    def is_bottom(self) -> bool:
        return self.type is FractalType.BOTTOM

    @property
    def price(self) -> float:
        return self.middle.high if self.is_top else self.middle.low

    @property
    def raw_index(self) -> int:
        return self.middle.high_raw if self.is_top else self.middle.low_raw

    @property
    def time(self):
        return self.middle.high_time if self.is_top else self.middle.low_time

    @property
    def high(self) -> float:
        """三根K线的最高价（顶分型就是顶）。"""
        return max(self.left.high, self.middle.high, self.right.high)

    @property
    def low(self) -> float:
        """三根K线的最低价（底分型就是底）。"""
        return min(self.left.low, self.middle.low, self.right.low)

    @property
    def span(self):
        """占用的合并K线序号范围 (left.index, right.index)。L77 结合律：相邻的两个分型（成笔时）不能共用K线。"""
        return self.left.index, self.right.index

    @property
    def interval(self):
        """分型区间 (low, high)：三根合并K线的最低价、最高价（L108 第3段）。
        "底部就是构成底分型的那个区间，而跌破分型最低点意味着底部构成失败，反之，有效站住分型区间上边沿，
        就意味着底部构造成功并至少展开一笔一上行情。……顶部反过来就是。"
        这是原文给的"粗糙一点"的操作办法（L108 第2段），笔的划分不用它；right 未定型时区间还可能变。"""
        return self.low, self.high

    # ------------------------------------------------------------------ 参考信息（动力学，L82）
    @property
    def has_inclusion(self) -> bool:
        """三根合并K线里有没有发生过包含。L82 第6段：包含意味着犹豫、观望，小级别上一般有中枢延伸、扩展。"""
        return self.left.is_merged or self.middle.is_merged or self.right.is_merged

    @property
    def strength(self) -> FractalStrength:
        """分型力度（L82 第10段，参考信息，形态学不使用）。

        顶分型：第三根K线跌破第一根K线的低点，而且收盘不高于第一根K线区间的一半 → 强（"有着较强的杀伤力"）。
        底分型：第三根K线升破第一根K线的高点，而且收盘不低于第一根K线区间的一半 → 强。
        right 未定型时（还是最后一根合并K线）结论可能改变。
        """
        mid = (self.left.high + self.left.low) / 2.0
        if self.is_top:
            strong = self.right.low < self.left.low and self.right.close <= mid
        else:
            strong = self.right.high > self.left.high and self.right.close >= mid
        return FractalStrength.STRONG if strong else FractalStrength.NORMAL

    @property
    def is_final(self) -> bool:
        """三根K线都已定型。分型本身在 right 出现时就确定了，这里只关系到 strength。"""
        return self.right.final

    def explain(self) -> str:
        """人读的说明（文档、回放页面、调试用）。"""
        word = '顶' if self.is_top else '底'
        return '合并K线 #%d 方向%s、#%d 方向%s → #%d 是%s，%s = %s（第 %d 根原始K线 %s）' % (
            self.middle.index, self.middle.direction.label, self.right.index, self.right.direction.label,
            self.middle.index, self.type.label, word, self.price, self.raw_index, self.time)

    def to_dict(self) -> dict:
        return {
            'type': self.type.value, 'index': self.index, 'price': self.price, 'raw_index': self.raw_index,
            'time': str(self.time), 'span': list(self.span), 'strength': self.strength.value,
            'has_inclusion': self.has_inclusion,
        }

    def __repr__(self) -> str:
        return '%s#%d[%s @raw%d %s]' % (self.type.label, self.index, self.price, self.raw_index, self.time)


class FractalDetector(Stage):
    """分型检测器：每生成一根新合并K线，检查倒数第二根是否构成分型。输出序列 fractals（= items）。"""
    name = 'fractal'

    @property
    def fractals(self) -> List[Fractal]:
        return self._items

    @property
    def last(self) -> Optional[Fractal]:
        return self._items[-1] if self._items else None

    def update(self, bars: Sequence[MergedBar], event: MergeEvent) -> Optional[Fractal]:
        """bars：合并K线序列（处理完 event 之后）。只有生成新合并K线（NEW）时才可能出现新分型；
        合并（MERGE）只改变最后一根，不会产生或消除分型。返回新出现的分型，没有则 None。"""
        if event.action is not MergeAction.NEW or len(bars) < 3:
            return None
        f = classify(bars[-3], bars[-2], bars[-1])
        if f is not None:
            self._items.append(f)
        return f

    def process(self, bars: Sequence[MergedBar]) -> List[Fractal]:
        """对一串已完成包含处理的合并K线一次性找出全部分型（与逐根 update 结果相同）。"""
        self._items = [f for f in (classify(bars[k - 1], bars[k], bars[k + 1])
                                   for k in range(1, len(bars) - 1)) if f is not None]
        return self._items


PATTERNS = {
    (Direction.UP, Direction.UP): '上升K线',
    (Direction.UP, Direction.DOWN): '顶分型',
    (Direction.DOWN, Direction.DOWN): '下降K线',
    (Direction.DOWN, Direction.UP): '底分型',
}
"""L62 第8段、图7：包含处理后三根相邻K线的完全分类，按 (第二根方向, 第三根方向) 索引。"""


def pattern_name(middle: MergedBar, right: MergedBar) -> str:
    """三根相邻合并K线（middle 的前一根、middle、right）属于四种组合中的哪一种。"""
    return PATTERNS.get((middle.direction, right.direction), '')


def classify(left: MergedBar, middle: MergedBar, right: MergedBar) -> Optional[Fractal]:
    """三根相邻合并K线 → 顶分型 / 底分型 / None（上升K线或下降K线）。L62 图7 的完全分类。"""
    if middle.direction is Direction.UP and right.direction is Direction.DOWN:
        return Fractal(FractalType.TOP, left, middle, right)
    if middle.direction is Direction.DOWN and right.direction is Direction.UP:
        return Fractal(FractalType.BOTTOM, left, middle, right)
    return None


def find_fractals(bars: Sequence[MergedBar]) -> List[Fractal]:
    """便捷函数：在合并K线序列上找出全部分型。"""
    return FractalDetector().process(bars)
