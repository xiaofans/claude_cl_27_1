import json
import math
import time
from datetime import datetime

import numpy as np
import pandas as pd
import requests
import talib as ta
from jqdatasdk import finance, query

from ESHangYe import ESHangYe
from ESRank import ESRank
from db.basic.DailyHoldingMoneyAmountModel import create_day_record as create_daily_money_amount_record
from db.basic.DailyHoldingMoneyAmountModel import delete_daily_money_amount_record as delete_daily_money_amount_record
from db.basic.DailyHoldingStockModel import create_day_record as create_daily_holding_record
from db.basic.DailyHoldingStockModel import delete_stock_record as delete_daily_holding_stock_record
from db.basic.DailyHoldingStockModel import get_stock_record_info as get_daily_holiding_stock_record
from db.basic.DailyHoldingStockModel import create_day_record as create_daily_holding_record
from db.basic.DailyHoldingStockModel import get_stock_record_info as get_stock_record_info
from db.basic.DailyOperateLogModel import create_day_record as create_daily_log_record
from db.basic.DailyOperateLogModel import delete_date_log_record as delete_daily_log_record
from db.basic.DailyStockHangYeModel import get_day_record2 as hy_get_day_record3
from db.basic.DayRecordModel import get_sell_stock_by_date as get_sell_stock_by_date
from db.basic.DayRecordModel import get_buy_stock_by_date as get_buy_stock_by_date
from db.basic.DayRecordModel import get_sorted_day_record_31
from db.basic.DayRecordModel import get_sorted_day_record_ld3
from db.basic.LongHoldingStockRecordModel import get_long_holding_stock_list
from db.basic.TradingS_Constant import *
from ts_data_source import TSDataSource
from ts_trading_s import TSTradingS
from ocr.east_money import *
from db.basic.CondidateStockModel import *
import json
from db.basic.CLDayStockInfoModel import get_cl_day_stock_info
from db.basic.SignalDayStockInfoModel import get_signal_day_stock_list
from db.basic.SignalDayStockInfoModel import get_signal_day_stock_list2

from sklearn import preprocessing

from db.basic.DailyRankStockModel import create_day_record as create_daily_rank_stock
from db.basic.StrengthDayStockInfoModel import get_strength_day_stock_list
from db.basic.ClassifySignalDayStockInfoModel import get_signal_day_stock_kind_list

from db.basic.MyHoldStockInfoModel import *

from idea_xtfx_b3_1_kind_classify import cal_stock_should_sell


# from sklearn import preprocessing

# http://hq.sinajs.cn/list=sz000811
# http://qt.gtimg.cn/q=sz000001

#################
# Redis 使用
# https://blog.csdn.net/qq_45093552/article/details/107107496 redis 使用
# https://www.cnblogs.com/weitaming/p/8952660.html   删除缓存
#################

