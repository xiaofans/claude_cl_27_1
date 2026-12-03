# -*- coding: utf-8 -*-
"""
枚举：方向、分型类型、包含处理动作、分型力度。

方向、分型类型是整套理论最基础的两个"字母"：包含处理之后，任意相邻两根K线
只有"向上 / 向下"两种关系（L62 图7），分型就是方向的转折（向上转向下 = 顶分型，
向下转向上 = 底分型）。后面的笔、线段、中枢都建立在这两个字母上。
"""
from enum import Enum, IntEnum


class Direction(IntEnum):
    """方向。取值 +1 / -1，可直接参与运算（例如 d * (a - b) > 0 表示 a 比 b 更往 d 方向）。"""
    UP = 1
    DOWN = -1

    @property
    def opposite(self) -> 'Direction':
        return Direction.DOWN if self is Direction.UP else Direction.UP

    @property
    def label(self) -> str:
        return '向上' if self is Direction.UP else '向下'

    def __str__(self) -> str:
        return self.label


class FractalType(Enum):
    """分型类型（L62）。"""
    TOP = 'top'          # 顶分型：中间K线高点最高、低点也最高
    BOTTOM = 'bottom'    # 底分型：中间K线低点最低、高点也最低

    @property
    def opposite(self) -> 'FractalType':
        return FractalType.BOTTOM if self is FractalType.TOP else FractalType.TOP

    @property
    def label(self) -> str:
        return '顶分型' if self is FractalType.TOP else '底分型'

    def __str__(self) -> str:
        return self.label


class MergeAction(Enum):
    """包含处理对一根新原始K线做了什么（L65 顺序原则）。"""
    NEW = 'new'          # 与最后一根合并K线无包含：生成一根新的合并K线
    MERGE = 'merge'      # 有包含：并入最后一根合并K线

    @property
    def label(self) -> str:
        return '新K线' if self is MergeAction.NEW else '合并'


class Inclusion(Enum):
    """新原始K线与最后一根合并K线的包含关系。"""
    NONE = 'none'                # 无包含
    NEW_INSIDE = 'new_inside'    # 新K线落在前一根之内（被包含）
    NEW_COVERS = 'new_covers'    # 新K线把前一根完全盖住（包含前一根）

    @property
    def label(self) -> str:
        return {Inclusion.NONE: '无包含',
                Inclusion.NEW_INSIDE: '新K线被前一根包含',
                Inclusion.NEW_COVERS: '新K线包含前一根'}[self]


class FractalStrength(Enum):
    """分型力度（L82，动力学参考信息，形态学划分不使用）。

    L82 第10段：非包含关系处理后的顶分型中，第三根K线如果跌破第一根K线的底，
    而且不能高收到第一根K线区间的一半之上，"这顶分型有着较强的杀伤力"。底分型对称。
    """
    STRONG = 'strong'    # 满足 L82 第10段的条件
    NORMAL = 'normal'    # 不满足

    @property
    def label(self) -> str:
        return '强' if self is FractalStrength.STRONG else '一般'


class StrokeMode(Enum):
    """成笔标准。原文先后有两套，都实现，用 ChanConfig.stroke_mode 选择。"""
    OLD = 'old'    # 旧笔：L62 第6段、L77 第11段——顶底分型之间至少一根K线不属于两者
    NEW = 'new'    # 新笔：2007-09-18 博文第4段——不共用K线，且两个极值K线之间至少 3 根原始K线

    @property
    def label(self) -> str:
        return '旧笔' if self is StrokeMode.OLD else '新笔'
