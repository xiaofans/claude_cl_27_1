# -*- coding: utf-8 -*-
"""
chan_engine_v2 —— ts_hx_finder_c1_cdb2 的修正版（原文件不动）。

与原引擎相同的接口：make_fenxing / buy_sell / restore_lines / get_pivot / process_pivot /
zs_arr_str / 各买卖点函数，返回格式不变。调用方把
    from ts_hx_finder_c1_cdb2 import ...
换成
    from chan_engine_v2 import ...
即可切换。

修正内容（每条都有单元测试，见 test_chan_engine_v2.py）：
  1. 包含处理：最后一对K线也做包含处理（原实现漏掉）；改为栈式合并，O(n)，
     96000 根 1 分钟K线从约 35 秒降到 0.1 秒，其余结果逐行一致
  2. 笔：同类更极端的分型延伸上一笔；反向分型太近成不了笔、但比上一个同类端点更极端时回退修正；
     笔的终点必须是本笔极值（原实现约 13% 的笔终点不是极值）
  3. 线段（标准特征序列）：
       - 特征序列做包含处理（第二元素之后被包含的笔按线段方向合并），第三元素破坏才算分型成立
       - 第一、二元素有缺口时，还要反向走势的特征序列出现分型；期间创新高（低）则线段延续
       - 线段被线段破坏：前一段的结束要由新线段成立来确认，新线段成立前反向越过前一段终点，
         则前一段延续到越过点（可逐级回溯）。每条线段的起点、终点都是段内极值
       （原实现约 27% 的线段端点不是段内极值、约 21% 属于提前结束）
  4. 中枢：进入段 + 至少 3 段组成段；ZG/ZD 取前三段重叠，DD/GG 取全部组成段，离开段单独计算；
     延伸到 9 段升级时，ZG/ZD 取三组（每组 3 段）波动区间的重叠（原实现用累计 dd/gg，等于只看第一组）；
     超过 27 段截断后继续向后找中枢（不再中断）
  5. 级别：修正后的线段比原实现粗约 3 倍。LEVEL_BASE 默认 1 分钟递归第 0 级用笔
     （1min=笔中枢，5min=线段，30min=线段的线段，与原实现 30min 级的粗细最接近），
     其它周期（如日线 level=0）第 0 级仍是线段
  6. 与原实现一样把买卖点写入 dayrecord2（PERSIST_DEFAULT=True）；并行验证时设 PERSIST_DEFAULT=False 或
     buy_sell(..., persist=False)。数据库模块只在真正写库时才导入，导入本模块不连库
"""
import sys    # noqa: F401  与原模块保持同样的顶层名字（有调用方用 from ... import *）
import time   # noqa: F401

import numpy as np
import pandas as pd

# ============================================================================
# 以下函数从 ts_hx_finder_c1_cdb2 原样复制（未修改）
# ============================================================================

def cook_lines_arr(lines,df1):
    line_arr = []
    for line in lines:
        lineDict = {}
        lineDict['start_index'] = line[0][0]
        lineDict['start_price'] = line[0][1]
        lineDict['end_index'] = line[1][0]
        lineDict['end_price'] = line[1][1]
        lineDict['start_time'] = df1['trade_time'].values[line[0][0]]
        lineDict['end_time'] = df1['trade_time'].values[line[1][0]]
        #lineDict['ori'] = str(line)
        line_arr.append(lineDict)
    return line_arr


def restore_lines(line_arr):
    lines = []
    for item in line_arr:
        start_index = item['start_index']
        start_price = item['start_price']
        end_index = item['end_index']
        end_price = item['end_price']
        # 重新拼装成 [[start_index, start_price], [end_index, end_price]]
        lines.append([
            [start_index, start_price],
            [end_index, end_price]
        ])
    return lines


def cook_tails_dict(tails, df1):
    print('tails:',tails)
    tailsDict = {}
    tailsDict['start_index'] = tails[0]
    tailsDict['start_price'] = tails[1]
    tailsDict['end_index'] = tails[2]
    tailsDict['end_price'] =  tails[3]
    tailsDict['state'] = tails[4]
    tailsDict['start_time'] =  df1[df1['datetime']==tails[0]]['trade_time'].values[0]
    tailsDict['end_time'] = df1[df1['datetime']==tails[2]]['trade_time'].values[0]
    #tailsDict['ori'] = str(tails)
    return tailsDict


# utility
def same_d(a1, a2, b1, b2, a_sign):
    # a1 low a2 high b1 low b2 high
    if a_sign == 1:
        return (a1 > b1 and a2 > b2)
    else:
        return (a1 < b1 and a2 < b2)


def new_extreme(a1, a2, b1, b2, a_sign):
    # whether b has new extreme than a,true return true
    if a_sign == 1:
        return b2 >= a2
    else:
        return a1 >= b1


def write_seg(temp_lines, file, buy_sign, interval):
    if buy_sign == True:
        f = open(file, 'w')
        f.write('seg-3:' + str(df1.iloc[temp_lines[-3][0][0], 3]) + ' ' + \
                str(df1.iloc[temp_lines[-3][0][0], 1]) + str(df1.iloc[temp_lines[-3][1][0], 3]) + ' ' + \
                str(df1.iloc[temp_lines[-3][1][0], 0]))
        f.write('\n')
        f.write('seg-2:' + str(df1.iloc[temp_lines[-2][0][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-2][0][0], 0]) + str(df1.iloc[temp_lines[-2][1][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-2][1][0], 1]))
        f.write('\n')
        f.write('seg-1:' + str(df1.iloc[temp_lines[-1][0][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-1][0][0], 1]) + str(df1.iloc[temp_lines[-1][1][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-1][1][0], 0]))
        f.write('cur_price:\n' + str(df1.iloc[-1, 0]))
        f.write('\n')
        f.write('cur_time:\n' + str(df1.iloc[-1, 3]))
        f.write('\n')
        if df1.iloc[temp_lines[-1][1][0], 0] < interval:
            f.write('target_price:' + str(interval))
        else:
            f.write('supp_price:' + str(interval))

        f.close()
    else:
        f = open(file, 'w')
        f.write('seg-3:' + str(df1.iloc[temp_lines[-3][0][0], 3]) + ' ' + \
                str(df1.iloc[temp_lines[-3][0][0], 0]) + str(df1.iloc[temp_lines[-3][1][0], 3]) + ' ' + \
                str(df1.iloc[temp_lines[-3][1][0], 1]))
        f.write('\n')
        f.write('seg-2:' + str(df1.iloc[temp_lines[-2][0][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-2][0][0], 1]) + str(df1.iloc[temp_lines[-2][1][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-2][1][0], 0]))
        f.write('\n')
        f.write('seg-1:' + str(df1.iloc[temp_lines[-1][0][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-1][0][0], 0]) + str(df1.iloc[temp_lines[-1][1][0], 3]) + ' ' +
                str(df1.iloc[temp_lines[-1][1][0], 1]))
        f.write('cur_price:\n' + str(df1.iloc[-1, 1]))
        f.write('\n')
        f.write('cur_time:\n' + str(df1.iloc[-1, 3]))
        f.write('\n')
        if df1.iloc[temp_lines[-1][1][0], 0] > interval:
            f.write('target_price:' + str(interval))
        else:
            f.write('resist_price:' + str(interval))

        f.close()


