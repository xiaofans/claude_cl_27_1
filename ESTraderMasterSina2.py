import json
import time
from datetime import datetime

import jqdatasdk as jq
import numpy as np
import pandas as pd
import requests
import talib as ta
from jqdatasdk import finance, query

from ESRank import ESRank
from db.basic.DailyHoldingMoneyAmountModel import create_day_record as create_daily_money_amount_record
from db.basic.DailyHoldingMoneyAmountModel import delete_daily_money_amount_record as delete_daily_money_amount_record
from db.basic.DailyHoldingStockModel import create_day_record as create_daily_holding_record
from db.basic.DailyHoldingStockModel import get_day_record  as daily_holding_get_record
from db.basic.DailyHoldingStockModel import get_stock_record_info  as get_stock_record_info
from db.basic.DailyOperateLogModel import create_day_record as create_daily_log_record
from db.basic.DailyOperateLogModel import delete_date_log_record as delete_daily_log_record
from db.basic.DailyStockHangYeModel import get_day_record2 as hy_get_day_record3
from db.basic.DayRecordModel import get_sell_stock_by_date as get_sell_stock_by_date
from db.basic.DayRecordModel import get_sorted_day_record as ts_get_sorted_day_record
from db.basic.TradingS_Constant import *
from ts_data_source import TSDataSource
from ts_trading_s import TSTradingS


from db.basic.DayRecordModel import get_sorted_day_record_31
from db.basic.DayRecordModel import get_sorted_day_record_39
from db.basic.DayRecordModel import get_sorted_day_record_ld3

from db.basic.DayRecordModel import get_sorted_day_record_pre_date_ld3_buy3

from db.basic.DayRecordModel import get_sorted_day_record_current_date_td3_buy3

from ESHangYe import  ESHangYe

from db.basic.DayRecordModel import get_sell_code_date

from db.basic.LongHoldingStockRecordModel import create_long_holding_stock_record
from db.basic.LongHoldingStockRecordModel import get_long_holding_stock_list


#from sklearn import preprocessing

#http://hq.sinajs.cn/list=sz000811
#http://qt.gtimg.cn/q=sz000001

#################
#Redis 使用
# https://blog.csdn.net/qq_45093552/article/details/107107496 redis 使用
#https://www.cnblogs.com/weitaming/p/8952660.html   删除缓存
#################

