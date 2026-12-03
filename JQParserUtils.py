import re
import os
import pandas as pd
#import talib as ta
from datetime import date
from datetime import  datetime,timedelta
import jqdatasdk as jq
import  numpy as np

from db.basic.JQDayRecordModel import  *

class ParserUtils:


    def __init__(self,path):
        self.path = path
        jq.auth('18811797388', 'YU8162516yu')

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
                    f1 = re.search('security=\d{6}.{5}', s)
                    f2 = re.search('mode=OrderValue',s)
                    f3 = re.search('mode=OrderTargetAmount',s)
                    if f1:
                        c1 = f1.group(0)
                        # print(f1.group(0))
                        c2 = re.search('\d{6}',c1).group(0)
                        if f2:
                            buycodeArr.append(c2)
                        if f3:
                            sellcodeArr.append(c2)
        print('buycodeArr',buycodeArr)
        print('sellcodeArr',sellcodeArr)
        return buycodeArr,sellcodeArr

    def parser(self):
        buyInfo = []
        sellInfo = []
        files = os.listdir(self.path)
        #for i in range(2, len(files) - 1):
        for i in range(0,len(files)):
            name = files[i]
            print(name)
            if name!='new_whole_1.txt':
                continue
            date = name.split(".")[0]
            buycodeArr,sellcodeArr = self.getTradeStock(files[i])
            for b in buycodeArr:
                buyInfo.append(date+':'+b)
            for s in sellcodeArr:
                sellInfo.append(date+':'+s)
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

    def sigmoid(self, z):
        return 1 / (1 + np.exp(-z))






if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    pu = ParserUtils('E:/my_dev/mychanlun/clfree/cl_log/')
    #pu.getStockCode()
    buyInfo,sellInfo = pu.parser()
    for bi in buyInfo:
        code = bi.split(':')[1]
        date = bi.split(':')[0]
        create_day_record(code,date,'buy','buy')

    for si in sellInfo:
        code = si.split(':')[1]
        date = si.split(':')[0]
        create_day_record(code, date, 'sell', 'sell')