def get_seg_wei_info(temp_lines, buy_sign, interval):
    infoArr = []
    infoDict = {}
    if buy_sign == True:
        s3Arr = []
        s3Arr.append(str(df1.iloc[temp_lines[-3][0][0], 3]))
        s3Arr.append(str(df1.iloc[temp_lines[-3][0][0], 1]))
        s3Arr.append(str(df1.iloc[temp_lines[-3][1][0], 3]))
        s3Arr.append(str(df1.iloc[temp_lines[-3][1][0], 0]))
        infoDict['seg-3'] = s3Arr
        infoArr.append('seg-3:' + str(df1.iloc[temp_lines[-3][0][0], 3]) + ' ' + \
                       str(df1.iloc[temp_lines[-3][0][0], 1]) + str(df1.iloc[temp_lines[-3][1][0], 3]) + ' ' + \
                       str(df1.iloc[temp_lines[-3][1][0], 0]))
        infoArr.append('\n')

        s2Arr = []
        s2Arr.append(str(df1.iloc[temp_lines[-2][0][0], 3]))
        s2Arr.append(str(df1.iloc[temp_lines[-2][0][0], 0]))
        s2Arr.append(str(df1.iloc[temp_lines[-2][1][0], 3]))
        s2Arr.append(str(df1.iloc[temp_lines[-2][1][0], 1]))
        infoDict['seg-2'] = s2Arr
        infoArr.append('seg-2:' + str(df1.iloc[temp_lines[-2][0][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-2][0][0], 0]) + str(df1.iloc[temp_lines[-2][1][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-2][1][0], 1]))
        infoArr.append('\n')
        s1Arr = []
        s1Arr.append(str(df1.iloc[temp_lines[-1][0][0], 3]))
        s1Arr.append(str(df1.iloc[temp_lines[-1][0][0], 1]))
        s1Arr.append(str(df1.iloc[temp_lines[-1][1][0], 3]))
        s1Arr.append(str(df1.iloc[temp_lines[-1][1][0], 0]))
        infoDict['seg-1'] = s1Arr

        infoArr.append('seg-1:' + str(df1.iloc[temp_lines[-1][0][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-1][0][0], 1]) + str(df1.iloc[temp_lines[-1][1][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-1][1][0], 0]))
        infoArr.append('cur_price:\n' + str(df1.iloc[-1, 0]))

        infoDict['cur_price'] = str(df1.iloc[-1, 0])
        infoArr.append('\n')
        infoArr.append('cur_time:\n' + str(df1.iloc[-1, 3]))

        infoDict['cur_time'] = str(df1.iloc[-1, 3])
        infoArr.append('\n')
        if df1.iloc[temp_lines[-1][1][0], 0] < interval:
            infoArr.append('target_price:' + str(interval))
            infoDict['target_price'] = str(interval)
        else:
            infoArr.append('supp_price:' + str(interval))
            infoDict['supp_price'] = str(interval)

    else:
        infoArr.append('seg-3:' + str(df1.iloc[temp_lines[-3][0][0], 3]) + ' ' + \
                       str(df1.iloc[temp_lines[-3][0][0], 0]) + str(df1.iloc[temp_lines[-3][1][0], 3]) + ' ' + \
                       str(df1.iloc[temp_lines[-3][1][0], 1]))
        infoArr.append('\n')
        s3Arr = []
        s3Arr.append(str(df1.iloc[temp_lines[-3][0][0], 3]))
        s3Arr.append(str(df1.iloc[temp_lines[-3][0][0], 0]))
        s3Arr.append(str(df1.iloc[temp_lines[-3][1][0], 3]))
        s3Arr.append(str(df1.iloc[temp_lines[-3][1][0], 1]))
        infoDict['seg-3'] = s3Arr

        infoArr.append('seg-2:' + str(df1.iloc[temp_lines[-2][0][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-2][0][0], 1]) + str(df1.iloc[temp_lines[-2][1][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-2][1][0], 0]))
        infoArr.append('\n')
        s2Arr = []
        s2Arr.append(str(df1.iloc[temp_lines[-2][0][0], 3]))
        s2Arr.append(str(df1.iloc[temp_lines[-2][0][0], 1]))
        s2Arr.append(str(df1.iloc[temp_lines[-2][1][0], 3]))
        s2Arr.append(str(df1.iloc[temp_lines[-2][1][0], 0]))
        infoDict['seg-2'] = s2Arr

        infoArr.append('seg-1:' + str(df1.iloc[temp_lines[-1][0][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-1][0][0], 0]) + str(df1.iloc[temp_lines[-1][1][0], 3]) + ' ' +
                       str(df1.iloc[temp_lines[-1][1][0], 1]))

        s1Arr = []
        s1Arr.append(str(df1.iloc[temp_lines[-1][0][0], 3]))
        s1Arr.append(str(df1.iloc[temp_lines[-1][0][0], 0]))
        s1Arr.append(str(df1.iloc[temp_lines[-1][1][0], 3]))
        s1Arr.append(str(df1.iloc[temp_lines[-1][1][0], 1]))
        infoDict['seg-1'] = s1Arr

        infoArr.append('cur_price:\n' + str(df1.iloc[-1, 1]))
        infoArr.append('\n')

        infoDict['cur_price'] = str(df1.iloc[-1, 1])

        infoArr.append('cur_time:\n' + str(df1.iloc[-1, 3]))
        infoArr.append('\n')
        infoDict['cur_time'] = str(df1.iloc[-1, 3])

        if df1.iloc[temp_lines[-1][1][0], 0] > interval:
            infoArr.append('target_price:' + str(interval))
            infoDict['target_price'] = str(interval)
        else:
            infoArr.append('resist_price:' + str(interval))
            infoDict['resist_price'] = str(interval)

    return str(infoDict).replace("'", '"')


