import jqdatasdk as jq
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import random

# https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
# https://mrjbq7.github.io/ta-lib/func_groups/momentum_indicators.html

# https://stackoverflow.com/questions/29904189/programmatically-detect-convergence-and-divergence-of-two-lines

from ts_data_source import TSDataSource
from ts_trading_s import TSTradingS
import talib as ta
# import similaritymeasures
from db.basic.DailyRankStockModel import get_day_record as get_daily_rank_record
from db.basic.DayRecordModel import get_day_record as get_daily_record
from db.basic.DayRecordModel import get_day_record2 as get_daily_record2
from db.basic.DayRecordModel import get_day_record3 as get_daily_record3

from db.basic.DayRecordModel import get_day_record_freq_subtype as get_day_record_freq_subtype
from db.basic.DayRecordModel import get_stock_sub_type as get_stock_sub_type

from db.basic.TSBuySellRecordModel import get_day_record as ts_get_day_record
from db.basic.TSBuySellRecordModel import get_stock_record_info as ts_get_stock_record_info
from db.basic.TSBuySellRecordModel import get_stock_s_price as ts_get_stock_s_price

from db.basic.TSBuySellRecordModel import get_day_record2 as ts_get_day_record2

from db.basic.DailyHoldingStockModel import get_day_record  as daily_holding_get_record
from db.basic.DailyStockHangYeModel import get_sort_hangye_day_reocrd  as get_sort_hangye_day_reocrd
from db.basic.DailyStockHangYeModel import get_hangye_max_stock  as get_hangye_max_stock


from db.basic.DayRecordModel import get_sorted_day_record_31

import time
from jqdatasdk import finance, query

import requests
import json

from ESRank import ESRank
from ESHangYe import ESHangYe

from db.basic.HXStockRecordModel import get_recent_hx_stock_list
from db.basic.HXStockRecordModel import get_recent_hx_stock_macd_list


