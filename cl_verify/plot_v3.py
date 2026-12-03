# -*- coding: utf-8 -*-
"""
画 chan_v3 的多级别结构（K线 + 各级别走势类型 + 中枢），可选叠加旧的“线段的线段”做对照。

    python cl_verify/plot_v3.py cl_testdata/001317.SZ.csv.gz --out img
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                     # noqa: E402
from matplotlib import font_manager                 # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import chan_v3 as cv                                # noqa: E402
from resample_lv import resample                    # noqa: E402

for f in font_manager.findSystemFonts():
    if any(k in f for k in ('NotoSansCJK', 'SourceHan', 'msyh', 'simhei', 'wqy')):
        font_manager.fontManager.addfont(f)
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=f).get_name()
        break
plt.rcParams['axes.unicode_minus'] = False


def draw(ax, kb, res, t0, t1, trend_styles, pivot_styles, extra=()):
    kb = kb[(kb['trade_time'] >= t0) & (kb['trade_time'] <= t1)].reset_index(drop=True)
    times = kb['trade_time'].values
    xs = np.arange(len(kb))
    up = kb['close'] >= kb['open']
    ax.vlines(xs, kb['low'], kb['high'], color=np.where(up, '#d9534f', '#3c9a5f'), lw=0.6)
    ax.bar(xs, (kb['close'] - kb['open']).abs().clip(lower=1e-6), bottom=kb[['open', 'close']].min(axis=1),
           color=np.where(up, '#d9534f', '#3c9a5f'), width=0.7, alpha=0.55)

    def x_of(p):
        return int(np.searchsorted(times, p.time + ' ' if len(p.time) <= 10 else p.time))

    def visible(a, b):
        return not (b.time < t0 or a.time > t1)

    for name, color, lw, ls in extra:          # 对照线：[(点列, 颜色, 线宽, 线型)]
        pts = name
        for a, b in zip(pts, pts[1:]):
            if visible(a, b):
                ax.plot([x_of(a), x_of(b)], [a.price, b.price], color=color, lw=lw, ls=ls, alpha=0.9)
    for name, color, lw in trend_styles:
        lv = res.level(name)
        for t in (lv.trends if lv else []):
            a, b = t.move.start, t.move.end
            if visible(a, b):
                ls = ':' if t.grouped else ('-' if t.state == 'confirmed' else '--')
                ax.plot([x_of(a), x_of(b)], [a.price, b.price], color=color, lw=lw, alpha=0.95, ls=ls)
        if lv and lv.tail is not None:            # 进行中那段之后，价格已越过它的起点
            a, b = lv.trends[-1].move.end, lv.tail
            ax.plot([x_of(a), x_of(b)], [a.price, b.price], color=color, lw=max(lw - 1, 1), alpha=0.4, ls=':')
    for name, color, alpha, label in pivot_styles:
        for p in (res.level(name).pivots if res.level(name) else []):
            first_turn = p.parts[0].end                  # 画框从第一段的终点（第一次转折）画到离开段的起点
            if visible(first_turn, p.end):
                a, b = x_of(first_turn), x_of(p.end)
                ax.add_patch(plt.Rectangle((a, p.zd), max(b - a, 1), p.zg - p.zd, color=color, alpha=alpha, lw=0))
                if label:
                    ax.text(a, p.zg, f'ZG {p.zg:.2f}', fontsize=7, color=color, va='bottom')
                    ax.text(a, p.zd, f'ZD {p.zd:.2f}', fontsize=7, color=color, va='top')
    ticks = np.linspace(0, len(kb) - 1, 9).astype(int)
    ax.set_xticks(ticks)
    ax.set_xticklabels([times[t][:10] for t in ticks], fontsize=8)
    ax.set_xlim(-1, len(kb))
    ax.grid(alpha=0.25)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('csv')
    ap.add_argument('--out', default='img')
    ap.add_argument('--zoom-from', default='2026-06-15')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    code = os.path.basename(a.csv).split('.csv')[0]
    df = pd.read_csv(a.csv)
    res = cv.analyze(df)
    segseg = cv.upper_points(res.segments, cv.segment_can_end, cv.segment_ends)
    t0, t1 = df['trade_time'].iat[0], df['trade_time'].iat[-1]

    # 图 1：全段，日K线。5 分钟 / 30 分钟级别走势类型与中枢，灰色细线是“线段的线段”
    fig, ax = plt.subplots(figsize=(17, 7.5))
    draw(ax, resample(df, 'D'), res, t0, t1,
         trend_styles=[('5min', '#e67e22', 1.4), ('30min', '#c0392b', 2.8)],
         pivot_styles=[('5min', '#2e86c1', 0.12, False), ('30min', '#1e8449', 0.16, True)],
         extra=[(segseg, '#888888', 0.8, '-')])
    ax.set_title(f'{code}  chan_v3：橙=5分钟级别走势类型  红=30分钟级别走势类型  蓝框=5分钟中枢  绿框=30分钟中枢'
                 f'  灰线=“线段的线段”  （虚线=尚未确认，点线=从背驰点取三段构成的段，淡点线=进行中那段之后越过起点的价格）', fontsize=10)
    plt.tight_layout()
    f1 = os.path.join(a.out, f'{code}_v3_levels_daily.png')
    plt.savefig(f1, dpi=110)
    plt.close(fig)

    # 图 2：近期，30 分钟K线。线段、1 分钟 / 5 分钟级别走势类型，1 分钟与 5 分钟中枢
    fig, ax = plt.subplots(figsize=(17, 7.5))
    draw(ax, resample(df, '30min'), res, a.zoom_from, t1,
         trend_styles=[('1min', '#e67e22', 1.8), ('5min', '#c0392b', 2.6)],
         pivot_styles=[('1min', '#2e86c1', 0.16, True), ('5min', '#1e8449', 0.12, True)],
         extra=[(res.segments, '#7f8c8d', 0.8, '-')])
    ax.set_title(f'{code}  {a.zoom_from} 起，30分钟K线：灰=线段  橙=1分钟级别走势类型  红=5分钟级别  '
                 f'蓝框=1分钟中枢  绿框=5分钟中枢  （虚线=尚未确认，点线=从背驰点取三段构成的段，淡点线=进行中那段之后越过起点的价格）', fontsize=10)
    plt.tight_layout()
    f2 = os.path.join(a.out, f'{code}_v3_levels_recent.png')
    plt.savefig(f2, dpi=110)
    plt.close(fig)
    print(f1, f2)