# end class Seg
# each object of pivot is a pivot
# 1min pivot
class Pivot1:
    def __init__(self, lines, d):  # lines a 3 element list of Seg.getlines()

        self.trend = -2
        self.level = 1
        self.enter_d = d  #
        self.aft_l_price = 0
        self.aft_l_time = '00'  # time for third type buy or sell point
        self.future_zd = -float('inf')
        self.future_zg = float('inf')
        if d == 1:  # pivot=[zg,zd,dd,gg,start_time,end_time,d] d the direction of
            # the seg pre-entering but not in pivot
            if lines[3][1][1] <= lines[1][0][1]:  # low of line i+3 < low of line i+1
                self.zg = min(lines[1][0][1], lines[3][0][1])
                self.zd = max(lines[3][1][1], lines[1][1][1])
                self.dd = lines[2][0][1]
                self.gg = max(lines[1][0][1], lines[2][1][1])

        else:  # pivot=[zg,zd,dd,gg,start_time,end_time,start_seg_index,end_seg_index,d] d the seg pre-entering pivot
            if lines[3][1][1] >= lines[1][0][1]:
                self.zg = min(lines[1][1][1], lines[3][1][1])
                self.zd = max(lines[3][0][1], lines[1][0][1])
                self.dd = min(lines[2][1][1], lines[1][0][1])
                self.gg = lines[2][0][1]

        self.start_index = lines[1][0][0]
        self.end_index = lines[2][1][0]  # should be updated after growing
        # lines[self.end_index] is the leaving seg
        self.finished = 0
        self.enter_force = seg_force(lines[0])
        self.leave_force = seg_force(lines[3])  # should be updated after growing
        self.size = 3  # should be updated
        self.mean = 0.5 * (self.zd + self.zg)
        self.start_time = df1.iloc[self.start_index, 3]
        self.leave_start_time = df1.iloc[self.end_index, 3]  # should be updated after growing
        self.leave_end_time = df1.iloc[lines[3][1][0], 3]  # should be updated after growing
        self.leave_d = -d  # should be updated after growing
        self.leave_end_price = lines[3][1][1]  # should be updated after growing
        self.leave_start_price = lines[3][0][1]
        self.prev2_force = seg_force(lines[1])
        self.prev1_force = seg_force(lines[2])
        self.prev2_end_price = lines[1][1][1]
        # tail_price the leave seg's end price,if the seg
        # is still not finished,its leave seg is the last seg within the pivot

    def grow(self, seg):  # seg a Seg.getlines()

        self.prev2_force = self.prev1_force
        self.prev1_force = self.leave_force
        self.prev2_end_price = self.leave_start_price
        if seg[1][1] > seg[0][1]:  # d for the line is 1
            if (seg[1][1] >= self.zd and seg[0][1] <= self.zg) and (self.size <= 28):  # then the seg is
                # added to the pivot
                self.end_index = seg[0][0]

                self.size = self.size + 1
                self.dd = min(self.dd, seg[0][1])

                self.leave_force = seg_force(seg)
                self.leave_start_time = df1.iloc[self.end_index, 3]
                self.leave_end_time = df1.iloc[seg[1][0], 3]
                self.leave_d = 2 * int(seg[1][1] > seg[0][1]) - 1
                self.leave_start_price = seg[0][1]
                self.leave_end_price = seg[1][1]

                if self.size in [4, 7, 10, 19, 28]:  # level expansion
                    self.future_zd = max(self.future_zd, self.dd)
                    self.future_zg = min(self.future_zg, self.gg)

                if self.size in [10, 28]:  # level expansion
                    self.level = self.level + 1
                    self.zd = self.future_zd
                    self.zg = self.future_zg
                    self.future_zd = -float('inf')
                    self.future_zg = float('inf')

            else:

                if (seg[1][1] >= self.zd and seg[0][1] <= self.zg):
                    self.dd = min(self.dd, seg[0][1])
                    self.finished = 0.5
                else:
                    self.finished = 1

                self.aft_l_price = seg[1][1]
                self.aft_l_time = df1.iloc[seg[1][0], 3]
                # only when the seg is finished is the tail_price different from end_price
        else:  # d for the line is -1. falling line
            if (seg[1][1] <= self.zg and seg[0][1] >= self.zd) and self.size <= 28:  # then the seg is
                # added to the pivot
                self.end_index = seg[0][0]
                self.end_price = seg[0][1]
                self.size = self.size + 1
                self.gg = max(self.gg, seg[0][1])

                self.leave_force = seg_force(seg)
                self.leave_start_time = df1.iloc[self.end_index, 3]
                self.leave_end_time = df1.iloc[seg[1][0], 3]
                self.leave_d = 2 * int(seg[1][1] > seg[0][1]) - 1
                self.leave_start_price = seg[0][1]
                self.leave_end_price = seg[1][1]

                if self.size in [4, 7, 10, 19, 28]:  # level expansion
                    self.future_zd = max(self.future_zd, self.dd)
                    self.future_zg = min(self.future_zg, self.gg)

                if self.size in [10, 28]:  # level expansion
                    self.level = self.level + 1
                    self.zd = self.future_zd
                    self.zg = self.future_zg
                    self.future_zd = -float('inf')
                    self.future_zg = float('inf')
            else:

                if (seg[1][1] <= self.zg and seg[0][1] >= self.zd):  # broke because it is too long
                    self.gg = max(self.gg, seg[0][1])
                    self.finished = 0.5
                else:
                    self.finished = 1

                self.aft_l_price = seg[1][1]
                self.aft_l_time = df1.iloc[seg[1][0], 3]

    def display(self):
        print('enter_d:' + str(self.enter_d))
        print('zd:' + str(self.zd))
        print('zg:' + str(self.zg))
        print('dd:' + str(self.dd))
        print('gg:' + str(self.gg))
        print('start_index:' + str(self.start_index))
        print('end_index:' + str(self.end_index))
        print('start_time:' + str(self.start_time))

        print('size:' + str(self.size))
        print('enter_force:' + str(self.enter_force))
        print('leave_force:' + str(self.leave_force))
        print('finished:' + str(self.finished))
        print('leave_start_time:' + str(self.leave_start_time))
        print('leave_end_time:' + str(self.leave_end_time))
        print('leave_d:' + str(self.leave_d))
        print('leave_start_price:' + str(self.leave_start_price))
        print('leave_end_price:' + str(self.leave_end_price))
        print('mean:' + str(self.mean))
        print('aft_l_price:' + str(self.aft_l_price))

    def dis1(self):
        print('trend:' + str(self.trend))
        print('level:' + str(self.level))
        print('enter_d:' + str(self.enter_d))
        print('zd:' + str(self.zd))
        print('zg:' + str(self.zg))
        print('dd:' + str(self.dd))
        print('gg:' + str(self.gg))
        print('leave_d:' + str(self.leave_d))
        print('start_time:' + str(self.start_time))
        print('leave_start_time:' + str(self.leave_start_time))
        print('\n')

    def write_out(self, filepath, extra=''):
        f = open(filepath, 'w')
        f.write(' zd:' + str(self.zd) + ' zg:' + str(self.zg) +
                ' dd:' + str(self.dd) + ' gg:' + str(self.gg) +
                ' leave_d:' + str(self.leave_d) +
                ' prev2_leave_force:' + str(self.prev2_force) + ' leave_force:' + str(self.leave_force) +
                '\n  start_time:' + str(self.start_time) +
                '  leave_start_time:' + str(self.leave_start_time) +
                '  leave_end_time:' + str(self.leave_end_time) +
                '  prev2_end_price:' + str(self.prev2_end_price) +
                '  leave_end_price:' + str(self.leave_end_price) +
                '\n  size: ' + str(self.size) + ' finished: ' + str(self.finished) + ' trend:' +
                str(self.trend) + ' level:' +
                str(self.level))
        f.write('\n')
        if extra != '':
            f.write('tails:')
            f.write(str(extra))
            f.write('\n')
            f.write('now')
            f.write(str(df1.iloc[-1]))
        f.close()
        return

    def get_wei_info(self, extra=''):
        infoArr = []
        infoDict = {}
        infoDict['zd'] = str(self.zd)
        infoDict['zg'] = str(self.zg)
        infoDict['dd'] = str(self.dd)
        infoDict['gg'] = str(self.gg)
        infoDict['leave_d'] = str(self.leave_d)
        infoDict['prev2_leave_force'] = str(self.prev2_force)
        infoDict['leave_force'] = str(self.leave_force)
        infoDict['start_time'] = str(self.start_time)
        infoDict['leave_start_time'] = str(self.leave_start_time)
        infoDict['leave_end_time'] = str(self.leave_end_time)
        infoDict['prev2_end_price'] = str(self.prev2_end_price)
        infoDict['leave_end_price'] = str(self.leave_end_price)
        infoDict['size'] = str(self.size)
        infoDict['finished'] = str(self.finished)
        infoDict['trend'] = str(self.trend)
        infoDict['level'] = str(self.level)
        infoArr.append(' zd:' + str(self.zd) + ' zg:' + str(self.zg) +
                       ' dd:' + str(self.dd) + ' gg:' + str(self.gg) +
                       ' leave_d:' + str(self.leave_d) +
                       ' prev2_leave_force:' + str(self.prev2_force) + ' leave_force:' + str(self.leave_force) +
                       '\n  start_time:' + str(self.start_time) +
                       '  leave_start_time:' + str(self.leave_start_time) +
                       '  leave_end_time:' + str(self.leave_end_time) +
                       '  prev2_end_price:' + str(self.prev2_end_price) +
                       '  leave_end_price:' + str(self.leave_end_price) +
                       '\n  size: ' + str(self.size) + ' finished: ' + str(self.finished) + ' trend:' +
                       str(self.trend) + ' level:' +
                       str(self.level))
        if extra != '':
            infoArr.append('tails:')
            infoArr.append(str(extra))
            infoArr.append('\n')
            infoArr.append('now')
            infoArr.append(str(df1.iloc[-1]))

            infoDict['tails'] = str(extra)
            infoDict['now'] = str(df1.iloc[-1])
        return str(infoDict).replace("'", '"')

    def to_db_str(self,df1):
        infoDict = {}
        infoDict['enter_d'] = str(self.enter_d)
        infoDict['zd'] = str(self.zd)
        infoDict['zg'] = str(self.zg)
        infoDict['dd'] = str(self.dd)
        infoDict['gg'] = str(self.gg)
        infoDict['start_index'] = str(self.start_index)
        infoDict['end_index'] = str(self.end_index)
        infoDict['start_time'] = df1['trade_time'].values[self.start_index]
        infoDict['end_time'] = df1['trade_time'].values[self.end_index]

        infoDict['size'] = str(self.size)
        infoDict['enter_force'] = str(self.enter_force)
        infoDict['leave_force'] = str(self.leave_force)
        infoDict['prev2_leave_force'] = str(self.prev2_force)
        infoDict['finished'] = str(self.finished)
        infoDict['leave_start_time'] = df1[df1['datetime']==self.leave_start_time]['trade_time'].values[0] #str(self.leave_start_time)
        infoDict['leave_end_time'] = df1[df1['datetime']==self.leave_end_time]['trade_time'].values[0]#str(self.leave_end_time)
        infoDict['leave_d'] = str(self.leave_d)
        infoDict['leave_start_price'] = str(self.leave_start_price)
        infoDict['leave_end_price'] = str(self.leave_end_price)
        infoDict['prev2_end_price']=str(self.prev2_end_price)
        infoDict['mean'] = str(self.mean)
        infoDict['aft_l_price'] = str(self.aft_l_price)
        infoDict['finished'] = str(self.finished)
        infoDict['trend'] = str(self.trend)
        infoDict['level']=str(self.level)
        return str(infoDict)


