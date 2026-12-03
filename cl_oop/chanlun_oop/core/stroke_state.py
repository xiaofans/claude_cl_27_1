# -*- coding: utf-8 -*-
"""
L91 笔状态：(方向, 阶段)。

L91 第8段（缠中说禅笔定理）：任何的当下，在任何时间周期的K线图中，走势必然落在一确定的具有明确方向的笔当中
    （向上笔或向下笔），而在笔当中的位置，必然只有两种情况：一、在分型构造中。二、分型构造确认后延伸为笔的过程中。
L91 第9–10段：(1,1) 向上笔延伸中；(-1,1) 向下笔延伸中；(1,0) 向上笔出现顶分型构造；(-1,0) 向下笔出现底分型构造。
L91 第11段：(1,1) 之后只能连接 (1,0)；(-1,1) 只能连接 (-1,0)；(1,0) 可以连接 (1,1)、(-1,1)；(-1,0) 可以连接 (-1,1)、(1,1)。

怎么从笔的划分得到状态（StrokeBuilder.state 的定义，实现约定，见 docs/step03 第6节）：
    设最后一笔方向为 d、终点分型为 E，最新一根合并K线为 L：
      · L 越过了 E（向上笔创新高 / 向下笔创新低）              → (d, 1)   这一笔还在延伸；
      · 否则，若 L 是 E 之后最极端的反向价格，并且在 L 处出现反向分型
        就能被采纳（成一笔新的反向笔，或触发边角情形①的撤销） → (-d, 1)  E 的分型构造已确认，反向笔在延伸；
      · 否则                                                     → (d, 0)   E 处的分型还在构造中。
    这样定义的状态与严格的笔划分一致：进入 (-d,1) 之后，只要价格一回头，反向笔就成立。

只看走完的K线时，一根K线内部可能走完了不止一步（例如一根K线先创新高、随即跌破上一笔的起点），
状态会"跳过"中间状态。StateTracker 按 L91 的连接规则补出中间经过的状态（passed），并单独计数，
所以记录下来的状态序列始终符合 L91 第11段。
"""
from collections import deque
from typing import List, NamedTuple, Optional, Tuple

from .enums import Direction


class StrokeState(NamedTuple):
    direction: Direction     # 1 向上笔 / -1 向下笔
    phase: int               # 1 延伸中 / 0 分型构造中

    @property
    def code(self) -> str:
        return '(%d,%d)' % (int(self.direction), self.phase)

    @property
    def label(self) -> str:
        if self.direction is Direction.UP:
            return '向上笔延伸中' if self.phase else '向上笔出现顶分型构造'
        return '向下笔延伸中' if self.phase else '向下笔出现底分型构造'

    def __str__(self) -> str:
        return self.code


UP_EXTENDING = StrokeState(Direction.UP, 1)
UP_TOPPING = StrokeState(Direction.UP, 0)
DOWN_EXTENDING = StrokeState(Direction.DOWN, 1)
DOWN_BOTTOMING = StrokeState(Direction.DOWN, 0)
ALL_STATES = (UP_EXTENDING, UP_TOPPING, DOWN_EXTENDING, DOWN_BOTTOMING)

NEXT = {                                                        # L91 第11段
    UP_EXTENDING: (UP_TOPPING,),
    UP_TOPPING: (UP_EXTENDING, DOWN_EXTENDING),
    DOWN_EXTENDING: (DOWN_BOTTOMING,),
    DOWN_BOTTOMING: (DOWN_EXTENDING, UP_EXTENDING),
}


def allowed(a: StrokeState, b: StrokeState) -> bool:
    return b in NEXT[a]


def path_between(a: StrokeState, b: StrokeState) -> List[StrokeState]:
    """按 L91 的连接规则，从 a 走到 b 的最短路径（不含 a，含 b）。"""
    prev = {a: None}
    q = deque([a])
    while q:
        s = q.popleft()
        if s == b:
            break
        for t in NEXT[s]:
            if t not in prev:
                prev[t] = s
                q.append(t)
    out, s = [], b
    while s != a:
        out.append(s)
        s = prev[s]
    return out[::-1]


class StateTransition(NamedTuple):
    at: int                                  # 发生在第几根原始K线处理完之后
    frm: Optional[StrokeState]
    to: Optional[StrokeState]
    passed: Tuple[StrokeState, ...] = ()     # 一根K线内部经过、但没有单独停留的状态


class StateTracker:
    """记录状态序列。record() 返回状态是否改变。"""

    def __init__(self):
        self.state = None                    # type: Optional[StrokeState]
        self.log = []                        # type: List[StateTransition]
        self.pass_throughs = 0               # 需要补出中间状态的次数

    def record(self, at: int, new: Optional[StrokeState]) -> bool:
        if new == self.state:
            return False
        passed = ()
        if self.state is not None and new is not None and not allowed(self.state, new):
            passed = tuple(path_between(self.state, new)[:-1])
            self.pass_throughs += 1
        self.log.append(StateTransition(at, self.state, new, passed))
        self.state = new
        return True

    def segments(self) -> List[List[StrokeState]]:
        """展开后的状态序列（含补出的中间状态），在状态为 None（还没有笔）的地方断开。"""
        out, cur = [], []
        for t in self.log:
            if t.to is None:
                if cur:
                    out.append(cur)
                cur = []
                continue
            cur.extend(t.passed)
            cur.append(t.to)
        if cur:
            out.append(cur)
        return out

    def sequence(self) -> List[StrokeState]:
        """展开后的完整状态序列（各段首尾相接；中间若断开过，断开处不保证符合连接规则，见 segments）。"""
        return [s for seg in self.segments() for s in seg]