#### 查看全部日志
# https://unix.stackexchange.com/questions/225401/how-to-see-full-log-from-systemctl-status-service/225407
# buy sell hold
# 远程代码同步
# https://stackoverflow.com/questions/6373277/synchronizing-a-local-git-repository-with-a-remote-one
class ESTraderMasterSina8:
    def __init__(self, isRealRun):
        # print('init jq')
        # jq.auth('18811797388', 'YU8162516yu')
        self.emc = getClient()
        self.baseUrl = 'http://123.57.84.73:3000/api/'
        self.authToken = ""
        self.login()
        self.tadings = TSTradingS()
        self.tsds = TSDataSource()
        self.esrank = ESRank()
        self.eshangye = ESHangYe()
        self.isRealRun = isRealRun
        self.longHoldingStocks = []
        self.get_long_holding_stocks()
        self.preCodeArrPriceDict = {}
        self.sellingStocks = []

    def get_long_holding_stocks(self):
        try:
            stock_list = get_long_holding_stock_list()
            for sl in stock_list:
                if sl.code.lower() not in self.longHoldingStocks:
                    self.longHoldingStocks.append(sl.code.lower())
            print('load long holding:', self.longHoldingStocks)
        except Exception as e:
            print(e)

    def login(self):
        try:
            self.emc.login()
        except Exception as e:
            try:
                self.emc.login()
            except Exception as e1:
                try:
                    self.emc.login()
                except Exception as e2:
                    self.emc.login()

    # -----------------------------------------------------
    def getAssets(self):
        # print(self.emc.getassets())
        resp = eval(self.emc.getassets())['Data'][0]
        totalMoney = resp['Zzc']
        availableMoney = resp['Kyzj']
        accountInfo = {}
        # availableAmount
        accountInfo['totalAmount'] = float(totalMoney)
        accountInfo['availableAmount'] = float(availableMoney)
        print(accountInfo)
        return accountInfo

    # ------------------------------------------------------
    # {"Status":0,"Count":1,"Data":[{"Wtbh":"817671"}],"Errcode":0}
    def buy(self, code, buyMoney):
        name = self.getStockName(code)
        price = self.getCurrentPrice(code)
        stockName = name
        stockPrice = round(price * 1.005, 2)
        amount = (int)(buyMoney / stockPrice)
        n_buy_left = amount % 100
        amount = amount - n_buy_left
        print('buyAmount:', amount, 'leftAmount:', n_buy_left, 'buyPrice:', stockPrice)
        buyCode = code.split('.')[0]
        resp = self.emc.submit(amount, stockPrice, 'B', buyCode, stockName)
        print(resp)

    def buy_target(self, code, buyMoney, targetPrice):
        name = self.getStockName(code)
        price = targetPrice  # self.getCurrentPrice(code)
        stockName = name
        stockPrice = round(price * 1.002, 2)
        amount = (int)(buyMoney / stockPrice)
        n_buy_left = amount % 100
        amount = amount - n_buy_left
        print('buyAmount:', amount, 'leftAmount:', n_buy_left, 'buyPrice:', stockPrice)
        buyCode = code.split('.')[0]
        resp = self.emc.submit(amount, stockPrice, 'B', buyCode, stockName)
        print(resp)

    # resp: {'message': None}
    def sell(self, code, holdAmount):
        # 持仓为0的时候 代表已经卖出
        if int(holdAmount) == 0:
            return

        name = self.getStockName(code)
        price = self.getCurrentPrice(code)
        print('currentPrice:', price)
        stockName = name
        stockPrice = round(price * 0.998, 2)
        print('sellPrice:', stockPrice)
        amount = holdAmount
        # print('sellApi:', sellApi)
        sellCode = code.split('.')[0]
        resp = self.emc.submit(amount, stockPrice, 'S', sellCode, stockName)
        print(resp)

    def getCurrentDate(self):
        date = datetime.today().strftime('%Y-%m-%d')
        # print('current date:',date)
        return date

    # 股票信息
    def getCurrentPrice(self, code):
        currentPrice = self.eshangye.getCurrentPrice(code)
        print('currentPrice:', currentPrice)
        return float(currentPrice)
        # return float(currentPrice)

    # 股票信息
    def getCurrentPirceSinaSource(self, code):
        return self.eshangye.getCurrentPrice(code)

    def getTodayRise(self, code):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=self.tsds.getCurrentDate(), frequency='1d', fq='pre', count=10,
                               panel=False)
        currentPrice = pricedf['close'][-1]
        lastClosePrice = pricedf['close'][-2]
        todayRise = (currentPrice / lastClosePrice - 1) * 100
        return todayRise

    # 0932 price
    def getFakeCurrentPrice(self, code, date):
        df = self.tsds.getStockInfoFreqForTest(code, '2021-12-03', '2021-12-04', '1min')
        p0932 = df['open'][2]
        return p0932

    def getLastClosePriceTS(self, code, date):
        df = self.tsds.getStockInfoFreqForTest(code, '2021-12-02', '2021-12-03', '1min')
        p0932 = df['close'].values[-1]
        return p0932

    def getTodayOpenPrice(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=1, panel=False)
        currentPrice = pricedf['open'][0]
        print('todayOpenPrice：', currentPrice)
        return currentPrice

    # openRate < -0.5 就跑
    def isStockRuningMode(self, code):
        openRate = self.isStockNormalOpenRate(code, self.getCurrentDate())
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
        # return should_run

    # 在-1和正1 之间 算正常  避免过高的竞价
    def isStockNormalOpenRate(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2, panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        print('open:', openPrice, 'last_close:', lastClosePrice)
        openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        return openRate

    def isStockMasterCon(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=12, panel=False)
        # lastOpenPrice = pricedf['open'].values[-2]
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

    def getHYOpenRate(self, code):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        df = jq.get_industry(nCode)
        print(df)
        df = finance.run_query(query(finance.SW1_DAILY_PRICE).filter(finance.SW1_DAILY_PRICE.code == '801120').order_by(
            finance.SW1_DAILY_PRICE.date.desc()).limit(5))
        print(df)

    def getStockName(self, code):
        return self.tsds.getStockName(code)

    def stockCanBuy(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2, panel=False)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        lastClosePriceTS = self.getLastClosePriceTS(code, date)
        currentPrice = self.getCurrentPrice(code)
        if self.isRealRun == False:
            currentPrice = self.getFakeCurrentPrice(code, date)
        print('currentPrice:', currentPrice, 'open:', openPrice, 'last_close:', lastClosePrice, 'lastClosePriceTS:',
              lastClosePriceTS)
        openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        riseRate = round((currentPrice / lastClosePriceTS - 1) * 100, 2)
        con1 = -0.1 < openRate <= 0.5
        con2 = riseRate >= 1
        if not self.isRealRun:
            con2 = con2
        return con1 and con2

    # 当前持有股票数量，金额
    def getCurrenHoldStocks(self):
        stocks = []
        html = self.emc.getstocklist()
        print('html:', html)
        resp = json.loads(html)
        print('resp:', resp)
        sList = resp['Data']
        for s in sList:
            sDict = {}
            market = 'SZ'
            if s['Market'] == 'SA':
                market = 'SZ'
            elif s['Market'] == 'HA':
                market = 'SH'
            sDict['code'] = s['Zqdm'] + '.' + market
            sDict['amount'] = s['Zqsl']
            sDict['price'] = float(s['Zxjg'])
            sDict['costPrice'] = float(s['Cbjg'])
            stocks.append(sDict)
        print(stocks)
        return stocks

    # 当前持有股票数量，金额
    def getAccountInfo(self):
        return self.getAssets()

    def isMatchedStockMACD(self, code, date):
        df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate(date, 250), date, 'D')
        macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        mm = round(macdhist[-1] * 2, 2)
        print('code:', code, 'MACD:', mm)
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
        print('code:', code, 'con:riseRate >= 4 and lastRiseRate >= 0', 'riseRate:', riseRate, 'lastRiseRate:',
              lastRiseRate)
        return con
        # print('open:', openPrice, 'last_close:', lastClosePrice)
        # openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        # return openRate

    def stock_can_da_ban_31_sina(self, code, date):
        cook_code = code.split('.')[1].lower() + code.split('.')[0]
        riseRate = 0
        if cook_code in self.preCodeArrPriceDict.keys():
            infoDict = self.preCodeArrPriceDict[cook_code]
            riseRate = (infoDict['today_current'] / infoDict['last_close'] - 1) * 100
        con = riseRate >= 3
        print('code:', code, 'con:riseRate>=3', riseRate)
        return con

    def stock_last_day_is_not_weakness(self, code, date):
        df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(date, 60), date, 'D')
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

    # {"totalRecords":4,"data":[{"stockCode":"600610","name":"中毅达","exchange":"sh","abbreviation":"zyd","totalVolume":100,"price":12.400,"availableVolume":0,"costPrice":12.390,"profit":0.98,"rate":0.000000},{"stockCode":"601456","name":"国联证券","exchange":"sh","abbreviation":"glzq","totalVolume":0,"price":14.620,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.015983},{"stockCode":"601688","name":"华泰证券","exchange":"sh","abbreviation":"htzq","totalVolume":0,"price":15.810,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.001901},{"stockCode":"300059","name":"东方财富","exchange":"sz","abbreviation":"dfcf","totalVolume":0,"price":30.500,"availableVolume":0,"costPrice":0,"profit":0,"rate":-0.014858}],"extraData":null}
    # {"totalAmount":1301.56,"availableAmount":61.46,"withdrawableAmount":61.46,"frozenAmount":0.00}
    # {'totalAmount': 20028.0, 'availableAmount': 5583.9, 'withdrawableAmount': 5583.9, 'frozenAmount': 0.0}
    def trade_day(self, date):
        print('---- trading start----')
        # logArr = self.trade_day_handle_sell(date)
        time.sleep(10)
        self.trade_day_sell_all(date)
        time.sleep(8)

        totalBuyArr1 = self.buy_strategy_s2(date)
        time.sleep(5)

        totalBuyArr2 = self.buy_strategy_s3(date)
        time.sleep(5)

        totalBuyArr = []
        for tb in totalBuyArr1:
            totalBuyArr.append(tb)

        for tb2 in totalBuyArr2:
            totalBuyArr.append(tb2)
        print('---- trading end----')
        return totalBuyArr

    def sysoutp(self, str):
        print('==============================================' + str + '==============================================')

    def stock_macd_con_sell(self, code, date):
        # 修改macd_sell为 跌破中枢高点
        stockList = get_cl_day_stock_info(code=code, freq='60min', date=date)
        zs_zg = 0
        for s in stockList:
            pro_a_list = json.loads(s.pro_a)
            zs = eval(pro_a_list[-1])
            print('last_zs:', zs)
            zs_zg = float(zs['zg'])
        currentPrice = self.getCurrentPrice(code)
        print('currentPrice:', currentPrice, 'zg:', zs_zg)
        if currentPrice < zs_zg and zs_zg != 0:
            return True
        else:
            return False
        # dateTs = self.tsds.formatDateTS(date)
        # print('dateTS:', dateTs)
        # df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(dateTs), dateTs, 'D')
        # macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        # isMACDG =macdhist[-1]*2 <=-0.05
        # return isMACDG

    def stock_macd_con(self, code, date):
        dateTs = self.tsds.formatDateTS(date)
        print('dateTS:', dateTs)
        df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(dateTs), dateTs, 'D')
        macd, macdsignal, macdhist = ta.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        isMACDG = 0 <= abs(macdhist[-1] * 2) <= 0.05
        return isMACDG

    def stock_vol_con(self, code, date):
        dateTs = self.tsds.formatDateTS(date)
        print('dateTS:', dateTs)
        df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(dateTs), dateTs, 'D')
        lastVol = df['vol'].values[-1]
        df.drop(df.tail(1).index, inplace=True)
        lastMAVol = ta.MA(df['vol'].values, 3)[-1]
        volRate = lastVol / lastMAVol
        return volRate < 1.5

    def filter_master_can_buy_code_arr(self, date, freq, type,level):
        typeS2CodeArr = []
        if type=='s3':
            typeS2CodeList = get_signal_day_stock_kind_list(date,'30min','buy2')
            for s2_stock in typeS2CodeList:
                if s2_stock.code not in typeS2CodeArr:
                    typeS2CodeArr.append(s2_stock.code)
            print('type s2 code arr:',typeS2CodeArr)
        totalBuyArr = get_signal_day_stock_list(date=date, freq=freq, type=type)
        buyCodeDict = {}
        buyCodeArr = []
        torArr = []
        volArr = []
        distanceArr = []
        forceArr = []
        codeArr = []
        buyCodePriceDict = {}
        target_score = 1
        if level == 'l1':
            target_score = -1
        elif level == 'l2':
            target_score = 1

        for s in totalBuyArr:
            checkCon = False
            if type == TRADER_TYPE_S3:
                checkCon = s.code in typeS2CodeArr
            elif type == TRADER_TYPE_S2:
                checkCon = True
            if int(s.score) > target_score and checkCon:
                try:
                    tor, last_close, vol = self.tsds.getStockTorRate(code=s.code.lower(), date=date)
                except Exception as e:
                    print('tor error:', e)
                    tor, last_close, vol = self.getStockTorRate(code=s.code.lower(), date=date)
                # stock_current_price = self.getCurrentPrice(s.code.lower())
                # if stock_current_price != 0 and self.isRealRun:
                #     last_close = stock_current_price
                line_start = float(s.line_start)
                line_end = float(s.line_end)
                if line_end == last_close:
                    left_distance_rate = 1
                else:
                    left_distance_rate = abs((line_end - line_start) / (
                                line_end - last_close))  # abs(abs(last_close-line_end) / abs(line_start-line_end) -1) * 100
                    # left_distance_rate = (line_end - line_start) / (line_end - last_close)
                torArr.append(tor)
                volArr.append(vol)
                distanceArr.append(left_distance_rate)
                forceArr.append(float(s.force_rate))
                # buyCodeDict[s.code.lower()] = tor * left_distance_rate
                codeArr.append(s.code.lower())
                buyCodePriceDict[s.code.lower()] = float(s.line_end)
            else:
                print('code:', s.code, 'not buy')
        if len(torArr) == 0:
            return buyCodePriceDict, buyCodeArr
        torArr = self.normalization(torArr)
        volArr = self.normalization(volArr)
        distanceArr = self.normalization(distanceArr)
        forceArr = self.normalization(forceArr)
        print('torArr:', torArr)
        print('volArr:', volArr)
        print('distanceArr:', distanceArr)
        for i in range(0, len(codeArr)):
            buyCodeDict[codeArr[i]] = torArr[0][i] * volArr[0][i] * distanceArr[0][i] * forceArr[0][i]
            # buyCodeDict[codeArr[i]] =  distanceArr[0][i]
        sort_lists = sorted(buyCodeDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)
        for sl in sort_lists:
            buyCodeArr.append(sl[0])
        print('buy_cour_price_dict', buyCodePriceDict)
        return buyCodePriceDict, buyCodeArr

    def cook_total_buy_stock(self, date, freq, type,level):
        buyCodeDict, codeTotalBuyArr = self.filter_master_can_buy_code_arr(date, freq, type,level)
        s1TotalCodeArr = []
        s1TotalCodeDict = {}
        for c in codeTotalBuyArr:
            if c not in s1TotalCodeArr:
                s1TotalCodeArr.append(c)
                s1TotalCodeDict[c] = buyCodeDict[c]
        print('type:', type, 'stock:', s1TotalCodeArr)
        return s1TotalCodeDict, s1TotalCodeArr

    def cook_stock_not_weak_arr(self, date):
        notWeakArr = []
        strength_list_arr = get_strength_day_stock_list(date)
        for s in strength_list_arr:
            if s.weak == 0 and  s.code.lower() not  in notWeakArr:
                notWeakArr.append(s.code.lower())
        print('notWeakArr:',notWeakArr)
        return notWeakArr

    # 特征归一化
    def normalization(self, data):
        # _range = np.max(data) - np.min(data)
        # return (data - np.min(data)) / _range
        normalized_arr = preprocessing.normalize([data])
        print(normalized_arr)
        return normalized_arr

    def cal_stock_support_price(self, weiInfo):
        zsInfo = eval(weiInfo)
        return zsInfo['zg']

    def buy_strategy_s2(self, date):
        self.sysoutp('start buy_strategy_s2')
        realBuyArr = []
        MAX_BUY_COUNT = TRADER_TYPE_S2_MAX_BUY_COUNT
        MIN_BUY_MONEY = TRADER_TYPE_S2_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = TRADER_TYPE_S2_MAX_BUY_MONEY

        totalBuyArr = []
        notWeakArr = self.cook_stock_not_weak_arr(date)
        buyCodeDict2, codeTotalBuyArr2 = self.cook_total_buy_stock(date, '5min', TRADER_TYPE_S2,'l2')
        totalBuyCodeDict = {}
        totalBuyWeightDict = {}
        isL2Find = False
        for s2 in codeTotalBuyArr2:
            stock = s2
            name = str(self.tsds.getStockName(stock))
            if 'ST' in name or "*ST" in name:
                print('------------------------ST or *ST not process:', stock)
                continue
            if stock.lower() in self.sellingStocks:
                continue
            if stock not in notWeakArr:
                print('------------------------WEAK STOCK NOT PROCESS:', stock)
                continue
            totalBuyArr.append(stock)
            totalBuyCodeDict[stock] = buyCodeDict2[stock]
            totalBuyWeightDict[stock] = 0.20
            isL2Find = True
            break
        yhrl_s = '511880.SH'
        if not isL2Find:
            totalBuyArr.append(yhrl_s)
            totalBuyCodeDict[yhrl_s] = 200
            totalBuyWeightDict[yhrl_s] = 0.20

        print('totalBuyArr:', totalBuyArr)
        print('totalBuyWeightArr:', totalBuyWeightDict)
        current_type_buy_count = 0
        for s in totalBuyArr:
            stock = s
            # 备用条件
            con_backup = True
            if con_backup:
                accountInfo = self.getAccountInfo()
                print('账户信息:', accountInfo)
                availableMoney = accountInfo['availableAmount']
                totalMoney = accountInfo['totalAmount']
                if totalMoney > MAX_TOTAL_MONEY:
                    totalMoney = MAX_TOTAL_MONEY
                print('totalMoney:', totalMoney)
                stockBuyWeight = totalBuyWeightDict[stock]
                avgMoney = totalMoney * stockBuyWeight
                print('总金额:', totalMoney, '标的:', stock, '权重:', stockBuyWeight, '可用余额:', availableMoney, '购买:', avgMoney)
                stocksInfo = self.getCurrenHoldStocks()
                print('当前持仓', stocksInfo)
                currentBuyCount = self.getCBCount(stocksInfo, TRADER_TYPE_S2)
                currentBuyCodeArr = self.getCBCodeArr(stocksInfo, TRADER_TYPE_S2)
                print('当前持仓代码', currentBuyCodeArr)
                if stock in currentBuyCodeArr:
                    print('当前持仓含有该股票 ', stock, ' 不再购买1')
                    if self.isRealRun:
                        continue

                if currentBuyCount >= MAX_BUY_COUNT:
                    print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                    break

                if availableMoney < MIN_BUY_MONEY:
                    print('可用资金小于3000，不进行操作.........')
                    time.sleep(3)
                    break

                vacation = MAX_BUY_COUNT - currentBuyCount
                if vacation > 0:
                    buyCash = totalMoney * stockBuyWeight
                    # 如果购买金额超出平均购买金额，按购买金额算
                    if buyCash > availableMoney:
                        buyCash = availableMoney
                    if self.isRealRun:
                        self.buy(stock, buyCash)
                        realBuyArr.append(stock)
                        current_type_buy_count += 1
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                        add_new_hold_stock(code=stock,type=TRADER_TYPE_S2,buyDate=date)
                        time.sleep(3)
                    else:
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
            # 跳出循环，只买一只
            # break
        self.sysoutp('end buy_strategy_master')
        return realBuyArr
    def buy_strategy_s3(self, date):
        self.sysoutp('start buy_strategy_s3')
        realBuyArr = []
        MAX_BUY_COUNT = TRADER_TYPE_S3_MAX_BUY_COUNT
        MIN_BUY_MONEY = TRADER_TYPE_S3_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = TRADER_TYPE_S3_MAX_BUY_MONEY

        totalBuyArr = []
        buyCodeDict2, codeTotalBuyArr2 = self.cook_total_buy_stock(date, '5min', 's3','l1')
        totalBuyCodeDict = {}
        totalBuyWeightDict = {}
        isL2Find = False
        for s2 in codeTotalBuyArr2:
            stock = s2
            # name = str(self.tsds.getStockName(stock))
            # if 'ST' in name or "*ST" in name:
            #     print('------------------------ST or *ST not process:', stock)
            #     continue
            totalBuyArr.append(stock)
            totalBuyCodeDict[stock] = buyCodeDict2[stock]
            totalBuyWeightDict[stock] = 0.20
            isL2Find = True
            # break
        yhrl_s = '511880.SH'
        if not isL2Find:
            totalBuyArr.append(yhrl_s)
            totalBuyCodeDict[yhrl_s] = 200
            totalBuyWeightDict[yhrl_s] = 0.20

        print('totalBuyArr:', totalBuyArr)
        print('totalBuyWeightArr:', totalBuyWeightDict)
        current_type_buy_count = 0
        for s in totalBuyArr:
            stock = s
            # 备用条件
            con_backup = True
            if con_backup:
                accountInfo = self.getAccountInfo()
                print('账户信息:', accountInfo)
                availableMoney = accountInfo['availableAmount']
                totalMoney = accountInfo['totalAmount']
                if totalMoney > MAX_TOTAL_MONEY:
                    totalMoney = MAX_TOTAL_MONEY
                print('totalMoney:', totalMoney)
                stockBuyWeight = totalBuyWeightDict[stock]
                avgMoney = totalMoney * stockBuyWeight
                print('总金额:', totalMoney, '标的:', stock, '权重:', stockBuyWeight, '可用余额:', availableMoney, '购买:', avgMoney)
                stocksInfo = self.getCurrenHoldStocks()
                print('当前持仓', stocksInfo)
                currentBuyCount = self.getCBCount(stocksInfo, TRADER_TYPE_S3)
                currentBuyCodeArr = self.getCBCodeArr(stocksInfo, TRADER_TYPE_S3)
                print('当前持仓代码', currentBuyCodeArr)
                if stock in currentBuyCodeArr:
                    print('当前持仓含有该股票 ', stock, ' 不再购买1')
                    if self.isRealRun:
                        continue

                if currentBuyCount >= MAX_BUY_COUNT:
                    print('当前持仓数量大于等于', MAX_BUY_COUNT, '，今日不进行任何操作......')
                    break

                if availableMoney < MIN_BUY_MONEY:
                    print('可用资金小于3000，不进行操作.........')
                    time.sleep(3)
                    break

                vacation = MAX_BUY_COUNT - currentBuyCount
                if vacation > 0:
                    buyCash = totalMoney * stockBuyWeight
                    # 如果购买金额超出平均购买金额，按购买金额算
                    if buyCash > availableMoney:
                        buyCash = availableMoney
                    if self.isRealRun:
                        self.buy(stock, buyCash)
                        realBuyArr.append(stock)
                        current_type_buy_count += 1
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                        add_new_hold_stock(code=stock,type=TRADER_TYPE_S3,buyDate=date)
                        time.sleep(3)
                    else:
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
            # 跳出循环，只买一只
            # break
        self.sysoutp('end buy_strategy_master')
        return realBuyArr

    def trade_day_sell_all(self, date):
        logArr = []
        stocksInfo = self.getCurrenHoldStocks()
        print('当前持仓:', stocksInfo)
        real_sell = False
        for s in stocksInfo:
            c = s['code']
            a = s['amount']
            p = s['price']
            cp = s['costPrice']
            print('c:', c, 'checking should sell........')
            if c.lower() in self.longHoldingStocks:
                print(c, '###########################IN LONG HOLDING not sell##############################')
                continue

            if cp == 0 or a == 0:
                if self.isRealRun:
                    continue
            if self.isRealRun:
                type,buyDate = self.get_hold_stock_type(c)
                if type == TRADER_TYPE_S3:
                    if c == TRADER_COMMON_STOCK:
                        print('s3')
                        self.sell(c, a)
                        remove_hold_stock(c)
                    else:
                        shouldSell,stockReturn,sellCode = cal_stock_should_sell(code=c,buy_date=buyDate,cur_date=date)
                        if shouldSell:
                            print('s3')
                            self.sell(c, a)
                            remove_hold_stock(c)
                else:
                    self.sell(c, a)
                    remove_hold_stock(c)
                    try:
                        if c.lower() not in self.sellingStocks:
                            self.sellingStocks.append(c.lower())
                    except Exception as e:
                        print(e)
                real_sell = True
            else:
                logArr.append('Sell：' + c + ',Reason:' + 'ALL SELL..')
                print('Sell：' + c + ',Reason:' + 'ALL SELL....')
        return real_sell, logArr
    def get_hold_stock_type(self,stock):
        hold_stock_type_info_arr = get_hold_stock_type(stock)
        type = 's2'
        buyDate= ''
        for type_info in hold_stock_type_info_arr:
            type = type_info.type
            buyDate = type_info.buyDate
            break
        return type,buyDate

    def trade_day_handle_sell(self, date):
        logArr = []
        stocksInfo = self.getCurrenHoldStocks()
        print('当前持仓:', stocksInfo)
        for s in stocksInfo:
            c = s['code']
            a = s['amount']
            p = s['price']
            cp = s['costPrice']
            print('c:', c, 'checking should sell........')
            # holding_list = get_stock_record_info(c)
            # holding_dict = {}
            # for hl in holding_list:
            #    holding_dict[hl.code.lower()] = hl.type
            # print('holding_dict:', holding_dict)
            if c.lower() in self.longHoldingStocks:
                print(c, '###########################IN LONG HOLDING not sell##############################')
                continue
            if cp == 0 or a == 0:
                continue
            currentPrice = self.getCurrentPrice(c.lower())
            cPercent = (currentPrice / cp - 1) * 100
            shouldStopLoss = cPercent <= -10 and currentPrice != 0
            shouldStopRise = cPercent >= 20 and currentPrice != 0

            isMACDSell = False  # self.stock_macd_con_sell(c,date)
            isSupportLowerSell = False
            suppCodeInfoList = get_daily_holiding_stock_record(c.lower())
            for x in suppCodeInfoList:
                suppPrice = x.suppPrice
                print('code:', c, 'suppPrice:', suppPrice)
                if currentPrice < eval(suppPrice):
                    isSupportLowerSell = True
            bArr = []
            cBuyList = get_buy_stock_by_date(date, c)
            for bs in cBuyList:
                bArr.append(bs.code)
            if len(bArr) > 0:
                print(c, ' 在下跌过程中产生买点，不卖@')
                logArr.append('Hold:' + c + 'REASON:下跌过程中产生买点')
                continue

            csellList = get_sell_stock_by_date(date, c)
            cArr = []
            for cs in csellList:
                cArr.append(cs.subType)
            print('sell list:', cArr, 'cPercent:', cPercent, 'shouldStopLoss:', shouldStopLoss, 'shouldStopRise:',
                  shouldStopRise, 'isMACDSell:', isMACDSell, 'isSupportLowerSell:', isSupportLowerSell)
            if len(cArr) > 0 or shouldStopLoss or shouldStopRise or isMACDSell or isSupportLowerSell:
                if self.isRealRun:
                    self.sell(c, a)
                else:
                    logArr.append('Sell：' + c + ',Reason:' + 'TRADER_TYPE_MASTER SELL..')
                    print('Sell：' + c + ',Reason:' + 'TRADER_TYPE_MASTER SELL....')
        return logArr

    def recording_daily_logs(self, logsArr, isRecordToDB, date):
        if isRecordToDB and len(logsArr) > 0:
            delete_daily_log_record(date)

        for log in logsArr:
            if isRecordToDB:
                create_daily_log_record(date, log)

    def recording_daily_info(self, totalBuyArr, isRecodToDB, date):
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
        accountInfoDict = {}
        delete_daily_money_amount_record(self.tsds.getCurrentDate())
        # 更新每天账户金额
        accountInfo = self.getAccountInfo()
        availableMoney = accountInfo['availableAmount']
        totalMoney = accountInfo['totalAmount']
        create_daily_money_amount_record(self.tsds.getCurrentDate(), totalMoney, availableMoney)
        accountInfoDict['totalMoney'] = totalMoney
        accountInfoDict['availableMoney'] = availableMoney
        print('更新完成 OK...')
        return accountInfoDict

    def getCBCodeArr(self, stocksInfo, TRADE_TYPE):
        codeArr = []
        for x in stocksInfo:
            if x['costPrice'] > 0 and x['code'].lower() not in self.longHoldingStocks:
                holding_list = get_hold_stock_type(x['code'].lower())
                holding_dict = {}
                for hl in holding_list:
                   holding_dict[hl.code.lower()] = hl.type
                print('holding_dict:', holding_dict)
                if x['code'].lower() in holding_dict.keys() and holding_dict[x['code'].lower()] == TRADE_TYPE:
                    codeArr.append(x['code'].lower())
        return codeArr

    def getCBCount(self, stocksInfo, TRADE_TYPE):
        cbCount = 0
        for x in stocksInfo:
            if x['costPrice'] > 0 and x['code'].lower() not in self.longHoldingStocks:
                holding_list = get_hold_stock_type(x['code'].lower())
                holding_dict = {}
                for hl in holding_list:
                   holding_dict[hl.code.lower()] = hl.type
                print('holding_dict:', holding_dict)
                if x['code'].lower() in holding_dict.keys() and holding_dict[x['code'].lower()] == TRADE_TYPE:
                    cbCount += 1
        print('当前持仓数量:', cbCount)
        return cbCount

    def processBuy(self, date):
        return self.esrank.processBuy(date)

    def processBuy2(self, date):
        oriBuyArr = self.esrank.processBuy(date)
        return self.sorted_stocks_list_hangye_open_rate(oriBuyArr)

    def processBuy3(self, date, buyType):
        oriBuyArr = self.esrank.processBuyByType(date, buyType)
        return self.sorted_stocks_list_hangye_open_rate(oriBuyArr)

    def sigmoid(self, z):
        return 1 / (1 + np.exp(-z))

    def guiyihua(self, num):
        # num_gyh = preprocessing.normalize([num])
        # print(num_gyh)
        print('guiyihua....')

    def sorted_stocks_list_hangye_open_rate(self, stock_list):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:
            try:
                rise, k = self.eshangye.getHangYeInfo(stock)
                # 行业涨幅小于等于0
                if rise <= 0:
                    continue
                hangye_count = len(hy_get_day_record3(self.tsds.getCurrentDate(), k))
                stockOpenRate = self.isStockNormalOpenRate(stock, self.tsds.getCurrentDate())
                print('行业出现次数：', hangye_count)
                stock_dict[stock] = self.sigmoid(rise) * \
                                    self.sigmoid(self.tsds.getStockMarketValue(stock)) * \
                                    self.sigmoid(stockOpenRate) * \
                                    self.sigmoid(self.esrank.getStockBuyRank(stock, self.tsds.getCurrentDate())) * \
                                    self.sigmoid(hangye_count / 100)
            except Exception as e:
                print('rank code', stock, 'error..........')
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

    def analysis_stock_date_return(self, date, freq, type):
        total_count = 0
        up_count = 0
        down_count = 0
        total_rise = 0
        stock_return_dict = {}
        totalBuyArr = get_signal_day_stock_list(date=date, freq=freq, type=type)
        if date == self.tsds.getCurrentDate():
            codeArr = []
            for s in totalBuyArr:
                if s.code not in codeArr and int(s.score) >= 1:
                    codeArr.append(s.code)
            sort_code_arr = self.eshangye.getCurrentPriceStockSortedArr2(codeArr)
            for scr in sort_code_arr:
                stock_daily_return = scr[1]
                total_count += 1
                total_rise += stock_daily_return
                if stock_daily_return >= 0:
                    up_count += 1
                else:
                    down_count += 1
            print('total_count:', total_count, 'total_rise:', total_rise, 'up_count:', up_count, 'down_count:',
                  down_count)
            return sort_code_arr
        else:
            dateTS = self.tsds.formatDateTS(date)
            for s in totalBuyArr:
                if int(s.score) >= 1:
                    stock_daily_return = self.tsds.getStockDateReturn(s.code, dateTS)
                    total_count += 1
                    total_rise += stock_daily_return
                    if stock_daily_return >= 0:
                        up_count += 1
                    else:
                        down_count += 1
                    stock_return_dict[s.code] = stock_daily_return
            sort_lists = sorted(stock_return_dict.items(), key=lambda e: e[1], reverse=True)
            print('sort_lists:', sort_lists)
            print('total_count:', total_count, 'total_rise:', total_rise, 'up_count:', up_count, 'down_count:',
                  down_count)
        return sort_lists

    def rank_stock_to_db(self, date, freq, type):
        buyCodePriceDict, buyCodeArr = self.filter_master_can_buy_code_arr(date, freq, type)
        rank = 0
        for c in buyCodeArr:
            rank = rank + 1
            create_daily_rank_stock(c, date, rank, freq, type)

    def getStockTorRate(self, code, date):
        df = self.eshangye.get_code_k_line2(code,
                                            'D')  # self.getStockInfoFreqFactors(code=code,startDate=self.getStartByEdate(date,5),endDate=date,freq='D')
        tor = df['turnover_rate'].values[-1]
        last_close = df['close'].values[-1]
        vol = df['vol'].values[-1]
        print('tor:', tor)
        return tor, last_close, vol


if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    date = '2023-01-31'
    try:
        est = ESTraderMasterSina8(True)
        # est.rank_stock_to_db(date)
        # est.analysis_stock_date_return(date,'5min','s1sc')
        # est.filter_master_can_buy_code_arr(date,'5min','s2sc')
        est.trade_day(date)
    except Exception as e:
        print(e)
        est = ESTraderMasterSina8(True)
        # est.analysis_stock_date_return(date, '5min', 's1sc')
        # est.rank_stock_to_db(date)
        # est.filter_master_can_buy_code_arr(date,'5min','s2sc')
        est.trade_day(date)

    # add_new_hold_stock('002096.sz', 's3', '2022-01-05')