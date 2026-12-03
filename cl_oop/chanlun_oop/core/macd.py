# -*- coding: utf-8 -*-
"""
MACD 与一段走势的力度（L24 第5–8段、L25 第2段与第7段、L27 第3段、L50 第2段、L56 第7段、L60 第6段）。

MACD 是动力学的辅助工具，从收盘价算，与形态学（笔、线段、中枢）无关：
    · 参数用原文的 12、26、9（L25 第2段："一般都取用12、26、9为参数"），可在 ChanConfig.macd 改；
    · DIF = EMA(收盘, 12) − EMA(收盘, 26)（"白线"），DEA = EMA(DIF, 9)（"黄线"），合称"黄白线"；
    · 柱子 = 2 × (DIF − DEA)，红柱为正、绿柱为负（国内行情软件的通行画法；乘 2 不影响任何比较）；
    · EMA 从第一根K线的收盘价起算（EMA₀ = 收盘₀，所以 DIF₀ = DEA₀ = 0），与通达信、同花顺相同。
      开头几十根K线的值受起点影响，比较力度时最好避开数据最开始的一段（MacdCalculator.warmup）。

看几分钟的 MACD（period）：
    L50 第2段："1分钟和30分钟MACD之间并没有实质的区别，只是计算的周期不同而已……是先定好比较哪两段走势，然后才去
    选择看是1分钟的还是30分钟的更适宜辅助判断"。所以 MACD 的周期可以和K线图不同：period='30min' 就是在 5 分钟图上
    看 30 分钟的 MACD——原始K线按交易时段并成 30 分钟K线（与 Resampler 的分组完全一致），在 30 分钟K线上算
    12、26、9。当下那根 30 分钟K线还没走完时，用到目前为止的收盘价算（和行情软件盘中显示的一样），
    走完以后就固定——仍然没有未来函数。每根原始K线记下它所在那根大周期K线"到这根为止"的 MACD。

一段走势的力度（Force）——原文比较力度用的三样东西（L25 第7段："1 黄白线 2 柱子面积 3 柱子高度"）：
    · 黄白线的极值：向上的一段取这段时间里 DIF 的最高值，向下的一段取最低值（L25 第7段"黄白线不能创新高"）；
    · 柱子面积：这段时间里同向柱子之和——向上看红柱、向下看绿柱（L24 第6段："向上的看红柱子，向下看绿柱子"；
      L56 第7段、L60 第6段：一段的面积要把这一段里所有同色柱子加起来）；
    · 柱子高度：这段时间里同向柱子最长的一根（L25 第7段"伸长的高度"）。
一段走势的时间范围 = 起点极值所在的原始K线到终点极值所在的原始K线（Move.raw_span），两端都含；
period 不是原始周期时，取这两根原始K线所在的大周期K线之间（含两端）的全部大周期K线。

L50 第2段："先根据中枢与走势运动的分析，然后选出需要比较力度的走势段，最后才用MACD辅助判断"——
这里只提供度量，比较哪两段由上层决定（core/divergence.py 的 Step 7 背驰、topics/two_pivot_trend.py 的专题 1）。
"""
from typing import List, NamedTuple, Optional, Sequence, Tuple

from .stage import Stage


class MacdPoint(NamedTuple):
    """一根K线收盘时的 MACD（period 不是原始周期时，是它所在那根大周期K线到这根为止的 MACD）。"""
    dif: float
    dea: float
    hist: float          # 柱子 = 2 × (DIF − DEA)


