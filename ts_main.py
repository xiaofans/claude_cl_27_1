import tushare as ts
from ts_trading_s import TSTradingS
from ts_data_source import TSDataSource
from ts_hx_finder import *
from db.basic.DayRecordModel import get_day_record
import random
from multiprocessing import  Process,Pool
import  numpy as np



# https://stackoverflow.com/questions/46909373/how-to-find-the-exact-intersection-of-a-curve-as-np-array-with-y-0
class TSMain:
    def __init__(self):
        self.tsds = TSDataSource()
        self.trades = TSTradingS()

    def tickRun(self):
        stocks = self.tsds.findAllStocks()
        split_list = np.array_split(stocks,5)
        p = Pool(5)
        print('split_list:',split_list)
        process_list = []
        for s in split_list:
            p.apply_async(self.mainRunFreq2,args=(s,))
            #p = Process(target=self.mainRunFreq2, args=(s,))
            #p.start()
            #p.join()
        print('Waiting for all subprocesses done...')
        p.close()
        p.join()
        print('All subprocesses done.')


    def mainRunFreq2(self, stocks):
        print('mainRunFreq2............')
        for s in stocks:
            print('stock:',s)


    def mainRunFreq(self):
        stocks = self.tsds.findAllStocks()
        print('stocks', stocks)
        random.shuffle(stocks)
        count = 0
        for i in stocks:
            count = count + 1
            print('count:', count, 'code:', i)
            try:
                canBuy, supportPrice = self.trades.stockCanBuy(i, self.tsds.getCurrentDate())
                if canBuy:
                    print('processing:', i, 'freq:', '******************************************************************15min')
                    df15min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250), self.tsds.getCurrentDate(),
                                                         '15min')
                    #print(df15min)
                    buy_sell(i, self.tsds.getCurrentDate(), df15min,'15min')

                    print('processing:', i, 'freq:', '*******************************************************************30min')
                    df30min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2), self.tsds.getCurrentDate(),
                                                         '30min')
                    buy_sell(i, self.tsds.getCurrentDate(), df30min,'30min')

                    print('processing:', i, 'freq:', '*******************************************************************60min')
                    df60min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2), self.tsds.getCurrentDate(),
                                                         '60min')
                    buy_sell(i, self.tsds.getCurrentDate(), df60min,'60min')

                    #print('processing:', i, 'freq:', '***********************************************************************120min')
                    #df120min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2*2), self.tsds.getPreDate(),
                    #                                      '120min')
                    #buy_sell(i, self.tsds.getCurrentDate(), df120min)

                    print('processing:', i, 'freq:', '******************************************************************************D')
                    df1d = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2*2*2), self.tsds.getCurrentDate(),
                                                      'D')
                    buy_sell(i, self.tsds.getCurrentDate(), df1d,'D')


            except Exception as e:
                print(e)
                print('process code: ', i, ' eccor an error.')
                continue

    def mainRunFreqDate(self,date):
        stocks = self.tsds.findAllStocks()
        random.shuffle(stocks)
        count = 0
        for i in stocks:
            count = count + 1
            print('count:', count, 'code:', i)
            try:
                canBuy, supportPrice = self.trades.stockCanBuy(i, date)
                if canBuy:
                    print('processing:', i, 'freq:',
                          '******************************************************************15min')
                    df15min = self.tsds.getStockInfoFreq(i, self.tsds.getStartByEdate(date,250), date,
                                                         '15min')
                    print(df15min)
                    buy_sell(i, date, df15min)

                    print('processing:', i, 'freq:',
                          '*******************************************************************30min')
                    df30min = self.tsds.getStockInfoFreq(i, self.tsds.getStartByEdate(date,250 * 2),
                                                         self.tsds.getCurrentDate(),
                                                         '30min')
                    buy_sell(i, date, df30min)

                    print('processing:', i, 'freq:',
                          '*******************************************************************60min')
                    df60min = self.tsds.getStockInfoFreq(i, self.tsds.getStartByEdate(date,250 * 2 * 2),
                                                         self.tsds.getCurrentDate(),
                                                         '60min')
                    buy_sell(i, date, df60min)

                    # print('processing:', i, 'freq:', '***********************************************************************120min')
                    # df120min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2*2), self.tsds.getPreDate(),
                    #                                      '120min')
                    # buy_sell(i, self.tsds.getCurrentDate(), df120min)

                    print('processing:', i, 'freq:',
                          '******************************************************************************D')
                    df1d = self.tsds.getStockInfoFreq(i, self.tsds.getStartByEdate(date,250 * 2 * 2 * 2),
                                                      self.tsds.getCurrentDate(),
                                                      'D')
                    buy_sell(i, date, df1d)


            except Exception as e:
                print(e)
                print('process code: ', i, ' eccor an error.')
                continue


if __name__ == '__main__':
    tsmain = TSMain()
    tsmain.mainRunFreqDate('2021-01-04')
