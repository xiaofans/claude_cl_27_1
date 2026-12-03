# -*- coding: utf-8 -*-
"""
chan_v3 用法示例：打印每个级别最近几段走势类型、最近的中枢和第三类买卖点。

    python cl_verify/demo_v3.py cl_testdata/001317.SZ.csv.gz
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import chan_v3 as cv                                # noqa: E402

STATE = {'confirmed': '已确认', 'ended': '已结束', 'open': '进行中'}


def show(res, last=3):
    print(f'笔 {len(res.strokes) - 1} 段，线段 {len(res.segments) - 1} 段')
    for lv in res.levels:
        print(f'\n== {lv.name} 级别：组成段 {len(lv.moves)}，走势类型 {len(lv.trends)}，中枢 {len(lv.pivots)}')
        for t in lv.trends[-last:]:
            a, b = t.move.start, t.move.end
            inside = t.move.low < min(a.price, b.price) or t.move.high > max(a.price, b.price)
            print(f'  {STATE[t.state]:3s} {t.kind:4s} {a.time[:16]} {a.price:>8.2f} → {b.time[:16]} {b.price:>8.2f}'
                  + (f'（段内 {t.move.low:.2f}~{t.move.high:.2f}）' if inside else '')
                  + f'  （{len(t.parts)} 段次级别走势，{len(t.pivots)} 个中枢，{len(t.centers)} 组）')
        if lv.pivots:
            p = lv.pivots[-1]
            tp = cv.third_point(p, lv.moves)
            done = cv.third_point(p, lv.moves, final=True) is not None
            print(f'  最近的中枢：ZD {p.zd:.2f}  ZG {p.zg:.2f}  DD {p.dd:.2f}  GG {p.gg:.2f}'
                  f'  {p.start.time[:16]} 起，{len(p.swings)} 段{"（9 段以上，已构成高一级别中枢）" if p.upgraded else ""}，'
                  f'{("向上离开" if p.side == 1 else "向下离开") if p.left else "仍在延伸"}'
                  + (f'，第三类{"买" if p.side == 1 else "卖"}点 {tp.time[:16]} {tp.price:.2f}{"" if done else "（回试段还没走完）"}' if tp else ''))


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), 'cl_testdata', '001317.SZ.csv.gz')
    show(cv.analyze(pd.read_csv(path)))
