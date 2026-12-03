import jqdatasdk as jq
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import random

#https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
#https://mrjbq7.github.io/ta-lib/func_groups/momentum_indicators.html
import talib as ta
from  datetime import  datetime


class DailyStockFilter:
    def __init__(self):
        jq.auth('17611260322', 'YU8162516yu')

    def get_stock_dataMACD(self, i):
        df = jq.get_price(i, end_date='2021-06-17', frequency='1d', fq='pre', count=250)
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        isUpper = self.isArrUpper(macdhist)
        isMACDG = macdhist[-1] * 2 > 0.2
        return isUpper

    # 上升
    def isArrUpper(self, arr):
        isUpper = arr[-2] < arr[-1]
        return isUpper

    def filterMyStockPool(self,p):
        if not p:
            print('p is none')
            return
        pn = jq.normalize_code(p)
        dict1 = {}
        uperArr = []
        lowerArr = []
        for x in pn:
           isUpper = self.get_stock_dataMACD(x)
           if isUpper:
               uperArr.append(x)
           else:
               lowerArr.append(x)
        #print('upper',uperArr)
        #print('lower',lowerArr)
        dict1['buy1'] = uperArr
        dict1['buy2'] = lowerArr
        print(dict1)
        return dict1

    def get_buy_point_stock_macd(self, i,endDate):
        iDate = datetime.strptime(endDate, '%Y-%m-%d')


        df = jq.get_price(i, end_date='2021-06-12', frequency='1d', fq='pre', count=250)
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        isUpper = self.isArrUpper(macdhist)
        isMACDG = macdhist[-1] * 2 > 0.2
        print('MACD:',macdhist[-1] * 2)
        return isUpper and isMACDG




if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    dsa = DailyStockFilter()
    dict1 = {'buy1': ['600068', '601727', '603658', '600989', '600048', '000157', '000656', '000671', '600690', '000100', '600297', '000425', '600340', '300142', '300740', '603718', '002061', '600499', '002803', '603687', '603579', '002393', '000910', '300224', '002310', '002216'], 'buy2': ['002120', '002945', '601607', '000703', '601360', '600018', '601155', '002384', '600115', '300033', '603369', '600584', '600570', '601162', '601288', '600369', '002475', '600999', '600109', '002938', '002493', '600872', '601881', '000166', '002414', '000768', '600010', '600848', '601066', '002049', '600926', '600705', '601952', '300137', '600738', '603360', '000901', '002041', '603258', '300229', '601886', '600626', '603060', '002741', '603777', '688033', '300369', '000040', '600331', '002605', '600305'], 'buy3': ['002555', '603156', '600703', '002916', '002508', '000063', '600760', '000070', '300034', '300438', '600602', '002792', '603025', '300204', '000829', '600103'], 'buy23': ['002555', '600760'], 'sell1': ['600028', '603259', '601808', '002821', '603799', '000776', '600271', '601919', '600660', '600837', '601009', '688036', '600933', '000968', '002978', '688007', '002232', '002261', '300533', '000801', '600110', '601886', '603979', '600761', '002446', '600059', '002484', '603348', '002274', '603881', '601666', '002017', '601827', '688006', '000851', '603313'], 'sell2': ['601088', '603383', '600114'], 'sell3': ['002463', '000596', '600009', '002939', '000786', '600886', '600685'], 'sell23': []}
    print('---------------------buy1------------------')
    dictbuy1 = dsa.filterMyStockPool(dict1['buy1'])
    print('---------------------buy2------------------')
    dictbuy2 = dsa.filterMyStockPool(dict1['buy2'])
    print('---------------------buy23------------------')
    dictbuy23 = dsa.filterMyStockPool(dict1['buy23'])
    print('---------------------buy3------------------')
    dictbuy3 = dsa.filterMyStockPool(dict1['buy3'])
    #dsa.getMyStocksPool()
    #dsa.getCallAuction('601015.XSHG')
    totalDict = {}
    totalDictBuy1 = []
    for x in dictbuy1['buy1']:
        totalDictBuy1.append(x)

    for y in dictbuy2['buy1']:
        totalDictBuy1.append(y)

    for z in dictbuy23['buy1']:
        totalDictBuy1.append(z)
    for zz in dictbuy3['buy1']:
        totalDictBuy1.append(zz)

    totalDict['buy1'] = totalDictBuy1
    totalDict['buy2'] = []
    totalDict['buy23'] = []
    totalDict['buy3'] = []
    print(totalDict)
