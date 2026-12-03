# -*- coding: utf-8 -*-
"""
测试工具：构造K线、随机序列、真实数据路径，以及不依赖 pytest 的简易运行器。

    python tests/test_step01_kline.py          # 直接运行
    python -m pytest -q tests                  # 或者用 pytest
"""
import os
import random
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from chanlun_oop import RawBar, Move  # noqa: E402
from chanlun_oop.data import default_testdata_dir, clfree_dir  # noqa: E402


def raws(pairs):
    """[(high, low), ...] → [RawBar]；open/close 取中点，时间用序号。"""
    out = []
    for i, (h, l) in enumerate(pairs):
        m = (h + l) / 2.0
        out.append(RawBar(i, i, m, float(h), float(l), m, 0.0))
    return out


def raws_ohlc(rows):
    """[(open, high, low, close), ...] → [RawBar]"""
    return [RawBar(i, i, float(o), float(h), float(l), float(c), 0.0) for i, (o, h, l, c) in enumerate(rows)]


def random_raws(n, seed, tick=0.01, start=10.0):
    """随机游走的原始K线，价格是 tick 的整数倍（模拟真实的两位小数报价，制造大量等价与包含）。"""
    rng = random.Random(seed)
    p = start
    out = []
    for i in range(n):
        p = max(1.0, p + rng.choice([-3, -2, -1, 0, 1, 2, 3]) * tick)
        up = rng.choice([0, 0, 1, 2, 3, 5]) * tick
        dn = rng.choice([0, 0, 1, 2, 3, 5]) * tick
        h, l = round(p + up, 2), round(p - dn, 2)
        o = round(rng.uniform(l, h), 2)
        c = round(rng.uniform(l, h), 2)
        out.append(RawBar(i, i, o, h, l, c, 0.0))
    return out


def walk(*points):
    """一条逐根移动 1 的价格路径（K线中心价），依次经过给定的整数点：walk(12, 10, 14) → 12,11,10,11,12,13,14。
    在列表里放一个 list 可以插入跳空：walk(10, 15, [9], 12) → …,14,15,9,10,11,12。"""
    out = []
    for p in points:
        if isinstance(p, list):
            out.extend(float(x) for x in p)
            continue
        if not out:
            out.append(float(p))
            continue
        step = 1.0 if p > out[-1] else -1.0
        while abs(out[-1] - p) > 1e-9:
            out.append(out[-1] + step if abs(out[-1] + step - p) < abs(out[-1] - p) else float(p))
    return out


def bars_from_centers(centers, half=0.4):
    """每个中心价一根K线 [c - half, c + half]。中心价逐根变化时相邻K线没有包含，合并K线 = 原始K线。"""
    return raws([(c + half, c - half) for c in centers])


def strokes_of(raw_list, **cfg):
    """逐根喂给 ChanAnalyzer，返回 (analyzer, 每根K线的 UpdateResult 列表)。"""
    from chanlun_oop import ChanAnalyzer, ChanConfig
    an, results = ChanAnalyzer(ChanConfig(**cfg)), []
    for r in raw_list:
        results.append(an.feed(r))
    return an, results


def endpoints_of(an):
    """笔的端点：[(中心价, 顶/底)]，中心价 = 顶 - 0.4 或 底 + 0.4（配合 bars_from_centers 使用）。"""
    S = an.strokes
    pts = [S[0].start] + [s.end for s in S] if S else list(an.stroke_builder.endpoints)
    return [(round(f.price - 0.4, 6) if f.is_top else round(f.price + 0.4, 6), 'T' if f.is_top else 'B') for f in pts]


class Pt:
    """线段测试用的笔端点：只带线段划分要用的属性（价格、顶/底、序号、时间）。"""
    __slots__ = ('price', 'is_top', 'index', 'raw_index', 'time')

    def __init__(self, i, price, is_top):
        self.price, self.is_top, self.index, self.raw_index, self.time = float(price), is_top, i, i, i

    @property
    def is_bottom(self):
        return not self.is_top

    def __repr__(self):
        return '%s%s' % ('T' if self.is_top else 'B', self.price)


def seg_points(*prices):
    """一串交替的笔端点价格 → [Pt]。第一个点是顶还是底由前两个价格决定。"""
    first_top = prices[1] < prices[0]
    return [Pt(i, p, (i % 2 == 0) == first_top) for i, p in enumerate(prices)]