class Force(NamedTuple):
    """一段走势的 MACD 力度（L25 第7段：黄白线、柱子面积、柱子高度）。

    direction   1 向上的一段（看红柱、DIF 最高值），-1 向下的一段（看绿柱、DIF 最低值）
    start / end 原始K线序号（含两端）
    dif         这段时间里 DIF 的极值（向上取最高、向下取最低）；dif_at 是它所在的原始K线
    dea         DEA 的极值（同上）；dea_at
    area        同向柱子的面积（绝对值）：向上 = 红柱之和，向下 = 绿柱之和的绝对值
    height      同向柱子最长的一根（绝对值）；height_at
    bars        红柱（向下段为绿柱）的根数（MACD 周期的K线根数）"""
    direction: int
    start: int
    end: int
    dif: float
    dif_at: int
    dea: float
    dea_at: int
    area: float
    height: float
    height_at: int
    bars: int

    def strength(self, what: str) -> float:
        """把度量统一成"越大越强"：向上段 DIF 越高越强，向下段 DIF 越低越强（取负）。"""
        if what == 'dif':
            return self.dif * self.direction
        if what == 'dea':
            return self.dea * self.direction
        return getattr(self, what)

    def to_dict(self) -> dict:
        return dict(self._asdict())


AUTO_PERIOD = {'1min': '5min', '5min': '30min', '15min': '120min', '30min': 'D', '60min': 'D', '120min': 'W',
               'D': 'W', 'W': 'M'}
"""period='auto' 时，K线图周期 → 看哪个周期的 MACD（实现约定，约 4–8 倍；专题 1 定下，Step 7 背驰沿用）。
理由（L50 第2段，"先定好比较哪两段走势，然后才去选择看是1分钟的还是30分钟的更适宜辅助判断"）：比较的走势段至少是
一段线段，5 分钟图上一段线段平均两百多根K线，同周期的 MACD(12,26,9) 在里面要来回几十次，柱子面积、黄白线高点都
说明不了这一段的力度；换到 30 分钟，一段线段三四十根K线，大致就是一组柱子、一个黄白线的高点——"在30分钟上是很明显的
两个柱子面积以及标准的黄白线变化，那当然就选择用30分钟看"（L50 第2段）。"""


def period_for(freq: str, period) -> Optional[str]:
    """'auto' → AUTO_PERIOD[freq]；None 或 '' → None（与K线图相同）；其余原样（'30min'、'D'……）。"""
    if period == 'auto':
        return AUTO_PERIOD.get(freq)
    return period or None


def _ema_alpha(n: int) -> float:
    return 2.0 / (n + 1.0)