def zs_to_str(zs,df):
    infoDict = {}
    infoDict['enter_d'] = str(zs.enter_d)
    infoDict['zd'] = str(zs.zd)
    infoDict['zg'] = str(zs.zg)
    infoDict['dd'] = str(zs.dd)
    infoDict['gg'] = str(zs.gg)
    infoDict['start_index'] = str(zs.start_index)
    infoDict['end_index'] = str(zs.end_index)
    infoDict['start_time'] = df['trade_time'].values[zs.start_index]
    infoDict['end_time'] = df['trade_time'].values[zs.end_index]

    infoDict['size'] = str(zs.size)
    infoDict['enter_force'] = str(zs.enter_force)
    infoDict['leave_force'] = str(zs.leave_force)
    infoDict['prev2_leave_force'] = str(zs.prev2_force)
    infoDict['finished'] = str(zs.finished)
    infoDict['leave_start_time'] = df1[df1['datetime'] == zs.leave_start_time]['trade_time'].values[
        0]  # str(self.leave_start_time)
    infoDict['leave_end_time'] = df1[df1['datetime'] == zs.leave_end_time]['trade_time'].values[
        0]  # str(self.leave_end_time)
    infoDict['leave_d'] = str(zs.leave_d)
    infoDict['leave_start_price'] = str(zs.leave_start_price)
    infoDict['leave_end_price'] = str(zs.leave_end_price)
    infoDict['prev2_end_price'] = str(zs.prev2_end_price)
    infoDict['mean'] = str(zs.mean)
    infoDict['aft_l_price'] = str(zs.aft_l_price)
    infoDict['finished'] = str(zs.finished)
    infoDict['trend'] = str(zs.trend)
    infoDict['level'] = str(zs.level)
    return str(infoDict)


def zs_arr_str(zs_arr,df):
    pro_a_arr = []
    for p in zs_arr:
        pro_a_arr.append(zs_to_str(p,df))
    return pro_a_arr


def seg_force(seg):
    return 1000 * abs(seg[1][1] / seg[0][1] - 1) / (seg[1][0] - seg[0][0])


def process_pivot(pivot):
    for i in range(0, len(pivot) - 1):
        if pivot[i].level == 1 and pivot[i + 1].level == 1:
            if pivot[i].dd > pivot[i + 1].gg:
                pivot[i + 1].trend = -1
            else:
                if pivot[i].gg < pivot[i + 1].dd:
                    pivot[i + 1].trend = 1
                else:
                    pivot[i + 1].trend = 0
        else:
            if pivot[i].gg > pivot[i + 1].gg and pivot[i].dd > pivot[i + 1].dd:
                pivot[i + 1].trend = -1
            else:
                if pivot[i].gg < pivot[i + 1].gg and pivot[i].dd < pivot[i + 1].dd:
                    pivot[i + 1].trend = 1
                else:
                    pivot[i + 1].trend = 0
    return pivot


def buy_point1_2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) == 0:
        return False, 0
    if (pro_pivot[-1].prev2_end_price > pro_pivot[-1].leave_end_price) and \
            (pro_pivot[-1].leave_start_time == tails[0]) and \
            df1.iloc[-1][0] < pro_pivot[-1].dd and \
            1.2 * pro_pivot[-1].leave_force < pro_pivot[-1].prev2_force and \
            (pro_pivot[-1].dd > pro_pivot[-1].leave_end_price):
        return True, pro_pivot[-1].dd  # target price
    else:
        return False, 0


def buy_point1(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) == 0:
        return False, 0
    con1 = pro_pivot[-1].prev2_end_price > pro_pivot[-1].leave_end_price
    con2 = pro_pivot[-1].leave_start_time == tails[0]
    con3 = df1.iloc[-1][0] < pro_pivot[-1].dd
    print('leave_force:',pro_pivot[-1].leave_force,'prev2_force:',pro_pivot[-1].prev2_force)
    con4 = pro_pivot[-1].leave_force < pro_pivot[-1].prev2_force
    con5 = pro_pivot[-1].dd * 1.01 > pro_pivot[-1].leave_end_price
    print('BUY1 con1:',con1,'con2:',con2,'con3:',con3,'con4:',con4,'con5:',con5)
    if (con1) and \
            (con2) and \
            con4 and \
            (con5):
        return True, pro_pivot[-1].dd  # target price
    else:
        return False, 0


def buy_point2_2(pro_pivot, tails, num_pivot=2):

    if len(pro_pivot) == 0:
        return False, 0
    else:
        con1 = pro_pivot[-1].prev2_end_price <= pro_pivot[-1].leave_end_price
        con2 = pro_pivot[-1].leave_start_time == tails[0]
        con3 = pro_pivot[-1].prev2_end_price == pro_pivot[-1].dd
        con4 =True #pro_pivot[-1].leave_start_price > 0.51 * (pro_pivot[-1].zd + pro_pivot[-1].zg)
        print('BUY2 con1:', con1, 'con2:', con2, 'con3:', con3, 'con4:', con4)

    if con1 and con2 and con3 and con4:
        return True, pro_pivot[-1].prev2_end_price  # support price
    else:
        return False, 0


def buy_point2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) <= 3 or tails[4] == 1 or pro_pivot[-1].size >= 8 or pro_pivot[-1].finished != 0 \
            or df1.iloc[-1][0] / pro_pivot[-1].leave_end_price - 1 > 0 or \
            df1.iloc[-1][0] > tails[3]:
        return False, 0
    else:  # two pivot descending
        # no slow down
        if (pro_pivot[-1].prev2_end_price < pro_pivot[-1].leave_end_price) and \
                (pro_pivot[-1].leave_start_time == tails[0]) and \
                pro_pivot[-1].prev2_end_price == pro_pivot[-1].dd and \
                pro_pivot[-1].leave_start_price > 0.51 * (pro_pivot[-1].zd + pro_pivot[-1].zg):
            return True, pro_pivot[-1].prev2_end_price  # support price
        else:
            return False, 0


def buy_point3_des_2(pro_pivot, tails):
    if len(pro_pivot) == 0:
        return False, 0
    if df1.iloc[-1][0] < 0.98 * pro_pivot[-1].leave_end_price and df1.iloc[-1][0] > 1.02 * pro_pivot[-1].zg and \
            pro_pivot[-1].aft_l_price > 1.02 * pro_pivot[-1].zg and \
            tails[0] == pro_pivot[-1].leave_end_time and \
            pro_pivot[-1].leave_force > pro_pivot[-1].prev2_force and \
            pro_pivot[-1].leave_end_price > pro_pivot[-1].prev2_end_price:
        return True, pro_pivot[-1].zg  # support price
    else:
        return False, 0


def buy_point3_des(pro_pivot, tails):
    if len(pro_pivot) == 0:
        return False,0
    # last_close_price = df1.iloc[-1][0]
    con1 = True #last_close_price <  pro_pivot[-1].leave_end_price
    con2 = True #last_close_price > pro_pivot[-1].zg
    con3 = pro_pivot[-1].aft_l_price > pro_pivot[-1].zg
    con4 = tails[0] == pro_pivot[-1].leave_end_time
    con5 = True#pro_pivot[-1].leave_force > pro_pivot[-1].prev2_force
    con6 = pro_pivot[-1].leave_end_price > pro_pivot[-1].prev2_end_price
    print('buy3 con1:',con1,'con2:',con2,'con3:',con3,'con4:',con4,'con5:',con5,'con6:',con6)
    if con1 and con2 and \
            con3 and \
            con4 and \
            con5 and \
            con6:
        return True, pro_pivot[-1].zg  # support price
    else:
        return False, 0


def buy_point23_2(pro_pivot, tails):
    if len(pro_pivot) == 0:
        return False, 0
    if df1.iloc[-1][0] < 0.98 * pro_pivot[-1].leave_end_price and df1.iloc[-1][0] > 1.01 * pro_pivot[-1].zg and \
            pro_pivot[-1].trend == -1 \
            and tails[3] > 1.01 * \
            pro_pivot[-1].zg and tails[0] == pro_pivot[-1].leave_end_time and \
            pro_pivot[-1].leave_start_price == pro_pivot[-1].dd:
        return True, pro_pivot[-1].zg  # support price
    else:
        return False, 0


