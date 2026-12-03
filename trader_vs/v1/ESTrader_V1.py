import jqdatasdk as jq
import requests
import json
from datetime import  datetime,timedelta
from ts_trading_s import TSTradingS
from ts_hx_finder import  buy_sell
from ts_data_source import TSDataSource
from db.basic.TSBuySellRecordModel import get_day_record as ts_get_day_record
from db.basic.TSBuySellRecordModel import get_stock_record_info as ts_get_stock_record_info
import time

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
class ESTrader:
    def __init__(self,isRealRun):
        print('init jq')
        jq.auth('18811797388', 'YU8162516yu')
        self.baseUrl = 'http://123.57.84.73:3000/api/'
        self.authToken=""
        self.login()
        self.tadings = TSTradingS()
        self.tsds = TSDataSource()
        self.isRealRun = isRealRun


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
        pricedf = jq.get_price(nCode, end_date=self.tsds.getCurrentDate(), frequency='1d', fq='pre', count=1)
        currentPrice = pricedf['close'][0]
        print('currentPrice：',currentPrice)
        return currentPrice

    def getStockName(self,code):
        return self.tsds.getStockName(code)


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

    #{"totalRecords":4,"data":[{"stockCode":"600610","name":"中毅达","exchange":"sh","abbreviation":"zyd","totalVolume":100,"price":12.400,"availableVolume":0,"costPrice":12.390,"profit":0.98,"rate":0.000000},{"stockCode":"601456","name":"国联证券","exchange":"sh","abbreviation":"glzq","totalVolume":0,"price":14.620,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.015983},{"stockCode":"601688","name":"华泰证券","exchange":"sh","abbreviation":"htzq","totalVolume":0,"price":15.810,"availableVolume":0,"costPrice":0,"profit":0,"rate":0.001901},{"stockCode":"300059","name":"东方财富","exchange":"sz","abbreviation":"dfcf","totalVolume":0,"price":30.500,"availableVolume":0,"costPrice":0,"profit":0,"rate":-0.014858}],"extraData":null}
    #{"totalAmount":1301.56,"availableAmount":61.46,"withdrawableAmount":61.46,"frozenAmount":0.00}
    #{'totalAmount': 20028.0, 'availableAmount': 5583.9, 'withdrawableAmount': 5583.9, 'frozenAmount': 0.0}
    def trade_day(self):
        print('---- trading start----')
        stocksInfo = self.getCurrenHoldStocks()
        print('当前持仓:',stocksInfo)
        sellList = self.processSell()
        print('需要卖出:',sellList)
        totalBuyArr = self.processBuy()
        print('totalBuyArr:', totalBuyArr)
        for s in stocksInfo:
            c = s['code']
            a = s['amount']
            p = s['price']
            cp = s['costPrice']
            if cp == 0 or a == 0:
                continue

            #print('c:', c)
            #是否在卖的列表
            if c in sellList:
                if self.isRealRun:
                    self.sell(c, a)
                    time.sleep(3)
                else:
                    print('TESTING: sell stock ', c, 'and REASON ', 'CL-SELL')
            #cRise = 0
            #if cp!=0:
            #    cPercent = (p / cp - 1) * 100
            #    cRise = cPercent
            #print('cRise:',cRise,"%")
            #是否开盘顶分型  盈利1.5个点就卖出(以稳为主)
            isTop120min = self.tadings.isMountainTop(code=c,date=self.tsds.getCurrentDate(),freq='60min')
            isTop1Day = self.tadings.isMountainTop(code=c,date=self.tsds.getCurrentDate(),freq='D')
            if isTop120min or  isTop1Day:
                if self.isRealRun:
                    self.sell(c,a)
                    #if c in totalBuyArr:
                    #    totalBuyArr.remove(c)
                    time.sleep(3)
                else:
                    print('TESTING: sell stock ',c,'and REASON ','60M-MOUNTAIN OR 1 DAY-MOUNTAIN')

            shouldStopLoss = False
            if cp!=0:
                cPercent = (p / cp - 1) * 100
                shouldStopLoss = cPercent <= -10.1
            if shouldStopLoss:
                if self.isRealRun:
                    self.sell(c, a)
                    time.sleep(3)
                else:
                    print('TESTING: sell stock ', c, 'and REASON ', 'LOSS AT MAX-10.1')

            #是否需要止损
            rList =  ts_get_stock_record_info(c)
            #print('rList:',rList)
            supportPrice = 0
            if len(rList) > 0:
                supportPrice = float(rList[0].sPrice)
                print('supportPrice')
                isShouldStopLowLoss = p <= round(supportPrice * 0.97,2)
                if isShouldStopLowLoss and c not in totalBuyArr:
                    if self.isRealRun:
                        self.sell(c, a)
                        time.sleep(3)
                    else:
                        print('TESTING: sell stock ', c, 'and REASON ', 'LOSS AT LOWEST-SUPPORT')
        #休息5s 等成交
        time.sleep(5)
        realBuyArr = []
        MAX_BUY_COUNT = 3
        MIN_BUY_MONEY = 3000
        for stock in totalBuyArr:
            accountInfo = self.getAccountInfo()
            print('账户信息:', accountInfo)
            availableMoney = accountInfo['availableAmount']
            totalMoney = accountInfo['totalAmount']
            avgMoney = totalMoney / MAX_BUY_COUNT
            print('总金额:',totalMoney,'可用余额:', availableMoney,'平均购买:',avgMoney)
            stocksInfo = self.getCurrenHoldStocks()
            print('当前持仓', stocksInfo)
            currentBuyCount = self.getCBCount(stocksInfo)
            currentBuyCodeArr = self.getCBCodeArr(stocksInfo)
            print('当前持仓代码',currentBuyCodeArr)
            if stock in currentBuyCodeArr:
                print('当前持仓含有该股票 ',stock,' 不再购买')
                continue

            if currentBuyCount >= MAX_BUY_COUNT:
                print('当前持仓数量大于等于3，今日不进行任何操作......')
                break
            if availableMoney < MIN_BUY_MONEY:
                print('可用资金小于3000，不进行操作.........')
                time.sleep(3)
                continue

            vacation = 3 - currentBuyCount
            if vacation>0:
                buyCash = availableMoney / vacation
                #如果购买金额超出平均购买金额，按购买金额算
                if buyCash > avgMoney:
                    buyCash = avgMoney
                if self.isRealRun:
                    self.buy(stock,buyCash)
                else:
                    print('TESTING:buy stock:', stock, 'money:', buyCash)
                realBuyArr.append(stock)
            #休息3s
            time.sleep(3)
        return realBuyArr

    def getCBCodeArr(self,stocksInfo):
        codeArr = []
        for x in stocksInfo:
            if x['costPrice'] > 0:
                codeArr.append(x['code'])
        return codeArr

    def getCBCount(self,stocksInfo):
        cbCount = 0
        for x in stocksInfo:
            if x['costPrice'] > 0:
                cbCount +=1
        print('当前持仓数量:',cbCount)
        return cbCount

    def processBuy(self):
        buyList = ts_get_day_record(self.tsds.getCurrentDate())
        totalBuyArr = []
        for r in buyList:
            if r.code not in totalBuyArr:
                isTop120min = self.tadings.isMountainTop(code=r.code, date=self.tsds.getCurrentDate(),
                                                         freq='60min')
                isTop1Day = self.tadings.isMountainTop(code=r.code, date=self.tsds.getCurrentDate(), freq='D')
                if isTop120min:
                    print('r code:',r.code,'m top 60')
                    continue
                if isTop1Day:
                    print('r code:', r.code, 'm top 1 day')
                    continue
                totalBuyArr.append(r.code)
        return self.sorted_stocks_list(totalBuyArr)

    def sorted_stocks_list(self, stock_list):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:
            #h = attribute_history(stock, 120, unit='1d', fields=('close'), skip_paused=True)
            h = self.tsds.getStockInfo(stock,self.tsds.getStartDate(5),self.tsds.getCurrentDate())
            #修复国庆假期出现的问题
            if len(h) < 2:
                h = self.tsds.getStockInfo(stock,self.tsds.getStartDate(15),self.tsds.getCurrentDate())
            #修复过年出现的问题
            if len(h) < 2:
                h = self.tsds.getStockInfo(stock, self.tsds.getStartDate(30), self.tsds.getCurrentDate())
            #print(h)
            rise = (h.close.values[-1] / h.close.values[0] - 1) * 100
            #print('rise:',rise)
            if (rise > 0):
                stock_dict[stock] = rise

        # 根据涨幅进行排序
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        target_list = [key for key, value in sort_lists]
        for key, value in sort_lists:
            print("股票：[{0}] 涨幅：[{1}]".format(key, value))
            pass
        return target_list


    def processSell(self):
        sellStocks = []
        stocks = self.getCurrenHoldStocks()
        count = 0
        for i in stocks:
            count = count + 1
            print('count:', count, 'code:', i['code'])
            df = self.tsds.getStockInfoFreq(i['code'], self.tsds.getStartDate(1920), self.tsds.getCurrentDate(),'D')
            #print(df)
            try:
                bs_list = buy_sell(i['code'], self.tsds.getCurrentDate(), df)
                print(bs_list)
                for bsdict in bs_list:
                    if bsdict['type'] == 'sell':
                        sellStocks.append(i['code'])
            except:
                print('process code: ', i['code'], ' eccor an error.')
                continue
        return sellStocks

if __name__ == "__main__":
    est = ESTrader(True)
    realBuyArr = est.trade_day()
    print(realBuyArr)