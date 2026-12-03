import jqdatasdk as jq
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import random

#https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
#https://mrjbq7.github.io/ta-lib/func_groups/momentum_indicators.html

#https://stackoverflow.com/questions/29904189/programmatically-detect-convergence-and-divergence-of-two-lines

import talib as ta
import similaritymeasures

class DailyStockAnalysis:
    def __init__(self):
        jq.auth('18811797388', 'YU8162516yu')

    def get_stock_data(self,i,index):
        df = jq.get_price(i, end_date='2021-10-15', frequency='1d', fq='pre', count=2)
        #print(df)
        p1 = df['close'][0]
        p2 = df['close'][1]
        dailyReturn = round((p2 / p1 - 1) * 100,2)
        info  = jq.get_security_info(i)
        hangye = jq.get_industry(i)
        name = info.display_name

        print(i,'-',name, 'daily return:',dailyReturn,"%")
        #print('行业:',hangye['sw_l1']['industry_name'])
        return dailyReturn,name


    def get_stock_dataMACD(self,i,index):
        df = jq.get_price(i, end_date='2021-10-15', frequency='1d', fq='pre', count=250)
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        diff = macd[-1]
        dea  = macdsignal[-1]
        macd = macdhist[-1]
        print('diff:',diff,'dea:',dea,'macd:',macdhist[-1])
        #print('dif:',macd[-1])
        #print('dea:',macdsignal[-1])
        #print('macd:',macdhist[-1])
        diffp = diff >=0
        if diffp:
           # print('--------------------------------------------------:',i)
          print(i,'  diff>0')
        return diffp

    #上升
    def isArrUpper(self,arr):
        isUpper = arr[-1] < arr[-1]
        return isUpper

    def getCallAuction(self,i):
        df = jq.get_call_auction(i,'2021-06-03','2021-06-04')
        print(df)


    def sellAnalysis(self):
        #缩量
        p = ['002340','603486','603177','600238']
        #p = ['300363','002810','300725','000995','002466']
        pn = jq.normalize_code(p)
        for s in pn:
            df = jq.get_price(s, end_date='2021-06-02', frequency='1d', fq='pre', count=3)
            print(df)
            open = df['open'][1]
            preClose = df['high'][0]
            openPercent = round((open / preClose), 4)
            print('preClose:',preClose,'open:',open,'openPercent:',openPercent)
            #self.get_stock_dataMACD(s,0)


    def getMyStocksPool(self,p):
        if not p:
            print('p is none')
            return
        # p = ['000002','002271','600104','601238',
        #         '000063','002311' , '600111',  '601600',
        #         '000066'  ,'002558' , '600177',  '601696',
        #         "000069" , "002602" , "600233" , "601727",
        #         "000157" , "002821" , "600276"  ,"601766",
        #         "000425" , "002939" , "600362"  ,"601800",
        #         "000596" , "002958" , "600584"  ,"601816",
        #         "000725" , "300408" , "600588"  ,"601818",
        #          "000876" , "300433" , "600660"  ,"601899",
        #         "000977" , "300601" , "600690"  ,"601939",
        #         "001979" , "300676" , "600900"  ,"601998",
        #         "002044" , "600009" , "600926"  ,"603087",
        #         "002050" , "600025" , "601088"  ,"603195",
        #         "002157" , "600029" , "601155"  ,"603392",
        #         "002202" , "600048" , "601216"  ,"603993",
        #         "002236" , "600066" , "601225"]
        #p = ['002094', '603618', '300715', '002850', '600405', '002559', '002703', '000788', '603755', '002690', '688568', '002043', '000962', '600479', '002284', '300543', '600552', '002030', '000821', '603919', '300151', '600222', '300121', '603893', '000948', '600507', '600549', '600171', '688558', '002129', '002875', '000528', '000049', '002832', '603444', '603010', '688298', '002245', '002805', '002585', '601636', '600798', '300737', '603008', '688389', '300518', '600111', '300755', '600827', '002932', '603260', '002271', '000822', '002390', '300763', '002340']
        #p = ['000833', '002068', '300673', '002538', '002221', '601011', '600965', '600985', '600256', '603916', '600740', '603223', '002306', '002601', '600348', '300592', '002290', '601225', '601101', '600236', '000069', '688299', '000983', '600188', '600215', '603378', '000713', '603538', '688357', '000698', '601699', '002088', '002274', '601015', '002762']
        #p = [ "300601","002475","000858","603156","601857","601066","300287","002906","603520","600420","300130","300785","300054","300352" ,"688019","300079","002792" ]
        #p =  ['000697', '000069', '601618', '601808', '601162', '601881', '002607', '601607', '600926', '002271', '600588', '600570', '002938', '002120', '300033', '000001', '000333', '600600', '601600', '603392', '601288', '601601', '600351', '603081', '600395', '603579', '600783', '300788', '002852', '002145', '002126']
        #p =  ['000157', '600297', '000656', '600340', '600887', '600989', '000601', '002224', '000918', '600986', '603301', '300441', '300702', '002537', '603557']
        pn = jq.normalize_code(p)
        count = 0
        zhangCount = 0
        jiangCount = 0

        stock_dict = {}
        totalR = 0
        for x in pn:
            dailyReturn,name = self.get_stock_data(x,count)
            totalR = totalR + dailyReturn
            stock_dict[x] = dailyReturn
            #stock_dict['n'] = name
            diffp = self.get_stock_dataMACD(x,count)
            if dailyReturn >=0:
                zhangCount += 1
            else:
                jiangCount += 1
            count = count + 1

        print('上涨:',zhangCount," 下降:",jiangCount,"收益和:",totalR)
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        print(sort_lists)



    def stockCanBuy(self,code,date):
        marr = []
        diffarr = []
        deaarr = []
        moneyarr = []
        df = jq.get_price(code, end_date=date, frequency='1d', fq='pre', count=250)
        macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        m1 = pd.Series(macdhist).sort_index(ascending=False)
        lastIndex = -1
        lastMacdValue = macdhist[lastIndex]
        while lastMacdValue == 0:
            lastIndex = lastIndex - 1
            lastMacdValue = macdhist[lastIndex]
        if lastMacdValue < 0:
            for x, v in m1.iteritems():
                print('x',x)
                money = pd.Series(df['money'])[x]
                print('money：',money)
                macdr = round(v * 2, 2)
                if macdr > 0:
                    break
                marr.append(macdr)
                moneyarr.append(money)
                diffarr.append(macd[x])
                deaarr.append(macdhist[x])
        elif lastMacdValue > 0:
            for x, v in m1.iteritems():
                print('x', x)
                money = pd.Series(df['money'])[x]
                print('money：', money)
                macdr = round(v * 2, 2)
                if macdr < 0:
                    break
                marr.append(macdr)
                moneyarr.append(money)
                diffarr.append(macd[x])
                deaarr.append(macdhist[x])
        if len(marr) < 3:
            return False

        pdArr = pd.Series(marr)
        dfArr = pd.Series(diffarr)
        deArr = pd.Series(deaarr)
        print('macd:',pdArr.skew(),'diff:',dfArr.skew(),'dea:',deArr.skew())
        return pdArr.skew() > 0.2

    def sigmoid(self,z):
        return 1 / (1 + np.exp(-z))

    #弗雷谢距离
    #https://zh.wikipedia.org/zh-tw/%E6%98%8E%E6%B0%8F%E8%B7%9D%E7%A6%BB
    def lastMacd(self,code,date):
        marr = []
        diffarr = []
        deaarr = []
        df = jq.get_price(code, end_date=date, frequency='1d', fq='pre', count=250)
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        m1 = macdhist.sort_index(ascending=False)
        m2 = macd.sort_index(ascending=False)
        m3 = macdsignal.sort_index(ascending=False)
        lastIndex = -1;
        lastMacdValue = macdhist[lastIndex]
        while lastMacdValue == 0 :
            lastIndex = lastIndex -1
            lastMacdValue = macdhist[lastIndex]
        if lastMacdValue <0:
            for x, v in m1.items():
                macdr = round(v*2,2);
                if macdr >0:
                    break
                marr.append(macdr)

        elif lastMacdValue >0:
            for x, v in m1.items():
                macdr = round(v*2,2);
                if macdr <0:
                    break
                marr.append(macdr)
        pdArr = pd.Series(marr)
        #print(pdArr.skew())
        #return pdArr.skew() > 0.2
        print('梯度:',np.gradient(marr))
        return pdArr