class Mv(Move):
    """中枢测试用的一段走势：两个端点（Pt），可以指定段内实际的高低点（起点不是极值时）和确认程度；
    sub：次级别以下的连接（上一级走势里的连接段，不参与构成中枢，见 core/recursion.py）；
    split、units：它是下一级哪个中枢组按中枢分出的一组（同 LevelMove；units 的最后一个相同 = 同一个中枢组）。"""
    __slots__ = ('index', '_start', '_end', '_hi', '_lo', 'status', 'sub', 'split', 'units')

    def __init__(self, index, start, end, status='confirmed', hi=None, lo=None, sub=False):
        self.index, self._start, self._end, self.status = index, start, end, status
        self._hi = hi if hi is not None else max(start.price, end.price)
        self._lo = lo if lo is not None else min(start.price, end.price)
        self.sub = sub
        self.split, self.units = False, []

    @property
    def start(self):
        return self._start

    @property
    def end(self):
        return self._end

    @property
    def high(self):
        return self._hi

    @property
    def low(self):
        return self._lo

    @property
    def is_confirmed(self):
        return self.status == 'confirmed'

    @property
    def is_open(self):
        return self.status == 'open'

    def __repr__(self):
        return 'Mv#%d[%s→%s %s]' % (self.index, self._start.price, self._end.price, self.status)


def moves_of(*prices, confirmed=None, last='open', ranges=None, subs=(), groups=()):
    """一串首尾相接的走势（中枢测试用）：端点价格依次为 prices。
    confirmed：前几段是已确认的（默认除最后一段外全部），其余已结束；last：最后一段的状态（默认进行中）；
    ranges：{序号: (低, 高)}，指定某段的实际区间（起点不是段内极值的线段，L78 第16段）；
    subs：哪几段是次级别以下的连接（上一级走势里的连接段）；
    groups：[(起, 止)]，这几段是下一级同一个中枢组按中枢分出的组（LevelMove.split，所属的走势类型相同）。"""
    pts = seg_points(*prices)
    n = len(pts) - 1
    confirmed = n - 1 if confirmed is None else confirmed
    out = []
    for i in range(n):
        st = last if i == n - 1 else ('confirmed' if i < confirmed else 'ended')
        lo, hi = (ranges or {}).get(i, (None, None))
        out.append(Mv(i, pts[i], pts[i + 1], st, hi, lo, i in subs))
    for a, b in groups:
        unit = object()
        for m in out[a:b]:
            m.split, m.units = True, [unit]
    return out


def walk_raws(*points):
    """拐点依次为 points 的K线（中心价逐根移动 1，没有包含关系）：前面补两根，让第一个拐点也是分型；
    后面补两根，让最后一个拐点的分型出现。相邻拐点至少差 4，笔的端点就正好是这些拐点。"""
    lead = points[0] + (2 if points[1] > points[0] else -2)
    tail = points[-1] + (2 if points[-1] < points[-2] else -2)
    return bars_from_centers(walk(lead, *points, tail))


def centers_of(points):
    """端点（分型）的价格写回中心价：顶 = 中心 + 0.4，底 = 中心 - 0.4（配合 walk_raws 使用）。"""
    return [round(f.price - 0.4, 6) if f.is_top else round(f.price + 0.4, 6) for f in points]


def local_data_path(code):
    root = default_testdata_dir()
    p = os.path.join(root, code + '.csv.gz')
    return p if os.path.exists(p) else None


def chan_v3_module():
    """clfree 根目录下现有的 chan_v3.py（用来交叉核对），没有则返回 None。"""
    root = clfree_dir()
    if not os.path.exists(os.path.join(root, 'chan_v3.py')):
        return None
    if root not in sys.path:
        sys.path.append(root)
    import chan_v3
    return chan_v3


class Skip(Exception):
    """测试条件不具备（例如本地没有真实数据）。"""


def run_module(namespace):
    """收集并运行 namespace 里所有 test_ 开头的函数，打印结果。"""
    tests = [(k, v) for k, v in namespace.items() if k.startswith('test_') and callable(v)]
    passed = failed = skipped = 0
    for name, fn in tests:
        try:
            fn()
            passed += 1
            print('  ok    %s' % name)
        except Skip as e:
            skipped += 1
            print('  skip  %s  (%s)' % (name, e))
        except Exception:
            failed += 1
            print('  FAIL  %s' % name)
            traceback.print_exc()
    print('\n%d passed, %d failed, %d skipped' % (passed, failed, skipped))
    return failed == 0


def skip(reason):
    """pytest 下用 pytest.skip，直接运行时抛 Skip。"""
    try:
        import pytest
        if 'pytest' in sys.modules and getattr(sys.modules['pytest'], '__file__', None):
            if os.environ.get('PYTEST_CURRENT_TEST'):
                pytest.skip(reason)
    except ImportError:
        pass
    raise Skip(reason)
