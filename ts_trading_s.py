import numpy as np
import pandas as pd

from ts_data_source import TSDataSource
import talib as ta
import math
# https://stackoverflow.com/questions/26891971/mysql-connection-not-available-when-use-sqlalchemymysql-and-flask
from ts_hx_vertexs import *


class TSTradingS:
    def __init__(self):
        self.tsds = TSDataSource()

    # 是否处在底分型右侧
    def isMountainBottomRight(self, code, date):
        df = self.tsds.getStockInfoFreq(code, startDate=self.tsds.getStartByEdate(date, 110), endDate=date,
                                        freq='D')
        # df = get_price(code, end_date=date, frequency='1d', fq='pre', count=100)
        # print(df)
        # df = get_price(code, end_date=date, frequency='1d', fq='pre', count=50)
        df1 = processdf(code, date, df)
        tailCount = min(len(df1), 15)
        if tailCount < 5:
            return False, 0
        df1 = df1.tail(tailCount).reset_index(drop=True)

        dpoint = df1['low'].min()
        dpoint_index = df1[df1['low'] == dpoint]
        lowIndex = dpoint_index.index.values[0]
        lastIndex = df1.index.values[-1]

        hpoint = df1['high'].max()
        hpoint_index = df1[df1['high'] == hpoint]
        highIndex = hpoint_index.index.values[0]

        print('lastIndex:', lastIndex, 'lowIndex:', lowIndex)

        # 寻找底分型 最低点位置
        containsTopM = False
        mHighIndex = 0
        containsBottomM = False
        mLowIndex = 0

        mLowIndexArr = []
        mHighIndexArr = []
        si = 1
        while True:
            # print('si:', si)
            I1_HIGH = df1['high'].values[si - 1]
            I1_LOW = df1['low'].values[si - 1]

            I2_HIGH = df1['high'].values[si]
            I2_LOW = df1['low'].values[si]

            I3_HIGH = df1['high'].values[si + 1]
            I3_LOW = df1['low'].values[si + 1]

            I4_HIGH = df1['high'].values[si + 2]
            I4_LOW = df1['low'].values[si + 2]

            con1 = I1_HIGH > I2_HIGH and I2_HIGH < I3_HIGH
            con2 = I1_LOW > I2_LOW and I2_LOW < I3_LOW
            con3 = I3_HIGH > I1_HIGH * 0.998
            con4 = I4_LOW > I1_HIGH * 0.998
            c1 = con1 and con2 and con3 and con4
            if c1:
                print('high:', I2_HIGH, 'low:', I2_LOW)
                mLowIndexArr.append(si)
                mLowIndex = si
                containsBottomM = True
            if si == tailCount - 3:
                break
            si += 1

        LAST_HIGH = df1['high'].values[-1]
        LAST_LOW = df1['low'].values[-1]

        si = 1
        while True:
            # print('sii:', si)
            I1_OPEN = df1['open'].values[si - 1]
            I1_CLOSE = df1['close'].values[si - 1]
            I1_HIGH = df1['high'].values[si - 1]
            I1_LOW = df1['low'].values[si - 1]

            I2_HIGH = df1['high'].values[si]
            I2_LOW = df1['low'].values[si]
            I2_OPEN = df1['open'].values[si]
            I2_CLOSE = df1['close'].values[si]

            I3_HIGH = df1['high'].values[si + 1]
            I3_LOW = df1['low'].values[si + 1]

            con1 = I1_HIGH < I2_HIGH and I2_HIGH > I3_HIGH
            con2 = I1_LOW < I2_LOW and I2_LOW > I3_LOW
            con3_c1 = (I2_HIGH / I2_LOW - 1) * 100
            # print('con3_c1:',con3_c1)
            con3 = (I2_HIGH / I2_LOW - 1) * 100 > 1.5
            con4_1 = False
            con4_2 = False
            if I2_HIGH != I2_LOW:
                con4_c1 = (I3_HIGH - I2_LOW) / (I2_HIGH - I2_LOW)
                # print('con4_c1:',con4_c1)
                con4_1 = con4_c1 < 0.5

            if I1_HIGH != I1_LOW:
                con4_c2 = (I3_HIGH - I1_LOW) / (I1_HIGH - I1_LOW)
                # print('con4_c2:', con4_c2)
                con4_2 = con4_c2 < 0.5
            con4 = con4_1 or con4_2
            con5 = I2_HIGH > LAST_HIGH and I2_LOW > LAST_LOW
            # print('con1:',con1,'con2:',con2,'con3:',con3,'con4:',con4,'con5:',con5)
            c1 = con1 and con2 and con3 and con4 and con5
            if c1:
                print('high:', I2_HIGH, 'low:', I2_LOW)
                mHighIndexArr.append(si)
                mHighIndex = si
                containsTopM = True
            if si == tailCount - 2:
                break
            si += 1

        if len(mLowIndexArr) > 1:
            mLowIndex = mLowIndexArr[0]
        if len(mHighIndexArr) > 1:
            mHighIndex = mHighIndexArr[0]
        print('mLowIndexArr:', mLowIndexArr)
        print('mHighIndexArr:', mHighIndexArr)
        if containsBottomM:
            print('bm index:', mLowIndex)
            con1 = mLowIndex + 1 != lastIndex
            con2 = df1['high'].values[-1] > df1['high'].values[mLowIndex + 1]
            # 稳健策略
            supportRise = (df1['high'].values[highIndex] / df1['high'].values[mLowIndex] - 1) * 100
            con4 = supportRise < 5.1
            con3 = highIndex > mLowIndex
            if containsTopM:
                con3 = mLowIndex < mHighIndex
            con = con1 and con2 and con3 and con4
            return con, df1['low'][mLowIndex]
        elif containsTopM:
            print('hm index:', mHighIndex)
            con1 = df1['high'].values[-1] > df1['high'].values[mHighIndex + 1]
            supportRise = (df1['high'].values[-1] / df1['high'].values[mHighIndex] - 1) * 100
            con2 = supportRise < 5.1
            con3 = True
            if containsBottomM:
                con3 = mHighIndex < mLowIndex
            con = con1 and con2 and con3
            return con, df1['high'][mHighIndex]
        else:
            return False, 0



    #止盈
    def isMountainTop(self, code, date,freq,calCount):
        df = self.tsds.getStockInfoFreq(code, startDate=self.tsds.getStartByEdate(date, 50*4*2), endDate=date,
                                        freq=freq)
        if freq=='D':
            if df['trade_date'].values[-1] == date.replace('-', ''):
                df = df.iloc[:-1, :]
        #print(df)
        # df = df.drop(df.tail(1).index)
        df1 = processdf(code, date, df)
        #print(df1)
        tailCount = min(len(df1), calCount)
        if tailCount < calCount:
            return False
        df1 = df1.tail(tailCount).reset_index(drop=True)
        hpoint = df1['high'].max()
        hpoint_index = df1[df1['high'] == hpoint]
        highIndex = hpoint_index.index.values[0]
        mHighIndexArr = []
        mHighIndex=0
        containsTopM = False
        LAST_HIGH = df1['high'].values[-1]
        LAST_LOW = df1['low'].values[-1]
        si = 1
        while True:
            # print('sii:', si)
            I1_OPEN = df1['open'].values[si - 1]
            I1_CLOSE = df1['close'].values[si - 1]
            I1_HIGH = df1['high'].values[si - 1]
            I1_LOW = df1['low'].values[si - 1]

            I2_HIGH = df1['high'].values[si]
            I2_LOW = df1['low'].values[si]
            I2_OPEN = df1['open'].values[si]
            I2_CLOSE = df1['close'].values[si]

            I3_HIGH = df1['high'].values[si + 1]
            I3_LOW = df1['low'].values[si + 1]

            con1 = I1_HIGH < I2_HIGH and I2_HIGH > I3_HIGH
            con2 = I1_LOW < I2_LOW and I2_LOW > I3_LOW
            con3_c1 = (I2_HIGH / I2_LOW - 1) * 100
            #print('con3_c1:',con3_c1)
            con3 = (I2_HIGH / I2_LOW - 1) * 100 > 1.5
            con4_1 = False
            con4_2 = False
            if I2_HIGH != I2_LOW:
                con4_c1 = (I3_HIGH - I2_LOW) / (I2_HIGH - I2_LOW)
                #print('con4_c1:',con4_c1)
                con4_1 = con4_c1 < 0.5

            if I1_HIGH != I1_LOW:
                con4_c2 = (I3_HIGH - I1_LOW) / (I1_HIGH - I1_LOW)
                #print('con4_c2:', con4_c2)
                con4_2 = con4_c2 < 0.5
            con4 = con4_1 or con4_2
            con5 = I2_HIGH > LAST_HIGH and I2_LOW > LAST_LOW
            #print('con1:',con1,'con2:',con2,'con3:',con3,'con4:',con4,'con5:',con5)
            c1 = con1 and con2 and con3 and con4 and con5
            if c1:
                print('high:', I2_HIGH, 'low:', I2_LOW)
                mHighIndexArr.append(si)
                mHighIndex = si
                containsTopM = True
            if si == tailCount - 2:
                break
            si += 1

        return containsTopM



    def findLastMacdArr(self, code, date):
        marr = []
        diffarr = []
        deaarr = []
        moneyarr = []
        # df = get_price(code, end_date=date, frequency=freq, fq='pre', count=250)
        df = self.tsds.getStockInfo(code, startDate=self.tsds.getStartByEdate(date), endDate=date)
        df = df.dropna()
        if len(df) < 250:
            return pd.Series(marr), pd.Series(diffarr), pd.Series(deaarr), [], -1
        # print(df)
        macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        # m1 = pd.Series(macdhist).sort_index(ascending=False)
        targetIndex = -1
        CON1 = 'UPPER_ZERO'
        CON2 = 'LOWER_ZERO'
        targetCon = CON1
        index = -1
        while True:
            m1 = macdhist[index]
            if math.isnan(m1):
                return pd.Series([]), pd.Series([]), pd.Series([]), [], -1
            if m1 == 0:
                index = index - 1
                continue
            if m1 > 0:
                m2 = macdhist[index - 1]
                if (m2 > 0):
                    m3 = macdhist[index - 2]
                    if m3 > 0:
                        targetIndex = index
                        targetCon = CON1
                        break
                    else:
                        index = index - 1
                        continue
                else:
                    index = index - 1
                    continue
            elif m1 < 0:
                m2 = macdhist[index - 1]
                if m2 < 0:
                    m3 = macdhist[index - 2]
                    if m3 < 0:
                        targetIndex = index
                        targetCon = CON2
                        break
                    else:
                        index = index - 1
                        continue
                else:
                    index = index - 1
                    continue

        print('targetIndex:', targetIndex)
        # df.drop(df.tail(abs(targetIndex)).index, inplace=True)
        # print(df)
        while True:
            if abs(targetIndex) > len(macdhist):
                return pd.Series([]), pd.Series([]), pd.Series([]), [], -1
            mvalue = macdhist[targetIndex]
            diffvalue = macd[targetIndex]
            deavalue = macdsignal[targetIndex]
            if targetCon == CON1:
                if mvalue < 0:
                    break
            elif targetCon == CON2:
                if mvalue > 0:
                    break
            marr.append(mvalue * 2)
            diffarr.append(diffvalue)
            deaarr.append(deavalue)
            targetIndex = targetIndex - 1

        marr.reverse()
        diffarr.reverse()
        deaarr.reverse()
        # print('marr:',marr)
        # print('diffarr',diffarr)
        # print('deaarr',deaarr)

        pdArr = pd.Series(marr)
        pdDiffArr = pd.Series(diffarr)
        pdDeaArr = pd.Series(deaarr)
        return pdArr, pdDiffArr, pdDeaArr, macdhist, targetIndex

    def stockCanBuy(self, code, date):
        if str(code).startswith('300'):
            print('------------------------cyb NOT HANDLE:', code)
            return False,0
        if str(code).startswith('688'):
            print('------------------------kcb NOT HANDLE:', code)
            return False,0
        name = str(self.tsds.getStockName(code))
        if 'ST' in name:
            print('------------------------ST not process:', code)
            return False,0
        return True,0
        #isP, lowP = self.isMountainBottomRight(code, date)
        #pdArr, pdDiffArr, pdDeaArr, macdhist, targetIndex = self.findLastMacdArr(code, date)
        #conLH = False
        #if len(pdArr) > 0:
        #    if macdhist[-1] <= 0 and pdArr.values[-1] < 0:
        #        conLH = macdhist[-1] * 2 > pdArr.quantile(0.7)
        #    elif macdhist[-1] >= 0 and pdArr.values[-1] > 0:
        #        conLH = macdhist[-1] * 2 > pdArr.quantile(0.1)
        #return pdArr.skew() > 0  and isP,lowP
        #return isP, lowP

    def stockSell(self, code, date):
        pdArr, pdDiffArr, pdDeaArr, macdhist, targetIndex = self.findLastMacdArr(code, date)
        isInSellList = False
        return isInSellList

    # 是否在MA5 周围
    def isArroundEMA5(self, code, date, freq):
        df = self.tsds.getStockInfoFreq(code, startDate=self.tsds.getStartByEdate(date, 50 * 4 * 2), endDate=date,
                                        freq=freq)
        result = ta.MA(df['close'].values, timeperiod=5)
        lastMA = result[-1]
        lastHigh = df['high'].values[-1]
        lastLow = df['low'].values[-1]
        isHalfUp = (lastHigh - lastMA) / (lastHigh - lastLow)
        print('isHalfUp:', isHalfUp)
        return isHalfUp > 0.5

        # 是否在MA5 周围

    #是否在MA5之上
    def isUperEMA5(self, code, date, freq):
        df = self.tsds.getStockInfoFreq(code, startDate=self.tsds.getStartByEdate(date, 50 * 4 * 2), endDate=date,
                                        freq=freq)
        result = ta.MA(df['close'].values, timeperiod=5)
        lastMA = result[-1]
        lastClose = df['close'].values[-1]
        isUpperMA5 = lastClose >= lastMA*0.998
        return isUpperMA5


if __name__ == '__main__':
    tss = TSTradingS()
    imt = tss.isMountainTop('600025.sh','2021-03-17','60min')
    print('mt:',imt)