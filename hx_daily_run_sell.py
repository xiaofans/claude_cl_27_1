from hx_auto_2 import  t1_sell_loop


from ts_data_source import TSDataSource
from ESTraderMasterSina4 import ESTraderMasterSina4

import random
import numpy as np

from multiprocessing import Pool

def process_hold_stock_sell_loop_multi_process(date):
    est = ESTraderMasterSina4(False)
    currentStocks = []
    try:
        currentStocks = est.getCurrenHoldStocks()
    except Exception as e:
        try:
            currentStocks = est.getCurrenHoldStocks()
        except Exception as e1:
            currentStocks = est.getCurrenHoldStocks()
    codeArr = []
    for c in currentStocks:
        codeArr.append(c['code'])
    tsds = TSDataSource()
    random.shuffle(codeArr)
    split_list = np.array_split(codeArr, len(codeArr))
    p = Pool(len(codeArr))
    print('split_list:', split_list)
    for s in split_list:
        p.apply_async(t1_sell_loop, args=(s, str(date),))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def process_hold_stock_sell_loop(date):
    est = ESTraderMasterSina4(False)
    try:
        currentStocks = est.getCurrenHoldStocks()
    except Exception as e:
        try:
            currentStocks = est.getCurrenHoldStocks()
        except Exception as e1:
            currentStocks = est.getCurrenHoldStocks()

    codeArr = []
    for c in currentStocks:
        codeArr.append(c['code'])
    t1_sell_loop(codeArr, str(date))

if __name__ == '__main__':
    tsds = TSDataSource()
    #date = tsds.getCurrentDate2()
    date='20220507'
    #process_hold_stock_sell_loop(date)
    process_hold_stock_sell_loop_multi_process(date)


