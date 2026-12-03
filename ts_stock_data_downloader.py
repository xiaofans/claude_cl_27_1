import tushare as ts
from ts_trading_s import TSTradingS
from ts_data_source import TSDataSource
from ts_hx_finder_test import  *
import calendar
import os
import platform
from db.basic.TaskModel import  *
from db.basic.StockModel import  *

class TSStockFilter:
    def __init__(self):
        self.tsds = TSDataSource()
        self.trades = TSTradingS()
        self.initDownloadPath()

    def initDownloadPath(self):
        basePath = os.path.abspath('.')
        self.data_dir = basePath + '/stockdata'
        if not os.path.exists(self.data_dir):
            if platform.system().lower() == 'windows':
                basePath = 'E:/my_dev/mychanlun/clfree'
            else:
                basePath = '/root/clfree'
            self.data_dir = basePath + '/stockdata'
        print('basPath:', self.data_dir)

    def cleanData(self,path):
        # path = 'E:/my_dev/mychanlun/clfree/testdata/'
        ls = os.listdir(path)
        for i in ls:
            c_path = os.path.join(path, i)
            if os.path.isdir(c_path):
                self.cleanData(c_path)
            else:
                os.remove(c_path)

    def cleanDateData(self,date,freq):
        datePath = self.data_dir+"/"+date+'/'+freq
        self.cleanData(datePath)


    def filterDateStock(self,date,freq):
        datePath = self.data_dir + '/' + date+'/'+freq
        if not os.path.exists(datePath):
            os.makedirs(datePath)
        else:
            self.cleanDateData(date,freq)

        stocks = self.tsds.findAllStocks()
        count = 0
        for i in stocks:
            count = count + 1
            print('count:', count, 'code:', i)
            try:
                df = self.tsds.getStockInfoFreq(i, self.tsds.getStartByEdate(date,2000), self.tsds.getStartByEdate(date,1),freq)
                #buy_sell(i, date, freq,df)
                codeDatePath = datePath+"/" + i + ".csv"
                print('codeDatePath:',codeDatePath)
                df.to_csv(codeDatePath)
            except Exception as e:
                print(e)
                print('process code: ', i, ' eccor an error.')
                continue

    def filterDateStock2(self, date, task,stocks):
        count = task.doneCount
        alerdayDoneCout = task.doneCount
        currentFreq = task.freq
        for i in range(alerdayDoneCout,len(stocks)):
            stock = stocks[i]
            count = count + 1
            print('count:', count, 'code:', stock)
            try:
                df = self.tsds.getStockInfoFreq(stock, self.tsds.getStartByEdate(date, 300),
                                                date, currentFreq)
                buy_sell(stock, date, currentFreq,df)
                print('updateing task....')
                updateTask(task.id,currentFreq,date,i)
            except Exception as e:
                print(e)
                print('process code: ', stock, ' eccor an error.')
                continue



    def getWorkDaysByRange(self,year,month):
        daysArr = []
        cal = calendar.Calendar()
        for week in cal.monthdayscalendar(year, month):
            for i, day in enumerate(week):
                # not this month's day or a weekend
                if day == 0 or i >= 5:
                    continue
                dayStr = str(year)+'-'
                if month < 10:
                    dayStr = dayStr + '0'+str(month)+'-'
                else:
                    dayStr = dayStr + str(month)+'-'
                if day < 10:
                    dayStr = dayStr + '0' + str(day)
                else:
                    dayStr = dayStr  + str(day)
                #print(dayStr)
                daysArr.append(dayStr)
        return daysArr

if __name__ == '__main__':
    tssf = TSStockFilter()
    tasks = get_tasks()
    stocks = get_stocks()
    #print(stocks)
    stockArr = []
    for s in stocks:
        stockArr.append(s.code)
        #if len(stockArr) > 10:
        #    break
    #print(stockArr)
    for task in tasks:
        year = task.year
        month = task.month
        daysArr = tssf.getWorkDaysByRange(year, month)
        date = task.date
        #print(daysArr.index(date))
        dateIndex = 0
        if date in daysArr:
            dateIndex = daysArr.index(date)
        for i in range(dateIndex,len(daysArr)):
            #print(daysArr[i])
            #当前日期处理完，处理下个日期按0算
            if i != dateIndex:
                task.doneCount = 0

            #超过4400支股票就认为处理完成
            if task.doneCount > 4400:
                task.doneCount = 0
                continue
            tssf.filterDateStock2(daysArr[i],task,stockArr)
