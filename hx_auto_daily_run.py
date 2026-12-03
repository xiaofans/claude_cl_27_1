from multiprocessing import Pool

from ts_hx_finder import *
import random
from multiprocessing import Pool

from ts_data_source import TSDataSource
from ts_hx_finder import *


def tickAutoRun():
    tsds = TSDataSource()
    date = tsds.getCurrentDate2()
    tickRun(date,4)


def tickRun(date,processNum):
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    split_list = np.array_split(stocks, processNum)
    p = Pool(processNum)
    print('split_list:', split_list)
    for s in split_list:
        p.apply_async(t1, args=(s,date,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def t1(x,date):
    tsds = TSDataSource()
    date_for_db = tsds.formatDateDB(date)
    print('date:',date,'formtDateDB:',date_for_db)
    for i in x:
        try:
            if str(i).startswith('300'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue
            # name = str(tsds.getStockName(i))
            # if 'ST' in name:
            #    print('------------------------ST not process:', i)
            #    continue

            # print('processing:', i, 'freq:', '******************************************************************1min')
            # df1min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
            #                               '1min')
            # buy_sell(i, date_for_db, df1min, '1min')


            print('processing:', i, 'freq:', '******************************************************************5min')
            df5min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
                                            '5min')
            # print(df15min)
            buy_sell(i, date_for_db, df5min, '5min')

            print('processing:', i, 'freq:', '******************************************************************15min')
            df15min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250), date,
                                            '15min')
            # print(df15min)
            buy_sell(i, date_for_db, df15min, '15min')

            # print('processing:', i, 'freq:', '*******************************************************************30min')
            # df30min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250 * 2), date,
            #                                 '30min')
            # buy_sell(i, date_for_db, df30min, '30min')
            #
            # print('processing:', i, 'freq:', '*******************************************************************60min')
            # df60min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250 * 2 * 2), date,
            #
            #                                 '60min')
            # buy_sell(i, date_for_db, df60min, '60min')

            # print('processing:', i, 'freq:', '***********************************************************************120min')
            # df120min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2*2), self.tsds.getPreDate(),
            #                                      '120min')
            # buy_sell(i, self.tsds.getCurrentDate(), df120min)

            # print('processing:', i, 'freq:',
            #      '******************************************************************************D')
            # df1d = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250 * 2 * 2 * 2 * 2), date,
            #                             'D')
            # buy_sell(i, date_for_db, df1d, 'D')
            #
            # print('processing:', i, 'freq:',
            #       '******************************************************************************WEEK')
            # dfWeek = tsds.getWeekStockInfo(i, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2 * 2 * 2), date)
            # buy_sell(i, date_for_db, dfWeek, 'WEEK')

        except Exception as e:
            print('error:',e)

if __name__ == '__main__':

    tickAutoRun()




