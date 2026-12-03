from ts_data_source import TSDataSource
import talib as ta
import pandas as pd
import random
from db.basic.DayRecordModel import  get_day_record_freq_subtype_sg
from db.basic.GrowthingStockModel import create_growthing_stock
from hx_auto_2 import getWorkDaysByRange2

class StockGrowth:
    def __init__(self):
        self.tsds = TSDataSource()

    def isGrowthing(self,curDate,buyDate,code):
        print('isGrowthing:',code,'buyDate:',buyDate,'curDate:',curDate)
        df = self.tsds.getStockInfoFreq(code,self.tsds.getStartByEdate2(curDate,250),curDate,'D')
        #print(df)
        macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        indexArr = df[df['trade_date']==buyDate].index
        if len(indexArr.values) == 0:
            return False,'',0,0
        buyDateIndex = indexArr.values[0]
        macdArr = macdhist[buyDateIndex:]
        cookMacdArr=[]
        macdGreaterZeroCount = 0
        for macd in macdArr:
            if macd >0:
                if macd == macdArr[-1]:
                    cookMacdArr.append(round(macd * 2, 2))
                    continue
                macdGreaterZeroCount+=1
            cookMacdArr.append(round(macd * 2, 2))
        print(cookMacdArr)
        if(len(cookMacdArr) <3):
            return False,'',0,0
        isGrowthingCon1 = macdGreaterZeroCount == 0
        isGrowthingCon2 = cookMacdArr[-1] > cookMacdArr[-2] > cookMacdArr[-3]
        isGrowthing = isGrowthingCon1 and isGrowthingCon2
        print('isGrowthing:',isGrowthing)
        return isGrowthing,str(cookMacdArr),df['close'].values[buyDateIndex],df['close'].values[-1]

    def candidateStockList(self,daysCount,curDate,subtype,freq):
        #60min
        daysArr = self.tsds.getPreDateList(self.tsds.formatDateDB(curDate), daysCount)
        #random.shuffle(daysArr)
        #print(daysArr)
        stockArr = []
        for day in daysArr:
            stockCoursor = get_day_record_freq_subtype_sg(day,'buy',subtype,freq)
            for sc in stockCoursor:
               isGrowthing,macd,buyClosePrice,newClosePrice =  self.isGrowthing(curDate,self.tsds.formatDateTS(day),sc.code)
               if isGrowthing:
                   create_growthing_stock(sc.code,day,self.tsds.formatDateDB(curDate),'buy',subtype,freq,str(macd),buyClosePrice,newClosePrice)
                   stockArr.append(sc.code)
        print(stockArr)
        return stockArr
    def generate_month_growthing_stock(self,year,month,count,freqList):
        for freq in freqList:
            work_days = getWorkDaysByRange2(year,month)
            print('work_days:',work_days)
            for day in work_days:
                if day=='20220621':
                    break
                self.candidateStockList(count,day,'buy1',freq)
                self.candidateStockList(count, day, 'buy2', freq)
                self.candidateStockList(count, day, 'buy3', freq)

    def generate_date_txt(self,codeArr,date,freq):
        file_path = 'D:\selected_stocks\\' + date + '_'+freq+'_stock_growing.txt'
        f = open(file_path, 'w')
        for code in codeArr:
            f.write(code)
            f.write('\n')
        f.close()

if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    sg = StockGrowth()
    sg.generate_month_growthing_stock(2022,6,40,['15min','30min','60min','D'])