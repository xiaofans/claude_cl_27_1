#根据数据库中的数据 生成csv文件
#MACD 成交量 前3天的

import pandas as pd
import numpy as np
import talib as ta
from ts_data_source import TSDataSource

from db.basic.JQDayRecordModel import  *

class CLDataGenerater:
    def __init__(self):
        self.tsds = TSDataSource()
        print('CLDataGenerater init...')

    def db_data_to_csv(self):
        #code macd1,macd2,macd3,volumn1,volumn2,volumn3    buy
        dfDict = {}
        clList = get_day_record_type('buy')
        reclList = []
        for cl in clList:
            codeDict = {}
            codeDict['code'] = cl.code
            codeDict['date'] = cl.date
            reclList.append(codeDict)
        print(reclList)

        vol1Arr = []
        vol2Arr = []
        vol3Arr = []
        macd1Arr = []
        macd2Arr = []
        macd3Arr = []
        buy1Arr = []
        buy2Arr = []
        buy3Arr = []
        codeArr= []
        for x in reclList:
            #print(x['code'])
            #print(x['date'])
            code = x['code']
            date = x['date']
            f_code = self.code_convert(code)
            f_date = self.tsds.formatDateTS(date)
            macd = self.get_MACD(f_code,f_date)
            #print(macd)
            volumn = pd.Series(self.getVolumn(f_code,f_date))
            vol1Arr.append(volumn.values[-3])
            vol2Arr.append(volumn.values[-2])
            vol3Arr.append(volumn.values[-1])

            macd1Arr.append(macd.values[-3])
            macd2Arr.append(macd.values[-2])
            macd3Arr.append(macd.values[-1])

            buy1Arr.append(0)
            buy2Arr.append(0)
            buy3Arr.append(1)

            codeArr.append(f_code)

        dfDict['code'] = codeArr

        dfDict['v1'] = vol1Arr
        dfDict['v2'] = vol2Arr
        dfDict['v3'] = vol3Arr

        dfDict['m1'] = macd1Arr
        dfDict['m2'] = macd2Arr
        dfDict['m3'] = macd3Arr

        dfDict['b1'] = buy1Arr
        dfDict['b2'] = buy2Arr
        dfDict['b3'] = buy3Arr



        df = pd.DataFrame(data=dfDict)
        print(df)
        df.to_csv('cl.csv')



    def get_MACD(self,code,date):
        df = self.tsds.getStockInfoFreq(code,self.tsds.getStartByEdate2(date,250),date,'D')
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        return macd

    def getVolumn(self,code,date):
        df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(date, 250), date, 'D')
        return df['vol']

    def code_convert(self,code):
        codeArr = code.split('.')
        print(codeArr)
        c1 = codeArr[0]
        c2 = codeArr[1]
        newCode = c1
        if c2 == 'XSHE':
            newCode = c1+'.SZ'
        elif c2 == 'XSHG':
            newCode = c1+'.SH'
        return newCode


if __name__ == "__main__":
    data_gent = CLDataGenerater()
    data_gent.db_data_to_csv()