import jqdatasdk as jq
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import random
import sys

class GetStockData:

    def __init__(self):
        jq.auth('18811797388', 'YU8162516yu')

    def get_stock_data(self,i,index):
        print(i)
        # df = jq.get_bars(security=i, count=12 * 8 * 90, unit='5m', fields=['date', 'open', 'high', 'low', 'close'],
        #                include_now=False, end_dt=None, fq_ref_date=None, df=True)
        df = jq.get_price(i, end_date='2021-05-28', frequency='60m', fq='pre', count=4*8*60)
        df = df.reset_index(drop=False)
        # print(df)
        df = df.rename(columns={"index": "datetimeOri"})
        print(df)
        df.to_csv("testdata/" + str(index) + "_" + str(i) + ".csv")

    def get_patch_stock_data(self,indexstr):
        stocks = jq.get_index_stocks(indexstr)
        random.shuffle(stocks)
        count = 0
        for i in stocks:
            self.get_stock_data(i,count)
            count = count+1
            if count == 500:
                break

    def getMyStocksPool(self):
        #p = ['688289','300010','000536','002385','000027','000933','002092','002176','601919','002172','603501','000612','601899']
        p = ['002847']
        pn = jq.normalize_code(p)
        count = 0
        for x in pn:
            self.get_stock_data(x,count)
            count = count + 1

    def cleanData(self):
        path = 'E:/my_dev/mychanlun/clfree/testdata/'
        ls = os.listdir(path)
        for i in ls:
            c_path = os.path.join(path, i)
            if os.path.isdir(c_path):
                self.cleanData(c_path)
            else:
                os.remove(c_path)


if __name__ == "__main__":
    #print(os.path.abspath('.'))
    gsd = GetStockData()
    #gsd.cleanData()
    gsd.getMyStocksPool()
    #gsd.get_stock_data('002158.XSHE',23)
    #gsd.get_stock_data('601919.XSHG', 24)
    #gsd.get_stock_data('000027.XSHE', 487)
    #gsd.get_stock_data('600031.XSHG', 26)
    #gsd.get_patch_stock_data('000852.XSHG')