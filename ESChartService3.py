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
from ts_hx_finder_c1_cdb import buy_sell
from ESHangYe import  ESHangYe
import pandas as pd

class ESChartService3:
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

    def cook_ts_data(self, code, freq, date):
        if self.current == '1':
            df1 = self.eshy.get_code_k_line(code,freq)
            if self.current_count != '-1':
                cur_count = int(self.current_count)
                df1 = df1.head(cur_count)

            df2 = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(date, 250*2*2), date,
                                             freq)
            # dft = df2.append(df1,ignore_index=True)
            dft = pd.concat([df2,df1],ignore_index=True)
            # dft = dft.dropna().reset_index()
            # print('dft:',dft)
            df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft, freq=freq,level=0,lines=[])
            # print(lines)
            df1_l1, lines_l1, pro_a_l1, trails_l1 = buy_sell(code=code, date=date, dft=df1, freq=freq, level=1,
                                                             lines=lines)
            df1_l2, lines_l2, pro_a_l2, trails_l2 = buy_sell(code=code, date=date, dft=df1, freq=freq, level=2,
                                                             lines=lines_l1)
            self.lines = str(lines)
            self.pro_a = str(pro_a)
            self.tails = str(trails)

            self.line_l1 = str(lines_l1)
            self.pro_a_l1 = str(pro_a_l1)
            self.trails_l1 = str(trails_l1)

            self.line_l2 = str(lines_l2)
            self.pro_a_l2 = str(pro_a_l2)
            self.trails_l2 = str(trails_l2)
        else:
            cl_stock_info = []#get_cl_day_stock_info(code=code, date=self.tsds.formatDateDB(date), freq=freq)
            if len(cl_stock_info) == 0:
                default_count = 250
                if freq=='1min':
                    default_count = 1920
                elif freq=='5min':
                    default_count = 1920
                elif freq=='15min':
                    default_count=1920
                elif freq == '30min':
                    default_count = 1920 * 2
                elif freq == '60min':
                    default_count = 1920 * 2 * 2
                elif freq == 'D':
                    default_count = 1920 * 2 * 2 * 2
                elif freq == 'W':
                    default_count = 1920 * 2 * 2 * 2 * 2
                elif freq == 'M':
                    default_count = 1920 * 2 * 2 * 2 * 2 * 2
                if self.current_count != '-1':
                    cur_count = int(self.current_count)
                    dft = self.tsds.getStockInfoFreqLastHeadCount(code, self.tsds.getStartByEdate2(date, default_count), date,
                                          freq,cur_count)
                    # sdate = dft['trade_time'].values[0]
                    # print('sdate:',sdate)

                else:
                    dft = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(date, default_count), date,
                                                     freq,page=12)
                    # sdate = dft['trade_time'].values[0]
                    # print('sdate:', sdate)
                    # sdate2 = self.tsds.toDate22(sdate)
                    # print('sdate2:',sdate2)
                    # spredate = self.tsds.getNextTradeDate(sdate2)
                    # print('spredate:',spredate)

                dft = dft.dropna().reset_index()
                # print(dft)
                df1,lines,pro_a,trails = buy_sell(code=code,date=date,dft=dft,freq=freq,level=0,lines=[])
                df1_l1, lines_l1, pro_a_l1, trails_l1 = buy_sell(code=code, date=date, dft=dft, freq=freq, level=1, lines=lines)
                df1_l2, lines_l2, pro_a_l2, trails_l2 = buy_sell(code=code, date=date, dft=dft, freq=freq, level=2,
                                                                 lines=lines_l1)
                # print(lines)
                self.lines = str(lines)
                self.pro_a = str(pro_a)
                self.tails = str(trails)

                self.line_l1 = str(lines_l1)
                self.pro_a_l1 = str(pro_a_l1)
                self.trails_l1 = str(trails_l1)

                self.line_l2 = str(lines_l2)
                self.pro_a_l2 = str(pro_a_l2)
                self.trails_l2 = str(trails_l2)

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
        cook_echarts_data = []
        for index, row in df.iterrows():
            echarts_row_data = []
            echarts_row_data.append(df['trade_time'].values[index])
            echarts_row_data.append(df['open'].values[index])
            echarts_row_data.append(df['close'].values[index])
            echarts_row_data.append(df['low'].values[index])
            echarts_row_data.append(df['high'].values[index])
            echarts_row_data.append(df['vol'].values[index])
            echarts_row_data.append(index)
            if  not math.isnan(macdhist[index]):
                echarts_row_data.append(macdhist[index])
            else:
                echarts_row_data.append(0)

            if not math.isnan(macd[index]):
                echarts_row_data.append(macd[index])
            else:
                echarts_row_data.append(0)

            if not math.isnan(macdsignal[index]):
                echarts_row_data.append(macdsignal[index])
            else:
                echarts_row_data.append(0)
            # echarts_row_data.append(macd[index])
            # echarts_row_data.append(macdsignal[index])
            cook_echarts_data.append(echarts_row_data)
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

    def split_data_part2(self, data) -> Sequence:
        return self.mark_area_data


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
        result: List[Union[float, str]] = []

        for i in range(len(data["times"])):
            if i < day_count:
                result.append("-")
                continue
            sum_total = 0.0
            for j in range(day_count):
                sum_total += float(data["datas"][i - j][1])
            result.append(abs(float("%.2f" % (sum_total / day_count))))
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
        grid_chart = Grid(init_opts=opts.InitOpts(page_title='YUTHUANXI CHART',width='1920px',height='900px',bg_color='#e4e4e4'))

        # 这个是为了把 data.datas 这个数据写入到 html 中,还没想到怎么跨 series 传值
        # demo 中的代码也是用全局变量传的
        grid_chart.add_js_funcs("var barData = {}".format(data["datas"]))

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
