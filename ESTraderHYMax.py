import jqdatasdk as jq
import requests
import json
from datetime import  datetime,timedelta

from jqdatasdk import finance, query

from ts_trading_s import TSTradingS
from ts_hx_finder import  buy_sell
from ts_data_source import TSDataSource
from db.basic.TSBuySellRecordModel import get_day_record as ts_get_day_record
from db.basic.TSBuySellRecordModel import get_day_record2 as ts_get_day_record2
from db.basic.TSBuySellRecordModel import get_stock_record_info as ts_get_stock_record_info
from db.basic.TSBuySellRecordModel import get_stock_record_date_info as ts_get_stock_record_date_info
from db.basic.DailyRankStockModel import create_day_record as create_daily_rank_record
from db.basic.DailyRankStockModel import delete_rank_date_stock as delete_daily_rank_record
from db.basic.DailyHoldingStockModel import create_day_record as create_daily_holding_record
from db.basic.DailyHoldingStockModel import delete_daily_holding_stock as delete_daily_holding_record
from db.basic.DailyHoldingMoneyAmountModel import delete_daily_money_amount_record as delete_daily_money_amount_record
from db.basic.DailyHoldingMoneyAmountModel import create_day_record as create_daily_money_amount_record

from db.basic.DailyOperateLogModel import create_day_record as create_daily_log_record
from db.basic.DailyOperateLogModel import delete_date_log_record as delete_daily_log_record

from db.basic.DailyStockHangYeModel import get_day_record2 as hy_get_day_record3

from db.basic.TSBuySellRecordModel import get_stock_s_price as ts_get_stock_s_price

from db.basic.DayRecordModel import get_sorted_day_record as ts_get_sorted_day_record
from db.basic.DayRecordModel import get_stock_sub_type as ts_et_stock_sub_type

from db.basic.DailyHoldingStockModel import get_day_record  as daily_holding_get_record
from db.basic.DailyStockHangYeModel import get_sort_hangye_day_reocrd  as get_sort_hangye_day_reocrd
from db.basic.DailyStockHangYeModel import get_hangye_max_stock  as get_hangye_max_stock

from ESRank import ESRank
from ESHangYe import ESHangYe
import time
import math
import numpy as np
import pandas as pd
import talib as ta
from db.basic.TradingS_Constant import *

