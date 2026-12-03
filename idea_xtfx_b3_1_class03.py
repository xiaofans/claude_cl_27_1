import pandas as pd

from db.basic.CLDayStockInfoModel import get_cl_day_stock_list
from db.basic.CLDayStockInfoModel import get_cl_day_stock_info
from ts_data_source import TSDataSource
import random

from ESHangYe import ESHangYe
from db.basic.SignalDayStockInfoModel import *


from sqlalchemy import create_engine
from db.basic.SignalDayStockInfoModel import get_signal_day_stock_list
from db.basic.StrengthDayStockInfoModel import *
from ts_hx_finder_c1 import buy_sell
from db.basic.TradingS_Constant import CURRENT_SQL_SERVER
import talib as ta
import numpy as np

#2中枢上涨 最后一笔向上 在此之前为中枢(5min,15min)
#次级别 二中枢下降，最后一笔为上下，并且下的低点高于zg
#buy3

class B31S3:
    def __init__(self,date,freq,sub_freq):
        self.tsds = TSDataSource()
        self.date = date
        self.freq = freq
        self.sub_freq = sub_freq
        engine = create_engine(CURRENT_SQL_SERVER)
        sql_freq = "select * from cldaystockinfo WHERE date='" + date + "' and freq='" + freq + "'"
        sql_sub_freq = "select * from cldaystockinfo WHERE date='" + date + "' and freq='" + sub_freq + "'"
        self.df_freq  = pd.read_sql_query(sql_freq, engine)
        self.df_sub_freq = pd.read_sql_query(sql_sub_freq, engine)
        self.zslevel = [3,4,6,8]


    def filter_last_freq_zs(self,date,freq,sub_freq):
        zs5_appear_code_list = []
        #stock_info = get_cl_day_stock_list(date=date, freq=freq)
        #stock_info = get_cl_day_stock_info(date=date, freq=freq,code='601975.SH')
        #print('len(stock_info)', len(stock_info))
        df = self.df_freq
        for index,row in df.iterrows():
            s = df['code'].values[index]
            pro_a_arr = eval(df['pro_a'].values[index])
            lines_arr = eval(df['lines'].values[index])
            tails = eval(df['tails'].values[index])

            if len(pro_a_arr) < 2:
                continue
            last_pro = eval(pro_a_arr[-1])
            last_zs_time = last_pro['end_time']
            last_zs_zg_price = float(last_pro['zg'])
            last_zs_size = int(last_pro['size'])


            last_zs_zd_price = float(last_pro['zd'])
            pre_last_zs_pro = eval(pro_a_arr[-2])
            pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
            pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
            pre_last_zs_size = int(pre_last_zs_pro['size'])
            if pre_last_zs_size not in self.zslevel  or last_zs_size not in self.zslevel:
                continue

            # if last_zs_size > 9:
            #     continue

            #二中枢上涨
            two_zs_down_up = pre_last_zs_zd_price < last_zs_zd_price and pre_last_zs_zg_price < last_zs_zg_price
            #形态为上下，在此之前位中枢
            line_zs = lines_arr[-2]
            line_zs_con = line_zs['end_time'] == last_zs_time
            line_shang = lines_arr[-1]
            line_shang_con = line_shang['start_price'] < line_shang['end_price']
            #最后一笔的高点没有超过中枢的一半
            line_shang_max_con = line_shang['end_price'] < last_zs_zg_price*0.98
            #line_shang_time_con = pre_work_day_date in line_shang['end_time']
            # line_xia2 = lines_arr[-1]
            # line_xia2_con = line_xia2['start_price'] > line_xia2['end_price']
            # line_xia2_time_con = pre_work_day_date in line_xia2['end_time']
            # line_xia2_end_price_con = line_xia2['end_price'] > last_zs_zg_price
            last_xingtai_con = line_zs_con  and line_shang_con and line_shang_max_con
            if two_zs_down_up and last_xingtai_con:
                score,weak = self.filter_last_sub_freq_stock_score(date=date,code=s,freq=sub_freq)
                zs5_appear_code_list.append(s)
                force_rate =   float(last_pro['leave_force']) / float(pre_last_zs_pro['leave_force'])
                create_signal_day_stock_info(code=s, date=date, freq=freq,score=score,line_start=str(line_shang['start_price']),line_end=str(line_shang['end_price']),force_rate=str(force_rate),type='s3')
                print('code:', str(s), 'freq:', freq, 'zs  appeared')
                if weak == 0:
                    if line_shang['end_price']<(last_zs_zd_price+last_zs_zg_price)/2:
                        weak=1
                create_strength_day_stock_info(code=s,date=date,weak=weak)
            else:
                print('code:', s, 'freq:',freq, 'zs not appeared')

        print(zs5_appear_code_list)
        return zs5_appear_code_list



    #区间套定理 1min 区间分析
    def filter_last_sub_freq_stock_score(self,date,freq,code):
        zs1_appear_code_list = []
        #stock_info = get_cl_day_stock_info(date=date, freq=freq,code=code)
        #stock_info = get_cl_day_stock_info(date=date, freq=freq,code='600622.SH')
        #print('len(stock_info)', len(stock_info))
        pre_work_day_date = self.tsds.getStartByEdate(date, 1)
        df = self.df_sub_freq[self.df_sub_freq['code']==code].reset_index(drop=True)
        print(df)
        stock_score = 0
        weak = 0
        for index, row in df.iterrows():
            s = df['code'].values[index]
            pro_a_arr = eval(df['pro_a'].values[index])
            lines_arr = eval(df['lines'].values[index])
            tails = eval(df['tails'].values[index])
            #没有中枢 会报异常
            if len(pro_a_arr) < 2:
                continue
            last_pro = eval(pro_a_arr[-1])
            last_zs_time = last_pro['end_time']
            last_zs_zg_price = float(last_pro['zg'])
            last_zs_size = int(last_pro['size'])

            last_zs_zd_price = float(last_pro['zd'])
            pre_last_zs_pro = eval(pro_a_arr[-2])
            pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
            pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
            pre_last_zs_size = int(pre_last_zs_pro['size'])
            #二中枢上涨
            two_zs_up_con = pre_last_zs_zd_price < last_zs_zd_price and pre_last_zs_zg_price < last_zs_zg_price
            #在昨天产生第二个中枢
            line_zs = lines_arr[-2]
            line_zs_con = line_zs['end_time'] == last_zs_time
            line_xia2 = lines_arr[-1]
            line_xia2_con = line_xia2['start_price'] > line_xia2['end_price']
            last_xingtai_con = line_zs_con

            if two_zs_up_con:
                if last_xingtai_con:
                    stock_score =1
                    if line_xia2_con:
                        stock_score = stock_score+1
                        if line_xia2['end_price'] <= last_zs_zd_price:
                            weak = 1
                    if last_zs_size <= pre_last_zs_size:
                        stock_score = stock_score+1
            else:
                #三段式 最后一个是中枢 上下上
                line_zs_2 = lines_arr[-4]
                line_zs_2_con = line_zs_2['end_time'] == last_zs_time
                line_shang_1 = lines_arr[-3]
                line_shang_1_con = line_shang_1['start_price'] < line_shang_1['end_price']
                line_xia_1 = lines_arr[-2]
                line_xia_1_con = line_xia_1['start_price'] > line_xia_1['end_price'] > last_zs_zg_price
                line_shang_2 = lines_arr[-1]
                line_shang_2_con = line_shang_2['start_price'] < line_shang_2['end_price']
                if line_zs_2_con and line_shang_1_con and line_xia_1_con and line_shang_2_con:
                    stock_score = 3
            #stock_score = score
        return stock_score,weak


    def seg_force(self,seg):
        return 1000 * abs(seg['end_price'] / seg['start_price'] - 1) / (seg['end_index'] - seg['start_index'])

