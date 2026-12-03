from datetime import datetime
from time import sleep
import pandas as pd
import talib as ta

from ESHangYe import ESHangYe
from ESRank import ESRank
from db.basic.DailyHoldingMoneyAmountModel import create_day_record as create_daily_money_amount_record
from db.basic.DailyHoldingMoneyAmountModel import delete_daily_money_amount_record as delete_daily_money_amount_record
from db.basic.LongHoldingStockRecordModel import get_long_holding_stock_list
from db.basic.MyHoldStockInfoModel import *
from db.basic.TradingS_Constant import *
from db.basic.TwoLevelUniverseyqModel import get_universe_day_stock_list
from ocr.east_money import *
from ts_data_source import TSDataSource
from ts_trading_s import TSTradingS
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list2
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list26
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list62
from push.push_mail import send_qq_mail
from AStockScheduler import AStockScheduler
from db.basic.YQHoldingStockModel import create_holding_record
from db.basic.YQHoldingStockModel import delete_holding_stock
from db.basic.YQHoldingStockModel import get_holding_stock_record_info
from ts_hx_finder_c1_cdb2 import buy_sell as c1_buy_sell
from ts_hx_finder_c1_cdb2 import make_fenxing
from YQQJT2026_8 import analysis_lines25
from YQQJT2026_8 import restore_lines
from YQQJT2026_8 import get_pivot
from YQQJT2026_8 import zs_arr_str
from YQQJT2026_8 import str_to_date
from YQQJT2026_8 import filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real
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

