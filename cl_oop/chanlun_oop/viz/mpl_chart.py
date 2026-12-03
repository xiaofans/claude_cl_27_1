# -*- coding: utf-8 -*-
"""
静态图（matplotlib，用于文档）。

两种横坐标：
    · 原始K线序号（raw x）：原始K线一根一格；合并K线画成横跨它所含原始K线的方框，能看出"谁并进了谁"；
    · 合并K线序号（merged x）：合并K线一根一格，看包含处理之后的序列本身（分型就在这上面找）。
都用序号而不是时间做横轴，避免午休、隔夜、周末留下空白；刻度标签再换成时间。

    chart = ChanChart(an.raw_bars, start=100, end=220, title='...')
    ax = chart.new_axes()
    chart.draw_raw(ax)
    chart.draw_merged_boxes(ax, an.merged_bars)
    chart.draw_fractals(ax, an.fractals)
    chart.save('docs/img/xxx.png')

每一步加一组画法：draw_strokes_raw（Step 3）、draw_segments_raw（Step 4）、draw_pivots_raw（Step 5）、
draw_trend_types_raw 与 add_trend_band（Step 6）、draw_macd（MACD，专题 L25 起）、draw_bsps_raw 与
draw_bsp_timeline（Step 8 买卖点与确认时刻）……
"""
from typing import List, Optional, Sequence

from .style import LIGHT, setup_matplotlib


def _fmt_time(t, freq_hint=''):
    s = str(t)
    if len(s) >= 16 and (s[11:16] == '15:00' and freq_hint in ('D', 'W', 'M')):
        return s[:10]
    return s[5:16] if len(s) >= 16 else s


