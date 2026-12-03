from time import sleep

import tushare as ts
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from ts_data_source import TSDataSource
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list2
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list3
def filter_up_zs_zg_stocks_by_date2(date,type):
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list2(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        isEnterZSLineGG = stock.isEnterZSLineGG
        # if isEnterZSLineGG != '1':
        #     continue
        if not stock.lastZS:
            continue
        if not stock.lastZSSize:
            continue
        if stock.lastZS == '':
            continue
        lastZS1 = eval(stock.lastZS)
        lastZSSize = int(stock.lastZSSize)
        if lastZSSize >=1 and lastZSSize <=2:
            codePriceDict[code] = 1.0
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())
def find_macd_golden_cross(date):
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    # stocks = filter_up_zs_zg_stocks_by_date2(date=date,type='day_buy3')
    results = []
    process_count = 0
    total_count = len(stocks)
    for code in stocks:
        sleep(0.2)
        process_count = process_count + 1
        print('processing',process_count,'/',total_count,'code:',code)
        try:
            df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(eDate=date,count=8000), endDate=date, freq='D')
            # 计算 MACD
            df['EMA12'] = df['close'].ewm(span=12).mean()
            df['EMA26'] = df['close'].ewm(span=26).mean()
            df['DIF'] = df['EMA12'] - df['EMA26']
            df['DEA'] = df['DIF'].ewm(span=9).mean()
            df['MACD'] = (df['DIF'] - df['DEA']) * 2

            # 检查条件
            if len(df) >= 2:
                today_data = df.iloc[-1]
                yesterday_data = df.iloc[-2]

                # 0轴上金叉条件
                if (today_data['DIF'] > 0 and today_data['DEA'] > 0 and
                        today_data['DIF'] > today_data['DEA'] and
                        yesterday_data['DIF'] <= yesterday_data['DEA']):
                    print('>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> find macd gold code:',code)
                    results.append({
                        'code': code,
                    })
        except Exception as e:
            continue

    print(results)
    return results


def is_code_macd_golden_cross(code,date):
    tsds = TSDataSource()
    stocks = [code]
    process_count = 0
    total_count = len(stocks)
    is_code_macd_golden_cross = False
    for code in stocks:
        process_count = process_count + 1
        print('processing',process_count,'/',total_count,'code:',code)
        try:
            df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(eDate=date,count=8000), endDate=date, freq='D')
            # 计算 MACD
            df['EMA12'] = df['close'].ewm(span=12).mean()
            df['EMA26'] = df['close'].ewm(span=26).mean()
            df['DIF'] = df['EMA12'] - df['EMA26']
            df['DEA'] = df['DIF'].ewm(span=9).mean()
            df['MACD'] = (df['DIF'] - df['DEA']) * 2

            # 检查条件
            if len(df) >= 2:
                today_data = df.iloc[-1]
                yesterday_data = df.iloc[-2]

                # 0轴上金叉条件
                if (today_data['DIF'] > 0 and today_data['DEA'] > 0 and
                        today_data['DIF'] > today_data['DEA'] and
                        yesterday_data['DIF'] <= yesterday_data['DEA']):
                    print('>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> find macd gold code:',code)
                    is_code_macd_golden_cross = True
        except Exception as e:
            continue

    return is_code_macd_golden_cross


if __name__ == '__main__':
    find_macd_golden_cross('20260519')
    # filter_up_zs_zg_stocks_by_date2(date='20260506',type='day_buy3')