#####26UPDATE
#####收盘价跌破zg 1个点 止损
#####盘中价格突破zg 3个点买入
#####收盘生成新中枢1.中枢扩展 卖出 2.生成新中枢 卖出
class YQTrader:
    def __init__(self, isRealRun):
        self.emc = getClient()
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
        self.buy_code_arr = []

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
        if amount < 100:
            resp = '没有足够的金额'
            return resp
        buyCode = code.split('.')[0]
        resp = self.emc.submit(amount, stockPrice, 'B', buyCode, stockName)
        r = eval(resp)
        # if r['Message'] == '委托价格超过涨停价格':
        #     self.emc.submit(amount, price, 'B', buyCode, stockName)
        print(resp)
        return resp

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

    def isStocTodayRise(self, code, date):
        riseRate = 0
        cook_code = code.split('.')[1].lower() + code.split('.')[0]
        if cook_code in self.preCodeArrPriceDict.keys():
            infoDict = self.preCodeArrPriceDict[cook_code]
            riseRate = (infoDict['today_current'] / infoDict['last_close'] - 1) * 100
        return riseRate


    def getStockName(self, code):
        return self.tsds.getStockName(code)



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

    def getCurrenHoldStocks2(self):
        stocks = []
        msg = ''
        try:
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
                sDict['amount'] = s['Kysl']
                sDict['price'] = float(s['Zxjg'])
                sDict['costPrice'] = float(s['Cbjg'])
                stocks.append(sDict)
            print(stocks)
        except Exception as e:
            msg = 'error'
            print(e)
        return stocks,msg

    # 当前持有股票数量，金额
    def getAccountInfo(self):
        return self.getAssets()



    def trade_day(self, standByCodeArr):
        print('---- trading start----')
        sortedBuyArr = standByCodeArr
        if len(sortedBuyArr) > 0:
            for buy_stock_code in sortedBuyArr:
                #提前检查
                date = self.tsds.getCurrentDate2()
                code = buy_stock_code
                dft = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(date, 250 * 2 * 2 * 2), date,
                                            '1min', 8)
                df1 = self.eshangye.get_code_k_line(code, '1min')
                dft = pd.concat([dft, df1], ignore_index=True)
                print('dft:', dft)
                # dft = dft.dropna().reset_index()
                freq = '1min'
                print('Start make fenxing')
                fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
                print('end make fenxing')
                fx_df_0 = fx_df.copy()
                fx_df_1 = fx_df.copy()
                fx_df_2 = fx_df.copy()
                fx_df_3 = fx_df.copy()
                df1, lines, pro_a, trails, buyList = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0,
                                                              lines=[])
                df1_l1, lines_l1, pro_a_l1, trails_l1, buyList_l1 = c1_buy_sell(code=code, date=date, dft=fx_df_1,
                                                                             freq=freq, level=1, lines=lines)
                df1_l2, lines_l2, pro_a_l2, trails_l2, buyList_l2 = c1_buy_sell(code=code, date=date, dft=fx_df_2,
                                                                             freq=freq, level=2,
                                                                              lines=lines_l1)

                con1 = lines_l2[-1]['start_price'] < lines_l2[-1]['end_price']
                con2 = len(pro_a_l2) > 0
                #不考虑高级别
                con3 = False
                con4 = False
                if len(pro_a_l1) > 0:
                    last_5min_zs = eval(pro_a_l1[-1])
                    last_5min_zs_zg = float(last_5min_zs['zg'])
                    if float(lines[-1]['start_price']) > last_5min_zs_zg:
                        con4 = True
                l30min_level_last_line = lines_l2[-1]
                new_5min_level_lines = analysis_lines25('5min', l30min_level_last_line, lines_l1)
                if len(new_5min_level_lines) <= 3:
                    con3 = True
                    send_qq_mail('PRE CHECK BUY: '+buy_stock_code,'Last Line up:'+str(con1)+'\n pro_a_l2 len >0:'+str(con2)+'\n new_5min_lines len < 3:'+str(con3)+'\n 1min line above 5min zs zg:'+str(con4))
                elif len(new_5min_level_lines) > 3:
                    # 同级别重构中枢
                    new_5min_level_lines_re = restore_lines(new_5min_level_lines[::-1])
                    re_generate_new_5min_zs_arr, tails = get_pivot(new_5min_level_lines_re)
                    five_min_sub_zs_arr = zs_arr_str(re_generate_new_5min_zs_arr, fx_df_3)

                    if len(five_min_sub_zs_arr) > 1 or len(new_5min_level_lines) >= 9:
                        con3 = False
                    else:
                        con3 = True

                    send_qq_mail('PRE CHECK BUY: ' + buy_stock_code,
                                 'Last Line up:' + str(con1) + '\n pro_a_l2 len > 0:' + str(
                                     con2) + '\n new_5min_lines len < 3:' + str(con3)+'\n new_5min_lines len:'+str(len(new_5min_level_lines))+'\n new_5min_zs len:'+str(len(five_min_sub_zs_arr))+'\n 1min line above 5min zs zg:'+str(con4))
                if con1 and con2 and con3 and con4:
                    self.trade_day_pre_sell()
                    sleep(3)
                    buyWeight = 0.2
                    last_zs = eval(pro_a_l2[-1])
                    last_zs_zg = float(last_zs['zg'])
                    current_price = self.getCurrentPrice(code=code)
                    accountInfo = self.getAccountInfo()
                    availableMoney = accountInfo['availableAmount']
                    totalMoney = accountInfo['totalAmount']
                    stocksInfo = self.getCurrenHoldStocks()
                    print('当前持仓', stocksInfo)
                    currentBuyCount = self.getCBCount(stocksInfo)
                    currentBuyCodeArr = self.getCBCodeArr(stocksInfo)
                    print('当前持仓代码', currentBuyCodeArr)
                    if buy_stock_code.lower() in currentBuyCodeArr:
                        print('已经准备购买该股票 ', buy_stock_code, ' 不再购买1')
                        if self.isRealRun:
                            continue
                    if len(currentBuyCodeArr) >= 1:
                        print('持仓量为： ', len(currentBuyCodeArr), ' 不再购买')
                        if self.isRealRun:
                            continue
                    buy_m = totalMoney * buyWeight
                    real_buy_m = min(buy_m,availableMoney)
                    resp = self.buy(buy_stock_code, real_buy_m)
                    send_qq_mail('>>>>BUY STOCK:','code:'+buy_stock_code+'buy resp:'+resp)
                    sleep(3)
        print('---- trading end----')
        return sortedBuyArr

    def trade_day_sell(self):
        hold_stocks = self.getCurrenHoldStocks()
        for h_stock in hold_stocks:
            code = h_stock['code']
            hold_amount = h_stock['amount']
            if int(hold_amount) > 0:
                if self.checkStockShouldSell(code=code):
                    print('SELL CODE:'+code)
                    # self.sell(code,h_stock['amount'])
                    # send_qq_mail('SELL CODE:'+code,'Lower zs zg!')

    def trade_day_pre_sell(self):
        hold_stocks = self.getCurrenHoldStocks()
        for h_stock in hold_stocks:
            code = h_stock['code']
            if code == '511880.SH' or code == '511880.SZ':
                self.sell(code, h_stock['amount'])
                send_qq_mail('SELL CODE:' + code, 'FOR BUY NEW STOCK!')
    def getMACDCurrentBuy1SortedArr(self,date):
        codePriceDict = {}
        #先做buy3
        buy3_stocks = get_universe_day_stock_list62(date=date,type='buy3')
        for s in buy3_stocks:
            code = s.code
            if s.firstUpZSZD == '':
                continue
            codePriceDict[code] = float(1.0)

        sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)
        sort_code_arr = []
        for s in sort_lists:
            sort_code_arr.append(s[0].upper())
        print('sort_code_arr:', sort_code_arr)
        send_qq_mail('BUY_SIGNAL:',str(sort_code_arr))
        print('up_zs_code_arr:',sort_code_arr)
        return sort_code_arr

    def filterUpZSZGStocks2(self,date,type):
        up_zs_code_arr = []
        #先做buy3
        buy3_stocks = get_universe_day_stock_list62(date=date,type=type)
        for s in buy3_stocks:
            code = s.code
            if s.lastZS == '':
                continue
            if s.isEnterZSLineGG != '1':
                continue
            down_zs_size = int(1)
            zg_price = float(eval(s.lastZS)['zg'])
            cur_price = float(self.eshangye.getCurrentPrice(code))
            df =  self.tsds.getStockInfoFreq(code=code,startDate='20190101',endDate=date,freq='D')
            last_close_price = float(df['close'].values[-1])
            con1 = down_zs_size >= 1
            con2 = last_close_price < zg_price
            con3 = cur_price >= zg_price * 1.0002
            #大于3个点介入
            con4 = cur_price / last_close_price >= 1.05
            if  con1 and con2 and con3:
                up_zs_code_arr.append(code)
        send_qq_mail('BUY_SIGNAL:',str(up_zs_code_arr))
        print('up_zs_code_arr:',up_zs_code_arr)
        return up_zs_code_arr


    def filterUpZSZGStocks3(self,date,type):
        up_zs_code_arr = []
        #先做buy3
        buy3_stocks = get_universe_day_stock_list62(date=date,type=type)
        for s in buy3_stocks:
            code = s.code
            if s.lastZS == '':
                continue
            if s.isEnterZSLineGG != '1':
                continue
            down_zs_size = int(1)
            zg_price = float(eval(s.lastZS)['zg'])
            cur_price = float(self.eshangye.getCurrentPrice(code))
            df =  self.tsds.getStockInfoFreq(code=code,startDate='20190101',endDate=date,freq='D')
            last_close_price = float(df['close'].values[-1])
            con1 = down_zs_size >= 1
            con2 = last_close_price < zg_price
            con3 = cur_price >= zg_price * 1.0002
            #大于3个点介入
            con4 = cur_price / last_close_price >= 1.05
            if  con1 and con2 and con3:
                up_zs_code_arr.append(code)
        send_qq_mail('BUY_SIGNAL:',str(up_zs_code_arr))
        print('up_zs_code_arr:',up_zs_code_arr)
        return up_zs_code_arr


    def sysoutp(self, str):
        print('==============================================' + str + '==============================================')




    def buy_strategy_s2(self, date):
        self.sysoutp('start buy_strategy_s2')
        realBuyArr = []
        MAX_BUY_COUNT = TRADER_TYPE_S2_MAX_BUY_COUNT
        MIN_BUY_MONEY = TRADER_TYPE_S2_MIN_BUY_MONEY
        MAX_TOTAL_MONEY = TRADER_TYPE_S2_MAX_BUY_MONEY

        totalBuyArr = []
        # notWeakArr = self.cook_stock_not_weak_arr(date)
        totalBuyWeightDict = {}
        totalStockSupportPirceDict = {}
        codeTotalBuyArr2 = []
        # tlcursor = get_tl_stock_list2(date=date)
        tlcursor = get_universe_day_stock_list(date=date,filterMode='real',l1freq='60min')
        for t in tlcursor:
            if t.code not in codeTotalBuyArr2:
                codeTotalBuyArr2.append(t.code)
                totalStockSupportPirceDict[t.code] = float(t.supportPrice)
        for s2 in codeTotalBuyArr2:
            stock = s2
            totalBuyArr.append(stock)
            totalBuyWeightDict[stock] = 0.2
        print('totalBuyArr:', totalBuyArr)
        print('totalBuyWeightArr:', totalBuyWeightDict)
        totalBuyArr = self.eshangye.getCurrentPriceStockSortedArr(totalBuyArr)
        print('totalBuyArr sort:', totalBuyArr)
        current_type_buy_count = 0
        for s in totalBuyArr:
            stock = s
            name = str(self.tsds.getStockName(stock))
            if 'ST' in name or "*ST" in name:
                print('------------------------ST or *ST not process:', stock)
                continue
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
                if stock.lower() in self.buy_code_arr:
                    print('已经准备购买该股票 ', stock, ' 不再购买1')
                    if self.isRealRun:
                        continue

                if stock.lower() in currentBuyCodeArr:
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
                        cprice = self.getCurrentPrice(stock.lower())
                        if stock in totalStockSupportPirceDict.keys():
                            if cprice < totalStockSupportPirceDict[stock]:
                                print('价格低于支撑位，取消购买！')
                                continue
                        self.buy_code_arr.append(stock.lower())
                        self.buy(stock, buyCash)
                        realBuyArr.append(stock)
                        current_type_buy_count += 1
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
                        add_new_hold_stock(code=stock,type=TRADER_TYPE_S2,buyDate=date)
                        time.sleep(3)
                        # break
                        # currentBuyCount2 = self.getCBCount(stocksInfo, TRADER_TYPE_S2)
                        # if currentBuyCount2 > currentBuyCount:
                        #     break
                    else:
                        print('BuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuyBuy：' + stock + 'money:' + str(buyCash))
            # 跳出循环，只买一只
            # break
        self.sysoutp('end buy_strategy_master')
        return realBuyArr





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

    def getCBCodeArr(self, stocksInfo):
        codeArr = []
        for x in stocksInfo:
            if x['costPrice'] > 0 and x['code'].lower() not in self.longHoldingStocks:
                 codeArr.append(x['code'].lower())
        return codeArr

    def getCBCount(self, stocksInfo):
        cbCount = 0
        for x in stocksInfo:
            if x['costPrice'] > 0 and x['code'].lower() not in self.longHoldingStocks:
                cbCount += 1
        print('当前持仓数量:', cbCount)
        return cbCount

    def updateHodingStocks(self):
        delete_holding_stock()
        holding_list = self.getCurrenHoldStocks()
        for x in holding_list:
            code = x['code']
            if code == '511880.SH':
                continue
            buyDate = self.emc.getHoldStockBuyDate(code=code)
            print('buyDate:',buyDate)
            dft = self.tsds.getStockInfoFreq(code=code, startDate=self.tsds.getStartByEdate2(buyDate, 250 * 2 * 2 * 2), endDate=buyDate,
                                        freq='1min', page=12)
            freq = '1min'
            print('Start make fenxing')
            fx_df = make_fenxing(code=code, date=buyDate, dft=dft, freq=freq)
            print('end make fenxing')
            fx_df_0 = fx_df.copy()
            fx_df_1 = fx_df.copy()
            fx_df_2 = fx_df.copy()
            df1, lines, pro_a, trails, buy_list = c1_buy_sell(code=code, date=buyDate, dft=fx_df_0, freq=freq, level=0,
                                                              lines=[])
            df1_l1, lines_l1, pro_a_l1, trails_l1, buy_list = c1_buy_sell(code=code, date=buyDate, dft=fx_df_1, freq=freq,
                                                                          level=1,
                                                                          lines=lines)
            df1_l2, lines_l2, pro_a_l2, trails_l2, buyList_l2 = c1_buy_sell(code=code, date=buyDate, dft=fx_df_2,
                                                                            freq=freq, level=2,
                                                                            lines=lines_l1)
            supportPrice = '0'
            if len(pro_a_l2) > 0:
                last_zs = eval(pro_a_l2[-1])
                supportPrice = last_zs['zg']
                create_holding_record(code=str(code), buyDate=str(buyDate), supportPrice=str(supportPrice), type='buy3', signal='HOLD',signalMark='')
    def checkStockShouldSell(self,code):
        hold_code_cursor = get_holding_stock_record_info(code=code)
        for h_code in hold_code_cursor:
            today_df = self.eshangye.get_code_k_line(stockcode=code,freq='1min')
            if len(today_df) > 5:
                pre2_1min_price = float(today_df['close'].values[-4])
                pre1_1min_price = float(today_df['close'].values[-3])
                cur_1min_price = float(today_df['close'].values[-2])
                supportPrice = float(h_code.supportPrice)
                print('code:',code,'curPrice:',cur_1min_price,'supportPrice:',supportPrice)
                if pre2_1min_price  < supportPrice and pre1_1min_price  < supportPrice and cur_1min_price < supportPrice:
                    return True
        return False


    def isZSEquals(self,zs1,zs2):
        con1 = zs1['zd'] == zs2['zd']
        con2 = zs1['zg'] == zs2['zg']
        con3 = zs1['dd'] == zs2['dd']
        con4 = zs1['gg'] == zs2['gg']
        return  con1 and con2 and con3 and con4





    def analysisStock(self,code,date):
        dft = self.tsds.getStockInfoFreq(code=code, startDate=self.tsds.getStartByEdate2(date, 250 * 2 * 2 * 2),
                                         endDate=date,
                                         freq='1min', page=6)
        freq = '1min'
        print('Start make fenxing')
        fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
        print('end make fenxing')
        fx_df_0 = fx_df.copy()
        fx_df_1 = fx_df.copy()
        fx_df_2 = fx_df.copy()
        df1, lines, pro_a, trails, buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0,
                                                          lines=[])
        df1_l1, lines_l1, pro_a_l1, trails_l1, buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_1, freq=freq,
                                                                      level=1,
                                                                      lines=lines)
        return df1_l1, lines_l1, pro_a_l1, trails_l1, buy_list,lines