class ChanChart:

    def __init__(self, raw_bars: Sequence, start: int = 0, end: Optional[int] = None, title: str = '',
                 width: float = 14.0, height: float = 6.0, rows: int = 1, height_ratios=None,
                 theme: dict = None, freq: str = ''):
        self.plt = setup_matplotlib()
        self.raw_bars = raw_bars
        self.start = max(0, start)
        self.end = len(raw_bars) - 1 if end is None else min(end, len(raw_bars) - 1)
        self.c = theme or LIGHT
        self.freq = freq
        self.fig = self.plt.figure(figsize=(width, height), facecolor=self.c['surface'])
        self.rows = rows
        self.height_ratios = height_ratios or [1] * rows
        self._gs = self.fig.add_gridspec(rows, 1, height_ratios=self.height_ratios, hspace=0.32)
        self._next_row = 0
        self._bands = {}               # 坐标轴 → (分隔器, 最下面的色带)：同一个坐标轴下贴几条色带时依次往下排
        if title:
            self.fig.suptitle(title, x=0.01, ha='left', fontsize=13, color=self.c['ink'], fontweight='bold')

    # ------------------------------------------------------------------ 坐标轴
    def new_axes(self, subtitle: str = ''):
        ax = self.fig.add_subplot(self._gs[self._next_row, 0])
        self._next_row += 1
        ax.set_facecolor(self.c['surface'])
        for side in ('top', 'right'):
            ax.spines[side].set_visible(False)
        for side in ('left', 'bottom'):
            ax.spines[side].set_color(self.c['axis'])
        ax.tick_params(colors=self.c['muted'], labelsize=8.5)
        ax.grid(axis='y', color=self.c['grid'], linewidth=0.8)
        ax.set_axisbelow(True)
        if subtitle:
            ax.set_title(subtitle, loc='left', fontsize=10.5, color=self.c['ink2'], pad=6)
        return ax

    def _append_band(self, ax, where: str, size, pad: float):
        """在 ax 下方（上方）再贴一条与它共用横轴的色带；同一个 ax 的色带共用一个分隔器，一条接一条排下去，
        时间刻度只留在最下面那条。"""
        from mpl_toolkits.axes_grid1 import make_axes_locatable
        div, last = self._bands.get(id(ax), (None, None))
        if div is None:
            div = make_axes_locatable(ax)
        band = div.append_axes(where, size=size, pad=pad, sharex=ax)
        if where == 'bottom':
            (last or ax).tick_params(axis='x', labelbottom=False, length=0)
            self._bands[id(ax)] = (div, band)
        else:
            self._bands[id(ax)] = (div, last)
        return band

    def raw_window(self):
        return self.raw_bars[self.start:self.end + 1]

    def _ylim(self, ax, lows, highs, pad=0.06):
        lo, hi = min(lows), max(highs)
        span = (hi - lo) or abs(hi) * 0.01 or 1.0
        ax.set_ylim(lo - span * pad * 1.6, hi + span * pad * 1.6)

    def _time_ticks(self, ax, xs: List[int], times: List, n: int = 7):
        if not xs:
            return
        step = max(1, len(xs) // n)
        idx = list(range(0, len(xs), step))
        ax.set_xticks([xs[i] for i in idx])
        ax.set_xticklabels([_fmt_time(times[i], self.freq) for i in idx], rotation=0)

    # ------------------------------------------------------------------ 原始K线（raw x）
    def draw_raw(self, ax, width: float = 0.56, color: str = None, candle: bool = False, upto: int = None):
        """原始K线：默认画成灰色的高低区间条（不分阴阳）；candle=True 画成红空心 / 青实心的蜡烛。
        upto：只有这根及以前的K线是"当下已经走出来的"，之后的画成很淡的颜色（看"之后怎么走"用）。"""
        from matplotlib.patches import Rectangle
        bars = self.raw_window()
        col = color or self.c['raw']
        if not candle and (len(bars) > 2500 or upto is not None):   # K线很多时画成竖线（宽度按每根K线占的像素）
            ppx = self.fig.get_figwidth() * self.fig.dpi * 0.9 / max(1, len(bars))
            lw = max(0.5, min(2.0, ppx * 0.6 * 72 / self.fig.dpi))
            now = [b for b in bars if upto is None or b.index <= upto]
            later = [b for b in bars if upto is not None and b.index > upto]
            ax.vlines([b.index for b in now], [b.low for b in now], [b.high for b in now], colors=col,
                      linewidth=lw, zorder=2)
            if later:
                ax.vlines([b.index for b in later], [b.low for b in later], [b.high for b in later], colors=col,
                          linewidth=lw, zorder=2, alpha=0.28)
            bars_iter = ()
        else:
            bars_iter = bars
        for b in bars_iter:
            x = b.index
            if candle:
                up = b.close >= b.open
                cc = self.c['up'] if up else self.c['down']
                ax.vlines(x, b.low, b.high, color=cc, linewidth=0.8, zorder=2)
                lo, hi = min(b.open, b.close), max(b.open, b.close)
                ax.add_patch(Rectangle((x - width / 2, lo), width, max(hi - lo, 1e-9),
                                       facecolor=self.c['surface'] if up else cc, edgecolor=cc, linewidth=0.8,
                                       zorder=3))
            else:
                ax.add_patch(Rectangle((x - width / 2, b.low), width, max(b.high - b.low, 1e-9),
                                       facecolor=col, edgecolor=col, linewidth=0.6, zorder=2))
        ax.set_xlim(self.start - 1, self.end + 1)
        self._ylim(ax, [b.low for b in bars], [b.high for b in bars])
        self._time_ticks(ax, [b.index for b in bars], [b.time for b in bars])
        return ax

    def draw_merged_boxes(self, ax, merged_bars: Sequence, fill_groups: bool = True, lw: float = 1.3,
                          highlight=None):
        """合并K线画成方框，横跨它包含的原始K线：向上红实线、向下青虚线；包含了多根原始K线的方框加淡底色。"""
        from matplotlib.patches import Rectangle
        for m in merged_bars:
            if m.raw_end < self.start or m.raw_start > self.end:
                continue
            up = m.direction is None or int(m.direction) == 1
            cc = self.c['up'] if up else self.c['down']
            ls = '-' if up else (0, (3, 2))
            x0, x1 = m.raw_start - 0.44, m.raw_end + 0.44
            face = cc if (fill_groups and m.is_merged) else 'none'
            ax.add_patch(Rectangle((x0, m.low), x1 - x0, max(m.high - m.low, 1e-9), facecolor=face,
                                   alpha=0.14 if face != 'none' else 1.0, edgecolor='none', zorder=1))
            ax.add_patch(Rectangle((x0, m.low), x1 - x0, max(m.high - m.low, 1e-9), facecolor='none',
                                   edgecolor=cc, linewidth=(lw * 1.9 if highlight is not None and m.index in highlight
                                                            else lw), linestyle=ls, zorder=4))
        return ax

    def draw_fractals_raw(self, ax, fractals: Sequence, label_every: int = 0):
        """在原始K线坐标上标分型：顶 ▼ 在顶所在原始K线的上方，底 ▲ 在下方。"""
        lo, hi = ax.get_ylim()
        off = (hi - lo) * 0.025
        for n, f in enumerate(fractals):
            x = f.raw_index
            if x < self.start or x > self.end:
                continue
            if f.is_top:
                ax.plot([x], [f.price + off], marker='v', markersize=7, color=self.c['ink'], zorder=6,
                        markeredgecolor=self.c['surface'], markeredgewidth=1.2)
            else:
                ax.plot([x], [f.price - off], marker='^', markersize=7, color=self.c['ink'], zorder=6,
                        markeredgecolor=self.c['surface'], markeredgewidth=1.2)
            if label_every and n % label_every == 0:
                ax.annotate('%g' % f.price, (x, f.price + (2.2 * off if f.is_top else -2.2 * off)),
                            ha='center', va='bottom' if f.is_top else 'top', fontsize=7.5, color=self.c['ink2'])
        return ax

    # ------------------------------------------------------------------ 合并K线（merged x）
    def draw_merged_seq(self, ax, merged_bars: Sequence, k0: int, k1: int, width: float = 0.6,
                        fractals: Sequence = (), arrows: bool = False):
        """合并K线序列本身：一根一格。向上的画红色空心、向下的画青色实心（与方向一致的第二种编码）。"""
        from matplotlib.patches import Rectangle
        seq = [m for m in merged_bars if k0 <= m.index <= k1]
        for m in seq:
            up = m.direction is None or int(m.direction) == 1
            cc = self.c['up'] if up else self.c['down']
            ax.add_patch(Rectangle((m.index - width / 2, m.low), width, max(m.high - m.low, 1e-9),
                                   facecolor=self.c['surface'] if up else cc, edgecolor=cc, linewidth=1.1, zorder=3))
        ax.set_xlim(k0 - 1, k1 + 1)
        self._ylim(ax, [m.low for m in seq], [m.high for m in seq], pad=0.08)
        lo, hi = ax.get_ylim()
        off = (hi - lo) * 0.03
        for f in fractals:
            if not (k0 <= f.index <= k1):
                continue
            if f.is_top:
                ax.plot([f.index], [f.middle.high + off], marker='v', markersize=7.5, color=self.c['ink'],
                        zorder=6, markeredgecolor=self.c['surface'], markeredgewidth=1.2)
            else:
                ax.plot([f.index], [f.middle.low - off], marker='^', markersize=7.5, color=self.c['ink'],
                        zorder=6, markeredgecolor=self.c['surface'], markeredgewidth=1.2)
        if arrows:
            for m in seq:
                if m.direction is None:
                    continue
                ax.annotate('↑' if int(m.direction) == 1 else '↓', (m.index, lo + off * 0.6), ha='center',
                            va='bottom', fontsize=7, color=self.c['muted'])
        self._time_ticks(ax, [m.index for m in seq], [m.end_time for m in seq])
        return ax

    # ------------------------------------------------------------------ 笔（Step 3）
    STROKE_STYLE = {'confirmed': dict(ls='-', lw=2.0), 'ended': dict(ls=(0, (6, 3)), lw=1.9),
                    'open': dict(ls=(0, (1.2, 3)), lw=1.9)}

    def draw_strokes_raw(self, ax, strokes, color: str = None, with_status: bool = True, lw_scale: float = 1.0):
        """笔画在原始K线坐标上：端点是顶、底所在的原始K线和价格。已确认实线、已结束虚线、进行中点线。"""
        col = color or self.c['violet']
        for s in strokes:
            if s.end.raw_index < self.start or s.start.raw_index > self.end:
                continue
            st = self.STROKE_STYLE[s.status.value] if with_status else self.STROKE_STYLE['confirmed']
            ax.plot([s.start.raw_index, s.end.raw_index], [s.start.price, s.end.price], color=col,
                    linestyle=st['ls'], linewidth=st['lw'] * lw_scale, zorder=5, solid_capstyle='round')
        return ax

    def draw_strokes_merged(self, ax, strokes, k0: int, k1: int, color: str = None):
        """笔画在合并K线坐标上：端点是分型中间那根合并K线（看得出中间隔了几根K线）。"""
        col = color or self.c['violet']
        for s in strokes:
            if s.end.index < k0 or s.start.index > k1:
                continue
            st = self.STROKE_STYLE[s.status.value]
            ax.plot([s.start.index, s.end.index], [s.start.price, s.end.price], color=col, linestyle=st['ls'],
                    linewidth=st['lw'], zorder=5)
        return ax

    def draw_fractal_marks(self, ax, fractals, endpoint_ids, merged: bool = False, k0: int = None, k1: int = None):
        """分型：作为笔端点的画 ▼▲，没被采用的画灰色 ×（L69 第2段"打X"）。merged=True 时用合并K线坐标。"""
        lo, hi = ax.get_ylim()
        off = (hi - lo) * 0.028
        for f in fractals:
            x = f.index if merged else f.raw_index
            if merged and not (k0 <= x <= k1):
                continue
            if not merged and not (self.start <= x <= self.end):
                continue
            y = f.price + off if f.is_top else f.price - off
            if id(f) in endpoint_ids:
                ax.plot([x], [y], marker='v' if f.is_top else '^', markersize=7, color=self.c['ink'], zorder=6,
                        markeredgecolor=self.c['surface'], markeredgewidth=1.1)
            else:
                ax.plot([x], [y], marker='x', markersize=4.6, color=self.c['muted'], zorder=4, markeredgewidth=1.1)
        return ax

    # ------------------------------------------------------------------ 线段（Step 4）
    SEGMENT_STYLE = {'confirmed': dict(ls='-', lw=3.3), 'ended': dict(ls=(0, (6, 3)), lw=3.1),
                     'open': dict(ls=(0, (1.4, 2.6)), lw=3.0)}

    def draw_segments_raw(self, ax, segments, color: str = None, with_status: bool = True, mark_case: bool = True,
                          mark_start: bool = True, alpha: float = 0.9, lw_scale: float = 1.0, fs: float = 8.5):
        """线段画在原始K线坐标上（端点 = 笔端点所在的原始K线和价格）。已确认实线、已结束虚线、进行中点线。
        mark_case：在终点旁标结束情况（①第一种、②第二种、②'第二种情况里同时确认的下一段）；
        mark_start：起点不是段内极值时（L78 第16段），在段内真正的极值处画一个空心圈。"""
        col = color or self.c['ink']
        lo, hi = ax.get_ylim()
        off = (hi - lo) * 0.035
        for sg in segments:
            if sg.end.raw_index < self.start or sg.start.raw_index > self.end:
                continue
            stv = getattr(sg.status, 'value', sg.status)            # 递归出的次级别走势（LevelMove）的状态是字符串
            st = self.SEGMENT_STYLE[stv] if with_status else self.SEGMENT_STYLE['confirmed']
            ax.plot([sg.start.raw_index, sg.end.raw_index], [sg.start.price, sg.end.price], color=col,
                    linestyle=st['ls'], linewidth=st['lw'] * lw_scale, zorder=6, alpha=alpha, solid_capstyle='round')
            if mark_case and sg.end_info is not None and self.start <= sg.end.raw_index <= self.end:
                tag = {'case1': '①', 'case2': '②', 'case2_next': "②'"}[sg.end_info.case.value]
                up = sg.direction.value > 0
                ax.annotate(tag, (sg.end.raw_index, sg.end.price + (off if up else -off)), ha='center',
                            va='bottom' if up else 'top', fontsize=fs + 1, color=col, fontweight='bold', zorder=8)
            if mark_start and not sg.start_is_extreme:
                p = sg.high_point if sg.direction.value < 0 else sg.low_point
                if p is not None and self.start <= p.raw_index <= self.end:
                    ax.plot([p.raw_index], [p.price], marker='o', markersize=11, markerfacecolor='none',
                            markeredgecolor=self.c['accent2'], markeredgewidth=2.0, zorder=9)
        return ax

    def segment_legend_items(self, color: str = None):
        col = color or self.c['ink']
        return [('线段·已确认', dict(color=col, lw=3.3)), ('线段·已结束', dict(color=col, lw=3.1, ls=(0, (6, 3)))),
                ('线段·进行中', dict(color=col, lw=3.0, ls=(0, (1.4, 2.6)))),
                ('起点不是段内极值（L78 第16段）', dict(color=self.c['accent2'], marker='o', ls='none', markersize=9,
                                                    markerfacecolor='none', markeredgewidth=2.0))]

    # ------------------------------------------------------------------ 中枢（Step 5）
    PIVOT_STYLE = {'confirmed': dict(ls='-', lw=1.7), 'ended': dict(ls=(0, (5, 3)), lw=1.6),
                   'extending': dict(ls=(0, (1.2, 2.4)), lw=1.7)}
    RELATION_TAG = {'up': '↑', 'down': '↓', 'expand': '扩'}

    def draw_pivots_raw(self, ax, pivots, color: str = None, gg_dd: bool = False, z_marks: bool = False,
                        third: bool = True, labels: bool = True, fs: float = 8.0, alpha: float = 0.12):
        """中枢画在原始K线坐标上：[ZD, ZG] 是一个方框，从中枢第一段的起点画到最后一段震荡的终点
        （离开段、回试不在框里）。边框：实线已确认、虚线已结束、点线延伸中。
        gg_dd：GG、DD 画成框上下的细虚线（Z 走势段的最高、最低，L20 第6段）；
        z_marks：Z 走势段（与中枢第一段同向的震荡）画一道半透明的粗线；
        third：第三类买卖点——▲ 三买画在回试低点下方，▼ 三卖画在回抽高点上方，候选画空心；
               从框的右端到这一点画一条比较用的细虚线（三买比 ZG，三卖比 ZD，L20 第9段）；
        labels：框左上角标与前一个中枢的关系（↑ 上涨、↓ 下跌、扩 扩张，L20 中心定理二），9 段以上再标"9+"（L33）。"""
        from matplotlib.patches import Rectangle
        col = color or self.c['accent']
        lo, hi = ax.get_ylim()
        off = (hi - lo) * 0.03
        for p in pivots:
            x0, x1 = p.start.raw_index, p.end.raw_index
            if x1 < self.start or x0 > self.end:
                continue
            st = self.PIVOT_STYLE[p.status.value]
            h = max(p.zg - p.zd, (hi - lo) * 0.003)                 # 只有一个价位的中枢（L54）也看得见
            ax.add_patch(Rectangle((x0, p.zd), x1 - x0, h, facecolor=col, alpha=alpha, edgecolor='none', zorder=1.5))
            ax.add_patch(Rectangle((x0, p.zd), x1 - x0, h, facecolor='none', edgecolor=col, linewidth=st['lw'],
                                   linestyle=st['ls'], zorder=7))
            if gg_dd:
                for y in (p.gg, p.dd):
                    ax.plot([x0, x1], [y, y], color=col, lw=0.9, ls=(0, (2, 2)), zorder=7, alpha=0.9)
            if z_marks:
                for m in p.z:
                    ax.plot([m.start.raw_index, m.end.raw_index], [m.start.price, m.end.price], color=col, lw=10,
                            alpha=0.3, zorder=5.5, solid_capstyle='round')
            if labels:
                tags = []
                if p.relation is not None:
                    tags.append(self.RELATION_TAG[p.relation.value])
                if p.upgraded:
                    tags.append('9+')
                if tags:
                    ax.annotate(' '.join(tags), (x0, p.zd + h), xytext=(2, 2.5), textcoords='offset points',
                                ha='left', va='bottom', fontsize=fs, color=col, fontweight='bold', zorder=9)
            t = p.third
            if third and t is not None and self.start <= t.point.raw_index <= self.end:
                buy = t.kind > 0
                cc = self.c['up'] if buy else self.c['down']
                xt = t.point.raw_index
                ax.plot([x1, xt], [t.bound, t.bound], color=cc, lw=1.0, ls=(0, (3, 2)), zorder=7)
                y = t.price - off if buy else t.price + off
                ax.plot([xt], [y], marker='^' if buy else 'v', markersize=9.5, zorder=10,
                        markerfacecolor=self.c['surface'] if t.is_candidate else cc, markeredgecolor=cc,
                        markeredgewidth=1.6)
                if labels:
                    ax.annotate('三买' if buy else '三卖', (xt, y), xytext=(0, -8 if buy else 8),
                                textcoords='offset points', ha='center', va='top' if buy else 'bottom', fontsize=fs,
                                color=cc, fontweight='bold', zorder=10)
        return ax

    def pivot_legend_items(self, color: str = None, z_marks: bool = False, gg_dd: bool = False):
        col = color or self.c['accent']
        items = [('中枢 [ZD, ZG]·已确认', dict(color=col, lw=1.7)), ('·已结束', dict(color=col, lw=1.6, ls=(0, (5, 3)))),
                 ('·延伸中', dict(color=col, lw=1.7, ls=(0, (1.2, 2.4))))]
        if gg_dd:
            items.append(('GG / DD', dict(color=col, lw=0.9, ls=(0, (2, 2)))))
        if z_marks:
            items.append(('Z 走势段', dict(color=col, lw=8, alpha=0.3)))
        return items + [('第三类买点', dict(color=self.c['up'], marker='^', ls='none', markersize=8)),
                        ('第三类卖点', dict(color=self.c['down'], marker='v', ls='none', markersize=8))]

    # ------------------------------------------------------------------ 走势类型（Step 6）
    TREND_LS = {'confirmed': '-', 'ended': (0, (5, 3)), 'open': (0, (1.2, 2.4))}

    def trend_color(self, kind) -> str:
        """走势类型的颜色：上涨红、下跌青、盘整灰（扩张 / 中枢组用橙）。kind 是 TrendKind 或它的值。"""
        v = getattr(kind, 'value', kind)
        return {'up': self.c['up'], 'down': self.c['down'], 'range': self.c['muted'],
                'group': self.c['accent2']}[v]

    def draw_trend_types_raw(self, ax, trend_types, groups=(), labels: bool = True, extremes: bool = True,
                             fs: float = 8.5, lw: float = 7.0, label_ranges: bool = True):
        """走势类型画在原始K线坐标上：起点到终点一道半透明的粗线（上涨红、下跌青、盘整灰；实线已确认、虚线已结束、
        点线进行中），分界点（连接点，2007-05-21 答疑4）画黑点；中枢组画成震荡区间 [DD, GG] 的浅橙色底和虚框；
        extremes：起点、终点不是段内极值时，在真正的极值处画空心橙圈（L99 第6段：先保证中枢的确立）。"""
        from matplotlib.patches import Rectangle
        lo, hi = ax.get_ylim()
        off = (hi - lo) * 0.04
        bg = dict(facecolor=self.c['surface'], edgecolor='none', pad=0.6, alpha=0.8)
        for g in groups:
            x0, x1 = g.start.raw_index, g.end.raw_index
            if x1 < self.start or x0 > self.end:
                continue
            col = self.c['accent2']
            ax.add_patch(Rectangle((x0, g.dd), x1 - x0, g.gg - g.dd, facecolor=col, alpha=0.06, edgecolor='none',
                                   zorder=0.6))
            ax.add_patch(Rectangle((x0, g.dd), x1 - x0, g.gg - g.dd, facecolor='none', edgecolor=col, lw=1.1,
                                   ls=(0, (4, 3)), zorder=0.7))
            if labels:
                ax.annotate('中枢组 #%d：%s' % (g.index, g.label), (max(x0, self.start), g.gg), xytext=(3, 3),
                            textcoords='offset points', ha='left', va='bottom', fontsize=fs, color=col,
                            fontweight='bold', zorder=9, bbox=bg)
        shown = [t for t in trend_types if t.end.raw_index >= self.start and t.start.raw_index <= self.end]
        for t in shown:
            x0, x1 = t.start.raw_index, t.end.raw_index
            col = self.trend_color(t.kind)
            ax.plot([x0, x1], [t.start.price, t.end.price], color=col, lw=lw, alpha=0.38 if t.is_trend else 0.30,
                    ls=self.TREND_LS[t.status.value], solid_capstyle='round', zorder=4.6)
            if labels and (t.is_trend or (label_ranges and t.group is None)):
                xm, ym = (x0 + x1) / 2.0, (t.start.price + t.end.price) / 2.0
                ax.annotate('%s #%d' % (t.kind.label, t.index), (xm, ym), xytext=(0, 9 if t.is_trend else -12),
                            textcoords='offset points', ha='center', va='center', fontsize=fs, color=col,
                            fontweight='bold', zorder=9, bbox=bg)
            if extremes and t.is_trend:
                for ok, p in ((t.start_is_extreme, t.low_point if t.kind.sign > 0 else t.high_point),
                              (t.end_is_extreme, t.high_point if t.kind.sign > 0 else t.low_point)):
                    if not ok and p is not None and self.start <= p.raw_index <= self.end:
                        ax.plot([p.raw_index], [p.price], marker='o', markersize=12, markerfacecolor='none',
                                markeredgecolor=self.c['accent2'], markeredgewidth=2.0, zorder=9.5)
        pts = ([shown[0].start] + [t.end for t in shown]) if shown else []
        for p in pts:
            if self.start <= p.raw_index <= self.end:
                ax.plot([p.raw_index], [p.price], marker='o', markersize=5.5, color=self.c['ink'], zorder=9.6)
        return ax

    def trend_legend_items(self):
        return [('上涨', dict(color=self.c['up'], lw=7, alpha=0.4)), ('下跌', dict(color=self.c['down'], lw=7, alpha=0.4)),
                ('盘整', dict(color=self.c['muted'], lw=7, alpha=0.35)),
                ('中枢组（扩张）[DD, GG]', dict(color=self.c['accent2'], lw=1.2, ls=(0, (4, 3)))),
                ('连接点', dict(color=self.c['ink'], marker='o', ls='none', markersize=5.5)),
                ('真正的极值（起止点不是时）', dict(color=self.c['accent2'], marker='o', ls='none', markersize=9,
                                                markerfacecolor='none', markeredgewidth=2.0))]

    def add_trend_band(self, ax, items, label: str = '标准分解', size: str = '5%', pad: float = 0.05,
                       fs: float = 8.0, where: str = 'bottom'):
        """在 ax 下方（或上方）贴一条标准分解色带：每段走势类型（TrendType）或中枢组（PivotGroup，记为一段扩张）一格，
        上涨红、下跌青、盘整灰、扩张橙；进行中的那格画斜线。与 ax 共用原始K线横轴。"""
        from matplotlib.patches import Rectangle
        band = self._append_band(ax, where, size, pad)
        band.set_facecolor(self.c['surface'])
        for side in ('top', 'right', 'left', 'bottom'):
            band.spines[side].set_visible(False)
        band.set_yticks([])
        band.set_ylim(0, 1)
        for it in items:
            a, b = it.start.raw_index, it.end.raw_index
            a, b = max(a, self.start), min(b, self.end)
            if b <= a:
                continue
            is_group = not hasattr(it, 'kind')
            col = self.c['accent2'] if is_group else self.trend_color(it.kind)
            status = it.status.value
            band.add_patch(Rectangle((a, 0.08), b - a, 0.84, facecolor=col, alpha=0.55 if status != 'open' else 0.3,
                                     edgecolor=self.c['surface'], lw=1.0, hatch='///' if status == 'open' else None))
            text = '扩张' if is_group else it.kind.label
            if (b - a) > (self.end - self.start) * 0.035:
                band.text((a + b) / 2.0, 0.5, text, ha='center', va='center', fontsize=fs, color=self.c['ink'],
                          fontweight='bold')
        band.set_ylabel(label, rotation=0, ha='right', va='center', fontsize=8.5, color=self.c['ink2'], labelpad=6)
        if where == 'bottom':
            band.tick_params(axis='x', colors=self.c['muted'], labelsize=8.5, length=0)
        else:
            band.tick_params(axis='x', labelbottom=False, length=0)
        return band

    # ------------------------------------------------------------------ MACD（专题 L25）
    DEA_COLOR = '#c08f00'

    def draw_macd(self, ax, macd, upto: int = None, later=None, lw: float = 1.3, fs: float = 8.5):
        """MACD 画在原始K线坐标上。macd 是 MacdCalculator（可以是大一级周期的：每组画一根柱子，横跨它所含的原始K线）。
        柱子红正、青负；DIF（白线）用墨色、DEA（黄线）用暗黄；0 轴一条细线。
        upto：画到这根原始K线为止（当下）；later：另一份算到更后面的 MACD，upto 之后的部分画成淡色。"""
        from matplotlib.patches import Rectangle

        def rows(m, a, b):
            return [g for g in m.series() if g[1] >= a and g[0] <= b]

        def paint(G, alpha):
            for g0, g1, _, _, h in G:
                cc = self.c['up'] if h > 0 else self.c['down']
                ax.add_patch(Rectangle((g0 - 0.45, min(0.0, h)), g1 - g0 + 0.9, abs(h), facecolor=cc, edgecolor='none',
                                       alpha=0.75 * alpha, zorder=2))
            xs = [g[1] for g in G]
            ax.plot(xs, [g[2] for g in G], color=self.c['ink'], lw=lw, alpha=alpha, zorder=4)
            ax.plot(xs, [g[3] for g in G], color=self.DEA_COLOR, lw=lw, alpha=alpha, zorder=4)

        end = self.end if upto is None else min(self.end, upto)
        G = rows(macd, self.start, end)
        if upto is not None:
            G = [g for g in G if g[0] <= upto]
        paint(G, 1.0)
        vals = [v for g in G for v in (g[2], g[3], g[4])]
        if later is not None and upto is not None and upto < self.end:
            G2 = [g for g in rows(later, upto, self.end) if g[1] > upto]
            if G and G2:
                G2 = [G[-1]] + G2
            paint(G2, 0.3)
            vals += [v for g in G2 for v in (g[2], g[3], g[4])]
        ax.axhline(0, color=self.c['axis'], lw=0.9, zorder=3)
        ax.set_xlim(self.start - 1, self.end + 1)
        if vals:
            lo, hi = min(vals + [0.0]), max(vals + [0.0])
            sp = (hi - lo) or 1.0
            ax.set_ylim(lo - sp * 0.12, hi + sp * 0.22)
        bars = self.raw_window()
        self._time_ticks(ax, [b.index for b in bars], [b.time for b in bars])
        return ax

    def macd_legend_items(self, label: str = 'MACD'):
        return [('DIF（白线）', dict(color=self.c['ink'], lw=1.4)), ('DEA（黄线）', dict(color=self.DEA_COLOR, lw=1.4)),
                ('红柱 / 绿柱', dict(color=self.c['up'], lw=6, alpha=0.75))]

    STATE_COLORS = {'(1,1)': ('up', 1.0), '(1,0)': ('up', 0.32), '(-1,1)': ('down', 1.0), '(-1,0)': ('down', 0.32)}

    def add_state_band(self, ax, log, last_index: int, label: str = 'L91 状态', size: str = '6%', pad: float = 0.05):
        """在 ax 下方贴一条 L91 笔状态色带（与 ax 共用原始K线横轴，时间刻度移到色带下面）。
        (1,1) 红、(1,0) 浅红、(-1,1) 青、(-1,0) 浅青；log 为 StateTracker.log，t.at 处理完第 at 根K线后进入 t.to。
        一根K线内部经过的状态（t.passed）在色带上方画一个小黑点。"""
        from matplotlib.patches import Rectangle
        band = self._append_band(ax, 'bottom', size, pad)
        band.set_facecolor(self.c['surface'])
        for side in ('top', 'right', 'left', 'bottom'):
            band.spines[side].set_visible(False)
        band.set_yticks([])
        band.set_ylim(0, 1)
        for t, nxt in zip(log, list(log[1:]) + [None]):
            if t.to is None:
                continue
            a, b = t.at, (nxt.at if nxt is not None else last_index + 1)
            if t.passed and self.start <= t.at <= self.end:
                band.plot([t.at], [1.08], marker='o', markersize=2.6, color=self.c['ink'], clip_on=False)
            a, b = max(a, self.start), min(b, self.end + 1)
            if b <= a:
                continue
            key, alpha = self.STATE_COLORS[t.to.code]
            band.add_patch(Rectangle((a - 0.5, 0.0), b - a, 1.0, facecolor=self.c[key], alpha=alpha,
                                     edgecolor='none'))
        band.set_ylabel(label, rotation=0, ha='right', va='center', fontsize=8.5, color=self.c['ink2'], labelpad=6)
        band.tick_params(axis='x', colors=self.c['muted'], labelsize=8.5, length=0)
        return band

    # ------------------------------------------------------------------ 图例与输出
    # ------------------------------------------------------------------ Step 8 买卖点
    BSP_SIZE = {1: 11.0, 2: 10.0, 3: 9.5, 0: 8.0}

    def bsp_color(self, p) -> str:
        if not p.is_live:
            return self.c['muted']
        return self.c['up'] if p.side > 0 else self.c['down']

    def draw_bsps_raw(self, ax, points, labels: bool = True, lag: bool = True, fs: float = 8.2, closes=None,
                      when=None, skip=()):
        """买卖点（Step 8）：买点 ▲ 画在点位下方，卖点 ▼ 画在上方；三类买卖点实心，盘整背驰点空心，失效、撤销的灰色并标 ×。
        lag：从点位画一条点线到成立的那根K线（那时的收盘价 closes[k]，空心圆）——成立要等决定点位的那段线段结束。
        when：K线序号 → 时间文字（给出时标签第二行写成立时刻）。skip：不画的点（BSPoint 的 index）。"""
        lo, hi = ax.get_ylim()
        off = (hi - lo) * 0.028
        for p in points:
            if p.index in skip or not (self.start <= p.point_at <= self.end):
                continue
            buy = p.side > 0
            col = self.bsp_color(p)
            y = p.price - off if buy else p.price + off
            hollow = p.kind.cls == 0 or not p.is_live
            ax.plot([p.point_at], [y], marker='^' if buy else 'v', markersize=self.BSP_SIZE[p.kind.cls], zorder=11,
                    markerfacecolor=self.c['surface'] if hollow else col, markeredgecolor=col, markeredgewidth=1.6,
                    ls='none')
            if lag and closes is not None and p.ended_at is not None and p.ended_at <= self.end:
                e = p.ended_at
                ax.plot([p.point_at, e], [p.price, closes[e]], color=col, lw=1.0, ls=(0, (1.4, 1.8)), zorder=8)
                ax.plot([e], [closes[e]], marker='o', markersize=5, markerfacecolor=self.c['surface'],
                        markeredgecolor=col, markeredgewidth=1.3, zorder=9, ls='none')
            if labels:
                t = '%s %s%s' % (p.kind.short, ('%.2f' % p.price).rstrip('0').rstrip('.'), '' if p.is_live else ' ×')
                if when is not None and p.ended_at is not None and p.is_live:
                    t += '\n成立 %s' % when(p.ended_at)
                ax.annotate(t, (p.point_at, y), xytext=(0, -9 if buy else 9), textcoords='offset points',
                            ha='center', va='top' if buy else 'bottom', fontsize=fs, color=col, fontweight='bold',
                            zorder=12.5 if p.is_live else 11.5, linespacing=1.2,   # 有效的点的标签压在失效的上面
                            bbox=dict(boxstyle='round,pad=0.12', facecolor=self.c['surface'], edgecolor='none',
                                      alpha=0.9 if p.is_live else 0.75))
        return ax

    def bsp_legend_items(self):
        c = self.c
        return [('买点（实心：三类买卖点）', dict(color=c['up'], marker='^', ls='none', markersize=9)),
                ('卖点', dict(color=c['down'], marker='v', ls='none', markersize=9)),
                ('盘整背驰点（空心）', dict(color=c['up'], marker='^', ls='none', markersize=8,
                                       markerfacecolor=c['surface'], markeredgewidth=1.5)),
                ('失效 / 撤销', dict(color=c['muted'], marker='^', ls='none', markersize=8,
                                 markerfacecolor=c['surface'], markeredgewidth=1.5)),
                ('点位 → 成立（那时的收盘价）', dict(color=c['ink2'], lw=1.0, ls=(0, (1.4, 1.8)), marker='o',
                                             markersize=4.5, markerfacecolor=c['surface']))]

    def draw_bsp_timeline(self, ax, points, now: int, fs: float = 8.0, when=None):
        """确认时刻（Step 8）：每个点一行——● 点位所在的K线；细条 = 候选（决定点位的那段线段还在走），中条 = 已成立，
        粗条 = 已确认（画到结局第一次得出、至少一小段），◆ = 结局得出；× = 失效，⊘ = 撤销。横轴与K线图相同。"""
        pts = sorted([p for p in points if p.first_at <= self.end and (p.closed_at or now) >= self.start],
                     key=lambda p: (p.first_at, p.index))
        for row, p in enumerate(pts):
            col = self.c['up'] if p.side > 0 else self.c['down']
            stop = p.closed_at if p.closed_at is not None else now
            e1 = p.ended_at if p.ended_at is not None else stop
            e2 = p.confirmed_at if p.confirmed_at is not None else stop
            if p.confirmed_at is not None and p.closed_at is None:   # 已确认之后画到结局得出为止（至少一小段）
                stop = max(p.confirmed_at + (self.end - self.start) // 40, p.outcome_at or 0)
                stop = min(stop, self.end)
            y = -row
            ax.plot([p.first_at, e1], [y, y], color=col, lw=2.0, alpha=0.45, solid_capstyle='butt', zorder=3)
            if p.ended_at is not None:
                ax.plot([p.ended_at, e2], [y, y], color=col, lw=4.2, alpha=0.6, solid_capstyle='butt', zorder=3)
            if p.confirmed_at is not None:
                ax.plot([p.confirmed_at, stop], [y, y], color=col, lw=6.5, alpha=0.9, solid_capstyle='butt', zorder=3)
            ax.plot([p.point_at], [y], marker='o', markersize=5.5, color=col, zorder=5, ls='none')
            if p.outcome_at is not None and p.outcome_at <= self.end and p.is_live:
                ax.plot([p.outcome_at], [y], marker='D', markersize=5, color=col, markeredgecolor=self.c['ink'],
                        markeredgewidth=0.8, zorder=6, ls='none')
            ax.plot([p.point_at, p.first_at], [y, y], color=col, lw=0.8, ls=(0, (1, 1.6)), zorder=2)
            if p.closed_at is not None:
                ax.plot([p.closed_at], [y], marker='x' if p.status.value == 'failed' else '$\\oslash$',
                        markersize=8 if p.status.value == 'failed' else 9, color=self.c['ink'], mew=1.8, zorder=6,
                        ls='none')
            name = '%s %s' % (p.kind.short, ('%.2f' % p.price).rstrip('0').rstrip('.'))
            if p.lag is not None:
                name += '　lag %d' % p.lag
            ax.annotate(name, (max(min(p.point_at, p.first_at), self.start), y), xytext=(-5, 0),
                        textcoords='offset points', ha='right',
                        va='center', fontsize=fs, color=col if p.is_live else self.c['muted'], fontweight='bold',
                        zorder=7)
        ax.set_ylim(-len(pts) + 0.4, 0.8)
        ax.set_yticks([])
        ax.grid(False)
        ax.set_xlim(self.start - 1, self.end + 1)
        bars = self.raw_window()
        self._time_ticks(ax, [b.index for b in bars], [b.time for b in bars])
        return pts

    def bsp_timeline_legend_items(self):
        c = self.c
        return [('● 点位', dict(color=c['ink2'], marker='o', ls='none', markersize=5)),
                ('候选', dict(color=c['ink2'], lw=2.0, alpha=0.45)), ('已成立', dict(color=c['ink2'], lw=4.2, alpha=0.6)),
                ('已确认', dict(color=c['ink2'], lw=6.5, alpha=0.9)),
                ('◆ 结局得出', dict(color=c['ink2'], marker='D', ls='none', markersize=5, markeredgecolor=c['ink'])),
                ('失效', dict(color=c['ink'], marker='x', ls='none', markersize=7, mew=1.6))]

    def legend(self, ax, items, loc='upper left', ncol=None, handlelength=2.2):
        """items：[(说明, 样式 dict)]，样式 dict 交给 Line2D。线段的虚线花纹较长，图例里要 handlelength≈4 才看得出来。"""
        from matplotlib.lines import Line2D
        handles = [Line2D([0], [0], **st) for _, st in items]
        lg = ax.legend(handles, [t for t, _ in items], loc=loc, fontsize=8.5, frameon=False,
                       ncol=ncol or len(items), handlelength=handlelength)
        for t in lg.get_texts():                     # 文字用墨色（labelcolor 参数要 matplotlib 3.3+）
            t.set_color(self.c['ink2'])
        return lg

    def save(self, path: str, dpi: int = 150):
        import os
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        self.fig.savefig(path, dpi=dpi, facecolor=self.c['surface'], bbox_inches='tight', pad_inches=0.25)
        self.plt.close(self.fig)
        return path
