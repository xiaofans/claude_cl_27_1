import json

import pyecharts.options as opts
from pyecharts.charts import Line

from typing import List, Sequence, Union

from pyecharts import options as opts
from pyecharts.commons.utils import JsCode
from pyecharts.charts import Kline, Line, Bar, Grid

from ts_data_source import TSDataSource
import talib as ta
from db.basic.CLDayStockInfoModel import get_cl_day_stock_info
import numpy
import math
from hx_auto_2 import t1
# make_fenxing / buy_sell 换成加速版（结果与 ts_hx_finder_c1_cdb2 原版逐位一致），其余函数仍用原模块
from ts_hx_finder_c1_cdb2_fast import make_fenxing
from ts_hx_finder_c1_cdb2_fast import buy_sell
from es_chart_fast import FastGrid, get_stock_info_freq
from ESHangYe import  ESHangYe
import pandas as pd
import time
import datetime

from ts_hx_finder_c1_cdb2 import buy_point1
from ts_hx_finder_c1_cdb2 import buy_point2_2
from ts_hx_finder_c1_cdb2 import buy_point23
from ts_hx_finder_c1_cdb2 import buy_point3_des
from ts_hx_finder_c1_cdb2 import process_pivot
from ts_hx_finder_c1_cdb2 import get_pivot
from ts_hx_finder_c1_cdb2 import restore_lines
from ts_hx_finder_c1_cdb2 import zs_arr_str
from py_ts_macd_area3 import  cal_macd_area

from YQQJT2026_8 import  analysis_pre_zss_V2
from YQQJT2026_8 import  analysis_pre_zss_V3
from YQQJT2026_8 import  cal_growed_zs
from YQQJT2026_8 import  cal_growed_start_line_index
from YQQJT2026_8 import  cal_growed_lines_V2
from YQQJT2026_8 import  cal_growed_lines
from YQQJT2026_8 import  analysis_pre_zss_V7

# 日线预分析 analysis_pre_zss_V2 的结果在 cook_ts_data 里随后被 d_up_line_start_date = '' 覆盖，
# 对图没有任何影响，却要多取一次日线、再跑一遍原版（未加速的）分型和笔段。默认不跑；
# 以后恢复下面"按日线起涨点重算 30 分钟级别"那段逻辑时改成 True。
RUN_DAY_PRE_ANALYSIS = False