class ESDaily:
    def __init__(self):
        self.tsds = TSDataSource()
        self.tadings = TSTradingS()
        self.esrank = ESRank()
        self.eshangye = ESHangYe()
        jq.auth('18811797388', 'YU8162516yu')

    def get_stock_data(self, i, eDate):
        df = jq.get_price(i, end_date=eDate, frequency='1d', fq='pre', count=2)
        # print(df)
        p1 = df['close'][0]
        o1 = df['open'][0]
        p2 = df['close'][1]
        o2 = df['open'][1]
        dailyReturn = round((p2 / p1 - 1) * 100, 2)
        openRate = round((o2 / p1 - 1) * 100, 2)
        info = jq.get_security_info(i)
        hangye = jq.get_industry(i)
        # print(hangye[i]['sw_l3'])
        name = info.display_name
        cArr = i.split('.')
        c1 = cArr[0]
        c2 = cArr[1]
        newCode = c1
        if c2 == 'XSHE':
            newCode = newCode + '.sz'
        elif c2 == 'XSHG':
            newCode = newCode + '.sh'
        subTypeCoursor = get_stock_sub_type(newCode, eDate)
        subTypeArr = []
        for sc in subTypeCoursor:
            subTypeArr.append(sc.subType)
        # hyOpenRate,k = self.eshangye.getHangYeInfo(newCode)
        print(i, '-', name, 'daily return:', dailyReturn, "%", 'openRate:', openRate, 'subType', subTypeArr)
        # print(i, '-', k, 'hyOpenRate:', hyOpenRate)
        # print('行业:',hangye[i]['sw_l1']['industry_name'],hangye[i]['sw_l1']['industry_code'])
        return dailyReturn, name

    def getHYOpenRate(self, code):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        hangye = jq.get_industry(nCode)
        print(hangye)
        code = hangye[nCode]['sw_l1']['industry_code']
        df = finance.run_query(query(finance.SW1_DAILY_PRICE).filter(finance.SW1_DAILY_PRICE.code == code).order_by(
            finance.SW1_DAILY_PRICE.date.desc()).limit(5))
        print(df)

        # 查看股票人气

    def getStockRank(self, code):
        r = requests.post('https://emappdata.eastmoney.com/stockrank/getCurrentList', json={
            'appId': 'appId01',
            'globalId': '786e4c21-70dc-435a-93bb-18',
            'marketType': '',
            'srcSecurityCode': code
        })
        resp = json.loads(r.text)
        print(resp)
        dataArr = resp['data']
        rank = 0
        rank0 = 0
        rank1 = 1
        for d in dataArr:
            if d['calcTime'] == '2021-11-04 00:00:00':
                rank0 = d['rank']
            if d['calcTime'] == '2021-11-04 09:30:00':
                rank1 = d['rank']
        return rank0 - rank1

    def analysisToday(self):
        rankArr = []
        rank_list = get_daily_rank_record(self.getCurrentDate())
        print('rank_list:', rank_list)
        for rank in rank_list:
            if rank.code not in rankArr:
                rankArr.append(rank.code)
        self.sorted_stocks_list(rankArr, '')
        self.getMyStocksPool(rankArr, self.getCurrentDate())

    def analysis_change_arr(self):
        # arr  =['600724.sh', '000691.sz', '603636.sh', '002516.sz', '000419.sz', '600119.sh', '600035.sh', '000541.sz', '000657.sz']
        arr1 = ['600596.sh', '603806.sh', '000686.sz', '601990.sh', '603040.sh', '600712.sh', '000766.sz', '600616.sh',
                '002823.sz', '600843.sh', '002199.sz']
        arr1 = ['603806.sh', '600596.sh', '601990.sh', '000686.sz', '600616.sh', '002199.sz', '600843.sh', '000766.sz',
                '603040.sh', '002823.sz', '600712.sh']
        arr1 = ['603806.sh', '600596.sh', '601990.sh', '000686.sz', '600616.sh', '002199.sz', '600843.sh', '000766.sz',
                '603040.sh', '002823.sz', '600712.sh']
        arr1 = ['002342.sz', '002550.sz', '600560.sh', '600995.sh', '600770.sh', '603387.sh', '600266.sh', '002626.sz',
                '600115.sh', '002286.sz', '600811.sh', '600035.sh', '600868.sh', '002506.sz', '000591.sz']
        arr1 = ['603380.sh', '002669.sz', '603501.sh', '000883.sz', '600821.sh', '600230.sh', '000822.sz', '600169.sh',
                '000568.sz', '002451.sz']
        arr1 = ['300474.sz', '000609.sz', '603185.sh', '002283.sz', '300142.sz', '688556.sh', '002459.sz', '300139.sz',
                '002129.sz', '603816.sh', '002870.sz', '002079.sz', '688560.sh', '300003.sz', '002684.sz', '002940.sz',
                '002019.sz', '300347.sz', '300589.sz', '601899.sh', '605288.sh', '002032.sz', '600547.sh', '601908.sh',
                '601838.sh', '002048.sz', '600787.sh', '002975.sz', '603392.sh', '600373.sh', '603899.sh', '002625.sz',
                '600266.sh', '300558.sz', '300595.sz', '603060.sh', '689009.sh', '601100.sh', '600837.sh', '600509.sh',
                '300015.sz', '600859.sh', '300866.sz', '603345.sh', '300760.sz', '601788.sh', '600900.sh', '000089.sz',
                '002304.sz', '002832.sz', '600340.sh', '002818.sz', '000501.sz', '300757.sz', '688050.sh', '002568.sz',
                '002163.sz', '300144.sz', '688026.sh', '002675.sz', '603638.sh', '603233.sh', '688390.sh', '688029.sh',
                '002690.sz', '600802.sh', '603658.sh', '600186.sh', '688289.sh', '600532.sh', '603486.sh', '600872.sh',
                '300286.sz', '603707.sh', '603501.sh', '000860.sz']
        # self.sorted_stocks_list(arr1, '')
        self.getMyStocksPool(arr1, self.getCurrentDate())

    def analysis_hx_stock(self, date):
        dateList = self.tsds.getPreDateList(date, 15)
        print(dateList)
        sql_part_str = str(dateList).replace('[', '').replace(']', '')
        print(sql_part_str)
        hx_part_list = get_recent_hx_stock_list(date, sql_part_str)
        hxStockArr = []
        for stock in hx_part_list:
            if stock.code.lower() not in hxStockArr:
                print(stock.code, stock.countsum)
                hxStockArr.append(stock.code.lower())

        print(hxStockArr)
        self.getMyStocksPool(hxStockArr, date)
        return hxStockArr

    def analysis_macd_stock(self, date):
        dateList = self.tsds.getPreDateList(date, 15)
        print(dateList)
        sql_part_str = str(dateList).replace('[', '').replace(']', '')
        print(sql_part_str)
        hx_part_list = get_recent_hx_stock_macd_list(sql_part_str)
        hx_code_arr = []
        for hl in hx_part_list:
            print('hl:',hl.code)
            if hl.code.lower() not in hx_code_arr:
                hx_code_arr.append(hl.code.lower())
        matched_code_arr = []
        for stock in hx_code_arr:
            df = self.tsds.getStockInfoFreq(stock, self.tsds.getStartByEdate(date, 250), date, 'D')
            macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
            if macdhist.values[-2] < 0 and macdhist.values[-1] >= 0:
                matched_code_arr.append(stock)
        print(matched_code_arr)

    def analysisDate(self, date):
        print('-----------------current select---------------------')
        rankArr = []
        rank_list = get_daily_rank_record(date)
        for rank in rank_list:
            if rank.code not in rankArr:
                rankArr.append(rank.code)
        self.getMyStocksPool(rankArr, date)

        print('-----------------total------------------------------')
        rankArr = []
        rank_list = get_daily_record(date)
        for rank in rank_list:
            if rank.code not in rankArr:
                openRate = self.isStockNormalOpenRate(rank.code, date)
                if 0 < openRate < 1:
                    rankArr.append(rank.code)
        self.getMyStocksPool(rankArr, date)

        self.analysisByBuyType(date, 'buy1')
        self.analysisByBuyType(date, 'buy2')
        self.analysisByBuyType(date, 'buy3')

        # 股票信息

    def getCurrentPrice(self, code):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=self.getCurrentDate(), frequency='1d', fq='pre', count=1)
        currentPrice = pricedf['close'][0]
        print('currentPrice：', currentPrice)
        return currentPrice

    def getTodayOpenPrice(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=1)
        currentPrice = pricedf['open'][0]
        # print('todayOpenPrice：', currentPrice)
        return currentPrice

    def sorted_stocks_list(self, stock_list, date):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:
            rise = self.eshangye.getHangYeInfo(stock)
            stock_dict[stock] = rise

        # 根据涨幅进行排序
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        target_list = [key for key, value in sort_lists]
        for key, value in sort_lists:
            print("股票：[{0}] 涨幅：[{1}]".format(key, value))
            pass
        return target_list

    def sorted_stocks_list_open_rate(self, stock_list, date):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:
            rise = self.isStockNormalOpenRate(stock, date)
            stock_dict[stock] = rise

        # 根据涨幅进行排序
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=False)
        target_list = [key for key, value in sort_lists]
        for key, value in sort_lists:
            print("股票：[{0}] 涨幅：[{1}]".format(key, value))
            pass
        return target_list

    def sorted_stocks_list_rank(self, stock_list, date):
        # 记录涨幅的字典
        stock_dict = {}
        for stock in stock_list:
            rank = 0
            code = stock.split('.')[1].upper() + stock.split('.')[0]
            rank = self.getStockRank(code)
            print('code:', code, 'rank:', rank)
            stock_dict[stock] = rank
            time.sleep(1)

        # 根据涨幅进行排序
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        target_list = [key for key, value in sort_lists]
        for key, value in sort_lists:
            print("股票：[{0}] 涨幅：[{1}]".format(key, value))
            pass
        return target_list

    def analysisByBuySellType(self, date, subBuyType):
        print('-----------------', subBuyType, '------------------------------')
        rankArr = []
        # buy3
        rank_list = get_daily_record2(date, 'sell', 'seg_sell')
        for rank in rank_list:
            if rank.code not in rankArr:
                weiInfo = eval(rank.weiInfo)
                if 'target_price' in weiInfo.keys():
                    rankArr.append(rank.code)
        # rankArr = self.sorted_stocks_list(rankArr,date)
        self.getMyStocksPool(rankArr, date)

    def analysisByBuyType(self, date, subBuyType):
        print('-----------------', subBuyType, '------------------------------')
        rankArr = []
        # buy3
        rank_list = get_daily_record2(date, 'buy', subBuyType)
        for rank in rank_list:
            if rank.code not in rankArr:
                # openRate = self.isStockNormalOpenRate(rank.code, date)
                # if 0 < openRate < 1:
                rankArr.append(rank.code)
        # rankArr = self.sorted_stocks_list(rankArr,date)
        self.getMyStocksPool(rankArr, date)


    def analysisByBuy3Freq4(self, date):
        print('-----------------', date, '------------------------------')
        rankArr = []
        # buy3
        rank_list = get_sorted_day_record_31(date)
        for rank in rank_list:
            if rank.code not in rankArr:
                # openRate = self.isStockNormalOpenRate(rank.code, date)
                # if 0 < openRate < 1:
                rankArr.append(rank.code)
        # rankArr = self.sorted_stocks_list(rankArr,date)
        self.getMyStocksPool(rankArr, date)

    def analysisByBuy3FreqSignle(self, date,freq):
        print('-----------------', date, '------------------------------')
        rankArr = []
        # buy3
        rank_list = get_day_record_freq_subtype(date,'buy','buy3',freq)
        for rank in rank_list:
            if rank.code not in rankArr:
                # openRate = self.isStockNormalOpenRate(rank.code, date)
                # if 0 < openRate < 1:
                rankArr.append(rank.code)
        # rankArr = self.sorted_stocks_list(rankArr,date)
        self.getMyStocksPool(rankArr, date)

    def analysisByDateSell(self, date):
        # stock_list = ts_get_day_record2(date,'buy','buy2')
        stock_list = get_daily_record3(date, 'sell')
        rankArr = []
        for sl in stock_list:
            if sl.code.lower() not in rankArr:
                rankArr.append(sl.code.lower())
        # rankArr = self.esrank.processBuy(date)
        print('rankArr:', rankArr)
        return self.getMyStocksPool(rankArr, date), rankArr

    def analysisByDate(self, date):
        # stock_list = ts_get_day_record2(date,'buy','buy2')
        stock_list = get_daily_record3(date, 'buy')
        rankArr = []
        for sl in stock_list:
            if sl.code.lower() not in rankArr:
                rankArr.append(sl.code.lower())
        # rankArr = self.esrank.processBuy(date)
        print('rankArr:', rankArr)
        return self.getMyStocksPool(rankArr, date), rankArr

    def analysis_by_date_hy(self, date):
        top1HangYeList = get_sort_hangye_day_reocrd(date)
        top1_hangye_code = ''
        for hx_l in top1HangYeList:
            top1_hangye_code = hx_l.hangyecode
            print('top1_hangye_code:', top1_hangye_code)
            break
        totalBuyArr = get_hangye_max_stock(hangye_code=top1_hangye_code, date=date)
        print('totalBuyArr:', totalBuyArr)
        current_type_buy_count = 0
        stockDict = {}
        for s in totalBuyArr:
            stock = s.code.lower()
            stockDict[stock] = self.isStockRiseRate(code=stock, date=date)
        sort_lists = sorted(stockDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)

    def analysis_by_date_freq_subType(self, date, subType, freq):
        totalBuyArr = get_day_record_freq_subtype(date, 'buy', subType, freq)
        stockDict = {}
        for s in totalBuyArr:
            stock = s.code.lower()
            stockDict[stock] = self.isStockRiseRate(code=stock, date=date)
        sort_lists = sorted(stockDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)

    def analysisByDateRiseUpper5(self, date):
        rankArr = get_daily_record3(date, 'buy')
        upper5Arr = []
        for rank in rankArr:
            dailyReturn, name = self.get_stock_data(jq.normalize_code([rank.code.split('.')[0]])[0], date)
            if dailyReturn >= -10:
                if rank.code.lower() not in upper5Arr:
                    upper5Arr.append(rank.code.lower())
        return self.getMyStocksPool(upper5Arr, date), upper5Arr

    def getCurrentDate(self):
        cDate = time.strftime('%Y-%m-%d')
        # print(cDate)
        return cDate

    def getMyStocksPool(self, p, date):
        if not p:
            print('p is none')
            return
        pn = jq.normalize_code(p)
        count = 0
        zhangCount = 0
        jiangCount = 0

        stock_dict = {}
        totalR = 0
        for x in pn:
            dailyReturn, name = self.get_stock_data(x, date)
            totalR = totalR + dailyReturn
            stock_dict[x] = dailyReturn
            if dailyReturn >= 0:
                zhangCount += 1
            else:
                jiangCount += 1
            count = count + 1
            # time.sleep(1)

        succRate = zhangCount / (zhangCount + jiangCount)
        print('date:', date, '上涨:', zhangCount, " 下降:", jiangCount, "收益和:", totalR,
              '---------------------------------------------------------', '成功率:', succRate)
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        print('date:', date, '-', sort_lists)
        return totalR

    def isStockNormalOpenRate(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2)
        openPrice = pricedf['open'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        openRate = round((openPrice / lastClosePrice - 1) * 100, 2)
        print('code:', code, 'date:', date, 'open:', openPrice, 'last_close:', lastClosePrice, 'openRate:', openRate)
        return openRate

    def isStockRiseRate(self, code, date):
        nCode = jq.normalize_code([code.split('.')[0]])[0]
        pricedf = jq.get_price(nCode, end_date=date, frequency='1d', fq='pre', count=2)
        openPrice = pricedf['open'].values[-1]
        closePrice = pricedf['close'].values[-1]
        lastClosePrice = pricedf['close'].values[-2]
        riseRate = round((closePrice / lastClosePrice - 1) * 100, 2)
        print('code:', code, 'date:', date, 'open:', openPrice, 'close:', closePrice, 'riseRate:', riseRate)
        return riseRate


# http://30.push2his.eastmoney.com/api/qt/stock/kline/get?cb=jQuery33109761992596487439_1636715132174&secid=90.BK0910&ut=fa5fd1943c7b386f172d6893dbfba10b&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&beg=0&end=20500101&smplmt=1415&lmt=1000000&_=1636715132178
if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    dsa = ESDaily()
    # dsa.analysisToday()
    # dsa.analysisDate('2021-10-11')
    date = [
        '2021-10-08',
        '2021-10-11', '2021-10-12', '2021-10-13', '2021-10-14', '2021-10-15',
        '2021-10-18', '2021-10-19', '2021-10-20', '2021-10-21', '2021-10-22',
        '2021-10-25', '2021-10-26', '2021-10-27', '2021-10-28', '2021-10-29',
        '2021-11-01', '2021-11-02', '2021-11-03', '2021-11-04', '2021-11-05',
    ]
    date = [
        '2021-11-08', '2021-11-09', '2021-11-10', '2021-11-11'
    ]
    # total_return = 0
    # for d in date:
    #     dr,stockArr1 =  dsa.analysisByDate(d)
    #     if dr:
    #         total_return = total_return + dr
    # print('total_return:',total_return)


    #dsa.analysisByBuy3Freq4('2022-02-25')
    #dsa.analysisByBuy3FreqSignle('2022-02-15','60min')
    dsa.analysisByDateSell('2022-02-25')