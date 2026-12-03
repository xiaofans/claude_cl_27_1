from db.basic.CLDayStockInfoModel import get_cl_day_stock_list
from db.basic.CLDayStockInfoModel import get_cl_day_stock_info
from ts_data_source import TSDataSource
import random

from ESHangYe import ESHangYe
from db.basic.SignalDayStockInfoModel import *
import pandas as pd


#2中枢下跌 并在昨天生成向下的线段
# 5min -> 1min
# 30min -> 5min
class B21:
    def __init__(self,date,freq,sub_freq):
        self.tsds = TSDataSource()
        self.date = date
        self.freq = freq
        self.sub_freq = sub_freq
        engine = create_engine('mysql+mysqldb://root:8162516yu@123.57.84.73:3306/huanxi_cl')
        sql_freq = "select * from cldaystockinfo WHERE date='" + date + "' and freq='" + freq + "'"
        sql_sub_freq = "select * from cldaystockinfo WHERE date='" + date + "' and freq='" + sub_freq + "'"
        self.df_freq  = pd.read_sql_query(sql_freq, engine)
        self.df_sub_freq = pd.read_sql_query(sql_sub_freq, engine)

    def filter_last_5min_zs(self,date,freq,sub_freq):
        pre_work_day_date = self.tsds.getStartByEdate(date,1)
        zs5_appear_code_list = []
        df = self.df_freq
        for index, row in df.iterrows():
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
            last_zs_dd_price = float(last_pro['dd'])
            pre_last_zs_pro = eval(pro_a_arr[-2])
            pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
            pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
            pre_last_zs_size = int(pre_last_zs_pro['size'])

            # if last_zs_size > pre_last_zs_size:
            #    continue

            #二中枢下降
            two_zs_down_con = pre_last_zs_zd_price>last_zs_zd_price and pre_last_zs_zg_price>last_zs_zg_price
            #形态为下上下，在这之前是中枢
            line_zs = lines_arr[-4]
            line_zs_con = line_zs['end_time'] == last_zs_time
            line_xia = lines_arr[-3]
            line_xia_con = line_xia['start_price'] > line_xia['end_price']
            line_shang = lines_arr[-2]
            line_shang_con = line_shang['start_price'] < line_shang['end_price']
            line_shang_price_con = line_shang['end_price']*1.02 > last_zs_dd_price
            line_xia2 = lines_arr[-1]
            line_xia2_con = line_xia2['start_price'] > line_xia2['end_price']
            line_xia2_time_con = pre_work_day_date in line_xia2['end_time']
            line_xia2_price_con = line_xia2['end_price'] > line_xia['end_price']
            last_xingtai_con = line_zs_con and line_xia_con and line_shang_con and line_shang_price_con and line_xia2_con and line_xia2_time_con and line_xia2_price_con
            if two_zs_down_con and last_xingtai_con:
                # 期间有分红 不考虑
                # is_fh, fh_date = self.tsds.getStockFH(s)
                # if is_fh:
                #     zs_1_start = pre_last_zs_pro['start_time']
                #     zs_2_end = last_pro['end_time']
                #     is_fh_in_2zs = self.tsds.isFHDateBetweenZS(zs_1_start, zs_2_end, fh_date)
                #     print('s:', s, 'fh:', is_fh, 'is_fh_in_2zs:', is_fh_in_2zs)
                #     if is_fh_in_2zs:
                #         continue
                score = self.filter_last_1min_stock_score(date=date,code=s,freq=sub_freq)
                zs5_appear_code_list.append(s)
                force_rate = float(pre_last_zs_pro['leave_force']) / float(last_pro['leave_force'])
                create_signal_day_stock_info(code=s, date=date, freq=freq,score=score,line_start=str(line_shang['start_price']),line_end=str(line_shang['end_price']),force_rate=str(force_rate),type='s1')
                print('code:', str(s), 'freq:', freq, 'zs  appeared')

            else:
                print('code:', s, 'freq:',freq, 'zs not appeared')

        print(zs5_appear_code_list)
        return zs5_appear_code_list



    #区间套定理 1min 区间分析
    def filter_last_1min_stock_score(self,date,freq,code):
        pre_work_day_date = self.tsds.getStartByEdate(date,1)
        zs1_appear_code_list = []
        df = self.df_sub_freq[self.df_sub_freq['code'] == code].reset_index(drop=True)
        print(df)
        stock_score = 0
        for index, row in df.iterrows():
            score = 0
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
            last_zs_zd_price = float(last_pro['zd'])
            last_zs_dd_price = float(last_pro['dd'])
            last_zs_size = int(last_pro['size'])

            pre_last_zs_pro = eval(pro_a_arr[-2])
            pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
            pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
            pre_last_zs_size = int(pre_last_zs_pro['size'])
            last_line = lines_arr[-1]
            last_line_con = last_line['end_price']*1.02 > last_zs_dd_price

            #1m产生中枢 +1分
            if pre_work_day_date in last_zs_time:
                score = score+1
                #最后一笔向下+1分
                if tails['state'] ==-1 and last_line_con:
                    score = score+1
                    #1min是二中枢上涨+1
                    if last_zs_zd_price > pre_last_zs_zd_price and last_zs_zg_price > pre_last_zs_zg_price:
                        score = score+1
            else:
                #即将产生中枢
                # 形态为下上下，在这之前是中枢
                line_zs = lines_arr[-4]
                line_zs_con = line_zs['end_time'] == last_zs_time
                line_xia = lines_arr[-3]
                line_xia_con = line_xia['start_price'] > line_xia['end_price']
                line_shang = lines_arr[-2]
                line_shang_con = line_shang['start_price'] < line_shang['end_price'] and line_shang['end_price'] > last_zs_dd_price
                line_xia2 = lines_arr[-1]
                line_xia2_con = line_xia2['start_price'] > line_xia2['end_price']
                last_line_strong_con = line_xia2['end_price'] > line_xia['end_price']
                last_xingtai_con = line_zs_con and line_xia_con and line_shang_con and line_xia2_con and last_line_strong_con
                if last_xingtai_con:
                    score = 2
                    # 1min是二中枢上涨+1
                    if last_zs_zd_price > pre_last_zs_zd_price and last_zs_zg_price > pre_last_zs_zg_price:
                        score = score + 1
            stock_score = score
        return stock_score


    def seg_force(self,seg):
        return 1000 * abs(seg['end_price'] / seg['start_price'] - 1) / (seg['end_index'] - seg['start_index'])



if __name__ == "__main__":
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20220201','20220630')
    for date in dateArr:
        date_db = tsds.formatDateDB(date)
        print('processing:',date_db)
        freq = '5min'
        sub_freq = '1min'
        b21 = B21(date_db,freq,sub_freq)
        b21.filter_last_5min_zs(date_db,freq,sub_freq)