class ESChartService4:
    def __init__(self,code,date,freq,current,current_count,target):
        print('ESChartService2')
        self.tsds = TSDataSource()
        self.eshy = ESHangYe()
        #code = '002998.SZ'
        #date = '20220624'
        #freq = '15min'
        self.code = code
        self.date =date
        self.freq=freq
        self.current = current
        self.current_count = current_count
        self.target = target

        self.cook_ts_data(code=code, freq=freq, date=date)

        self.data = self.split_data(self.echarts_data)
        self.zs_arr = []
        self.sub_zs_arr = []
        self.sub2_zs_arr = []

    def analysis_lines25(self,freq_l1, l1_last_line, new_l2_lines):
        new_line_list = []
        if freq_l1 == 'D':
            l1_line_start_datets = self.str_to_date3(l1_last_line['start_time'])
        else:
            l1_line_start_datets = self.str_to_date(l1_last_line['start_time'])

        index = -1

        while True:
            if abs(index) >= len(new_l2_lines):
                break
            line = new_l2_lines[index]
            line_start_datets = self.str_to_date(line['start_time'])
            line_end_datets = self.str_to_date(line['end_time'])
            if line_start_datets >= l1_line_start_datets:
                new_line_list.append(line)
                # if line_start_datets == l1_line_start_datets:
                #     pre_line = new_l2_lines[index - 1]
                #     new_line_list.append(pre_line)
                # if abs(index) < len(new_l2_lines):
                #     pre_line = new_l2_lines[index - 1]
                #     pre_line_start_datets = str_to_date(pre_line['start_time'])
                #     pre_line_end_datets = str_to_date(pre_line['end_time'])
                #     if pre_line_start_datets < l1_line_start_datets:
                #         new_line_list.append(pre_line)
                #         break
            index = index - 1
        return new_line_list

    def str_to_date3(self,date_str):
        date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y%m%d").timetuple())
        return date_ts

    def str_to_date(self,date_str):
        date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").timetuple())
        return date_ts



    def str_to_date3(self,date_str):
        date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y%m%d").timetuple())
        return date_ts
    def cook_ts_data(self, code, freq, date):
        cl_stock_info = []#get_cl_day_stock_info(code=code, date=self.tsds.formatDateDB(date), freq=freq)
        if len(cl_stock_info) == 0:
            default_count = 250*2*2*2*2*2*2*2
            # if RUN_DAY_PRE_ANALYSIS:
            #     d_up_line_start_date,d_up_zs_start_date, upRise = analysis_pre_zss_V2(code=code,date=date)
            # else:
            #     d_up_line_start_date, d_up_zs_start_date, upRise = '', '', ''
            # print('>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>d_up_line_start_date::',d_up_line_start_date,'upRise:',upRise,'d_up_zs_start_date:',d_up_zs_start_date)
            # 与 self.tsds.getStockInfoFreq(..., page=12) 返回相同的数据，分页并发 + 进程内短时缓存
            # page 每页 8000 根，可以大于 12（tushare 一次查询最多翻 10 万行，超过 12 页会自动分段取，见 es_chart_fast）。
            # 取的是起始日到 date 之间最新的 page*8000 根；default_count=1000 个工作日的 1 分钟线约 23 万根（约 29 页），
            # page 再大就要把 default_count 一起调大。
            dft = get_stock_info_freq(self.tsds, code, self.tsds.getStartByEdate2(date, default_count), date,
                                      freq, page=24)


            if self.current == '1':
                try:
                    df1 = self.eshy.get_code_k_line(code, freq)
                    if self.current_count != '-1':
                        cur_count = int(self.current_count)
                        df1 = df1.head(cur_count)
                        # dft = df2.append(df1,ignore_index=True)
                    dft = pd.concat([dft, df1], ignore_index=True)
                except Exception as e:
                    print(e)
            # sdate = dft['trade_time'].values[0]
            # print('sdate:', sdate)
            # sdate2 = self.tsds.toDate22(sdate)
            # print('sdate2:',sdate2)
            # spredate = self.tsds.getNextTradeDate(sdate2)
            # print('spredate:',spredate)
            # dft = dft.dropna().reset_index()
            # print(dft)
            print('Start make fenxing')
            fx_df = make_fenxing(code=code,date=date,dft=dft,freq=freq)
            print('end make fenxing')
            fx_df_0 = fx_df.copy()
            fx_df_1 = fx_df.copy()
            fx_df_2 = fx_df.copy()
            fx_df_3 = fx_df.copy()
            df1,lines,pro_a,trails,buyList = buy_sell(code=code,date=date,dft=fx_df_0,freq=freq,level=0,lines=[])
            df1_l1, lines_l1, pro_a_l1, trails_l1,buyList_l1 = buy_sell(code=code, date=date, dft=fx_df_1, freq=freq, level=1, lines=lines)
            df1_l2, lines_l2, pro_a_l2, trails_l2,buyList_l2 = buy_sell(code=code, date=date, dft=fx_df_2, freq=freq, level=2,
                                                             lines=lines_l1)
            df1_l3, lines_l3, pro_a_l3, trails_l3, buyList_l3 = buy_sell(code=code, date=date, dft=fx_df_3,
                                                                         freq=freq, level=3,
                                                                         lines=lines_l2)
            # df1_l4, lines_l4, pro_a_l4, trails_l4, buyList_l4 = buy_sell(code=code, date=date, dft=fx_df_3,
            #                                                              freq=freq, level=4,
            #                                                              lines=lines_l3)
            self.line_l3 = str(lines_l3)
            self.pro_a_l3 = str(pro_a_l3)
            self.trails_l3 = str(trails_l3)

            self.line_l4 = str([])
            self.pro_a_l4 = str([])
            self.trails_l4 = str([])

            d_up_line_start_date = analysis_pre_zss_V7(code=code,date=date,buyList_l3=buyList_l3,type_l1=trails,pro_a_l2=pro_a_l2,lines_l2=lines_l2,pro_a_l3=pro_a_l3,lines_l3=lines_l3,pro_a_l1=pro_a_l1,lines_l1=lines_l1,fx_df=fx_df_3)
            # print('d_up_line_start_date:',d_up_line_start_date)
            # if len(sub_zs_arr_same_level) > 0:
            #     self.pro_a_l3 = str(sub_zs_arr_same_level)
            # if self.target == 'W':
            #     last_l4_line = lines_l4[-1]
            #     if last_l4_line['start_price'] < last_l4_line['end_price']:
            #         print('l4 start time:',lines_l4[-2]['start_time'])
            #         l4_line_start_datets = self.str_to_date(lines_l4[-2]['start_time'])
            #         growed_lines, start_line_index = cal_growed_lines_V2(l4_line_start_datets, lines_l3)
            #         print('growed_lines:', growed_lines)
            #         new_re_l2_line_list = growed_lines
            #         new_30min_level_lines_re = restore_lines(new_re_l2_line_list[::-1])
            #         re_generate_new_30min_zs_arr, a = get_pivot(new_30min_level_lines_re)
            #         pro_a_30min = process_pivot(re_generate_new_30min_zs_arr)
            #         sub_zs_arr_30min = zs_arr_str(pro_a_30min, fx_df_3)
            #         if len(sub_zs_arr_30min) > 0:
            #             self.pro_a_l4 = str(sub_zs_arr_30min)

            # d_up_line_start_date = '20251204'
            if d_up_line_start_date != '':
                new_re_l2_line_list = []
                new_l2_lines = lines_l2
                index = -1
                l1_line_start_datets = self.str_to_date(d_up_line_start_date)
                growed_lines,start_line_index = cal_growed_lines_V2(l1_line_start_datets,lines_l2)
                print('l4 growed_lines:',growed_lines)
                new_re_l2_line_list = growed_lines
                new_30min_level_lines_re = restore_lines(new_re_l2_line_list[::-1])
                re_generate_new_30min_zs_arr, a = get_pivot(new_30min_level_lines_re)
                pro_a_30min = process_pivot(re_generate_new_30min_zs_arr)
                sub_zs_arr_30min = zs_arr_str(pro_a_30min, fx_df_3)
                if len(sub_zs_arr_30min) > 0:
                    self.pro_a_l2 = str(sub_zs_arr_30min)
                    # if abs(start_line_index - 4) < len(lines_l2):
                    #     start_line_index = start_line_index - 4
                    growed_lines_add_3 = growed_lines
                    df1_l3, lines_l3, pro_a_l3, trails_l3, buyList_l3 = buy_sell(code=code, date=date, dft=fx_df_3,
                                                                                 freq=freq, level=3,
                                                                                 lines=growed_lines_add_3[::-1])
                    # self.line_l3 = str(lines_l3)
                    # self.pro_a_l3 = str(pro_a_l3)
                    # self.trails_l3 = str(trails_l3)
                else:
                    self.pro_a_l2 = str(pro_a_l2)
            # print(lines)
            self.lines = str(lines)
            self.pro_a = str(pro_a)
            self.tails = str(trails)

            self.line_l1 = str(lines_l1)
            self.pro_a_l1 = str(pro_a_l1)
            self.trails_l1 = str(trails_l1)

            self.line_l2 = str(lines_l2)
            if d_up_line_start_date == '':
                self.pro_a_l2 = str(pro_a_l2)
            self.trails_l2 = str(trails_l2)


            if self.target == '30min':
                # ld_level_last_line = lines_l3[-3]
                # new_30min_level_lines = self.analysis_lines25('5min', ld_level_last_line, lines_l2)
                # new_30min_level_lines_re = restore_lines(new_30min_level_lines[::-1])
                # re_generate_new_30min_zs_arr, a = get_pivot(new_30min_level_lines_re)
                # print('re_generate_new_30min_zs___________  ________________________________________:')
                # self.zs_arr = zs_arr_str(re_generate_new_30min_zs_arr, fx_df_3)
                # if len(re_generate_new_30min_zs_arr) == 0 and len(lines_l3) > 1:
                #     ld_level_last_line = lines_l3[-2]
                #     new_30min_level_lines = self.analysis_lines25('5min', ld_level_last_line, lines_l2)
                #     new_30min_level_lines_re = restore_lines(new_30min_level_lines[::-1])
                #     re_generate_new_30min_zs_arr, a = get_pivot(new_30min_level_lines_re)
                #     print('re_generate_new_30min_zs___________________________________________________:')
                #     self.zs_arr = zs_arr_str(re_generate_new_30min_zs_arr, fx_df_3)

                l30min_level_last_line = lines_l2[-1]
                # 5min线段
                new_5min_level_lines = self.analysis_lines25('5min', l30min_level_last_line, lines_l1)
                if len(new_5min_level_lines) <3  :
                    l30min_level_last_line = lines_l2[-2]
                    new_5min_level_lines = self.analysis_lines25('5min', l30min_level_last_line, lines_l1)
                    print('contact 5min lines:', len(new_5min_level_lines))

                # 同级别重构中枢
                new_5min_level_lines_re = restore_lines(new_5min_level_lines[::-1])
                re_generate_new_5min_zs_arr, a = get_pivot(new_5min_level_lines_re)
                print('re_generate_new_5min_zs___________________________________________________:')
                self.sub_zs_arr = zs_arr_str(re_generate_new_5min_zs_arr,fx_df_3)
                for sub_zs_dict in self.sub_zs_arr:
                    sub_zs = eval(sub_zs_dict)
                    start_line_lindex = sub_zs['start_index']
                    end_line_index = sub_zs['end_index']
                    for re_line in new_5min_level_lines:
                        if int(re_line['start_index']) == int(start_line_lindex):
                            if re_line['start_price'] > re_line['end_price']:
                                print('start line:',re_line)
                        if int(re_line['end_index']) == int(start_line_lindex):
                            if re_line['start_price'] > re_line['end_price']:
                                print('start line:', re_line)

                        if int(re_line['start_index']) == int(end_line_index):
                            if re_line['start_price'] > re_line['end_price']:
                                print('end_line:',re_line)
                        if int(re_line['end_index']) == int(end_line_index):
                            if re_line['start_price'] > re_line['end_price']:
                                print('end_line:', re_line)
                l5min_level_last_line = lines_l1[-1]
                # 1min线段
                new_1min_level_lines = self.analysis_lines25('1min', l5min_level_last_line, lines)
                # if l5min_level_last_line['start_price'] < l5min_level_last_line['end_price']:
                #     l5min_level_last_line = lines_l1[-2]
                #     new_1min_level_lines = self.analysis_lines25('1min', l5min_level_last_line, lines)
                #     print('contact 1min lines:', len(new_1min_level_lines))

                # 同级别重构中枢
                new_1min_level_lines_re = restore_lines(new_1min_level_lines[::-1])
                if len(new_1min_level_lines_re) > 3:
                    re_generate_new_1min_zs_arr, a = get_pivot(new_1min_level_lines_re)
                    print('re_generate_new_1min_zs___________________________________________________:')

                    self.sub2_zs_arr = zs_arr_str(re_generate_new_1min_zs_arr, fx_df_3)
                    for sub_zs_dict in self.sub2_zs_arr:
                        sub_zs = eval(sub_zs_dict)
                        start_line_lindex = int(sub_zs['start_index'])
                        end_line_index = int(sub_zs['end_index'])
                        for re_line in new_1min_level_lines:
                            if int(re_line['start_index']) == int(start_line_lindex):
                                if re_line['start_price'] > re_line['end_price']:
                                    print('start line:', re_line)
                            if int(re_line['end_index']) == int(start_line_lindex):
                                if re_line['start_price'] > re_line['end_price']:
                                    print('start line:', re_line)

                            if int(re_line['start_index']) == int(end_line_index):
                                if re_line['start_price'] > re_line['end_price']:
                                    print('end_line:', re_line)
                            if int(re_line['end_index']) == int(end_line_index):
                                if re_line['start_price'] > re_line['end_price']:
                                    print('end_line:', re_line)
                else:
                    self.sub2_zs_arr = []
                check_buy_signal = ''
                l30min_level_last_line = lines_l2[-1]
                if l30min_level_last_line['start_price'] < l30min_level_last_line['end_price']:
                    l30min_level_last_line = lines_l2[-2]
                    cutted_lines_l2 = restore_lines(lines_l2[:-1])
                    a, tails = get_pivot(cutted_lines_l2)
                    pro_a = process_pivot(a)
                    signal, interval = buy_point1(pro_a, tails)
                    if signal:
                        check_buy_signal = 'buy1'
                    signal, interval = buy_point2_2(pro_a, tails)
                    if signal:
                        check_buy_signal = 'buy2'
                    signal, interval = buy_point3_des(pro_a, tails)
                    if signal:
                        check_buy_signal = 'buy3'
                    signal, interval = buy_point23(pro_a, tails)
                    if signal:
                        check_buy_signal = 'buy3'
                    print('check_buy_signal_3:', check_buy_signal)
            # codearr = []
            # codearr.append(code)
            # t1(codearr,date)
            # cl_stock_info = get_cl_day_stock_info(code=code, date=self.tsds.formatDateDB(date), freq=freq)
            # for cs in cl_stock_info:
            #     self.lines = cs.lines
            #     self.pro_a = cs.pro_a
            #     self.tails = cs.tails

        count = 250
        if freq =='D':
            count = 960
        elif freq=='60min':
            count = 480
        elif freq=='30min':
            count = 240
        elif freq=='15min':
            count = 120
        elif freq=='5min':
            count = 60
        elif freq=='1min':
            count = 30
        # df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(date, int(count)), date,
        #                                 freq)
        # if self.current == '1':
        if len(eval(self.pro_a))>=2:
            last_zs_size = eval(eval(self.pro_a)[-1])['size']
            pre_last_zs_size = eval(eval(self.pro_a)[-2])['size']
            print('last zs size:',last_zs_size)
            print('pre zs size:',pre_last_zs_size)
            print('last_zs_finished:',eval(eval(self.pro_a)[-1])['finished'])

        df = dft
        self.dfori = df
        macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        # 原来是 df.iterrows() 每行再取 6 次 df[列].values，9.6 万行要 9 秒；
        # 这里先把列取成数组，逐行拼出的内容和元素类型与原来完全相同
        cook_echarts_data = []
        tt_arr = df['trade_time'].values
        open_arr = df['open'].values
        close_arr = df['close'].values
        low_arr = df['low'].values
        high_arr = df['high'].values
        vol_arr = df['vol'].values
        isnan = math.isnan
        for index in df.index:
            h = macdhist[index]
            m = macd[index]
            s = macdsignal[index]
            cook_echarts_data.append([tt_arr[index], open_arr[index], close_arr[index], low_arr[index],
                                      high_arr[index], vol_arr[index], index,
                                      h if not isnan(h) else 0,
                                      m if not isnan(m) else 0,
                                      s if not isnan(s) else 0])
        self.echarts_data = cook_echarts_data
        # print(self.echarts_data)
        mark_line_data = []
        lines_arr = eval(self.lines)
        for line in lines_arr:
            mark_line_data.append(
                [
                    {
                        "xAxis": line['start_time'],
                        "yAxis": line['start_price'],
                        "name":str(line['start_price']) +'->'+str(line['end_price'])
                    },
                    {
                        "xAxis":line['end_time'],
                        "yAxis": line['end_price'],
                    }
                ]
            )
        self.mark_line_data = mark_line_data

        mark_line_data2 = []
        lines_arr2 = eval(self.line_l1)
        for line2 in lines_arr2:
            mark_line_data2.append(
                [
                    {
                        "xAxis": line2['start_time'],
                        "yAxis": line2['start_price'],
                        "name": str(line2['start_price']) + '->' + str(line2['end_price'])
                    },
                    {
                        "xAxis": line2['end_time'],
                        "yAxis": line2['end_price'],
                    }
                ]
            )
        self.mark_line_data2 = mark_line_data2

        mark_line_data3 = []
        lines_arr3 = eval(self.line_l2)
        for line3 in lines_arr3:
            mark_line_data3.append(
                [
                    {
                        "xAxis": line3['start_time'],
                        "yAxis": line3['start_price'],
                        "name": str(line3['start_price']) + '->' + str(line3['end_price'])
                    },
                    {
                        "xAxis": line3['end_time'],
                        "yAxis": line3['end_price'],
                    }
                ]
            )
        self.mark_line_data3 = mark_line_data3
        # print('mark line')
        # print(self.mark_line_data)
        mark_line_data4 = []
        lines_arr4 = eval(self.line_l3)
        for line4 in lines_arr4:
            mark_line_data4.append(
                [
                    {
                        "xAxis": line4['start_time'],
                        "yAxis": line4['start_price'],
                        "name": str(line4['start_price']) + '->' + str(line4['end_price'])
                    },
                    {
                        "xAxis": line4['end_time'],
                        "yAxis": line4['end_price'],
                    }
                ]
            )
        self.mark_line_data4 = mark_line_data4

        mark_line_data5 = []
        lines_arr5 = eval(self.line_l4)
        for line4 in lines_arr5:
            mark_line_data5.append(
                [
                    {
                        "xAxis": line4['start_time'],
                        "yAxis": line4['start_price'],
                        "name": str(line4['start_price']) + '->' + str(line4['end_price'])
                    },
                    {
                        "xAxis": line4['end_time'],
                        "yAxis": line4['end_price'],
                    }
                ]
            )
        self.mark_line_data5 = mark_line_data5

        mark_area_data=[]
        if self.target == '1min':
            pro_arr =eval(self.pro_a)
            for pro in pro_arr:
                pro_1 = eval(pro)
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['zd'],
                            "itemStyle":{
                                "color":"#3396ff"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['zg'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        }
                    ]
                )
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['dd'],
                            'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1['gg'] + ' DD: ' + pro_1[
                                'dd'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['gg'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        }
                    ]
                )
            #self.mark_area_data = mark_area_data
        elif self.target == '5min':
            #l1
            pro_arr = eval(self.pro_a_l1)
            for pro in pro_arr:
                pro_1 = eval(pro)
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['zd'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['zg'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        }
                    ]
                )
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['dd'],
                            'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1['gg'] + ' DD: ' +
                                    pro_1[
                                        'dd'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['gg'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        }
                    ]
                )
        elif self.target == '30min':
            #l2
            pro_arr = eval(self.pro_a_l2)
            for pro in pro_arr:
                pro_1 = eval(pro)
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['zd'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['zg'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        }
                    ]
                )
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['dd'],
                            'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1['gg'] + ' DD: ' +
                                    pro_1[
                                        'dd'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['gg'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        }
                    ]
                )
            #l2_sub
            pro_sub_arr = self.sub_zs_arr
            for pro in pro_sub_arr:
                pro_1 = eval(pro)
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['zd'],
                            "itemStyle": {
                                "color": "#807900"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['zg'],
                            "itemStyle": {
                                "color": "#807900"
                            }
                        }
                    ]
                )
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['dd'],
                            'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1['gg'] + ' DD: ' +
                                    pro_1[
                                        'dd'],
                            "itemStyle": {
                                "color": "#92B9D0B6"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['gg'],
                            "itemStyle": {
                                "color": "#92B9D0B6"
                            }
                        }
                    ]
                )

            # l2_sub2
            pro_sub_arr = self.sub2_zs_arr
            for pro in pro_sub_arr:
                pro_1 = eval(pro)
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['zd'],
                            "itemStyle": {
                                "color": "#c8b6ff"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['zg'],
                            "itemStyle": {
                                "color": "#c8b6ff"
                            }
                        }
                    ]
                )
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['dd'],
                            'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1[
                                'gg'] + ' DD: ' +
                                    pro_1[
                                        'dd'],
                            "itemStyle": {
                                "color": "#92bbd0ff"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['gg'],
                            "itemStyle": {
                                "color": "#92bbd0ff"
                            }
                        }
                    ]
                )

            # l1_zs
            # pro_sub_arr = self.zs_arr
            # for pro in pro_sub_arr:
            #     pro_1 = eval(pro)
            #     mark_area_data.append(
            #         [
            #             {
            #                 "xAxis": pro_1['start_time'],
            #                 "yAxis": pro_1['zd'],
            #                 "itemStyle": {
            #                     "color": "#E4343B"
            #                 }
            #             },
            #             {
            #                 "xAxis": pro_1['end_time'],
            #                 "yAxis": pro_1['zg'],
            #                 "itemStyle": {
            #                     "color": "#E4343B"
            #                 }
            #             }
            #         ]
            #     )
            #     mark_area_data.append(
            #         [
            #             {
            #                 "xAxis": pro_1['start_time'],
            #                 "yAxis": pro_1['dd'],
            #                 'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1[
            #                     'gg'] + ' DD: ' +
            #                         pro_1[
            #                             'dd'],
            #                 "itemStyle": {
            #                     "color": "#92DE7B7F"
            #                 }
            #             },
            #             {
            #                 "xAxis": pro_1['end_time'],
            #                 "yAxis": pro_1['gg'],
            #                 "itemStyle": {
            #                     "color": "#92DE7B7F"
            #                 }
            #             }
            #         ]
            #     )
        elif self.target == 'D':
            # l3
            pro_arr = eval(self.pro_a_l3)
            for pro in pro_arr:
                pro_1 = eval(pro)
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['zd'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['zg'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        }
                    ]
                )
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['dd'],
                            'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1['gg'] + ' DD: ' +
                                    pro_1[
                                        'dd'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['gg'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        }
                    ]
                )
        elif self.target == 'W':
            # l3
            pro_arr = eval(self.pro_a_l4)
            for pro in pro_arr:
                pro_1 = eval(pro)
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['zd'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['zg'],
                            "itemStyle": {
                                "color": "#3396ff"
                            }
                        }
                    ]
                )
                mark_area_data.append(
                    [
                        {
                            "xAxis": pro_1['start_time'],
                            "yAxis": pro_1['dd'],
                            'name': 'ZG: ' + pro_1['zg'] + ' ZD: ' + pro_1['zd'] + '\n\n GG: ' + pro_1['gg'] + ' DD: ' +
                                    pro_1[
                                        'dd'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        },
                        {
                            "xAxis": pro_1['end_time'],
                            "yAxis": pro_1['gg'],
                            "itemStyle": {
                                "color": "#9292D050"
                            }
                        }
                    ]
                )
        self.mark_area_data = mark_area_data

    def split_data(self, origin_data) -> dict:
        datas = []
        times = []
        vols = []
        macds = []
        difs = []
        deas = []

        for i in range(len(origin_data)):
            datas.append(origin_data[i][1:])
            times.append(origin_data[i][0:1][0])
            vols.append(origin_data[i][5])
            macds.append(origin_data[i][7])
            difs.append(origin_data[i][8])
            deas.append(origin_data[i][9])
        vols = [int(v) for v in vols]

        return {
            "datas": datas,
            "times": times,
            "vols": vols,
            "macds": macds,
            "difs": difs,
            "deas": deas,
        }

    def split_data_part(self, data) -> Sequence:
        return self.mark_line_data

    def split_data_partl1(self, data) -> Sequence:
        return self.mark_line_data2

    def split_data_partl2(self, data) -> Sequence:
        return self.mark_line_data3


    def split_data_partl3(self, data) -> Sequence:
        return self.mark_line_data4

    def split_data_part2(self, data) -> Sequence:
        return self.mark_area_data

    def split_data_partl4(self, data) -> Sequence:
        return self.mark_line_data5

    def getMarkPointData(self) -> Sequence:
        mark_point_data = []
        last_line = eval(self.lines)[-1]
        x = self.get_index_by_time(self.dfori,last_line['start_time'])
        x1 = self.get_index_by_time(self.dfori, eval(self.tails)['start_time'])
        # print('x:',x,'x1:',x1)
        mark_point_data.append({
                        "x": x,
                        "y": last_line['start_price'],
                        "name":last_line['end_price']
                    })
        mark_point_data.append({
            "x": x1,
            "y": eval(self.tails)['start_price'],
            "name": eval(self.tails)['end_price']
        })
        return mark_point_data


    def get_index_by_time(self, df, trade_time):
        return df[df['trade_time'] == trade_time].index.values[0]

    def calculate_ma(self, data, day_count: int):
        # 与原来的双重循环逐位相同：同样从 0.0 起、按 i, i-1, ..., i-day_count+1 的顺序累加，
        # 只是把加法换成 numpy 逐元素运算（IEEE 双精度，结果一致），格式化仍用 "%.2f"
        n = len(data["times"])
        result: List[Union[float, str]] = ["-"] * min(n, day_count)
        if n > day_count:
            closes = numpy.array([float(r[1]) for r in data["datas"][:n]], dtype=numpy.float64)
            sum_total = numpy.zeros(n - day_count, dtype=numpy.float64)
            for j in range(day_count):
                sum_total = sum_total + closes[day_count - j:n - j]
            avg = (sum_total / day_count).tolist()
            result.extend(abs(float("%.2f" % v)) for v in avg)
        return result

    def draw_chart(self, data):
        kline = (
            Kline()
                .add_xaxis(xaxis_data=data["times"])
                .add_yaxis(
                series_name="",
                y_axis=data["datas"],
                itemstyle_opts=opts.ItemStyleOpts(
                    color="#ef232a",
                    color0="#14b143",
                    border_color="#ef232a",
                    border_color0="#14b143",
                ),
                markpoint_opts=opts.MarkPointOpts(
                    data=self.getMarkPointData()
                ),
                markline_opts=opts.MarkLineOpts(
                    label_opts=opts.LabelOpts(
                        position="middle", color="blue", font_size=10
                    ),
                    data=self.split_data_part(data),
                    symbol=["circle", "none"],
                    linestyle_opts=opts.LineStyleOpts(type_='solid',color="#880015")
                ),

            )
            .add_yaxis(
                series_name="",
                y_axis=data["datas"],
                itemstyle_opts=opts.ItemStyleOpts(
                    color="#ef232a",
                    color0="#14b143",
                    border_color="#ef232a",
                    border_color0="#14b143",
                ),
                markline_opts=opts.MarkLineOpts(
                    label_opts=opts.LabelOpts(
                        position="middle", color="blue", font_size=10
                    ),
                    data=self.split_data_partl1(data),
                    symbol=["circle", "none"],
                    linestyle_opts=opts.LineStyleOpts(type_='solid',color="#3F48CC")
                ),

            )
            .add_yaxis(
                series_name="",
                y_axis=data["datas"],
                itemstyle_opts=opts.ItemStyleOpts(
                    color="#ef232a",
                    color0="#14b143",
                    border_color="#ef232a",
                    border_color0="#14b143",
                ),
                markline_opts=opts.MarkLineOpts(
                    label_opts=opts.LabelOpts(
                        position="middle", color="blue", font_size=10
                    ),
                    data=self.split_data_partl2(data),
                    symbol=["circle", "none"],
                    linestyle_opts=opts.LineStyleOpts(type_='solid',color='#FFF200')
                ),

            )
            .add_yaxis(
                series_name="",
                y_axis=data["datas"],
                itemstyle_opts=opts.ItemStyleOpts(
                    color="#ef232a",
                    color0="#14b143",
                    border_color="#ef232a",
                    border_color0="#14b143",
                ),
                markline_opts=opts.MarkLineOpts(
                    label_opts=opts.LabelOpts(
                        position="middle", color="blue", font_size=10
                    ),
                    data=self.split_data_partl3(data),
                    symbol=["circle", "none"],
                    linestyle_opts=opts.LineStyleOpts(type_='solid', color='#085820')
                ),

            ) .add_yaxis(
                series_name="",
                y_axis=data["datas"],
                itemstyle_opts=opts.ItemStyleOpts(
                    color="#ef232a",
                    color0="#14b143",
                    border_color="#ef232a",
                    border_color0="#14b143",
                ),
                markline_opts=opts.MarkLineOpts(
                    label_opts=opts.LabelOpts(
                        position="middle", color="blue", font_size=10
                    ),
                    data=self.split_data_partl4(data),
                    symbol=["circle", "none"],
                    linestyle_opts=opts.LineStyleOpts(type_='solid', color='#FB740E')
                ),

            )
                    .set_series_opts(
                    markarea_opts=opts.MarkAreaOpts(is_silent=True, data=self.split_data_part2(data))

                )
                .set_global_opts(
                title_opts=opts.TitleOpts(title=self.date+'-'+self.code+'-'+self.freq, pos_left="0"),
                xaxis_opts=opts.AxisOpts(
                    type_="category",
                    is_scale=True,
                    boundary_gap=False,
                    axisline_opts=opts.AxisLineOpts(is_on_zero=False),
                    splitline_opts=opts.SplitLineOpts(is_show=False),
                    split_number=20,
                    min_="dataMin",
                    max_="dataMax",
                ),
                yaxis_opts=opts.AxisOpts(
                    is_scale=True, splitline_opts=opts.SplitLineOpts(is_show=True)
                ),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="line"),
                datazoom_opts=[
                    opts.DataZoomOpts(
                        # is_show=False, type_="inside", xaxis_index=[0, 0], range_end=100
                        is_show=True, xaxis_index=[0, 1], pos_top="97%", range_start=20, range_end=100, is_realtime=True
                    ),
                    opts.DataZoomOpts(
                        is_show=True, xaxis_index=[0, 1], pos_top="97%", range_start=20,range_end=100,is_realtime=True
                    ),
                    opts.DataZoomOpts(is_show=False, xaxis_index=[0, 2], range_end=100),
                ],
                # 三个图的 axis 连在一块
                # axispointer_opts=opts.AxisPointerOpts(
                #     is_show=True,
                #     link=[{"xAxisIndex": "all"}],
                #     label=opts.LabelOpts(background_color="#777"),
                # ),
            )
        )

        kline_line = (
            Line()
                .add_xaxis(xaxis_data=data["times"])
                .add_yaxis(
                series_name="MA5",
                y_axis=self.calculate_ma(data=data, day_count=5),
                is_smooth=True,
                linestyle_opts=opts.LineStyleOpts(opacity=0.5),
                label_opts=opts.LabelOpts(is_show=False),
            )
                .set_global_opts(
                xaxis_opts=opts.AxisOpts(
                    type_="category",
                    grid_index=1,
                    axislabel_opts=opts.LabelOpts(is_show=False),
                ),
                yaxis_opts=opts.AxisOpts(
                    grid_index=1,
                    split_number=3,
                    axisline_opts=opts.AxisLineOpts(is_on_zero=False),
                    axistick_opts=opts.AxisTickOpts(is_show=False),
                    splitline_opts=opts.SplitLineOpts(is_show=False),
                    axislabel_opts=opts.LabelOpts(is_show=True),
                ),
            )
        )
        # Overlap Kline + Line
        overlap_kline_line = kline.overlap(kline_line)

        # Bar-1
        bar_1 = (
            Bar()
                .add_xaxis(xaxis_data=data["times"])
                .add_yaxis(
                series_name="Volumn",
                y_axis=data["vols"],
                xaxis_index=1,
                yaxis_index=1,
                label_opts=opts.LabelOpts(is_show=False),
                # 根据 echarts demo 的原版是这么写的
                # itemstyle_opts=opts.ItemStyleOpts(
                #     color=JsCode("""
                #     function(params) {
                #         var colorList;
                #         if (data.datas[params.dataIndex][1]>data.datas[params.dataIndex][0]) {
                #           colorList = '#ef232a';
                #         } else {
                #           colorList = '#14b143';
                #         }
                #         return colorList;
                #     }
                #     """)
                # )
                # 改进后在 grid 中 add_js_funcs 后变成如下
                itemstyle_opts=opts.ItemStyleOpts(
                    color=JsCode(
                        """
                    function(params) {
                        var colorList;
                        if (barData[params.dataIndex][1] > barData[params.dataIndex][0]) {
                            colorList = '#ef232a';
                        } else {
                            colorList = '#14b143';
                        }
                        return colorList;
                    }
                    """
                    )
                ),
            )
                .set_global_opts(
                xaxis_opts=opts.AxisOpts(
                    type_="category",
                    grid_index=1,
                    axislabel_opts=opts.LabelOpts(is_show=False),
                ),
                legend_opts=opts.LegendOpts(is_show=False),
            )
        )

        # Bar-2 (Overlap Bar + Line)
        bar_2 = (
            Bar()
                .add_xaxis(xaxis_data=data["times"])
                .add_yaxis(
                series_name="MACD",
                y_axis=data["macds"],
                xaxis_index=2,
                yaxis_index=2,
                label_opts=opts.LabelOpts(is_show=False),
                itemstyle_opts=opts.ItemStyleOpts(
                    color=JsCode(
                        """
                            function(params) {
                                var colorList;
                                if (params.data >= 0) {
                                  colorList = '#ef232a';
                                } else {
                                  colorList = '#14b143';
                                }
                                return colorList;
                            }
                            """
                    )
                ),
            )
                .set_global_opts(
                xaxis_opts=opts.AxisOpts(
                    type_="category",
                    grid_index=2,
                    axislabel_opts=opts.LabelOpts(is_show=False),
                ),
                yaxis_opts=opts.AxisOpts(
                    grid_index=2,
                    split_number=4,
                    axisline_opts=opts.AxisLineOpts(is_on_zero=False),
                    axistick_opts=opts.AxisTickOpts(is_show=False),
                    splitline_opts=opts.SplitLineOpts(is_show=False),
                    axislabel_opts=opts.LabelOpts(is_show=True),
                ),
                legend_opts=opts.LegendOpts(is_show=False),
            )
        )

        line_2 = (
            Line()
                .add_xaxis(xaxis_data=data["times"])
                .add_yaxis(
                series_name="DIF",
                y_axis=data["difs"],
                xaxis_index=2,
                yaxis_index=2,
                label_opts=opts.LabelOpts(is_show=False),
            )
                .add_yaxis(
                series_name="DIF",
                y_axis=data["deas"],
                xaxis_index=2,
                yaxis_index=2,
                label_opts=opts.LabelOpts(is_show=False),
            )
                .set_global_opts(legend_opts=opts.LegendOpts(is_show=False))
        )
        # 最下面的柱状图和折线图
        overlap_bar_line = bar_2.overlap(line_2)

        # 最后的 Grid
        # FastGrid：用法与 Grid 相同，图表配置不变，只是渲染快、页面小（见 es_chart_fast.py）
        grid_chart = FastGrid(init_opts=opts.InitOpts(page_title='YUTHUANXI CHART',width='1920px',height='900px',bg_color='#e4e4e4'))
        # grid_chart = Grid(init_opts=opts.InitOpts(
        #     page_title='YUTHUANXI CHART',
        #     width='100vw',
        #     height='100vh',
        #     bg_color='#e4e4e4'
        # ))
        # grid_chart.add_js_funcs("document.body.style.margin='0';document.documentElement.style.margin='0';")

        # 这个是为了把 data.datas 这个数据写入到 html 中,还没想到怎么跨 series 传值
        # demo 中的代码也是用全局变量传的
        grid_chart.add_js_funcs("var barData = {}".format(data["datas"]))
        # 4 个 K 线系列的 data 都是 data["datas"]，与 barData 内容完全相同：配置里直接引用 barData，
        # 页面里不再重复写 4 份 9.6 万行数据
        grid_chart.share_js_array(data["datas"], "barData")

        # K线图和 MA5 的折线图
        grid_chart.add(
            overlap_kline_line,
            grid_opts=opts.GridOpts(pos_left="3%", pos_right="1%", height="60%"),
        )
        # Volumn 柱状图
        grid_chart.add(
            bar_1,
            grid_opts=opts.GridOpts(
                pos_left="3%", pos_right="1%", pos_top="71%", height="10%"
            ),
        )
        # MACD DIFS DEAS
        grid_chart.add(
            overlap_bar_line,
            grid_opts=opts.GridOpts(
                pos_left="3%", pos_right="1%", pos_top="82%", height="14%"
            ),
        )
        # grid_chart.render("professional_kline_chart.html")
        return grid_chart