def auto_trade(now: datetime):
    tsds = TSDataSource()
    date = tsds.getCurrentDate2()

    try:
        est = YQTrader(True)
        # est.filterUpZSZGStocks2(date=date,type='day_buy3')
        send_qq_mail('Filter isEnterZSLineGG1 > 1', 'START')
        standByCodeArr = filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date=date,type='day_buy3',isEnterZSLineGG1='1')
        # est.trade_day(standByCodeArr)
        send_qq_mail('Filter isEnterZSLineGG1 > 2', 'START')
        standByCodeArr =filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date=date, type='day_buy3', isEnterZSLineGG1='2')
        # est.trade_day(standByCodeArr)
        standByCodeArr = filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date=date, type='day_buy3',
                                                                               isEnterZSLineGG1='3')
        send_qq_mail('Filter', 'ALL END')
    except Exception as e:
        print(e)
        est = YQTrader(True)
        # est.filterUpZSZGStocks2(date=date,type='day_buy3')
        send_qq_mail('Filter isEnterZSLineGG1 > 1', 'START')
        standByCodeArr = filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date=date, type='day_buy3',
                                                                               isEnterZSLineGG1='1')
        # est.trade_day(standByCodeArr)
        send_qq_mail('Filter isEnterZSLineGG1 > 2', 'START')
        standByCodeArr = filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date=date, type='day_buy3',
                                                                               isEnterZSLineGG1='2')
        standByCodeArr = filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date=date, type='day_buy3',
                                                                               isEnterZSLineGG1='3')
        # est.trade_day(standByCodeArr)
        send_qq_mail('Filter', 'ALL END')