#### 查看全部日志
#https://unix.stackexchange.com/questions/225401/how-to-see-full-log-from-systemctl-status-service/225407
# buy sell hold
#远程代码同步
#https://stackoverflow.com/questions/6373277/synchronizing-a-local-git-repository-with-a-remote-one
class ESTraderMASTERSina2:
    def __init__(self,isRealRun):
        print('init jq')
        jq.auth('18811797388', 'YU8162516yu')
        self.baseUrl = 'http://123.57.84.73:3000/api/'
        self.authToken=""
        self.login()
        self.tadings = TSTradingS()
        self.tsds = TSDataSource()
        self.esrank = ESRank()
        self.eshangye = ESHangYe()
        self.isRealRun = isRealRun
        self.longHoldingStocks = []
        self.get_long_holding_stocks()
        self.preCodeArrPriceDict = {}

    def get_long_holding_stocks(self):
        try:
            stock_list = get_long_holding_stock_list()
            for sl in stock_list:
                if sl.code.lower() not in self.longHoldingStocks:
                    self.longHoldingStocks.append(sl.code.lower())
            print('load long holding:',self.longHoldingStocks)
        except Exception as e:
            print(e)

    def login(self):
        headers = {'auth-token': self.authToken}
        loginApi = self.baseUrl + 'user/login'
        print('loginApi:',loginApi)
        r = requests.post(loginApi,
                          data={'username': 'wild', 'password': '8162516yu'},
                          headers= headers
                          )
        resp = json.loads(r.text)
        self.authToken = resp.get('token')
        print('token:',self.authToken)


    #
    def buy(self,code,buyMoney):
        name = self.getStockName(code)
        price = self.getCurrentPrice(code)
        stockName = name
        stockPrice = round(price*1.005,2)
        amount = (int)(buyMoney / stockPrice)
        n_buy_left = amount % 100
        amount = amount-n_buy_left
        print('buyAmount:',amount,'leftAmount:',n_buy_left,'buyPrice:',stockPrice)
        buyCode = code.split('.')[0]
        headers = {'auth-token': self.authToken}
        buyApi = self.baseUrl + 'trade/buy'
        print('buyApi:', buyApi)
        r = requests.post(buyApi,
                          data={'amount': amount, 'stockCode': buyCode,'price':stockPrice,'stockName':stockName},
                          headers=headers
                          )
        resp = json.loads(r.text)
        print('resp:',resp)
        #self.authToken = resp.get('token')
        #print('token:', self.authToken)


    #resp: {'message': None}
    def sell(self,code,holdAmount):
        #持仓为0的时候 代表已经卖出
        if int(holdAmount) == 0:
            return

        name = self.getStockName(code)
        price = self.getCurrentPrice(code)
        print('currentPrice:',price)
        stockName = name
        stockPrice = round(price * 0.998, 2)
        print('sellPrice:', stockPrice)
        amount = holdAmount
        headers = {'auth-token': self.authToken}
        sellApi = self.baseUrl + 'trade/sale'
        print('sellApi:', sellApi)
        sellCode = code.split('.')[0]
        pData = {'amount': amount, 'stockCode': sellCode, 'price': stockPrice, 'stockName': stockName}
        print('pData:',pData)
        r = requests.post(sellApi,
                          data={'amount': amount, 'stockCode': sellCode, 'price': stockPrice, 'stockName': stockName},
                          headers=headers
                          )
        resp = json.loads(r.text)
        print('resp:',resp)
        #self.authToken = resp.get('token')
        #print('token:', self.authToken)

    def getCurrentDate(self):
        date = datetime.today().strftime('%Y-%m-%d')
        #print('current date:',date)
        return date


    #股票信息
    def getCurrentPrice(self,code):
        currentPrice = self.eshangye.getCurrentPrice(code)
        print('currentPrice:',currentPrice)
        return float(currentPrice)
        #return float(currentPrice)

    # 股票信息
    def getCurrentPirceSinaSource(self,code):
        return self.eshangye.getCurrentPrice(code)


    def getTodayRise(self, code):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=self.tsds.getCurrentDate(), frequency='1d', fq='pre', count=10,
                               panel=False)
        currentPrice = pricedf['close'][-1]
        lastClosePrice = pricedf['close'][-2]
        todayRise = (currentPrice/lastClosePrice - 1) * 100
        return todayRise

    #0932 price
    def getFakeCurrentPrice(self,code,date):
        df = self.tsds.getStockInfoFreqForTest(code, '2021-12-03', '2021-12-04', '1min')
        p0932 = df['open'][2]
        return p0932

    def getLastClosePriceTS(self, code, date):
        df = self.tsds.getStockInfoFreqForTest(code, '2021-12-02', '2021-12-03', '1min')
        p0932 = df['close'].values[-1]
        return p0932

    def getTodayOpenPrice(self,code,date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=1,panel=False)
        currentPrice = pricedf['open'][0]
        print('todayOpenPrice：', currentPrice)
        return currentPrice

    #openRate < -0.5 就跑
    def isStockRuningMode(self,code):
        openRate = self.isStockNormalOpenRate(code,self.getCurrentDate())
        if openRate <= -1:
            return True
        else:
            return False
        # nCode = jq.normalize_code([code.split('.')[0]])[0]
        # pricedf = jq.get_price(nCode, end_date=self.tsds.getCurrentDate(), frequency='1d', fq='pre', count=2,panel=False)
        # currentPrice = pricedf['open'].values[-1]
        # lastLowPrice = pricedf['low'].values[-2]
        # print('open:',currentPrice,'last_low:',lastLowPrice)
        # should_run = currentPrice * 0.998 <= lastLowPrice
        #return should_run

    # 在-1和正1 之间 算正常  避免过高的竞价
    def isStockNormalOpenRate(self, code,date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2,panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        print('open:', openPrice, 'last_close:', lastClosePrice)
        openRate = round((openPrice / lastClosePrice - 1) * 100,2)
        return openRate

    def isStockMasterCon(self,code,date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=12, panel=False)
        #lastOpenPrice = pricedf['open'].values[-2]
        lastClosePrice = pricedf['close'].values[-2]
        llastClosePrice = pricedf['close'].values[-3]
        lastRiseRate = (lastClosePrice / llastClosePrice - 1) * 100
        return lastRiseRate

    def isStocTodayRise(self, code, date):
        riseRate = 0
        cook_code = code.split('.')[1].lower() + code.split('.')[0]
        if cook_code in self.preCodeArrPriceDict.keys():
            infoDict = self.preCodeArrPriceDict[cook_code]
            riseRate = (infoDict['today_current'] / infoDict['last_close'] - 1) * 100
        return riseRate

    def getHYOpenRate(self,code):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        df = jq.get_industry(nCode)
        print(df)
        df=finance.run_query(query(finance.SW1_DAILY_PRICE).filter(finance.SW1_DAILY_PRICE.code=='801120').order_by(finance.SW1_DAILY_PRICE.date.desc()).limit(5))
        print(df)

    def getStockName(self,code):
        return self.tsds.getStockName(code)

    def stockCanBuy(self,code,date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2, panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        lastClosePriceTS = self.getLastClosePriceTS(code,date)
        currentPrice = self.getCurrentPrice(code)
        if self.isRealRun == False:
            currentPrice = self.getFakeCurrentPrice(code,date)
        print('currentPrice:',currentPrice,'open:', openPrice, 'last_close:', lastClosePrice,'lastClosePriceTS:',lastClosePriceTS)
        openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        riseRate = round((currentPrice / lastClosePriceTS - 1) * 100, 2)
        con1 = -0.1 < openRate <= 0.5
        con2 = riseRate >= 1
        if not self.isRealRun:
            con2 = con2
        return con1 and con2


    #当前持有股票数量，金额
    def getCurrenHoldStocks(self):
        headers = {'auth-token': self.authToken}
        stockListApi = self.baseUrl + 'trade/stockList'
        print('stockListApi:',stockListApi)
        r = requests.post(stockListApi,
                          data={'start': '0', 'length': '10'},
                          headers= headers
                          )
        resp = json.loads(r.text)
        print(resp)
        stocks = []
        sList=[]
        try:
            sList = resp['data']
        except Exception as e:
            print('ERROR:',e)
        for s in sList:
            sDict = {}
            sDict['code'] =  s['stockCode']+'.'+s['exchange']
            sDict['amount'] = s['availableVolume']
            sDict['price'] = s['price']
            sDict['costPrice'] = s['costPrice']
            stocks.append(sDict)
        return stocks

    # 当前持有股票数量，金额
    def getAccountInfo(self):
        headers = {'auth-token': self.authToken}
        queryAccountApi = self.baseUrl + 'trade/queryAccount'
        print('queryAccountApi:', queryAccountApi)
        r = requests.post(queryAccountApi,
                          data={},
                          headers=headers
                          )
        resp = json.loads(r.text)
        return resp

    def isMatchedStockMACD(self,code,date):
        df  = self.tsds.getStockInfoFreq(code,self.tsds.getStartByEdate(date,250),date,'D')
        macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        mm = round(macdhist[-1] * 2,2)
        print('code:',code,'MACD:',mm)
        return -0.1 <= mm

    def stock_can_da_ban_39(self, code, date):
        global jq
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2, panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        lastOpenPrice = pricedf['open'].values[-2]
        currentPrice = self.getCurrentPrice(code)
        riseRate = (currentPrice / lastClosePrice - 1) * 100
        lastRiseRate = (lastClosePrice / lastOpenPrice - 1) * 100
        con = riseRate >= 4 and lastRiseRate >= 0
        print('current:', currentPrice, 'open:', openPrice, 'last_close:', lastClosePrice)
        print('code:', code, 'riseRate:', riseRate, 'lastRiseRate:', lastRiseRate)
        return con

    def stock_can_da_ban_39_sina(self, code, date):
        riseRate = 0
        cook_code = code.split('.')[1].lower() + code.split('.')[0]
        if cook_code in self.preCodeArrPriceDict.keys():
            infoDict = self.preCodeArrPriceDict[cook_code]
            riseRate = (infoDict['today_current'] / infoDict['last_close'] - 1) * 100
        global jq
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=12, panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        llastClosePrice = pricedf['close'].values[-3]
        lastOpenPrice = pricedf['open'].values[-2]
        lastRiseRate = (lastClosePrice / llastClosePrice - 1) * 100
        con = riseRate >= 4 and lastRiseRate >= 0
        print('code:',code,'con:riseRate >= 4 and lastRiseRate >= 0','riseRate:',riseRate,'lastRiseRate:',lastRiseRate)
        return con
        # print('open:', openPrice, 'last_close:', lastClosePrice)
        # openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        # return openRate

    def stock_can_da_ban_31_sina(self,code,date):
        cook_code =  code.split('.')[1].lower() + code.split('.')[0]
        riseRate = 0
        if cook_code in self.preCodeArrPriceDict.keys():
            infoDict = self.preCodeArrPriceDict[cook_code]
            riseRate = (infoDict['today_current']/infoDict['last_close'] - 1) * 100
        con = riseRate>=3
        print('code:', code, 'con:riseRate>=3',riseRate)
        return con

    def stock_last_day_is_not_weakness(self,code,date):
        df = self.tsds.getStockInfoFreq(code,self.tsds.getStartByEdate2(date,60),date,'D')
        lastClose = df['close'].values[-1]
        lastLow = df['low'].values[-1]
        return lastLow != lastClose

    def stock_can_da_ban_31(self, code, date):
        global jq
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2, panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        lastOpenPrice = pricedf['open'].values[-2]
        currentPrice = self.getCurrentPrice(code)
        riseRate = (currentPrice / lastClosePrice - 1) * 100
        lastRiseRate = (lastClosePrice / lastOpenPrice - 1) * 100
        con = riseRate >= 3
        print('current:', currentPrice, 'open:', openPrice, 'last_close:', lastClosePrice)
        print('code:', code, 'riseRate:', riseRate, 'lastRiseRate:', lastRiseRate)
        return con
        # print('open:', openPrice, 'last_close:', lastClosePrice)
        # openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        # return openRate
    #{"totalRecords":4,"data":[{"stockCode":"600610","name":"中毅达","exchange":"sh","abbreviation":"zyd","totalVolume":100,"price":12.400,"availableVolume":0,"costPrice":12.390,"profit":0.98,"rate":0.000000},{"stockCode":"601456","name":"国联证券","exchange":"sh","abbreviation":"glzq","totalVolume":0,"price":14.620,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.015983},{"stockCode":"601688","name":"华泰证券","exchange":"sh","abbreviation":"htzq","totalVolume":0,"price":15.810,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.001901},{"stockCode":"300059","name":"东方财富","exchange":"sz","abbreviation":"dfcf","totalVolume":0,"price":30.500,"availableVolume":0,"costPrice":0,"profit":0,"rate":-0.014858}],"extraData":null}
    #{"totalAmount":1301.56,"availableAmount":61.46,"withdrawableAmount":61.46,"frozenAmount":0.00}
    #{'totalAmount': 20028.0, 'availableAmount': 5583.9, 'withdrawableAmount': 5583.9, 'frozenAmount': 0.0}
    def trade_day(self):
        print('---- trading start----')
        logArr = self.trade_day_handle_sell()
        # 休息5s 等成交
        time.sleep(8)

        logArr = self.trade_day_handle_sell()
        # 休息5s 等成交
        time.sleep(8)

        #1 打板31
        totalBuyArr1 = self.buy_strategy_db_31()
        time.sleep(5)
        # 大于3个点的
        #totalBuyArr2 = self.buy_strategy_ld3()
        #time.sleep(5)
        #昨天大于3个点的buy3 排序
        #totalBuyArr3 = self.buy_strategy_ld3_buy3()

        #记录每天日志
        totalBuyArr = []
        for tb in totalBuyArr1:
            totalBuyArr.append(tb)
        #for tb in totalBuyArr2:
        #    totalBuyArr.append(tb)
       # for tb in totalBuyArr3:
        #    totalBuyArr.append(tb)
        self.recording_daily_info(totalBuyArr,self.isRealRun)
        self.recording_daily_logs(logArr,self.isRealRun)
        #self.recording_daily_info(totalBuyArr,True)@@
        print('log arr:',logArr)
        print('---- trading end----')
        return totalBuyArr

    def trade_day_39(self):
        print('---- trading start----')
        totalBuyArr = self.buy_strategy_db_39()
        time.sleep(5)
        self.recording_daily_info(totalBuyArr, self.isRealRun)
        print('---- trading end----')
        return totalBuyArr

    def trade_day_1301(self):
        self.sysoutp('start db_td_buy3_1301')
        print('---- trading start----')
        totalBuyArr = self.buy_strategy_td3_buy3()
        time.sleep(5)
        self.recording_daily_info(totalBuyArr, self.isRealRun)
        print('---- trading end----')
        self.sysoutp('end db_td_buy3_1301')
        return totalBuyArr

    def buy_strategy_ld3(self):
        self.sysoutp('start ld3')
        realBuyArr = []
        MAX_BUY_COUNT = MASTER_MAX_BUY_COUNT
        MIN_BUY_MONEY = MASTER_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = MASTER_MAX_BUY_MONEY
        totalBuyArr = get_sorted_day_record_ld3(cDate=self.tsds.getCurrentDate())
        print('totalBuyArr:', totalBuyArr)
        print('totalBuyArr:', totalBuyArr)
        codeTotalBuyArr = []
        for s in totalBuyArr:
            if s.code.lower() not in codeTotalBuyArr:
                codeTotalBuyArr.append(s.code.lower())
        self.preCodeArrPriceDict = self.eshangye.getCurrentPriceStockArr(codeTotalBuyArr)
        current_type_buy_count = 0
        for s in codeTotalBuyArr:
            stock =s
            lastDayRise = self.isStockMasterCon(stock,self.tsds.getCurrentDate())
            master_con1 = lastDayRise >=3
            print('processing stock:', stock,'lastDayRise：',lastDayRise)
            if (master_con1):
                accountInfo = self.getAccountInfo()
                print('账户信息:', accountInfo)
                availableMoney = accountInfo['availableAmount']
                totalMoney = accountInfo['totalAmount']
                if totalMoney > MAX_TOTAL_MONEY:
                    totalMoney = MAX_TOTAL_MONEY
                print('totalMoney:', totalMoney)

                avgMoney = totalMoney / MAX_BUY_COUNT
                print('总金额:', totalMoney, '可用余额:', availableMoney, '平均购买:', avgMoney)
                stocksInfo = self.getCurrenHoldStocks()
                print('当前持仓', stocksInfo)
                currentBuyCount = self.getCBCount(stocksInfo,TRADER_TYPE_MASTER)
                currentBuyCodeArr = self.getCBCodeArr(stocksInfo,TRADER_TYPE_MASTER)
                print('当前持仓代码', currentBuyCodeArr)
                if stock in currentBuyCodeArr:
                    print('当前持仓含有该股票 ', stock, ' 不再购买1')
                    continue

                if currentBuyCount >= MAX_BUY_COUNT:
                    print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                    break
                if availableMoney < MIN_BUY_MONEY:
                    print('可用资金小于3000，不进行操作.........')
                    time.sleep(3)
                    if self.isRealRun:
                        break
                    else:
                        continue
                vacation = MAX_BUY_COUNT - currentBuyCount
                if vacation > 0:
                    buyCash = availableMoney / vacation
                    # 如果购买金额超出平均购买金额，按购买金额算
                    if buyCash > avgMoney:
                        buyCash = avgMoney
                    if self.isRealRun:
                        self.buy(stock, buyCash)
                        realBuyArr.append(stock)
                        current_type_buy_count += 1
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                        create_daily_holding_record(stock, self.tsds.getCurrentDate(), TRADER_TYPE_MASTER)
                        time.sleep(3)
                    else:
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
            # 休息3s
        #time.sleep(3)
        self.sysoutp('end ld3')
        return realBuyArr

    def sysoutp(self,str):
        print('=============================================='+str+'==============================================')
    def buy_strategy_db_31(self):
        self.sysoutp('start db_31')
        realBuyArr = []
        MAX_BUY_COUNT = SHORT_MAX_BUY_COUNT
        MIN_BUY_MONEY = SHORT_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = SHORT_MAX_BUY_MONEY
        totalBuyArr = get_sorted_day_record_31(cDate=self.tsds.getCurrentDate())
        print('totalBuyArr:', totalBuyArr)
        codeTotalBuyArr = []
        for s in totalBuyArr:
            if s.code.lower() not in codeTotalBuyArr:
                codeTotalBuyArr.append(s.code.lower())
        codeTotalBuyArr = self.eshangye.getCurrentPriceStockSortedArr(codeTotalBuyArr)
        current_type_buy_count = 0
        for s in codeTotalBuyArr:
            stock = s
            con_da_ban = self.stock_last_day_is_not_weakness(stock, self.tsds.getCurrentDate2())
            if con_da_ban:
                accountInfo = self.getAccountInfo()
                print('账户信息:', accountInfo)
                availableMoney = accountInfo['availableAmount']
                totalMoney = accountInfo['totalAmount']
                if totalMoney > MAX_TOTAL_MONEY:
                    totalMoney = MAX_TOTAL_MONEY
                print('totalMoney:', totalMoney)

                avgMoney = totalMoney / MAX_BUY_COUNT
                print('总金额:', totalMoney, '可用余额:', availableMoney, '平均购买:', avgMoney)
                stocksInfo = self.getCurrenHoldStocks()
                print('当前持仓', stocksInfo)
                currentBuyCount = self.getCBCount(stocksInfo,TRADER_TYPE_DABAN)
                currentBuyCodeArr = self.getCBCodeArr(stocksInfo,TRADER_TYPE_DABAN)
                print('当前持仓代码', currentBuyCodeArr)
                if stock in currentBuyCodeArr:
                    print('当前持仓含有该股票 ', stock, ' 不再购买1')
                    continue

                if currentBuyCount >= MAX_BUY_COUNT:
                    print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                    break
                if availableMoney < MIN_BUY_MONEY:
                    print('可用资金小于3000，不进行操作.........')
                    time.sleep(3)
                    if self.isRealRun:
                        break
                    else:
                        continue
                vacation = MAX_BUY_COUNT - currentBuyCount
                if vacation > 0:
                    buyCash = availableMoney / vacation
                    # 如果购买金额超出平均购买金额，按购买金额算
                    if buyCash > avgMoney:
                        buyCash = avgMoney
                    if self.isRealRun:
                        self.buy(stock, buyCash)
                        realBuyArr.append(stock)
                        current_type_buy_count += 1
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                        time.sleep(3)
                        create_daily_holding_record(stock, self.tsds.getCurrentDate(), TRADER_TYPE_DABAN)
                    else:
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
            # 休息3s
            # time.sleep(3)
        self.sysoutp('end db_31')
        return realBuyArr


    def buy_strategy_db_39(self):
        self.sysoutp('start db_39')
        realBuyArr = []
        MAX_BUY_COUNT = SHORT_MAX_BUY_COUNT
        MIN_BUY_MONEY = SHORT_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = SHORT_MAX_BUY_MONEY
        totalBuyArr = get_sorted_day_record_39(cDate=self.tsds.getCurrentDate())
        print('totalBuyArr:', totalBuyArr)
        print('totalBuyArr:', totalBuyArr)
        codeTotalBuyArr = []
        for s in totalBuyArr:
            if s.code.lower() not in codeTotalBuyArr:
                codeTotalBuyArr.append(s.code.lower())
        self.preCodeArrPriceDict = self.eshangye.getCurrentPriceStockArr(codeTotalBuyArr)
        current_type_buy_count = 0
        for s in codeTotalBuyArr:
            stock = s
            con_da_ban = self.stock_can_da_ban_39_sina(stock, self.tsds.getCurrentDate())
            if con_da_ban:
                accountInfo = self.getAccountInfo()
                print('账户信息:', accountInfo)
                availableMoney = accountInfo['availableAmount']
                totalMoney = accountInfo['totalAmount']
                if totalMoney > MAX_TOTAL_MONEY:
                    totalMoney = MAX_TOTAL_MONEY
                print('totalMoney:', totalMoney)

                avgMoney = totalMoney / MAX_BUY_COUNT
                print('总金额:', totalMoney, '可用余额:', availableMoney, '平均购买:', avgMoney)
                stocksInfo = self.getCurrenHoldStocks()
                print('当前持仓', stocksInfo)
                currentBuyCount = self.getCBCount(stocksInfo,TRADER_TYPE_DABAN)
                currentBuyCodeArr = self.getCBCodeArr(stocksInfo,TRADER_TYPE_DABAN)
                print('当前持仓代码', currentBuyCodeArr)
                if stock in currentBuyCodeArr:
                    print('当前持仓含有该股票 ', stock, ' 不再购买1')
                    continue

                if currentBuyCount >= MAX_BUY_COUNT:
                    print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                    break
                if availableMoney < MIN_BUY_MONEY:
                    print('可用资金小于3000，不进行操作.........')
                    time.sleep(3)
                    if self.isRealRun:
                        break
                    else:
                        continue
                vacation = MAX_BUY_COUNT - currentBuyCount
                if vacation > 0:
                    buyCash = availableMoney / vacation
                    # 如果购买金额超出平均购买金额，按购买金额算
                    if buyCash > avgMoney:
                        buyCash = avgMoney
                    if self.isRealRun:
                        self.buy(stock, buyCash)
                        realBuyArr.append(stock)
                        current_type_buy_count += 1
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                        time.sleep(3)
                        create_daily_holding_record(stock, self.tsds.getCurrentDate(), TRADER_TYPE_DABAN)
                    else:
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
            # 休息3s
            # time.sleep(3)
        self.sysoutp('start db_39')
        return realBuyArr


    def buy_strategy_ld3_buy3(self):
        self.sysoutp('start ld3_buy3')
        realBuyArr = []
        MAX_BUY_COUNT = MASTER_MAX_BUY_COUNT
        MIN_BUY_MONEY = MASTER_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = MASTER_MAX_BUY_MONEY
        totalBuyArr = get_sorted_day_record_pre_date_ld3_buy3(cDate=self.tsds.getPreDate())
        print('totalBuyArr:', totalBuyArr)
        print('totalBuyArr:', totalBuyArr)
        codeTotalBuyArr = []
        for s in totalBuyArr:
            if s.code.lower() not in codeTotalBuyArr:
                codeTotalBuyArr.append(s.code.lower())
        self.preCodeArrPriceDict = self.eshangye.getCurrentPriceStockArr(codeTotalBuyArr)
        current_type_buy_count = 0
        stockDict = {}
        for s in codeTotalBuyArr:
            stock = s
            lastRiseRate = self.isStockMasterCon(stock, self.tsds.getCurrentDate())
            stockDict[stock] = lastRiseRate
        sort_lists = sorted(stockDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:',sort_lists)
        today_sell_list = get_sell_code_date(date=self.tsds.getCurrentDate())
        today_sell_code_arr = []
        for tsl in today_sell_list:
            if tsl.code.lower() not in today_sell_code_arr:
                today_sell_code_arr.append(tsl.code.lower())
        print('today_sell_code_arr:', today_sell_code_arr)
        for s in sort_lists:
            if s[1] < 3:
                continue
            stock = s[0]
            if stock in today_sell_code_arr:
                print('在今天卖的列表里面，不再次购买!')
                continue
            accountInfo = self.getAccountInfo()
            print('账户信息:', accountInfo)
            availableMoney = accountInfo['availableAmount']
            totalMoney = accountInfo['totalAmount']
            if totalMoney > MAX_TOTAL_MONEY:
                totalMoney = MAX_TOTAL_MONEY
            print('totalMoney:', totalMoney)

            avgMoney = totalMoney / MAX_BUY_COUNT
            print('总金额:', totalMoney, '可用余额:', availableMoney, '平均购买:', avgMoney)
            stocksInfo = self.getCurrenHoldStocks()
            print('当前持仓', stocksInfo)
            currentBuyCount = self.getCBCount(stocksInfo,TRADER_TYPE_MASTER)
            currentBuyCodeArr = self.getCBCodeArr(stocksInfo,TRADER_TYPE_MASTER)
            print('当前持仓代码', currentBuyCodeArr)
            if stock in currentBuyCodeArr:
                print('当前持仓含有该股票 ', stock, ' 不再购买1')
                continue

            if currentBuyCount >= MAX_BUY_COUNT:
                print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                break
            if availableMoney < MIN_BUY_MONEY:
                print('可用资金小于3000，不进行操作.........')
                time.sleep(3)
                if self.isRealRun:
                    break
                else:
                    continue
            vacation = MAX_BUY_COUNT - currentBuyCount
            if vacation > 0:
                buyCash = availableMoney / vacation
                # 如果购买金额超出平均购买金额，按购买金额算
                if buyCash > avgMoney:
                    buyCash = avgMoney
                if self.isRealRun:
                    self.buy(stock, buyCash)
                    realBuyArr.append(stock)
                    current_type_buy_count += 1
                    print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                    time.sleep(3)
                    create_daily_holding_record(stock, self.tsds.getCurrentDate(), TRADER_TYPE_MASTER)
                else:
                    print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
        self.sysoutp('end ld3_buy3')
        return realBuyArr

    def buy_strategy_td3_buy3(self):
        realBuyArr = []
        MAX_BUY_COUNT = MASTER_MAX_BUY_COUNT
        MIN_BUY_MONEY = MASTER_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = MASTER_MAX_BUY_MONEY
        totalBuyArr = get_sorted_day_record_current_date_td3_buy3(cDate=self.tsds.getCurrentDate())
        print('totalBuyArr:', totalBuyArr)
        print('totalBuyArr:', totalBuyArr)
        codeTotalBuyArr = []
        for s in totalBuyArr:
            if s.code.lower() not in codeTotalBuyArr:
                codeTotalBuyArr.append(s.code.lower())
        self.preCodeArrPriceDict = self.eshangye.getCurrentPriceStockArr(codeTotalBuyArr)
        current_type_buy_count = 0
        stockDict = {}
        for s in codeTotalBuyArr:
            stock = s
            todayRiseRate = self.isStocTodayRise(stock, self.tsds.getCurrentDate())
            stockDict[stock] = todayRiseRate
        sort_lists = sorted(stockDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)
        for s in sort_lists:
            if s[1] < 5:
                continue
            stock = s[0]
            accountInfo = self.getAccountInfo()
            print('账户信息:', accountInfo)
            availableMoney = accountInfo['availableAmount']
            totalMoney = accountInfo['totalAmount']
            if totalMoney > MAX_TOTAL_MONEY:
                totalMoney = MAX_TOTAL_MONEY
            print('totalMoney:', totalMoney)

            avgMoney = totalMoney / MAX_BUY_COUNT
            print('总金额:', totalMoney, '可用余额:', availableMoney, '平均购买:', avgMoney)
            stocksInfo = self.getCurrenHoldStocks()
            print('当前持仓', stocksInfo)
            currentBuyCount = self.getCBCount(stocksInfo, TRADER_TYPE_MASTER)
            currentBuyCodeArr = self.getCBCodeArr(stocksInfo, TRADER_TYPE_MASTER)
            print('当前持仓代码', currentBuyCodeArr)
            if stock in currentBuyCodeArr:
                print('当前持仓含有该股票 ', stock, ' 不再购买1')
                continue

            if currentBuyCount >= MAX_BUY_COUNT:
                print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                break
            if availableMoney < MIN_BUY_MONEY:
                print('可用资金小于3000，不进行操作.........')
                time.sleep(3)
                if self.isRealRun:
                    break
                else:
                    continue
            vacation = MAX_BUY_COUNT - currentBuyCount
            if vacation > 0:
                buyCash = availableMoney / vacation
                # 如果购买金额超出平均购买金额，按购买金额算
                if buyCash > avgMoney:
                    buyCash = avgMoney
                if self.isRealRun:
                    self.buy(stock, buyCash)
                    realBuyArr.append(stock)
                    current_type_buy_count += 1
                    print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                    time.sleep(3)
                    create_daily_holding_record(stock, self.tsds.getCurrentDate(), TRADER_TYPE_MASTER)
                else:
                    print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
        return realBuyArr


    def trade_day_sell_all(self):
        logArr = []
        sellList = self.processSell()
        print('需要卖出:', sellList)
        stocksInfo = self.getCurrenHoldStocks()
        print('当前持仓:', stocksInfo)
        real_sell = False
        for s in stocksInfo:
            c = s['code']
            a = s['amount']
            p = s['price']
            cp = s['costPrice']
            print('c:', c, 'checking should sell........')
            if cp == 0 or a == 0:
                if self.isRealRun:
                    continue
            if self.isRealRun:
                self.sell(c, a)
                real_sell = True
            else:
                logArr.append('Sell：' + c + ',Reason:' + 'ALL SELL..')
                print('Sell：' + c + ',Reason:' + 'ALL SELL....')
        return real_sell,logArr

    def trade_day_handle_sell(self):
        logArr = []
        sellList = self.processSell()
        print('需要卖出:', sellList)
        stocksInfo = self.getCurrenHoldStocks()
        print('当前持仓:', stocksInfo)
        for s in stocksInfo:
            c = s['code']
            a = s['amount']
            p = s['price']
            cp = s['costPrice']
            print('c:', c, 'checking should sell........')
            #holding_list = get_stock_record_info(c)
            #holding_dict = {}
            #for hl in holding_list:
            #    holding_dict[hl.code.lower()] = hl.type
            #print('holding_dict:', holding_dict)
            if c in self.longHoldingStocks:
                print(c, '###########################IN LONG HOLDING not sell##############################')
                continue
            if cp == 0 or a == 0:
                continue
            currentPrice = self.getCurrentPrice(c.lower())
            cPercent = (currentPrice / cp - 1) * 100
            shouldStopLoss = cPercent <= -10
            shouldStopRise = cPercent >= 10
            csellList = get_sell_stock_by_date(self.getCurrentDate(),c)
            cArr = []
            for cs in csellList:
                cArr.append(cs.subType)
            print('sell list:',cArr,'cPercent:',cPercent,'shouldStopLoss:',shouldStopLoss,'shouldStopRise:',shouldStopRise)
            if len(cArr) > 0 or shouldStopLoss or shouldStopRise:
                if self.isRealRun:
                    self.sell(c,a)
                else:
                    logArr.append('Sell：' + c + ',Reason:' + 'TRADER_TYPE_MASTER SELL..')
                    print('Sell：' + c + ',Reason:' + 'TRADER_TYPE_MASTER SELL....')
        return logArr

    def recording_daily_logs(self,logsArr,isRecordToDB):
        if isRecordToDB  and len(logsArr) > 0:
            delete_daily_log_record(self.tsds.getCurrentDate())

        for log in logsArr:
            if isRecordToDB:
                create_daily_log_record(self.tsds.getCurrentDate(),log)

    def recording_daily_info(self,totalBuyArr,isRecodToDB):
        # 删除当前日期的记录
        if isRecodToDB and len(totalBuyArr) > 0:
            delete_daily_money_amount_record(self.tsds.getCurrentDate())
        # 更新每天账户金额
        accountInfo = self.getAccountInfo()
        availableMoney = accountInfo['availableAmount']
        totalMoney = accountInfo['totalAmount']
        if isRecodToDB:
            create_daily_money_amount_record(self.tsds.getCurrentDate(), totalMoney, availableMoney)
        else:
            print('recording_daily_amount,total',totalMoney,'availableMoney:',availableMoney)

    def updateAccountMoney(self):
        delete_daily_money_amount_record(self.tsds.getCurrentDate())
        # 更新每天账户金额
        accountInfo = self.getAccountInfo()
        availableMoney = accountInfo['availableAmount']
        totalMoney = accountInfo['totalAmount']
        create_daily_money_amount_record(self.tsds.getCurrentDate(), totalMoney, availableMoney)
        print('更新完成 OK...')

    def getCBCodeArr(self,stocksInfo,TRADE_TYPE):
        codeArr = []
        for x in stocksInfo:
            if x['costPrice'] > 0:
                holding_list = get_stock_record_info(x['code'].lower())
                holding_dict = {}
                for hl in holding_list:
                    holding_dict[hl.code.lower()] = hl.type
                print('holding_dict:', holding_dict)
                if x['code'].lower() in holding_dict.keys() and holding_dict[x['code'].lower()] == TRADE_TYPE:
                    codeArr.append(x['code'])
        return codeArr

    def getCBCount(self,stocksInfo,TRADE_TYPE):
        cbCount = 0
        for x in stocksInfo:
            if x['costPrice'] > 0:
                holding_list = get_stock_record_info(x['code'].lower())
                holding_dict = {}
                for hl in holding_list:
                    holding_dict[hl.code.lower()] = hl.type
                print('holding_dict:', holding_dict)
                if x['code'].lower() in holding_dict.keys() and holding_dict[x['code'].lower()] == TRADE_TYPE:
                    cbCount += 1
        print('当前持仓数量:',cbCount)
        return cbCount


    def processBuy(self,date):
        return self.esrank.processBuy(date)

    def processBuy2(self,date):
        oriBuyArr = self.esrank.processBuy(date)
        return self.sorted_stocks_list_hangye_open_rate(oriBuyArr)

    def processBuy3(self,date,buyType):
        oriBuyArr = self.esrank.processBuyByType(date,buyType)
        return self.sorted_stocks_list_hangye_open_rate(oriBuyArr)

    def sigmoid(self,z):
        return 1 / (1 + np.exp(-z))

    def guiyihua(self,num):
        #num_gyh = preprocessing.normalize([num])
        #print(num_gyh)
        print('guiyihua....')

    def sorted_stocks_list_hangye_open_rate(self, stock_list):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:
            try:
                rise,k = self.eshangye.getHangYeInfo(stock)
                # 行业涨幅小于等于0
                if rise <= 0:
                    continue
                hangye_count = len(hy_get_day_record3(self.tsds.getCurrentDate(),k))
                stockOpenRate = self.isStockNormalOpenRate(stock,self.tsds.getCurrentDate())
                print('行业出现次数：',hangye_count)
                stock_dict[stock] = self.sigmoid(rise) * \
                                    self.sigmoid(self.tsds.getStockMarketValue(stock)) * \
                                    self.sigmoid(stockOpenRate) * \
                                    self.sigmoid(self.esrank.getStockBuyRank(stock,self.tsds.getCurrentDate())) * \
                                    self.sigmoid(hangye_count/100)
            except Exception as e:
                print('rank code',stock,'error..........')
                print(e)
            # if rise < 0:
            #     stock_dict[stock] = abs(rise * self.tsds.getStockMarketValue(stock)) / 10
            # else:
            #     stock_dict[stock] = abs(rise * self.tsds.getStockMarketValue(stock))
            time.sleep(1)
        # 根据涨幅进行排序
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        target_list = [key for key, value in sort_lists]
        for key, value in sort_lists:
            print("stock：[{0}] rank：[{1}]".format(key, value))
            pass
        return target_list

    def processSell(self):
        sellStocks = []
        # stocks = self.getCurrenHoldStocks()
        # count = 0
        # for i in stocks:
        #     count = count + 1
        #     print('count:', count, 'code:', i['code'])
        #     df = self.tsds.getStockInfoFreq(i['code'], self.tsds.getStartDate(1920), self.tsds.getCurrentDate(),'D')
        #     #print(df)
        #     try:
        #         bs_list = buy_sell(i['code'], self.tsds.getCurrentDate(), df,'15min')
        #         print(bs_list)
        #         for bsdict in bs_list:
        #             if bsdict['type'] == 'sell':
        #                 sellStocks.append(i['code'])
        #     except:
        #         print('process code: ', i['code'], ' eccor an error.')
        #         continue
        return sellStocks




if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    est = ESTraderMASTERSina2(False)
    est.trade_day()
    #est.trade_day_39()
   # est.trade_day_1301()
    #est.updateAccountMoney()