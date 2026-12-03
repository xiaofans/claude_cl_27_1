import os.path
import random
from multiprocessing import Pool

import numpy as np
import pandas as pd

from ESHangYe import ESHangYe
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list5
from ts_data_source import TSDataSource
# from db.basic.DayRecordModel import get_day_record_freq_subtype
from ts_hx_finder_c5 import buy_sell
from db.basic.TradeSignalDayRecordModel import create_trade_signal_day_record
from db.basic.TradeSignalDayRecordModel import remove_trade_signal_stock

from push.push_mail import send_qq_mail
from py_ts6 import calculate_macd_with_current_price


def filter_freq_buy_stocks(date,next_date,buy_freq,l1freq,l2freq,isReal):
    total_arr = []
    zstockscl = get_universe_day_stock_list5(date=date,l1freq=l1freq)
    tsds = TSDataSource()
    for zs in zstockscl:
        code = zs.code
        if code not in total_arr:
            total_arr.append(code)
    print('total_arr:', total_arr)
    random.shuffle(total_arr)
    t_count = 6
    filterRangeCount = len(total_arr)
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    if t_count == 0:
        t_count = 1
    split_list = np.array_split(total_arr, t_count)
    p = Pool(t_count)
    print('split_list:', split_list)
    process_list = []
    for s in split_list:
        p.apply_async(filter_freq_buy_stocks_p, args=(date,tsds.formatDateTS(next_date),buy_freq,l2freq,s,isReal))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')
    # print(total_arr)


def filter_freq_buy_stocks_p(date,next_date,freq,l2freq,codeArr,isReal):
    try:
        eshy = ESHangYe()
        stocks = []
        tsds = TSDataSource()
        if isReal:
            next_trade_date = tsds.formatDateTS(date)
        else:
            next_trade_date = next_date
        for zs in codeArr:
            code = zs
            # if code != '603713.SH':
            #     continue
            file_name = code+date+freq+'.csv'
            print('file_name:',file_name)
            full_file_name = 'E:\\sd\\'+file_name
            if not os.path.exists((full_file_name)):

                df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                                                    endDate=next_trade_date, freq=freq)
                df.to_csv(full_file_name)
            if isReal:
                last_date_df = eshy.get_code_k_line(stockcode=code, freq=freq)
                df = pd.read_csv(full_file_name)
                df = pd.concat([df, last_date_df],ignore_index=True)
                buy_list,pro_a_arr,lines_arr = buy_sell(code, date, df, freq)
                buy_signal = filter_buy_list(buy_list)
                trade_time = df['trade_time'].values[-1]
                support_price = eval(pro_a_arr[-1])['zg']
                is_macd_up = calculate_macd_with_current_price(stock_code=code,date=date,current_price=df['close'].values[-1])
                if buy_signal == 'buy3' and is_macd_up:
                    # df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                    #                            endDate=next_trade_date, freq=l2freq)
                    # buy_list, pro_a_arr, lines_arr = buy_sell(code, date, df, freq)
                    # buy_freq_last_zs = eval(pro_a_arr[-1])
                    # l2_last_line = lines_arr[-1]
                    #if float(buy_freq_last_zs['gg']) >= l2_last_line['end_price'] >= float(buy_freq_last_zs['dd']):
                    remove_trade_signal_stock(code=str(code),date=str(date),buyFreq=str(freq),isReal=str(isReal))
                    create_trade_signal_day_record(code=str(code),date=str(date),tradeTime=str(trade_time),supportPrice=str(support_price),buyFreq=str(freq),isReal=str(isReal))
            else:
                if freq == '5min':
                    f_count = 239
                else:
                    f_count = 47
                for i in range(1,f_count,5):
                    df = pd.read_csv(full_file_name)
                    last_date = df['trade_date'].values[-1]
                    last_date_df = df[df['trade_date'] == last_date]
                    df = df.drop(last_date_df.index)
                    last_date_df_piece = last_date_df.head(i)
                    df = pd.concat([df, last_date_df_piece],ignore_index=True)
                    buy_list,pro_a_arr,lines_arr = buy_sell(code, date, df, freq)
                    buy_signal = filter_buy_list(buy_list)
                    trade_time = df['trade_time'].values[-1]
                    support_price = eval(pro_a_arr[-1])['zg']
                    is_macd_up = calculate_macd_with_current_price(stock_code=code, date=date,
                                                                   current_price=df['close'].values[-1])
                    if buy_signal == 'buy3' and is_macd_up:
                        # df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                        #                            endDate=next_trade_date, freq=l2freq)
                        # buy_list, pro_a_arr, lines_arr = buy_sell(code, date, df, freq)
                        # buy_freq_last_zs = eval(pro_a_arr[-1])
                        # l2_last_line = lines_arr[-1]
                        # if float(buy_freq_last_zs['gg']) >= l2_last_line['end_price'] >= float(buy_freq_last_zs['dd']):
                        remove_trade_signal_stock(code=str(code), date=str(date), buyFreq=str(freq),
                                                  isReal=str(isReal))
                        create_trade_signal_day_record(code=str(code), date=str(date), tradeTime=str(trade_time),
                                                       supportPrice=str(support_price), buyFreq=str(freq),
                                                       isReal=str(isReal))

        print('|||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||',stocks)
    except Exception as e:
        print(e)

def filter_buy_list(buy_list):
    l2signal = ''
    if len(buy_list) >= 0:
        for bl in buy_list:
            if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                continue
            l2signal = bl['subType']
        print('buy_type_1:', l2signal)
        if l2signal == '':
            for bl in buy_list:
                l2signal = bl['subType']
        print('buy_type_2:', l2signal)
    return  l2signal


if __name__ == "__main__":
    # filter_freq_buy_stocks(date='2024-05-24',next_date='2024-05-27',buy_freq='1min',l1freq='60min',l2freq='15min',isReal=False)
    tsds = TSDataSource()
    # dateArr = tsds.getTradeDate('20231218','20240316')
    # dateArr = reversed(tsds.getTradeDate('20240527', '20240531').tolist())
    dateArr = ['20240603']
    for date in dateArr:
        send_qq_mail('Filter new zs', 'date:' + date + 'start')
        # print('processing date:',date)
        pre_trade_date = tsds.getPreTradeDate(date)
        filter_freq_buy_stocks(date=tsds.formatDateDB(date), next_date=tsds.formatDateDB(tsds.getNextTradeDate(date)), buy_freq='1min', l1freq='60min',
                               l2freq='15min', isReal=False)

        # filter_freq_buy_stocks(date=tsds.formatDateDB(date), next_date=tsds.formatDateDB(tsds.getNextTradeDate(date)),
        #                        buy_freq='5min', l1freq='60min',
        #                        l2freq='15min', isReal=False)
