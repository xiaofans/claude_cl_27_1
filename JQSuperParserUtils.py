import os
import os
import re
# import talib as ta
from datetime import datetime, timedelta

# Visualize result
import pandas as pd

from db.basic.JQDayRecordModel import *
from py_ts5 import w_cl_zs_fx_with_ccount
from py_ts5 import w_cl_zs_fx
from db.basic.ZBSPointL2DayRecordModel import add_zbs_point_l2_stock
from db.basic.ZBSPointL2DayRecordModel import delete_stock_zbs_l2_point
from db.basic.ZBSPointL2DayRecordModel import get_stock_zbs_point_l2_day_list
from ts_data_source import TSDataSource



class ParserUtils:


    def __init__(self,path):
        self.path = path
        # jq.auth('18811797388', 'YU8162516yu')

    def getStockCode(self):
        print('start..')
        codeArr = []
        with open(self.path,'r',encoding='utf-8') as f:
            line = f.readline()
            while line:
                line = f.readline()
                #print(line)
                #print(data)
                pattern = re.compile('\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - INFO  - \d{6}.+',flags=re.M)
                m = pattern.match(line)
                if m:
                    s = m.group()
                    f1 = re.search('\d{6}',s)
                    if f1:
                        c1 = f1.group(0)
                        #print(f1.group(0))
                        codeArr.append(c1)
        print(codeArr)
        return codeArr

    def getTradeStock(self,name):
        print('start..')
        buycodeArr = []
        sellcodeArr = []
        with open(self.path+name, 'r', encoding='utf-8') as f:
            line = f.readline()
            while line:
                line = f.readline()
                # print(line)
                # print(data)
                pattern = re.compile('\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} - INFO  - order StockOrder.+', flags=re.M)
                m = pattern.match(line)
                if m:
                    s = m.group()
                    d1 = re.search("(\d{4}-\d{1,2}-\d{1,2})",s)
                    date = ''
                    if d1:
                        date = d1.group(0)
                        #print('date',date)
                    f1 = re.search('security=\d{6}.{5}', s)
                    f2 = re.search('mode=OrderValue',s)
                    f3 = re.search('mode=OrderTargetAmount',s)
                    if f1:
                        c1 = f1.group(0)
                        # print(f1.group(0))
                        print('c1:',c1)
                        c2 = re.search('\d{6}.+',c1).group(0)
                        print('c2:',c2)
                        if f2:
                            buycodeArr.append(date+':'+c2)
                        if f3:
                            sellcodeArr.append(date+':'+c2)
        print('buycodeArr',buycodeArr)
        print('sellcodeArr',sellcodeArr)
        return buycodeArr,sellcodeArr

    def parser(self):
        buyInfo = []
        sellInfo = []
        files = os.listdir(self.path)
        for i in range(0,len(files)):
            name = files[i]
            print(name)
            if name != 'new_whole_1.txt':
                continue
            buycodeArr,sellcodeArr = self.getTradeStock(files[i])
            for b in buycodeArr:
                buyInfo.append(b)
            for s in sellcodeArr:
                sellInfo.append(s)
        print(buyInfo)
        print(sellInfo)
        return buyInfo,sellInfo




    def getPreWorkDay(self,date):
        today = datetime.strptime(date,'%Y-%m-%d')
        offset = max(1, (today.weekday() + 6) % 7 - 3)
        timedelta1 = timedelta(offset)
        most_recent = today - timedelta1
        preDate =most_recent.strftime('%Y-%m-%d')
        #print('date:',date,'preDate:',preDate)
        return  preDate

    def filter_standard_buy123(self,date):
        tsds = TSDataSource()
        cr = get_day_record(date)
        for c in cr:
            stock_1 = c.code.split('.')[0]
            stock_2 = c.code.split('.')[1]
            if stock_2 == 'XSHG':
                stock = stock_1 + '.SH'
            elif stock_2 == 'XSHE':
                stock = stock_1 + '.SZ'
            else:
                stock = stock_1 +'.BJ'
            print(stock)
            code = stock
            if c.type == 'buy':
                next_date = tsds.getNextTradeDate(tsds.formatDateTS(date))
                print('next_date:',next_date)
                buy_list = w_cl_zs_fx(code=stock,date=date,freq='1min')
                if len(buy_list) >= 0:
                    print(
                        '########################################################################################################')
                    con1 = False
                    buyType = ''
                    for bl in buy_list:
                        buyType = bl['subType']
                        if buyType == 'seg_buy':
                            continue
                        con1 = buyType == 'buy2' or buyType == 'buy3' or buyType == 'buy1'
                        if con1:
                            delete_stock_zbs_l2_point(code=code, date=date, buy_type=buyType)
                            add_zbs_point_l2_stock(code=code, date=date, buy_type=buyType)

    def filter_standard_sell123(self, date):
        tsds = TSDataSource()
        cr = get_day_record(date)
        for c in cr:
            stock_1 = c.code.split('.')[0]
            stock_2 = c.code.split('.')[1]
            if stock_2 == 'XSHG':
                stock = stock_1 + '.SH'
            elif stock_2 == 'XSHE':
                stock = stock_1 + '.SZ'
            else:
                stock = stock_1 + '.BJ'
            print(stock)
            code = stock
            if c.type == 'sell':
                next_date = tsds.getNextTradeDate(tsds.formatDateTS(date))
                print('next_date:', next_date)
                buy_list = w_cl_zs_fx(code=stock, date=date, freq='1min')
                if len(buy_list) >= 0:
                    print(
                        '########################################################################################################')
                    con1 = False
                    buyType = ''
                    for bl in buy_list:
                        buyType = bl['subType']
                        if buyType == 'seg_sell':
                            continue
                        con1 = buyType == 'sell2' or buyType == 'sell3' or buyType == 'sell1'
                        if con1:
                            delete_stock_zbs_l2_point(code=code, date=date, buy_type=buyType)
                            add_zbs_point_l2_stock(code=code, date=date, buy_type=buyType)

    def filter_dates(self):
        tsds = TSDataSource()
        dateArr = tsds.getTradeDate('20230101','20230922')
        for date in dateArr:
            print('processing date"',date)
            date_db = tsds.formatDateDB(date)
            self.filter_standard_buy123(date_db)
            self.filter_standard_sell123(date_db)


if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    pu = ParserUtils('E:/my_dev/mychanlun/clfree/cl_log/')
    pu.filter_dates()
    # buyInfo,sellInfo = pu.parser()
    # for bi in buyInfo:
    #     code = bi.split(':')[1]
    #     date = bi.split(':')[0]
    #     create_day_record(code, date, 'buy', 'buy')
    #
    # for si in sellInfo:
    #     code = si.split(':')[1]
    #     date = si.split(':')[0]
    #     create_day_record(code, date, 'sell', 'sell')


