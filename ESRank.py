import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import random

#https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
#https://mrjbq7.github.io/ta-lib/func_groups/momentum_indicators.html

#https://stackoverflow.com/questions/29904189/programmatically-detect-convergence-and-divergence-of-two-lines

from ts_data_source import TSDataSource
from ts_trading_s import TSTradingS
import talib as ta
#import similaritymeasures
from db.basic.DailyRankStockModel import get_day_record as get_daily_rank_record
from db.basic.DayRecordModel import get_day_record as get_daily_record
from db.basic.DayRecordModel import get_day_record2 as get_daily_record2

from db.basic.TSBuySellRecordModel import get_day_record as ts_get_day_record
from db.basic.TSBuySellRecordModel import get_stock_record_info as ts_get_stock_record_info
from db.basic.TSBuySellRecordModel import get_stock_s_price as ts_get_stock_s_price
from db.basic.TSBuySellRecordModel import get_stock_record_date_info as ts_get_stock_record_date_info

from db.basic.TSBuySellRecordModel import get_day_record2 as ts_get_day_record2

import time
from jqdatasdk import finance, query

import requests
import json

import pandas as  pd

class ESRank:
    def __init__(self):
        self.tsds = TSDataSource()
        self.tadings = TSTradingS()



    def processBuy(self,date):
        buy3Arr = self.buyingStockArrBuyType('buy3',date)
        buy3Arr = self.s2_sorted_stocks_list(buy3Arr,date)

        buy2Arr = self.buyingStockArrBuyType('buy2',date)
        buy2Arr = self.s2_sorted_stocks_list(buy2Arr,date)

        buy1Arr = self.buyingStockArrBuyType('buy1',date)
        buy1Arr = self.s2_sorted_stocks_list(buy1Arr,date)

        totalBuyArr = []
        for buy3_code in buy3Arr:
            if buy3_code not in totalBuyArr:
                totalBuyArr.append(buy3_code)
        for buy2_code in buy2Arr:
            if buy2_code not in totalBuyArr:
                totalBuyArr.append(buy2_code)
        for buy1_code in buy1Arr:
            if buy1_code not in totalBuyArr:
                totalBuyArr.append(buy1_code)

        return totalBuyArr

    def processBuyByType(self, date,buyType):
        buyArr = self.buyingStockArrBuyType(buyType, date)
        cookBuyArr = []
        for buy_code in buyArr:
            if buy_code not in cookBuyArr:
                cookBuyArr.append(buy_code)
        return buyArr

    def buyingStockArrBuyType(self, type,date):
        buyList = ts_get_day_record2(date, 'buy', type)
        buyListPreArr = []
        for r in buyList:
            if r.code.lower() not in buyListPreArr:
                buyListPreArr.append(r.code.lower())
        print('buyListPreArr:',buyListPreArr)
        stockArr = []
        for r in buyListPreArr:
            if r not in stockArr:
                isPreBuy = self.checkStockPreBuy(code=r, date=date)
                if isPreBuy:
                    stockArr.append(r)
        return stockArr

    def checkStockPreBuy(self, code, date):
        openRate = self.isStockNormalOpenRate(code=code, date=date)
        isNormalOpenRate = -0.5 <= openRate <= 0.5
        #isNormalOpenRate = openRate == 0
        if not isNormalOpenRate:
            print('r code:', code, 'openRate not normal....')
            return False

        h = self.tsds.getStockInfo(code, self.tsds.getStartByEdate(date, 30), date)
        todayOpenPrice = self.getTodayOpenPrice(code, date)

        if h['trade_date'].values[-1] == date.replace('-',''):
            h = h.iloc[:-1, :]
        #ma5=ta.SMA(h['close'].values,timeperiod=5)[-1]
        #ma3 = ta.SMA(h['close'].values,timeperiod=3)[-1]
        #print('ma5',ma5)
        #print('ma3',ma3)
        # if ma3 < ma5:
        #     print('r code:', code, 'MA3 LOWER MA5......')
        #     return False
        # yestarday_rise = h['close'].values[-1] / h['open'].values[-1] - 1
        # if yestarday_rise < 0:
        #     print('r code:', code, 'yestarday rise down ....')
        #     return False

        # h = h.tail(3).reset_index(drop=True)
        # #print(h)
        # rise = (todayOpenPrice / h.close.values[0] - 1) * 100
        # print('rise:', rise)
        # if rise < 0:
        #    return False

        # maket_value = self.tsds.getStockMarketValue(code)
        # if maket_value < 1000000:
        #     print('r code:', code, 'market value less 100 yi')
        #     return False

        isTop120min = self.tadings.isMountainTop(code=code, date=date,
                                                 freq='60min',calCount=5)
        if isTop120min:
            print('r code:', code, 'm top 60')
            return False

        isTop1Day = self.tadings.isMountainTop(code=code, date=date, freq='D',calCount=3)
        if isTop1Day:
            print('r code:', code, 'm top 1 day')
            return False
        return True

    def sorted_stocks_list_hangye_open_rate(self, stock_list,date):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:
            rise = self.eshangye.getHangYeInfo(stock)
            if rise < 0:
                stock_dict[stock] = abs(rise * self.tsds.getStockMarketValue(stock)) / 10
            else:
                stock_dict[stock] = abs(rise * self.tsds.getStockMarketValue(stock))
            time.sleep(1)
        # 根据涨幅进行排序
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        target_list = [key for key, value in sort_lists]
        for key, value in sort_lists:
            print("stock：[{0}] rank：[{1}]".format(key, value))
            pass
        return target_list

    def s2_sorted_stocks_list(self, stock_list, date):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:

            todayOpenPrice = self.getTodayOpenPrice(stock, date)
            priceArr = ts_get_stock_s_price(stock, date)
            lowSupportPirce = todayOpenPrice
            if len(priceArr) > 0:
                lowSupportPirce = float(priceArr[0])
            print('lowSupportPirce:', lowSupportPirce)
            # print(h)
            rise = (todayOpenPrice / lowSupportPirce - 1) * 100
            # print('rise:',rise)
            stock_dict[stock] = rise

        # 根据涨幅进行排序
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        target_list = [key for key, value in sort_lists]
        for key, value in sort_lists:
            print("股票：[{0}] 涨幅：[{1}]".format(key, value))
            pass
        return target_list

    def isStockNormalOpenRate(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2,panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        print('code:', code, 'date:', date, 'open:', openPrice, 'last_close:', lastClosePrice, 'openRate:', openRate)
        return openRate

    def getTodayOpenPrice(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=1,panel=False)
        currentPrice = pricedf['open'][0]
        # print('todayOpenPrice：', currentPrice)
        return currentPrice

    def getBuyTypeDateStock(self,code,date):
        stocks = ts_get_stock_record_date_info(code=code,date=date)
        if len(stocks)>0:
            return stocks[0].subType
        else:
            return 'buy1'

    def getStockBuyRank(self,code,date):
        buyType = self.getBuyTypeDateStock(code,date)
        print(buyType)
        if buyType == 'buy1':
            return 0.01
        elif buyType == 'buy2':
            return 0.02
        elif buyType == 'buy3':
            return 0.03
        return 0.1

if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