def buy_point23(pro_pivot, tails):
    if len(pro_pivot) == 0:
        return False, 0
    else:  # two pivot descending
        # no slow down
        if  pro_pivot[-1].trend == -1 \
            and tails[3] > 1.01 * \
            pro_pivot[-1].zg and tails[0] == pro_pivot[-1].leave_end_time and \
            pro_pivot[-1].leave_start_price == pro_pivot[-1].dd:
            return True, pro_pivot[-1].zg  # support price
        else:
            return False, 0


def sell_point1_2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) == 0:
        return False, 0
    if (pro_pivot[-1].prev2_end_price < pro_pivot[-1].leave_end_price) and \
            (pro_pivot[-1].leave_start_time == tails[0]) and \
            df1.iloc[-1][0] > pro_pivot[-1].zg and \
            1.2 * pro_pivot[-1].leave_force < pro_pivot[-1].prev2_force:
        return True, pro_pivot[-1].zg  # buyback and suppor price
    else:
        return False, 0


def sell_point1(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) <= 3 or tails[4] == -1 or pro_pivot[-1].size >= 8 or pro_pivot[-1].finished != 0 \
            or df1.iloc[-1][1] / pro_pivot[-1].leave_end_price - 1 < 0 or \
            df1.iloc[-1][0] < tails[3]:
        return False, 0
    else:  # two pivot descending
        # no slow down
        if (pro_pivot[-1].prev2_end_price < pro_pivot[-1].leave_end_price) and \
                (pro_pivot[-1].leave_start_time == tails[0]) and \
                df1.iloc[-1][0] > pro_pivot[-1].zg and \
                1.2 * pro_pivot[-1].leave_force < pro_pivot[-1].prev2_force:
            return True, pro_pivot[-1].zg  # buyback and suppor price
        else:
            return False, 0


def sell_point1_2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) > 0:
        con1 = pro_pivot[-1].prev2_end_price < pro_pivot[-1].leave_end_price
        con2 = pro_pivot[-1].leave_start_time == tails[0]
        con3 = df1.iloc[-1][0] > pro_pivot[-1].zg
        con4 = 1.002 * pro_pivot[-1].leave_force < pro_pivot[-1].prev2_force
        print('sell1:','con1:',con1,'con2:',con2,'con3:',con3,'con4:',con4)

    if len(pro_pivot) == 0 or tails[4] == -1 or pro_pivot[-1].finished != 0:
        return False, 0
    if (pro_pivot[-1].prev2_end_price < pro_pivot[-1].leave_end_price) and \
            (pro_pivot[-1].leave_start_time == tails[0]) and \
            df1.iloc[-1][0] > pro_pivot[-1].zg and \
            1.02 * pro_pivot[-1].leave_force < pro_pivot[-1].prev2_force:
        return True, pro_pivot[-1].zg  # buyback and suppor price
    else:
        return False, 0


def sell_point2_2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) == 0:
        return False, 0
    if (pro_pivot[-1].prev2_end_price > pro_pivot[-1].leave_end_price) and \
            (pro_pivot[-1].leave_start_time == tails[0]) and \
            df1.iloc[-1][0] > 0.51 * (pro_pivot[-1].zd + pro_pivot[-1].zg) and \
            pro_pivot[-1].prev2_end_price == pro_pivot[-1].gg:
        return True, pro_pivot[-1].zg  # buyback and support price
    else:
        return False, 0


def sell_point2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) <= 3 or tails[4] == -1 or pro_pivot[-1].size >= 8 or pro_pivot[-1].finished != 0 \
            or df1.iloc[-1][1] / pro_pivot[-1].leave_end_price - 1 < 0 or \
            df1.iloc[-1][0] < tails[3]:
        return False, 0
    else:  # two pivot descending
        # no slow down
        if (pro_pivot[-1].prev2_end_price > pro_pivot[-1].leave_end_price) and \
                (pro_pivot[-1].leave_start_time == tails[0]) and \
                df1.iloc[-1][0] > 0.51 * (pro_pivot[-1].zd + pro_pivot[-1].zg) and \
                pro_pivot[-1].prev2_end_price == pro_pivot[-1].gg:
            return True, pro_pivot[-1].zg  # buyback and support price
        else:
            return False, 0


def sell_point3_ris_2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) == 0:
        return False, 0
    if (1.02 * pro_pivot[-1].leave_end_price < df1.iloc[-1][0]) and \
            (pro_pivot[-1].leave_end_time == tails[0]) and \
            pro_pivot[-1].leave_force > pro_pivot[-1].prev2_force \
            and df1.iloc[-1][1] < pro_pivot[-1].zd:
        return True, pro_pivot[-1].zd  # resistance price
    else:
        return False, 0


def sell_point3_ris(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) <= 3 or tails[4] == -1 or pro_pivot[-1].size >= 8 or pro_pivot[-1].finished != 1 \
            or \
            df1.iloc[-1][0] < tails[3]:
        return False, 0
    else:  # two pivot descending
        # no slow down
        if (1.02 * pro_pivot[-1].leave_end_price < df1.iloc[-1][0]) and \
                (pro_pivot[-1].leave_end_time == tails[0]) and \
                pro_pivot[-1].leave_force > pro_pivot[-1].prev2_force \
                and df1.iloc[-1][1] < pro_pivot[-1].zd:
            return True, pro_pivot[-1].zd  # resistance price
        else:
            return False, 0


def sell_point3_ris_2(pro_pivot, tails, num_pivot=2):
    if len(pro_pivot) == 0:
        return False, 0
    con1 =  (1.02 * pro_pivot[-1].leave_end_price < df1.iloc[-1][0])
    con2 = (pro_pivot[-1].leave_end_time == tails[0])
    con3 = pro_pivot[-1].leave_force > pro_pivot[-1].prev2_force
    con4 = df1.iloc[-1][1] < pro_pivot[-1].zd
    print('sell3:','con1:',con1,'con2:',con2,'con3:',con3,'con4:',con4)
    if len(pro_pivot) == 0:
        return False, 0
    if     con2 and \
            con3 \
            and con4:
        return True, pro_pivot[-1].zd  # resistance price
    else:
        return False, 0


def seg_buy_2(lines):
    if len(lines) <= 4:
        return False, 0
    if lines[-1][1][1] < lines[-1][0][1] and (( \
                                                              1.2 * seg_force(lines[-1]) < seg_force(lines[-3]) and
                                                              lines[-1][1][1] < lines[-3][1][1]) or \
                                              lines[-1][1][1] > 1.02 * lines[-3][1][1]):
        return True, lines[-3][1][1]
    else:
        return False, 0


def seg_buy(lines):
    if len(lines) <= 4:
        return False, 0
    # print('lines[-1][1][1]:',lines[-1][1][1],'lines[-1][0][1]：',lines[-1][0][1])
    con1 = lines[-1][1][1] < lines[-1][0][1]
    con2_1_1 = 1.002 * seg_force(lines[-1]) < seg_force(lines[-3])
    con2_1_2 = lines[-1][1][1] < lines[-3][1][1]
    con2_1 = con2_1_1 and con2_1_2
    con2_2 = lines[-1][1][1] > 1.002 * lines[-3][1][1]
    con2 = con2_1 or con2_2
    con = con1 and con2
    print('seg_buy:','con1:',con1,'con2_1:',con2_1,'con2_2:',con2_2,'con2:',con2)
    if len(lines) <= 4:
        return False, 0
    else:
        if con:
            return True, lines[-3][1][1]
        else:
            return False, 0


def seg_sell(lines):
    if len(lines) <= 4:
        return False, 0
    print('lines[-1][1][1]:',lines[-1][1][1],'lines[-1][0][1]：',lines[-1][0][1])
    con1 = lines[-1][1][1] > lines[-1][0][1]
    con2_1_1 = 1.002 * seg_force(lines[-1]) < seg_force(lines[-3])
    con2_1_2 = lines[-1][1][1] > lines[-3][1][1]
    con2_1 = con2_1_1 and con2_1_2
    con2_2 = lines[-1][1][1] < 0.998 * lines[-3][1][1]
    con2 = con2_1 or con2_2
    con = con1 and con2
    print('seg_sell:','con1:',con1,'con2_1:',con2_1,'con2_2:',con2_2,'con2:',con2)
    if len(lines) <= 4:
        return False, 0
    else:
        if con:
            return True, lines[-3][1][1]
        else:
            return False, 0