if __name__ == "__main__":


    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    dsa = DailyStockAnalysis()
    # p = ['000425']
    # edate = '2021-06-16'
    # pc = jq.normalize_code(p)
    # df = jq.get_price(pc[0], end_date=edate, frequency='1d', fq='pre', count=250)
    # print(df)
    #macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)

    #dsa.stockCanBuy(pc[0],edate)
    #print('recentarr:',arr)
    #pdArr = pd.Series(arr)
    #print('skew',pdArr.skew())
    #print('kurt',pdArr.kurt())

    #print('money skew',df['money'].skew())
    



    #dict1 ={'buy1': [u'600460.XSHG', '000718.XSHE', u'600085.XSHG', u'688029.XSHG', '600704.XSHG', '002138.XSHE', u'002010.XSHE', u'600582.XSHG', u'000625.XSHE', u'603885.XSHG', u'601886.XSHG', u'000062.XSHE', u'600060.XSHG', '002614.XSHE', u'601238.XSHG', u'603956.XSHG', u'688268.XSHG', '601866.XSHG', u'001696.XSHE', u'601857.XSHG', u'002222.XSHE', u'600297.XSHG']}
    #dict1 = {'buy1': ['000858.SZ', '002069.SZ', '002294.SZ', '600267.SH', '600359.SH'], 'buy2': ['000150.SZ', '002174.SZ', '002232.SZ', '002250.SZ', '300015.SZ', '300220.SZ', '300496.SZ', '600070.SH'], 'buy3': ['000806.SZ', '600173.SH'], 'buy23': [], 'sell1': [], 'sell2': ['000669.SZ', '600176.SH'], 'sell3': [], 'sell23': []}








    #dict1 = {'buy1': ['605009.SH', '605198.SH', '000921.SZ', '002027.SZ', '002757.SZ', '603005.SH', '000969.SZ', '002506.SZ', '002430.SZ', '600893.SH', '603912.SH', '600749.SH', '600749.SH', '000524.SZ', '002413.SZ', '603877.SH', '600675.SH'], 'buy2': ['002454.SZ', '002454.SZ', '000888.SZ', '000888.SZ', '002116.SZ', '002116.SZ', '605118.SH', '605118.SH', '600197.SH', '000042.SZ', '600855.SH', '603587.SH', '002524.SZ', '002524.SZ', '002287.SZ', '002905.SZ', '600530.SH', '603877.SH', '603876.SH', '603876.SH', '603826.SH', '002959.SZ'], 'buy3': ['603063.SH', '002646.SZ', '000911.SZ', '600197.SH', '002013.SZ'], 'buy23': ['002038.SZ']}
    dict1 = {'buy1':  ['603063.SH', '000911.SZ', '000888.SZ', '600197.SH', '002027.SZ', '000524.SZ', '600530.SH', '605118.SH', '002454.SZ', '002038.SZ']}





    print('---------------------buy1------------------')
    dsa.getMyStocksPool(dict1['buy1'])
    print('---------------------buy2------------------')
    dsa.getMyStocksPool(dict1['buy2'])
    print('---------------------buy23------------------')
    dsa.getMyStocksPool(dict1['buy23'])
    print('---------------------buy3------------------')
    dsa.getMyStocksPool(dict1['buy3'])
    #dsa.getMyStocksPool()
    #dsa.getCallAuction('601015.XSHG')