def fenxi_date_rise(date):
    total_arr = []
    stock_arr  = get_signal_day_stock_list(date=date, freq='5min',type='s3')
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    es_hy = ESHangYe()
    sort_code_arr = es_hy.getCurrentPriceStockSortedArr2(total_arr)
    up_count = 0
    total_rise = 0
    down_count = 0
    for sca in sort_code_arr:
        if sca[1] >= 0:
            up_count = up_count + 1
        else:
            down_count = down_count + 1
        total_rise = total_rise + sca[1]
    print('上涨：', up_count, '下降', down_count, '收益和：', total_rise)

def filter_macd_gloden(date,freq,type):
    tsds = TSDataSource()
    cur_date_ts = tsds.formatDateTS(date)
    total_arr = []
    macd_gloden_arr = []
    stock_arr = get_signal_day_stock_list(date=date, freq=freq,type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    for code in total_arr:
        dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                        'D')

        macd, macdsignal, macdhist = ta.MACD(dft_day['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        last_1_macd = round(macdhist[-1]*2,2)
        last_2_macd = round(macdhist[-2]*2,2)
        if last_2_macd < 0 and last_1_macd >=0:
            macd_gloden_arr.append(code)
            dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500*5), cur_date_ts,
                                            freq)
            df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
            last_line = lines[-1]
            stop_loss_price = last_line['end_price']
            # remove_universe_stock(code=code,freq=freq,date=date)
            # create_stock_universe_item(code=code,date=date,freq=freq,type='buy3',stopLossPrice=str(stop_loss_price))


        close_values = dft_day['close'].values
        last_close = dft_day['close'].values[-1]
        yc_close = last_close * 1.03
        print(close_values[-1])
        close_values = np.append(close_values,yc_close)
        print(close_values[-1])
        yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(close_values, fastperiod=12, slowperiod=26, signalperiod=9)
        last_1_macd = round(yc_macdhist[-1] * 2, 2)
        last_2_macd = round(yc_macdhist[-2] * 2, 2)
        if last_2_macd < 0 and last_1_macd >= 0:
            macd_gloden_arr.append(code)
            dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500 * 5), cur_date_ts,
                                                freq)
            df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
            last_line = lines[-1]
            stop_loss_price = last_line['end_price']
            # remove_universe_stock(code=code, freq=freq, date=date)
            # create_stock_universe_item(code=code, date=date, freq=freq, type='buy3', stopLossPrice=str(stop_loss_price))
    print(macd_gloden_arr)

if __name__ == "__main__":
    # date = '2023-01-16'
    # freq = '5min'
    # sub_freq = '1min'
    # b31 = B31S3(date,freq,sub_freq)
    # b31.filter_last_freq_zs(date,freq,sub_freq)


    filter_macd_gloden('2023-02-10','5min','s3')
    # fenxi_date_rise(date)