def seg_sell_2(lines):
    if len(lines) <= 4:
        return False, 0
    if lines[-1][1][1] > lines[-1][0][1] and (( \
                                                              1.2 * seg_force(lines[-1]) < seg_force(lines[-3]) and
                                                              lines[-1][1][1] > lines[-3][1][1]) or \
                                              lines[-1][1][1] < .98 * lines[-3][1][1]):
        return True, lines[-3][1][1]
    else:
        return False, 0


# ============================================================================
# 以下为 v2 新写的部分（包含/分型、笔、线段、中枢、buy_sell）
# ============================================================================

PERSIST_DEFAULT = True       # 与原实现一样把买卖点写入 dayrecord2；测试/并行验证时设为 False，避免和旧引擎的记录混在一起
MIN_BI_GAP = 4               # 笔：顶底分型中间K线序号差 >= 4（老笔标准，与原引擎一致）
SEG_CONFIRM = True           # 线段被线段破坏：前一段的结束要由新线段成立来确认（端点必为段内极值）；False=只看特征序列分型
# 第 0 级用什么做“线”：'bi' = 笔（第1级=线段，第2级=线段的线段…）；'seg' = 线段（旧引擎的递归深度）。
# 修正后的线段比旧引擎粗约 3 倍。按验证结果默认：1 分钟递归用 'bi'（30min 级与旧引擎粗细最接近），
# 其它周期（如日线 level=0，analysis_pre_zss 用来找“周线中枢”）用 'seg'（与旧引擎日线第0级粗细最接近）。
# 可设成字符串（所有周期相同）或字典（按 freq）。
LEVEL_BASE = {'1min': 'bi', 'default': 'seg'}
MAX_PIVOT_SEGS = 27          # 中枢最多 27 段组成段，超过视为过长（原引擎 28 段含离开段）

df1 = None
od_list = []                 # 最近一次 level=0 调用得到的笔端点（去包含后K线位置），供审计使用
seg_bounds = []              # 最近一次调用得到的线段端点位置


def _include(low, high, op, cl, tt, dtm):
    """包含处理（栈式）。输入为等长列表，返回合并后的 (L, H, O, C, T, D)。
    向上（前一根低点高于再前一根）取高高、低高；否则取高低、低低。合并后的K线沿用最后一根的
    时间/开收盘（与原实现一致）。序列从第一对“严格向下”的K线开始（与原实现一致）。"""
    n0 = len(low)
    i = 0
    while i + 1 < n0 and ((low[i] <= low[i + 1]) or (high[i] <= high[i + 1])):
        i += 1
    L, H, O, C, T, D = [], [], [], [], [], []
    for k in range(i, n0):
        lk, hk = low[k], high[k]
        if len(L) >= 2:
            pl, ph = L[-1], H[-1]
            if (lk >= pl and hk <= ph) or (lk <= pl and hk >= ph):      # 包含
                if pl > L[-2]:                                          # 向上：高高、低高
                    lk, hk = max(pl, lk), max(ph, hk)
                else:                                                   # 向下：高低、低低
                    lk, hk = min(pl, lk), min(ph, hk)
                L[-1], H[-1], O[-1], C[-1], T[-1], D[-1] = lk, hk, op[k], cl[k], tt[k], dtm[k]
                continue
        L.append(lk); H.append(hk); O.append(op[k]); C.append(cl[k]); T.append(tt[k]); D.append(dtm[k])
    return L, H, O, C, T, D


def make_fenxing(code, date, dft, freq):
    """包含处理 + 分型。输出格式与原 make_fenxing 完全一致（low, high, od, datetime, trade_time, open, close）。
    修正：原实现循环到 len-4 为止，最后一对K线从不做包含处理；这里处理到最后一根。
    提速：原实现在列表中间 del 元素，O(n^2)；这里用栈式合并，O(n)，结果相同（已逐行比对）。"""
    L, H, O, C, T, D = _include(dft['low'].tolist(), dft['high'].tolist(), dft['open'].tolist(),
                                dft['close'].tolist(), dft['trade_time'].tolist(), dft['datetime'].tolist())
    n = len(L)
    ul = [0]
    for k in range(n - 2):
        if L[k + 2] < L[k + 1] and L[k] < L[k + 1]:
            ul.append(1)
        elif L[k + 2] > L[k + 1] and L[k] > L[k + 1]:
            ul.append(-1)
        else:
            ul.append(0)
    ul.append(0)
    a = 0
    while a < n - 2 and ul[a] == 0:
        a += 1
    b = 0
    while b < (n - a) - 2 and (sum(abs(x) for x in ul[a + b + 1:a + b + 4]) > 0 or ul[a + b] == 0):
        b += 1
    s = a + b
    out = pd.DataFrame({'low': L[s:], 'high': H[s:], 'od': ul[s:], 'datetime': D[s:],
                        'trade_time': T[s:], 'open': O[s:], 'close': C[s:]}, index=range(s, n))
    return out


# ----------------------------------------------------------------------------- 笔
def _bi_valid(lo, hi, j, tj, i, ti):
    """j(类型 tj) 与 i(类型 ti=-tj) 能否构成一笔：间隔、严格高低、新端点 i 是本笔极值。
    （不要求起点 j 也是极值：顶后过近的小回落若低于前底，起点无法同时满足，强求会让笔无法推进）"""
    if i - j < MIN_BI_GAP:
        return False
    if ti == 1:      # 底 j -> 顶 i
        if not (hi[i] > hi[j] and lo[i] > lo[j]):
            return False
        return hi[i] >= hi[j:i + 1].max()
    else:            # 顶 j -> 底 i
        if not (lo[i] < lo[j] and hi[i] < hi[j]):
            return False
        return lo[i] <= lo[j:i + 1].min()


def build_bi(lo, hi, od):
    """返回笔端点 [(位置, 类型)]，类型 1=顶 -1=底。最后一个端点为未确认端点，可被后续数据修正。
    修正：①同类型更极端的分型会替换上一个端点（笔的延伸）；②反向分型因太近成不了笔、
    却比上上个同类端点更极端时，回退并替换（笔的修正）；③新笔的端点必须是本笔极值。"""
    lo = np.asarray(lo, dtype=float); hi = np.asarray(hi, dtype=float)
    pts = []
    for i, t in enumerate(od):
        if t == 0:
            continue
        if not pts:
            pts.append([i, int(t)]); continue
        j, tj = pts[-1]
        if t == tj:
            if (t == 1 and hi[i] >= hi[j]) or (t == -1 and lo[i] <= lo[j]):
                if len(pts) == 1 or _bi_valid(lo, hi, pts[-2][0], pts[-2][1], i, t):
                    pts[-1] = [i, int(t)]
            continue
        if _bi_valid(lo, hi, j, tj, i, int(t)):
            pts.append([i, int(t)]); continue
        if len(pts) >= 2:
            k, tk = pts[-2]
            more_extreme = (t == 1 and hi[i] > hi[k]) or (t == -1 and lo[i] < lo[k])
            last_not_beyond = True
            if len(pts) >= 3:
                m = pts[-3][0]
                last_not_beyond = (tj == -1 and lo[j] >= lo[m]) or (tj == 1 and hi[j] <= hi[m])
            if more_extreme and last_not_beyond:
                ok = len(pts) < 3 or _bi_valid(lo, hi, pts[-3][0], pts[-3][1], i, int(t))
                if ok:
                    pts.pop(); pts[-1] = [i, int(t)]
    return pts


# ----------------------------------------------------------------------------- 线段
def _better(d, a, b):
    return a > b if d == 1 else a < b


def _find_start(P, k0=0):
    for s in range(k0, len(P) - 3):
        d = 1 if P[s + 1] > P[s] else -1
        if d == 1 and P[s + 2] > P[s] and P[s + 3] > P[s + 1]:
            return s, d
        if d == -1 and P[s + 2] < P[s] and P[s + 3] < P[s + 1]:
            return s, d
    return None, 0


