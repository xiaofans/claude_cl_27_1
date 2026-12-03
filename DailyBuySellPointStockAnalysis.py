import jqdatasdk as jq
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import random

#https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
#https://mrjbq7.github.io/ta-lib/func_groups/momentum_indicators.html
import talib as ta
from datetime import datetime, date, timedelta
import json
from ParserUtils import  ParserUtils

class DailyStockFilter:
    def __init__(self):
        jq.auth('17611260322', 'YU8162516yu')

    def get_stock_dataMACD(self, i):
        df = jq.get_price(i, end_date='2021-06-12', frequency='1d', fq='pre', count=250)
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        isUpper = self.isArrUpper(macdhist)
        isMACDG = macdhist[-1] * 2 > 0.2
        return isUpper and isMACDG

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
        iPreDate = iDate + timedelta(-1)
        iPreDateStr = iPreDate.strftime('%Y-%m-%d')
        print('preDateStr:',iPreDateStr)
        df = jq.get_price(i, end_date=iPreDateStr, frequency='1d', fq='pre', count=250)
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        isUpper = self.isArrUpper(macdhist)
        isMACDG = macdhist[-1] * 2 > 0.2
        MACD_1 = round(macdhist[-1] * 2,4)
        DIFF_1 = round(macd[-1],4)
        DEA_1 = round(macdsignal[-1],4)
        DIFF_DEA_1 = round(DIFF_1 - DEA_1,4)
        VAR_1 = round(np.var([DIFF_1,DEA_1]),4)
        STD_1 = round(np.std([DIFF_1, DEA_1],ddof=1),4)
        print('stock:',i,' MACD:',MACD_1,' DIFF:',DIFF_1,' DEA:',DEA_1,'DIFF-DEA:',DIFF_DEA_1)
        print('方差:',VAR_1)
        print('标准差:',STD_1)
        return STD_1,VAR_1,MACD_1



if __name__ == "__main__":
   f = DailyStockFilter()
   pu = ParserUtils('E:/my_dev/mychanlun/clfree/cl_log/')
   buyInfo, sellInfo = pu.parser()
   codeArr = []
   dateArr = []
   for bi in buyInfo:
       code = bi.split(':')[1]
       date = bi.split(':')[0]
       codeArr.append(code)
       dateArr.append(date)
   nCodeArtr = jq.normalize_code(codeArr)
   stdArr = []
   varArr =[]
   macdArr = []
   for c in range(0,len(nCodeArtr)):
       std_1,var_1,macd_1 = f.get_buy_point_stock_macd(nCodeArtr[c],dateArr[c])
       stdArr.append(std_1)
       varArr.append(var_1)
       macdArr.append(macd_1)
   stdArr.sort()
   varArr.sort()
   macdArr.sort()
   print(stdArr)
   print(varArr)
   print(macdArr)