class MacdCalculator(Stage):
    """逐根原始K线计算 MACD。items = 每根原始K线的 MacdPoint。

    period / base：看哪个周期的 MACD（None 或与原始K线周期 base 相同 = 原始周期）。大周期时，内部按大周期K线
    分组（groups），每组一个 MACD 值；dif / dea / hist 仍是逐根原始K线的序列（该组到这根为止的值）。
    区间度量（force、extreme、cross_up……）都在组上算：一段时间 = 它首尾两根原始K线所在的组之间的全部组。"""
    name = 'macd'

    def __init__(self, config=None, fast: int = None, slow: int = None, signal: int = None,
                 period: Optional[str] = None, base: Optional[str] = None):
        super().__init__(config)
        f, s, g = getattr(self.config, 'macd', (12, 26, 9))
        self.fast, self.slow, self.signal = fast or f, slow or s, signal or g
        if not (0 < self.fast < self.slow) or self.signal <= 0:
            raise ValueError('MACD 参数应满足 0 < 快线 < 慢线、信号线 > 0：%r' % ((self.fast, self.slow, self.signal),))
        self.base = base
        self.period = period if (period and period != base) else None
        if self.period is not None:
            from ..data.resample import Resampler
            Resampler.period_key(_PROBE, self.period)           # 不支持的周期在这里就报错
            self._key = lambda t, p=self.period: Resampler.period_key(t, p)
        else:
            self._key = None
        self._af, self._as, self._ag = _ema_alpha(self.fast), _ema_alpha(self.slow), _ema_alpha(self.signal)
        self.reset()

    def reset(self) -> None:
        super().reset()
        self.dif = []        # type: List[float]   逐根原始K线
        self.dea = []        # type: List[float]
        self.hist = []       # type: List[float]
        self.group = []      # type: List[int]     每根原始K线所在的组
        self.gdif = []       # type: List[float]   每组（大周期K线）的值；最后一组随原始K线更新
        self.gdea = []       # type: List[float]
        self.ghist = []      # type: List[float]
        self.gfirst = []     # type: List[int]     每组的第一根、最后一根原始K线
        self.glast = []      # type: List[int]
        self._pos = [0.0]    # 红柱前缀和（按组）：_pos[k] = ghist[0..k-1] 中正值之和
        self._neg = [0.0]    # 绿柱前缀和（绝对值）
        self._gkey = None
        self._state = None         # 最后一组到目前为止的 (ema_fast, ema_slow, dea)
        self._base_state = None    # 上一组走完时的 (ema_fast, ema_slow, dea)
        self._cache = {}     # 区间度量的缓存：只缓存已经走完的组（它们的 MACD 不会再变）

    @property
    def label(self) -> str:
        p = self.period or self.base or ''
        return 'MACD(%d,%d,%d)%s' % (self.fast, self.slow, self.signal, (' · ' + p) if p else '')

    @property
    def warmup(self) -> int:
        """开头这么多组（大周期K线）的 MACD 受起算点影响较大（约慢线周期的 3 倍），比较力度时最好避开。"""
        return 3 * self.slow

    def update(self, raw) -> MacdPoint:
        """喂一根原始K线（只用收盘价、时间），返回到这根为止的 MACD。"""
        c = float(raw.close)
        key = self._key(raw.time) if self._key is not None else None
        i = len(self.dif)
        new_group = self._key is None or not self.gdif or key != self._gkey
        if new_group and self.gdif:                         # 上一组走完：它的状态成为下一组的起点
            self._base_state = self._state
        if new_group:
            self._gkey = key
        if self._base_state is None:                        # 第一组：EMA 从收盘价起算，DEA₀ = DIF₀ = 0
            ef = es = c
            eg = dif = 0.0
        else:
            bf, bs, bg = self._base_state
            ef = bf + self._af * (c - bf)
            es = bs + self._as * (c - bs)
            dif = ef - es
            eg = bg + self._ag * (dif - bg)
        self._state = (ef, es, eg)
        h = 2.0 * (dif - eg)
        if new_group:
            self.gdif.append(dif)
            self.gdea.append(eg)
            self.ghist.append(h)
            self.gfirst.append(i)
            self.glast.append(i)
            self._pos.append(self._pos[-1] + (h if h > 0 else 0.0))
            self._neg.append(self._neg[-1] + (-h if h < 0 else 0.0))
        else:                                               # 同一组：改写最后一组（大周期K线还没走完）
            self.gdif[-1], self.gdea[-1], self.ghist[-1], self.glast[-1] = dif, eg, h, i
            self._pos[-1] = self._pos[-2] + (h if h > 0 else 0.0)
            self._neg[-1] = self._neg[-2] + (-h if h < 0 else 0.0)
        self.group.append(len(self.gdif) - 1)
        self.dif.append(dif)
        self.dea.append(eg)
        self.hist.append(h)
        p = MacdPoint(dif, eg, h)
        self._items.append(p)
        return p

    def process(self, raws: Sequence) -> List[MacdPoint]:
        self.reset()
        for r in raws:
            self.update(r)
        return self._items

    # ------------------------------------------------------------------ 组
    @property
    def groups(self) -> int:
        return len(self.gdif)

    def series(self) -> List[Tuple[int, int, float, float, float]]:
        """每组一行：(第一根原始K线, 最后一根原始K线, DIF, DEA, 柱子)。画图用。"""
        return list(zip(self.gfirst, self.glast, self.gdif, self.gdea, self.ghist))

    def _span(self, a: int, b: int) -> Tuple[int, int, bool]:
        """原始K线 a..b → 组 ga..gb，以及能不能缓存（gb 已经走完）。"""
        n = len(self.dif)
        if n == 0:
            raise ValueError('还没有 MACD 数据')
        if a > b:
            a, b = b, a
        a, b = max(0, a), min(b, n - 1)
        ga, gb = self.group[a], self.group[b]
        return ga, gb, gb < len(self.gdif) - 1

    # ------------------------------------------------------------------ 一段时间里的度量
    def area(self, a: int, b: int, direction: int = 1) -> float:
        """原始K线 a..b（所在的组）里同向柱子的面积：direction=1 红柱之和，-1 绿柱之和（绝对值）。"""
        ga, gb, _ = self._span(a, b)
        cum = self._pos if direction > 0 else self._neg
        return cum[gb + 1] - cum[ga]

    def force(self, a: int, b: int, direction: int) -> Force:
        """原始K线 a..b（含两端）这段时间的力度（见 Force）。direction：这段走势的方向，1 向上、-1 向下。"""
        ga, gb, final = self._span(a, b)
        d = 1 if direction > 0 else -1
        key = ('f', ga, gb, d)
        got = self._cache.get(key)
        if got is not None:
            return got
        dif, dea, hist = self.gdif, self.gdea, self.ghist
        bi = di = hi = ga
        bars, hv = 0, 0.0
        for k in range(ga, gb + 1):
            if (dif[k] - dif[bi]) * d > 0:
                bi = k
            if (dea[k] - dea[di]) * d > 0:
                di = k
            v = hist[k] * d
            if v > 0:
                bars += 1
                if v > hv:
                    hv, hi = v, k
        L = self.glast
        f = Force(d, self.gfirst[ga], L[gb], dif[bi], L[bi], dea[di], L[di], self.area(a, b, d), hv, L[hi], bars)
        if final:
            self._cache[key] = f
        return f

    def extreme(self, a: int, b: int, line: str = 'dif', direction: int = -1) -> Tuple[float, int]:
        """原始K线 a..b 里 DIF（或 DEA）的最低值（direction=-1）或最高值（1），及它所在组的最后一根原始K线。"""
        ga, gb, final = self._span(a, b)
        key = ('x', ga, gb, line, direction)
        got = self._cache.get(key)
        if got is not None:
            return got
        xs = self.gdif if line == 'dif' else self.gdea
        best = ga
        for k in range(ga, gb + 1):
            if (xs[k] - xs[best]) * direction > 0:
                best = k
        got = (xs[best], self.glast[best])
        if final:
            self._cache[key] = got
        return got

    def cross_up(self, a: int, b: int, line: str = 'dif') -> Optional[int]:
        """原始K线 a..b 里 DIF（或 DEA）第一次从 0 轴下方（≤0）上穿到上方（>0）的位置（那一组的最后一根原始K线）；
        没有则 None。比较的是相邻两组，所以 a 所在的组与它前一组之间的上穿也算。"""
        return self._cross(a, b, line, 1)

    def cross_down(self, a: int, b: int, line: str = 'dif') -> Optional[int]:
        """第一次从 0 轴上方（≥0）下穿到下方（<0）的位置；没有则 None。"""
        return self._cross(a, b, line, -1)

    def _cross(self, a: int, b: int, line: str, d: int) -> Optional[int]:
        ga, gb, _ = self._span(a, b)
        xs = self.gdif if line == 'dif' else self.gdea
        for k in range(max(ga, 1), gb + 1):
            if (d > 0 and xs[k - 1] <= 0 < xs[k]) or (d < 0 and xs[k - 1] >= 0 > xs[k]):
                return self.glast[k]
        return None

    def at(self, k: int) -> MacdPoint:
        return self._items[k]


class _Probe:
    """检查周期名是否支持用的假时间。"""
    hour, minute, year, month, day = 10, 0, 2000, 1, 3

    @staticmethod
    def isocalendar():
        return 2000, 1, 1


_PROBE = _Probe()


def macd_of(raws: Sequence, config=None, fast: int = None, slow: int = None, signal: int = None,
            period: Optional[str] = None, base: Optional[str] = None) -> MacdCalculator:
    """便捷函数：对一串原始K线一次算出 MACD（与逐根计算结果相同）。"""
    m = MacdCalculator(config, fast, slow, signal, period, base)
    m.process(raws)
    return m