def updateHolding(now: datetime):
    try:
        est = YQTrader(True)
        est.updateHodingStocks()
        send_qq_mail('Update holding stocks Succ','Update holding stocks Succ')
    except Exception as e:
        print(e)
        try:
            est = YQTrader(True)
            est.updateHodingStocks()
            send_qq_mail('Update holding stocks Succ','Update holding stocks rety Succ')
        except Exception as e:
            try:
                est = YQTrader(True)
                est.updateHodingStocks()
                send_qq_mail('Update holding stocks Fail retry2', 'Update holding stocks  retry2 Succ')
            except Exception as e:
                est = YQTrader(True)
                est.updateHodingStocks()
                send_qq_mail('Update holding stocks Fail retry2', 'Update holding stocks  retry3')



def aoto_trade_sell(now: datetime):
    try:
        est = YQTrader(True)
        est.trade_day_sell()
    except Exception as e:
        print(e)
def start_robot():
    scheduler = AStockScheduler()
    scheduler.add_job_every_3min(auto_trade)
    scheduler.add_daily_update_holding_job(updateHolding)
    scheduler.add_daily_update_holding_job2(updateHolding)
    scheduler.add_job_every_5sec(aoto_trade_sell)
    scheduler.start()
    while True:
        sleep(60)

if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    # filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date='20260909', type='day_buy3', isEnterZSLineGG1='1')
    # est = YQTrader(True)
    # ts = ['002528.SZ','000711.SZ']
    # est.trade_day(ts)
    # est.updateHodingStocks()
    # est.filterUpZSZGStocks2(date='20',type='day_buy3')
    # est.trade_day('20260409')
    # isSell,reason = est.checkStockShouldSell('000657.SZ','20260209','20260214')
    # print('isSell:',isSell,'reason:',reason)
    # est.trade_day('20260101')
    # est.filterUpZSZGStocks('20260224')
    # est.updateHodingStocks()
    # est.filterUpZSZGStocks2(date='20260126',type='buy2')
    start_robot()
    # auto_trade(now=datetime.now())