from db.basic.DailyHoldingStockModel import get_stock_record_info  as get_stock_record_info
from db.basic.DayRecordModel import get_sell_stock_by_date as get_sell_stock_by_date
from db.basic.DayRecordModel import get_stock_single_info as get_stock_single_info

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
class ESTraderHYMax:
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
        self.longHoldingStocks = ['603638.sh']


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
        price = self.getCurrentPrice(code.split('.')[0])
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
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=self.tsds.getCurrentDate(), frequency='1d', fq='pre', count=1,panel=False)
        currentPrice = pricedf['close'][0]
        print('currentPrice：',currentPrice)
        return currentPrice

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

        sList = resp['data']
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

    #{"totalRecords":4,"data":[{"stockCode":"600610","name":"中毅达","exchange":"sh","abbreviation":"zyd","totalVolume":100,"price":12.400,"availableVolume":0,"costPrice":12.390,"profit":0.98,"rate":0.000000},{"stockCode":"601456","name":"国联证券","exchange":"sh","abbreviation":"glzq","totalVolume":0,"price":14.620,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.015983},{"stockCode":"601688","name":"华泰证券","exchange":"sh","abbreviation":"htzq","totalVolume":0,"price":15.810,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.001901},{"stockCode":"300059","name":"东方财富","exchange":"sz","abbreviation":"dfcf","totalVolume":0,"price":30.500,"availableVolume":0,"costPrice":0,"profit":0,"rate":-0.014858}],"extraData":null}
    #{"totalAmount":1301.56,"availableAmount":61.46,"withdrawableAmount":61.46,"frozenAmount":0.00}
    #{'totalAmount': 20028.0, 'availableAmount': 5583.9, 'withdrawableAmount': 5583.9, 'frozenAmount': 0.0}
    def trade_day(self):
        print('---- trading start----')
        logArr = self.trade_day_handle_sell()
        # 休息5s 等成交
        time.sleep(5)
        totalBuyArr = self.trade_day_handle_buy()
        #记录每天日志
        self.recording_daily_info(totalBuyArr,self.isRealRun)
        self.recording_daily_logs(logArr,self.isRealRun)
        #self.recording_daily_info(totalBuyArr,True)@@
        print('log arr:',logArr)
        print('---- trading end----')
        return totalBuyArr

    def trade_day_handle_buy(self):
        realBuyArr = []
        MAX_BUY_COUNT = 1
        MIN_BUY_MONEY = SHORT_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = SHORT_MAX_BUY_MONEY
        top1HangYeList = get_sort_hangye_day_reocrd(self.tsds.getCurrentDate())
        top1_hangye_code = ''
        for hx_l in top1HangYeList:
            top1_hangye_code = hx_l.hangyecode
            print('top1_hangye_code:',top1_hangye_code)
            break
        totalBuyArr = get_hangye_max_stock(hangye_code=top1_hangye_code,date=self.tsds.getCurrentDate())
        print('totalBuyArr:', totalBuyArr)
        current_type_buy_count = 0
        stockDict = {}
        for s in totalBuyArr:
            stock = s.code.lower()
            stockDict[stock] = self.isStockNormalOpenRate(code=stock,date=self.tsds.getCurrentDate())
        sort_lists = sorted(stockDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)
        if len(sort_lists) <3:
            return realBuyArr

        #real_sell, logArr = self.trade_day_sell_all()
        #if real_sell:
        #    time.sleep(5)
        #stock = sort_lists[0][0]
        #print('buy_stock:', stock)
        for sls in sort_lists:
            stock = sls[0]
            openRate = sls[1]
            singleStockInfo = get_stock_single_info(stock,self.tsds.getCurrentDate())
            codeArr = []
            for ssi in singleStockInfo:
                codeArr.append(ssi.code)
            print('codeArr:', codeArr)
            if len(codeArr) >0 and openRate>0:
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
                currentBuyCount = self.getCBCount(stocksInfo)
                currentBuyCodeArr = self.getCBCodeArr(stocksInfo)
                print('当前持仓代码', currentBuyCodeArr)
                if stock in currentBuyCodeArr:
                    print('当前持仓含有该股票 ', stock, ' 不再购买1')
                    return realBuyArr

                if currentBuyCount >= MAX_BUY_COUNT:
                    print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                    return realBuyArr
                if availableMoney < MIN_BUY_MONEY:
                    print('可用资金小于3000，不进行操作.........')
                    if self.isRealRun:
                        return realBuyArr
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
                        create_daily_holding_record(stock, self.tsds.getCurrentDate(), TRADER_TYPE_HANGYE_MAX)
                        time.sleep(3)
                        break
                    else:
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
        return realBuyArr

    def trade_day_sell_all(self):
        holding_list = daily_holding_get_record(self.tsds.getPreDate())
        holding_dict = {}
        for hl in holding_list:
            holding_dict[hl.code.lower()] = hl.type
        print('holding_dict:', holding_dict)

        logArr = []
        #sellList = self.processSell()
        #print('需要卖出:', sellList)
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
            if c.lower() in holding_dict.keys() and holding_dict[c.lower()] in SHORT_GROUP:
                if self.isRealRun:
                    self.sell(c, a)
                    real_sell = True
                else:
                    logArr.append('Sell：' + c + ',Reason:' + 'ALL SELL..')
                    print('Sell：' + c + ',Reason:' + 'ALL SELL....')
        return real_sell, logArr

    def trade_day_handle_sell(self):
        logArr = []
        #sellList = self.processSell()
        #print('需要卖出:', sellList)
        stocksInfo = self.getCurrenHoldStocks()
        print('当前持仓:', stocksInfo)
        for s in stocksInfo:
            c = s['code']
            a = s['amount']
            p = s['price']
            cp = s['costPrice']
            print('c:', c, 'checking should sell........')
            holding_list = get_stock_record_info(c)
            holding_dict = {}
            for hl in holding_list:
                holding_dict[hl.code.lower()] = hl.type
            print('holding_dict:', holding_dict)
            if cp == 0 or a == 0:
                continue
            if c.lower() in holding_dict.keys():
                if holding_dict[c.lower()] == TRADER_TYPE_HANGYE_MAX:
                    currentPrice = self.getCurrentPrice(c.lower())
                    cPercent = (currentPrice / cp - 1) * 100
                    shouldStopLoss = cPercent <= -6
                    shouldStopRise = cPercent >= 20
                    csellList = get_sell_stock_by_date(self.getCurrentDate(), c)
                    cArr = []
                    for cs in csellList:
                        cArr.append(cs.subType)
                    print('sell Arr:',cArr)
                    print('cPercent:',cPercent)
                    if len(cArr) > 0 or shouldStopLoss or shouldStopRise:
                        if self.isRealRun:
                            self.sell(c, a)
                            print('Sell：' + c + ',Reason:' + 'TRADER_TYPE_HANGYE_MAX SELL....')
                        else:
                            logArr.append('HOLD：' + c + ',Reason:' + 'NOOT SELL..')
                            print('HOLD：' + c + ',Reason:' + 'NOOT SELL....')
        return logArr

    def recording_daily_logs(self,logsArr,isRecordToDB):
        if isRecordToDB  and len(logsArr) > 0:
            delete_daily_log_record(self.tsds.getCurrentDate())

        for log in logsArr:
            if isRecordToDB:
                create_daily_log_record(self.tsds.getCurrentDate(),log)

    def recording_daily_info(self, totalBuyArr, isRecodToDB):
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
            print('recording_daily_amount,total', totalMoney, 'availableMoney:', availableMoney)

    def updateAccountMoney(self):
        delete_daily_money_amount_record(self.tsds.getCurrentDate())
        # 更新每天账户金额
        accountInfo = self.getAccountInfo()
        availableMoney = accountInfo['availableAmount']
        totalMoney = accountInfo['totalAmount']
        create_daily_money_amount_record(self.tsds.getCurrentDate(), totalMoney, availableMoney)
        print('更新完成 OK...')

    def getCBCodeArr(self,stocksInfo):
        holding_list = daily_holding_get_record(self.tsds.getPreDate())
        holding_dict = {}
        for hl in holding_list:
            holding_dict[hl.code.lower()] = hl.type
        print('holding_dict:', holding_dict)
        codeArr = []
        for x in stocksInfo:
            if x['costPrice'] > 0 and x['code'] not in self.longHoldingStocks:
                if x['code'].lower() in holding_dict.keys() and holding_dict[x['code'].lower()] == TRADER_TYPE_HANGYE_MAX:
                    codeArr.append(x['code'])
        return codeArr

    def getCBCount(self,stocksInfo):
        holding_list = daily_holding_get_record(self.tsds.getPreDate())
        holding_dict = {}
        for hl in holding_list:
            holding_dict[hl.code.lower()] = hl.type
        print('holding_dict:', holding_dict)
        cbCount = 0
        for x in stocksInfo:
            sc = x['code']
            if x['costPrice'] > 0 and x['code'] not in self.longHoldingStocks:
                if x['code'].lower() in holding_dict.keys() and holding_dict[x['code'].lower()] == TRADER_TYPE_HANGYE_MAX:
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
    est = ESTraderHYMax(False)
    est.trade_day()
    #est.updateAccountMoney()