def _merge_seq(elems, up):
    """特征序列包含处理。elems: [(high, low)]；up=True 向上合并（取高高、高低），否则向下。"""
    out = []
    for h, l in elems:
        if out:
            ph, pl = out[-1]
            if (h <= ph and l >= pl) or (h >= ph and l <= pl):
                out[-1] = (max(h, ph), max(l, pl)) if up else (min(h, ph), min(l, pl))
                continue
        out.append((h, l))
    return out


def _has_gap(P, s, peak, d, thr=None):
    """特征序列分型的第一、二元素之间是否有缺口。thr 为第二元素（合并后）的低点/高点。"""
    thr = P[peak + 1] if thr is None else thr
    if d == 1:
        pre = [(P[t], P[t + 1]) for t in range(s + 1, peak - 1, 2)]
        if not pre:
            return False
        h_prev = _merge_seq(pre, up=True)[-1][0]
        return thr > h_prev
    else:
        pre = [(P[b + 1], P[b]) for b in range(s + 1, peak - 1, 2)]
        if not pre:
            return False
        l_prev = _merge_seq(pre, up=False)[-1][1]
        return thr < l_prev


def _second_seq_fx(P, peak, last, d):
    """缺口情况：从高(低)点开始的反向走势，其特征序列是否已出现底(顶)分型。"""
    if d == 1:   # 原上升段结束后的下跌走势，特征序列 = 向上笔，找底分型
        el = [(P[b + 1], P[b]) for b in range(peak + 1, last, 2) if b + 1 <= last]
        seq = _merge_seq(el, up=False)
        for k in range(1, len(seq) - 1):
            a, m, c = seq[k - 1], seq[k], seq[k + 1]
            if m[0] < a[0] and m[1] < a[1] and c[0] > m[0] and c[1] > m[1]:
                return True
    else:        # 原下跌段结束后的上涨走势，特征序列 = 向下笔，找顶分型
        el = [(P[t], P[t + 1]) for t in range(peak + 1, last, 2) if t + 1 <= last]
        seq = _merge_seq(el, up=True)
        for k in range(1, len(seq) - 1):
            a, m, c = seq[k - 1], seq[k], seq[k + 1]
            if m[0] > a[0] and m[1] > a[1] and c[0] < m[0] and c[1] < m[1]:
                return True
    return False


def _seg_scan(P, s, d, peak, k_from, guard=False):
    """从 k_from 起顺序扫描方向 d、起点 s 的线段（标准特征序列，含包含处理）。
    以上升线段为例：特征序列 = 向下笔；第二元素 = 从最高点开始的向下笔，其后被它包含的向下笔
    按向上方向合并（低点抬高为被包含笔的低点）；之后出现低点更低的向下笔 = 第三元素，顶分型成立。
      - 第一、二元素之间无缺口：线段在最高点结束；
      - 有缺口：还需从最高点开始的反向走势的特征序列（向上笔）出现底分型，期间若创新高则线段延续。
    guard=True 用于检验“新线段是否成立”：新线段在形成至少三笔且创出新极值之前，若反向越过起点，
    或越过起点之后又创出新极值（越过点被包进本段），返回 ('exceeded', 越过点)。
    返回 ('end', 极值位置) / ('exceeded', k) / ('open', 极值位置)。"""
    n = len(P)
    thr = None          # 第二元素（合并后）的低点（上升段）/ 高点（下降段）
    broken = False      # 缺口情况下第三元素已出现，等待反向特征序列分型
    exceed = None       # guard: 已越过起点、尚待本段在当前极值处结束
    for k in range(k_from, n):
        if (k - s) % 2 == 1:                      # 与极值同类的端点
            if _better(d, P[k], P[peak]):
                if exceed is not None:
                    return 'exceeded', exceed
                peak, thr, broken = k, None, False
            elif broken and _second_seq_fx(P, peak, k, d):
                return 'end', peak
            continue
        if guard and _better(-d, P[k], P[s]):     # 反向端点越过起点
            if peak < s + 3:
                return 'exceeded', k
            if exceed is None or _better(-d, P[k], P[exceed]):
                exceed = k
        if k == peak + 1:
            thr = P[k]
            continue
        if thr is None or peak < s + 3:
            if thr is None:
                thr = P[k]
            continue
        if broken:
            if _second_seq_fx(P, peak, k, d):
                return 'end', peak
            continue
        if _better(-d, P[k], thr):                # 第三元素：低点低于第二元素（合并后）低点
            if not _has_gap(P, s, peak, d, thr):
                return 'end', peak
            broken = True
            if _second_seq_fx(P, peak, k, d):
                return 'end', peak
        else:                                     # 被第二元素包含：向线段方向合并
            thr = P[k]
    return 'open', peak


def build_segments(P, confirm=None):
    """P: 交替端点价格序列。返回 (已完成线段 [(s,e)], 当前未完成线段 (s, 极值位置) 或 None)。
    confirm=True（默认，SEG_CONFIRM）：线段被线段破坏——前一段的结束要由新线段成立来确认；
      新线段成立之前若反向越过它的起点（=前一段终点），前一段延续到越过点，可逐级回溯。
      这样每条线段的起点、终点都是段内极值。
    confirm=False：只按特征序列分型结束（与 chan.py 等实现口径接近，但会出现起点不是极值的线段）。"""
    confirm = SEG_CONFIRM if confirm is None else confirm
    segs = []
    s, d = _find_start(P, 0)
    if s is None:
        return segs, None
    peak, k_from = s + 1, s + 2
    guard_iter = 0
    while True:
        guard_iter += 1
        if guard_iter > 20 * len(P) + 100:          # 安全阀，理论上不会触发
            raise RuntimeError('build_segments did not converge')
        res, idx = _seg_scan(P, s, d, peak, k_from, guard=confirm)
        if res == 'open':
            return segs, (s, idx)
        if res == 'exceeded':
            if not segs:                             # 第一段：起点不是极值，改从越过点重新起段
                s, peak, k_from = idx, idx + 1, idx + 2
                continue
            while True:                              # 前一段延续到越过点；若延续区间里又越过了
                ps, pe = segs.pop()                  # 前一段自己的起点，则继续向前回溯
                dp = -d
                worst = None
                for k in range(pe + 1, idx, 2):      # 与 ps 同类的端点
                    if _better(-dp, P[k], P[ps]) and (worst is None or _better(-dp, P[k], P[worst])):
                        worst = k
                if worst is None:
                    s, d, peak, k_from = ps, dp, idx, idx + 1
                    break
                if not segs:
                    s, d, peak, k_from = worst, dp, worst + 1, worst + 2
                    break
                idx, d = worst, dp
            continue
        segs.append((s, idx))
        s, d, peak, k_from = idx, -d, idx + 1, idx + 2


def _lines_from_vertices(vidx, vprice):
    """端点序列 -> 线段 lines（与原引擎相同的 [[(idx,price),(idx,price)],...] 格式）。
    最后两条为：当前未完成线段、以及其后的反向尾段（若有）。"""
    segs, cur = build_segments(vprice)
    lines = [[(vidx[a], vprice[a]), (vidx[b], vprice[b])] for a, b in segs]
    if cur is not None:
        s, peak = cur
        if peak > s:
            lines.append([(vidx[s], vprice[s]), (vidx[peak], vprice[peak])])
        if peak < len(vprice) - 1:
            up = vprice[peak] > vprice[s]
            rest = range(peak + 1, len(vprice))
            k = min(rest, key=lambda x: vprice[x]) if up else max(rest, key=lambda x: vprice[x])
            if k > peak:
                lines.append([(vidx[peak], vprice[peak]), (vidx[k], vprice[k])])
    return lines


# ----------------------------------------------------------------------------- 中枢
def _seg_hi(sg):
    return max(sg[0][1], sg[1][1])


def _seg_lo(sg):
    return min(sg[0][1], sg[1][1])


def _overlap(sg, zd, zg):
    return _seg_hi(sg) >= zd and _seg_lo(sg) <= zg


def _ends_outside(sg, zd, zg):
    e = sg[1][1]
    return e > zg or e < zd


