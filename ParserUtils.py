import re
import os
import pandas as pd
import talib as ta
from datetime import date
from datetime import  datetime,timedelta
import jqdatasdk as jq
import  numpy as np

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
        for i in range(1,len(files)-1):
            name = files[i]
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


    def stockCanBuy(self, code, date):
        marr = []
        diffarr = []
        deaarr = []
        df = jq.get_price(code, end_date=date, frequency='1d', fq='pre', count=250)
        #print('code:',code)
        #print('df:',df)
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        m1 = macdhist.sort_index(ascending=False)
        lastIndex = -1
        lastMacdValue = macdhist[lastIndex]
        while lastMacdValue == 0:
            lastIndex = lastIndex - 1
            lastMacdValue = macdhist[lastIndex]
        if lastMacdValue < 0:
            for x, v in m1.items():
                macdr = round(v * 2, 2)
                if macdr > 0:
                    break
                marr.append(macdr)
        elif lastMacdValue > 0:
            for x, v in m1.items():
                macdr = round(v * 2, 2)
                if macdr < 0:
                    break
                marr.append(macdr)
        pdArr = pd.Series(marr)
        # print(pdArr.skew())
        # return pdArr.skew() > 0.2
        #print('pdArr:',pdArr)
        macdO = round(macdhist[-1]*2,4)
        macdS = self.sigmoid(macdO)
        diffO = round(macd[-1],4)
        diffS = self.sigmoid(diffO)
        deaO = round(macdsignal[-1],4)
        deaS = self.sigmoid(deaO)
        #print('macdO:', macdO,'macdS:',macdS,'diffO:', diffO,'diffS:',diffS,'deaO:', deaO,'deaS:',deaS)
        #print('code:',code,'date:',date,'pdArr',marr,'skew ori:', pdArr.skew())
        #if pdArr.skew() is not None:
        #print('skew s:',np.tanh(macdO))
        #print('',pdArr)
        #print('kurt:',pdArr.kurt())
        #print(df)
        #价格
        p1 = df['close'][-1]
        p2 = df['close'][-2]
        pzhang = round(p1/p2 - 1,2)
       # print('涨幅',round(pzhang*100,2),'%')
        #成交量
        v1 = df['volume'][-1]
        v2 = df['volume'][-2]
        vzhang = round(v1/v2 - 1,2)
       # print('成交量', round(vzhang * 100, 2), '%')

        #diff 变化率
        d1 = macd[-1]
        d2 = macd[-2]
        d3 = macd[-3]
        dzhangPre = d2 - d3
        dzhang = d1 - d2

       # print('code:',code,'date:',date,'diff 变化:',dzhang/dzhangPre)

        dydx = np.diff(macd)
        print('dydx:',abs(dydx[-1]/dydx[-2]))
        return pdArr



if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    pu = ParserUtils('E:/my_dev/mychanlun/clfree/cl_log/')
    buyInfo,sellInfo = pu.parser()
    for bi in buyInfo:
        code = bi.split(':')[1]
        date = bi.split(':')[0]
        codeN = jq.normalize_code([code])[0]
        pu.stockCanBuy(codeN,pu.getPreWorkDay(date))
        #pu.getPreWorkDay(date)
    #pu.getTradeStock()