class Pivot2(Pivot1):
    """统一口径的中枢：进入段 + 至少 3 段组成段（ZG/ZD 取前三段重叠，DD/GG 取全部组成段），
    离开段单独计算、不参与 ZG/ZD/DD/GG。属性名与 Pivot1 一致，原有买卖点函数可直接使用。"""

    def __init__(self, lines, i, last_ov, cons_end, finished, zg, zd, level):
        enter = lines[i]
        cons = lines[i + 1:cons_end + 1]
        leave = lines[last_ov]
        self.trend = -2
        self.level = level
        self.enter_d = 2 * int(enter[1][1] > enter[0][1]) - 1
        self.zg, self.zd = zg, zd
        self.dd = min(_seg_lo(c) for c in cons)
        self.gg = max(_seg_hi(c) for c in cons)
        self.future_zd = -float('inf'); self.future_zg = float('inf')
        self.start_index = lines[i + 1][0][0]
        self.end_index = leave[0][0]
        self.n_constituents = len(cons)
        self.size = len(cons) + (1 if last_ov > cons_end else 0)
        self.finished = finished
        self.enter_force = seg_force(enter)
        self.leave_force = seg_force(leave)
        self.prev1_force = seg_force(lines[last_ov - 1])
        self.prev2_force = seg_force(lines[last_ov - 2])
        self.prev2_end_price = lines[last_ov - 2][1][1]
        self.mean = 0.5 * (self.zd + self.zg)
        self.start_time = df1.iloc[self.start_index, 3]
        self.leave_start_time = df1.iloc[leave[0][0], 3]
        self.leave_end_time = df1.iloc[leave[1][0], 3]
        self.leave_d = 2 * int(leave[1][1] > leave[0][1]) - 1
        self.leave_start_price = leave[0][1]
        self.leave_end_price = leave[1][1]
        self.aft_l_price = 0
        self.aft_l_time = '00'
        if finished == 1 and last_ov + 1 < len(lines):
            nxt = lines[last_ov + 1]
            self.aft_l_price = nxt[1][1]
            self.aft_l_time = df1.iloc[nxt[1][0], 3]


def get_pivot(lines):
    """返回 (中枢列表, tails)。tails 与原引擎格式一致。"""
    arr = []
    n = len(lines)
    i = 0
    while i + 3 < n:
        c3 = lines[i + 1:i + 4]
        zg = min(_seg_hi(c) for c in c3)
        zd = max(_seg_lo(c) for c in c3)
        if not zd < zg:
            i += 1
            continue
        level = 1
        j = i + 4
        capped = False
        while j < n and _overlap(lines[j], zd, zg):
            cnt = j - i            # 已吸收的段数（含 j）
            if cnt == 9 and level == 1:
                # 延伸到 9 段：升级为高一级中枢。三组（每组 3 段）各自的波动区间再求重叠：
                # ZG = min(各组GG)，ZD = max(各组DD)。原引擎本意如此，但用了累计的 dd/gg，结果等于只看第一组。
                groups = [lines[i + 1 + 3 * g:i + 4 + 3 * g] for g in range(3)]
                zg2 = min(max(_seg_hi(c) for c in grp) for grp in groups)
                zd2 = max(min(_seg_lo(c) for c in grp) for grp in groups)
                if zd2 < zg2:
                    level, zd, zg = 2, zd2, zg2
            if cnt > MAX_PIVOT_SEGS:
                capped = True
                break
            j += 1
        last_ov = j - 1
        finished = 0.5 if capped else (1 if j < n else 0)
        if finished != 0 or _ends_outside(lines[last_ov], zd, zg):
            cons_end = last_ov - 1          # 最后一段重叠段是离开段（或可能的离开段）
        else:
            cons_end = last_ov
        if cons_end - i < 3:                # 组成段不足三段：不是中枢
            if finished != 0:
                i += 1
                continue
            break
        arr.append(Pivot2(lines, i, last_ov, cons_end, finished, zg, zd, level))
        if finished != 0:
            i = last_ov                     # 离开段作为下一个中枢的进入段（过长被截断的同样继续向后找）
        else:
            break
    tails = [df1.iloc[lines[-1][0][0], 3], lines[-1][0][1],
             df1.iloc[lines[-1][1][0], 3], lines[-1][1][1],
             2 * int(lines[-1][1][1] > lines[-1][0][1]) - 1]
    return arr, tails


# ----------------------------------------------------------------------------- 入口
_SIGNALS = [
    ('buy', 'buy1', lambda pa, tl, ln: buy_point1(pa, tl)),
    ('buy', 'buy3', lambda pa, tl, ln: buy_point3_des(pa, tl)),
    ('buy', 'buy23', lambda pa, tl, ln: buy_point23(pa, tl)),
    ('buy', 'buy2', lambda pa, tl, ln: buy_point2_2(pa, tl)),
    ('sell', 'sell1', lambda pa, tl, ln: sell_point1_2(pa, tl)),
    ('sell', 'sell3', lambda pa, tl, ln: sell_point3_ris_2(pa, tl)),
    ('sell', 'sell2', lambda pa, tl, ln: sell_point2_2(pa, tl)),
    ('buy', 'seg_buy', lambda pa, tl, ln: seg_buy(ln[-5:])),
    ('sell', 'seg_sell', lambda pa, tl, ln: seg_sell(ln[-5:])),
]
_LEVEL_FREQ = {0: '1min', 1: '5min', 2: '30min', 3: 'D'}


def level_base(freq):
    if isinstance(LEVEL_BASE, dict):
        return LEVEL_BASE.get(freq, LEVEL_BASE.get('default', 'seg'))
    return LEVEL_BASE


def buy_sell(code, date, dft, freq, level, lines, persist=None):
    """与原 buy_sell 同签名、同返回：(df1, lines_arr, pro_a_arr, tailsDict, buy_list)。
    level=0 从K线构造笔再构造线段；level>0 把下一级线段端点当作“笔”再构造线段。"""
    global df1, od_list, seg_bounds
    persist = PERSIST_DEFAULT if persist is None else persist
    if dft is None or len(dft) <= 60:
        return None
    df1 = dft.reset_index(drop=True)
    if level == 0:
        pts = build_bi(df1['low'].values, df1['high'].values, df1['od'].values)
        od_list = [p[0] for p in pts]
        vidx = [p[0] for p in pts]
        vprice = [float(df1['high'].iat[p[0]]) if p[1] == 1 else float(df1['low'].iat[p[0]]) for p in pts]
    else:
        if not lines:
            return None
        vidx = [lines[0]['start_index']] + [l['end_index'] for l in lines]
        vprice = [float(lines[0]['start_price'])] + [float(l['end_price']) for l in lines]
    if level == 0 and level_base(freq) == 'bi':
        # 第 0 级直接用笔：中枢 = 三笔重叠（笔中枢），第 1 级 = 线段，第 2 级 = 线段的线段 ...
        raw = [[(vidx[k], vprice[k]), (vidx[k + 1], vprice[k + 1])] for k in range(len(vidx) - 1)]
    else:
        raw = _lines_from_vertices(vidx, vprice)
    seg_bounds = [(a[0], b[0]) for a, b in raw]
    if not raw:
        return None
    lines_arr = cook_lines_arr(raw, df1)
    a, tails = get_pivot(raw)
    pro_a = process_pivot(a)
    pro_a_arr = [p.to_db_str(df1) for p in pro_a]
    tailsDict = cook_tails_dict(tails, df1)
    buy_list = []
    db_freq = _LEVEL_FREQ.get(level, '30min')
    for typ, sub, fn in _SIGNALS:
        try:
            signal, interval = fn(pro_a, tails, raw)
        except Exception:
            signal, interval = False, 0
        if signal:
            buy_list.append({'type': typ, 'subType': sub, 'code': code, 's_price': interval})
            if persist:
                from db.basic.DayRecordModel import create_day_record
                if sub in ('seg_buy', 'seg_sell'):
                    wei = get_seg_wei_info(raw, sub == 'seg_buy', interval)
                else:
                    wei = pro_a[-1].get_wei_info(tails)
                create_day_record(code=str(code), date=str(date), type=str(typ),
                                  subType=str(sub), freq=str(db_freq), weiInfo=str(wei))
    return df1, lines_arr, pro_a_arr, tailsDict, buy_list
