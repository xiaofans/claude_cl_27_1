import time
import datetime

import pandas
# BDay is business day, not birthday...
from pandas.tseries.offsets import BDay
import tushare as ts
import random
import pandas as pd
import os


class TSDataSource:
    def __init__(self):
        ts.set_token('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')
        self.pro = ts.pro_api('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')
        self.tradeDateArr = []

    def findAllStocks(self):
        df = self.pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,list_date')
        #print(df['ts_code'])
        #for x in df:
        #    print('x:',x)
        codeArr = df['ts_code']
        return codeArr
    def filterAllStocks(self):
        df = self.pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,list_date')
        codeArr = df['ts_code']
        filterCodeArr = []
        for i in codeArr:
            if str(i).startswith('300') or str(i).startswith('301'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688') or str(i).startswith('689'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue
            filterCodeArr.append(i)
        return filterCodeArr

    def findMainStocks(self):
        df = self.pro.stock_basic(exchange='',market='主板', list_status='L', fields='ts_code,symbol,name,area,industry,list_date')
        # print(df['ts_code'])
        # for x in df:
        #    print('x:',x)
        codeArr = df['ts_code']
        return codeArr

    def findAllFund(self):
        df = self.pro.fund_basic(market='E',staus='L')
        codeArr = df['ts_code']
        return codeArr

    def findAllFundDF(self):
        df = self.pro.fund_basic(market='E', staus='L')
        #print(df)
        return df


    def findAllStocks2(self):
        df300 = self.pro.index_weight(index_code='399300.SZ', start_date=self.getPreDate2(), end_date=self.getCurrentDate2())
        arr300 = df300['con_code']

        df800 = self.pro.index_weight(index_code='000906.SH', trade_date=self.getPreDate2())
        print(df800)
        arr800 = df800['con_code']
        df1000 = self.pro.index_weight(index_code='000852.SH', start_date=self.getPreDate2(),
                                      end_date=self.getCurrentDate2())
        arr1000 = df1000['con_code']

        allCodeArr = []
        for c1 in arr300:
            allCodeArr.append(c1)
        for c2 in arr800:
            allCodeArr.append(c2)
        for c3 in arr1000:
            allCodeArr.append(c3)
        return allCodeArr

    def getIndexStocks(self,indexCode):
        df = self.pro.ths_index(exchange='A')
        print(df[df['type'] == 'I'])
        dfI = df[df['type'] == 'I']
        dfS = df[df['type'] == 'S']
        dfN = df[df['type'] == 'N']
        codeArr = dfI['ts_code']
        self.getIndexDailyInfo(codeArr.values)
        return codeArr

    def getIndexStocks2(self,indexCode):
        df = self.pro.index_weight(index_code=indexCode, start_date='20210901', end_date='20210901')
        print(df['con_code'])

    def getIndexDailyInfo(self,indexStr):
        startDate = self.getPreDate().replace('-','')
        endDate = startDate
        df = self.pro.ths_daily(ts_code=indexStr, start_date=startDate, end_date=endDate,
                           fields='ts_code,trade_date,open,close,high,low,pct_change')
        print(df)

    def getStockInfo(self,code,startDate,endDate):
        #df = pro.daily(ts_code='000001.SZ', start_date='20180701', end_date='20180718')
        df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate)
        df = df[::-1].reset_index(drop=True)
        #print(df)
        return df

    def getStockInfoDate(self,code,startDate,endDate):
        df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate,freq='D')
        return df

    def getStockInfoFreqCacheWrapper(self, code, startDate, endDate,freq,savedPath):
        file_name = code + endDate + freq + '.csv'
        print('file_name:', file_name)
        full_file_name = savedPath + file_name
        if not os.path.exists((full_file_name)):
            df = self.getStockInfoFreq(code=code,startDate=startDate,endDate=endDate,freq=freq)
            df.to_csv(full_file_name)
        else:
            df = pd.read_csv(full_file_name)
        return df



    def getStockInfoFreq(self, code, startDate, endDate,freq):
        # df = pro.daily(ts_code='000001.SZ', start_date='20180701', end_date='20180718')
        #print('startDate:',startDate)
        #print('endDate:',endDate)
        #print('freq',freq)
        #print('code:',code)
        #print('startDate',startDate,'endDate',endDate)
        if freq == 'D':
            df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate,freq=freq,adjfactor=True)
        else:
            df = ts.pro_bar(ts_code=code, adj='qfq',start_date=startDate, end_date=endDate, freq=freq,adjfactor=True)
        #df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate, freq=freq)
        #print(df)
        #print('df:',df)
        # print(df)
        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime']= df_copy.index
        # print(df)
        if freq == 'D' or freq == 'W' or freq == 'M':
            df['trade_time'] = df_copy['trade_date']
            if df['trade_date'].values[-1] == endDate.replace('-', ''):
                print('PROGRESS:DROP TODAY DATA.......................')
                df = df.iloc[:-1, :]
        print('LAST DATE:',df.values[-1][1])
        print('FIRST DATE:', df.values[0][1])
        return df
        #return df

    def getStockPrice(self, code, startDate, endDate):
        df = ts.pro_bar(ts_code=code, start_date=startDate, end_date=endDate, freq='D')
        df = df[::-1].reset_index(drop=True)
        df = df.iloc[:-1, :]
        return df['close'].values[-1]
        # return df

    def getStockOpenPrice(self, code, startDate, endDate):
        df = ts.pro_bar(ts_code=code, start_date=startDate, end_date=endDate, freq='D')
        df = df[::-1].reset_index(drop=True)
        # df = df.iloc[:-1, :]
        return df['open'].values[-1]
        # return df

    def getStockClosePrice(self, code, startDate, endDate):
        df = ts.pro_bar(ts_code=code, start_date=startDate, end_date=endDate, freq='D')
        df = df[::-1].reset_index(drop=True)
        # df = df.iloc[:-1, :]
        return df['close'].values[-1]
        # return df

    def getStockInfoFreq(self, code, startDate, endDate, freq, page=1):
        """
        获取股票数据，支持多次分页调用，以绕过 tushare 一次最多返回 8000 行数据的限制。

        参数:
          code: 股票代码，例如 '000001.SZ'
          startDate: 开始日期，格式 'YYYYMMDD' 或 'YYYY-MM-DD'
          endDate: 结束日期，格式同上
          freq: 数据频率，例如 'D'（日）、'W'（周）、'M'（月）等
          page: 分页数，page=1 返回 8000 行数据，page=2 返回 16000 行数据，以此类推

        返回:
          合并后的股票数据 DataFrame
        """
        import tushare as ts
        import pandas as pd

        # 用于存放每次分页调用返回的数据
        df_list = []
        page_size = 8000  # 每次调用返回最大行数

        for p in range(page):
            offset = p * page_size
            # 根据频率决定是否加权复权参数
            if freq == 'D':
                df_chunk = ts.pro_bar(
                    ts_code=code,
                    adj='qfq',
                    start_date=startDate,
                    end_date=endDate,
                    freq=freq,
                    offset=offset,
                    limit=page_size
                )
            else:
                df_chunk = ts.pro_bar(
                    ts_code=code,
                    start_date=startDate,
                    end_date=endDate,
                    freq=freq,
                    offset=offset,
                    limit=page_size
                )
            # 如果本次调用没有数据，则提前结束循环
            if df_chunk is None or df_chunk.empty:
                break
            df_list.append(df_chunk)

        # 如果没有获取到数据，则返回空 DataFrame
        if not df_list:
            return pd.DataFrame()

        # 合并所有分页数据
        df = pd.concat(df_list, ignore_index=True)

        # 这里注意 tushare 返回的数据一般是倒序排列（最新数据在前），
        # 如果需要正序排列（按时间从早到晚），则进行倒序处理
        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()

        # 增加 datetime 列，取当前索引作为时间序号（如有需要可改为其他处理）
        df['datetime'] = df_copy.index

        # 对于日、周、月数据，将 trade_date 赋值给 trade_time
        if freq in ['D', 'W', 'M']:
            df['trade_time'] = df_copy['trade_date']
            # 如果最后一行数据的交易日期等于 endDate（去掉今日数据）
            # 注意这里 endDate 可能带有 '-'，需要统一格式
            if df['trade_date'].values[-1] == endDate.replace('-', ''):
                print('PROGRESS: DROP TODAY DATA.......................')
                df = df.iloc[:-1, :]

        print('LAST DATE:', df.values[-1][1])
        print('FIRST DATE:', df.values[0][1])
        return df


    def getStockInfoFreqLastHeadCount(self, code, startDate, endDate, freq,headCount):

        if freq == 'D':
            df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate, freq=freq)
        else:
            df = ts.pro_bar(ts_code=code, start_date=startDate, end_date=endDate, freq=freq)

        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime'] = df_copy.index
        if freq == 'D':
            df['trade_time'] = df_copy['trade_date']
            if df['trade_date'].values[-1] == endDate.replace('-', ''):
                print('PROGRESS:DROP TODAY DATA.......................')
                df = df.iloc[:-1, :]
        last_date = df['trade_date'].values[-1]
        last_date_df = df[df['trade_date'] == last_date]
        df = df.drop(last_date_df.index)
        last_date_df = last_date_df.head(headCount)
        df = pandas.concat([df,last_date_df])
        return df

    def getStockInfoFreqNoLimit(self, code, startDate, endDate, freq):

        if freq == 'D':
            df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate, freq=freq)
        else:
            df = ts.pro_bar(ts_code=code, start_date=startDate, end_date=endDate, freq=freq)

        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime'] = df_copy.index
        new_end_date = df['trade_date'].values[0]
        new_end_date_df = df[df['trade_date'] == new_end_date]
        df = df.drop(new_end_date_df.index)
        new_end_date = self.getNextTradeDate(new_end_date)
        return df,new_end_date

    def getStockInfoFreq2(self, code, startDate, endDate, freq,page):
        df, new_end_date = self.getStockInfoFreqNoLimit(code=code, startDate=startDate, endDate=endDate, freq=freq)
        while(len(df) < page*8000):
            # === 5 到 15 秒随机等待 ===
            sleep_time = random.uniform(1, 2)
            print(f"sleep: {sleep_time:.2f}s")
            time.sleep(sleep_time)
            print("new_end_date:",new_end_date,"startDate:",startDate)
            pre_df,new_end_date = self.getStockInfoFreqNoLimit(code=code,startDate=startDate,endDate=new_end_date,freq=freq)
            df = pandas.concat([pre_df,df])
        return df


    def getStockInfoFreqLastHeadCountCacheWrapper(self, code, startDate, endDate, freq,headCount, savedPath):
        file_name =  code + endDate + freq + '.csv'
        print('file_name:', file_name)
        full_file_name = savedPath + file_name
        if not os.path.exists((full_file_name)):
            df = self.getStockInfoFreq(code=code, startDate=startDate, endDate=endDate, freq=freq)
            df.to_csv(full_file_name)
        else:
            df = pd.read_csv(full_file_name)

        last_date = df['trade_date'].values[-1]
        last_date_df = df[df['trade_date'] == last_date]
        df = df.drop(last_date_df.index)
        last_date_df = last_date_df.head(headCount)
        # df = df.concat(last_date_df)
        df = pandas.concat([df, last_date_df])
        return df

    def getStockInfoFreqFactors(self, code, startDate, endDate, freq):
        # df = pro.daily(ts_code='000001.SZ', start_date='20180701', end_date='20180718')
        # print('startDate:',startDate)
        # print('endDate:',endDate)
        # print('freq',freq)
        # print('code:',code)
        # print('startDate',startDate,'endDate',endDate)
        if freq == 'D':
            df = ts.pro_bar(ts_code=code,  start_date=startDate, end_date=endDate, freq=freq,factors=['tor'])
        else:
            df = ts.pro_bar(ts_code=code, start_date=startDate, end_date=endDate, freq=freq)
        # df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate, freq=freq)
        # print(df)
        # print('df:',df)
        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime'] = df_copy.index
        if freq == 'D':
            df['trade_time'] = df_copy['trade_date']
            if df['trade_date'].values[-1] == endDate.replace('-', ''):
                print('PROGRESS:DROP TODAY DATA.......................')
                df = df.iloc[:-1, :]
        print('LAST DATE:', df.values[-1][1])
        return df
        # return df
    def getStockTorRate(self,code,date):
        df = self.getStockInfoFreqFactors(code=code,startDate=self.getStartByEdate(date,5),endDate=date,freq='D')
        tor = df['turnover_rate'].values[-1]
        last_close=df['close'].values[-1]
        vol = df['vol'].values[-1]
        print('tor:',tor)
        return tor,last_close,vol

    def getFundInfoFreq(self, code, startDate, endDate,freq):
        # df = pro.daily(ts_code='000001.SZ', start_date='20180701', end_date='20180718')
        #print('startDate:',startDate)
        #print('endDate:',endDate)
        #print('freq',freq)
        #print('code:',code)
        #print('startDate',startDate,'endDate',endDate)
        if freq == 'D' or freq == 'W':
            df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate,freq=freq,asset='FD')
        else:
            df = ts.pro_bar(ts_code=code, start_date=startDate, end_date=endDate, freq=freq,asset='FD')
        #df = ts.pro_bar(ts_code=code, adj='qfq', start_date=startDate, end_date=endDate, freq=freq)
        #print(df)
        #print('df:',df)
        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime']= df_copy.index
        if freq == 'D':
            if df['trade_date'].values[-1] == endDate.replace('-', ''):
                print('PROGRESS:DROP TODAY DATA.......................')
                df = df.iloc[:-1, :]
        print(df)
        return df
        #return df

    def getWeekStockInfo(self, code, startDate, endDate):
        df = self.pro.weekly(ts_code=code, start_date=startDate, end_date=endDate)
        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime']= df_copy.index
        print(':::::WEEK:::::')
        print(df)
        return df
        #return df

    def getMonthStockInfo(self, code, startDate, endDate):
        df = self.pro.monthly(ts_code=code, start_date=startDate, end_date=endDate)
        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime'] = df_copy.index
        print(df)
        return df
        # return df

    def getStockInfoFreqForTest(self, code, startDate, endDate,freq):
        # df = pro.daily(ts_code='000001.SZ', start_date='20180701', end_date='20180718')
        #print('startDate:',startDate)
        #print('endDate:',endDate)
        #print('freq',freq)
        #print('code:',code)
        #print('startDate',startDate,'endDate',endDate)
        df = ts.pro_bar(ts_code=code, adj=None, start_date=startDate, end_date=endDate,freq=freq)
        #print(df)
        #print('df:',df)
        df = df[::-1].reset_index(drop=True)
        df_copy = df.copy()
        df['datetime']= df_copy.index
        if freq == 'D':
            if df['trade_date'].values[-1] == endDate.replace('-', ''):
                print('PROGRESS:DROP TODAY DATA.......................')
                df = df.iloc[:-1, :]
        #print(df)
        return df
        #return df
    def getStartDate(self,count=1920):
        today = datetime.datetime.today()
        #print(today - BDay(count))
        fDate = self.formatDate((today - BDay(count)).date())
        #print(fDate)
        return fDate

    def getStartByEdate(self,eDate,count=1920):
        d = datetime.datetime.strptime(eDate, '%Y-%m-%d')
        # print(today - BDay(count))
        fDate = self.formatDate((d - BDay(count)).date())
        # print(fDate)
        return fDate

    def getStartByEdate2(self, eDate, count=8000):
        d = datetime.datetime.strptime(eDate, '%Y%m%d')
        # print(today - BDay(count))
        fDate = self.formatDate2((d - BDay(count)).date())
        # print(fDate)
        return fDate

    def formatDate(self,t):
        cDate = t.strftime('%Y-%m-%d')
        # print(cDate)
        return cDate


    def formatDate2(self, t):
        cDate = t.strftime('%Y%m%d')
        # print(cDate)
        return cDate

    def formatDateDB(self,t):
        d = datetime.datetime.strptime(t, '%Y%m%d')
        return self.formatDate(d)

    def formatDate3(self, t):
        d = datetime.datetime.strptime(t, '%Y-%m-%d %H:%M:%S')
        return self.formatDate2(d)

    def formatDate4(self, t):
        dt = datetime.datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
        # 2. 调用 timestamp() 得到浮点数形式的时间戳（秒）
        ts = dt.timestamp()
        # 如果需要整数形式：
        ts_int = int(ts)
        return ts_int

    def formatDateTS(self, t):
        d = datetime.datetime.strptime(t, '%Y-%m-%d')
        return self.formatDate2(d)

    def getCurrentDate(self):
        cDate = time.strftime('%Y-%m-%d')
        #print(cDate)
        return cDate
        #return '2021-10-13'

    def getCurrentDate2(self):
        cDate = time.strftime('%Y%m%d')
        # print(cDate)
        return cDate

    def getCurrentDate3(self):
        cDate = time.strftime('%Y%m%d%H%M%S')
        # print(cDate)
        return cDate
        # return '2021-10-13'

    def getPreDate(self):
        today = datetime.datetime.today()
        preWorkingDay = today - BDay(1)
        #print(preWorkingDay.strftime('%Y-%m-%d'))
        return preWorkingDay.strftime('%Y-%m-%d')

    def getPreDateByEdate(self,edate):
        today =  datetime.datetime.strptime(edate, "%Y-%m-%d")
        preWorkingDay = today - BDay(1)
        # print(preWorkingDay.strftime('%Y-%m-%d'))
        return preWorkingDay.strftime('%Y-%m-%d')

    def getPreDate2(self):
        today = datetime.datetime.today()
        preWorkingDay = today - BDay(1)
        # print(preWorkingDay.strftime('%Y-%m-%d'))
        return preWorkingDay.strftime('%Y%m%d')

    def getStockName(self,code):
        df = self.pro.stock_basic(ts_code=code)
        if len(df) > 0:
            print(df['name'][0])
            return df['name'][0]
        else:
            return ''

    def testRun(self):
        stocks = self.findAllStocks()
        for i in range(0,10):
            self.getStockInfo(stocks[i],self.getStartDate(5),self.getCurrentDate())

    def getDailyTL(self,date):
        df = self.pro.limit_list(trade_date=date)
        print(df)

    def getStockMarketValue(self,code):
        df = self.pro.daily_basic(ts_code=code,start_date=self.getStartByEdate2(self.getCurrentDate2(),30),end_date=self.getCurrentDate2())
        #print(df)
        liutong_v = df['total_mv'].values[0]
        if df['trade_date'].values[0] == self.getCurrentDate2():
            liutong_v = df['total_mv'].values[1]
        macket_value = liutong_v/ 10000
        print('市值：',macket_value)
        market_rate = 0
        if macket_value < 100:
            market_rate = 0.01
        if 100 <= macket_value < 300:
            market_rate = 0.02
        if 300<= macket_value < 500:
            market_rate = 0.03
        if 500<= macket_value < 1000:
            market_rate = 0.05
        if macket_value > 1000:
            market_rate = 0.08
        return market_rate

    def getStockChengJiaoAmount(self, code):
        df =  self.getStockInfo(code,self.getStartByEdate(self.getCurrentDate(), 30),self.getCurrentDate())
        #print(df)
        liutong_v = df['amount'].values[-1]
        if df['trade_date'].values[-1] == self.getCurrentDate2():
            liutong_v = df['amount'].values[-2]
        print('成交量：', liutong_v)
        return liutong_v

    def getAllHangYe_THS(self):
        hy_df = self.pro.ths_index(exchange='A',type='I')
        print('total:', hy_df['count'].sum())
        print(hy_df)
        return hy_df
    def getAllHangYe_SW(self):
        hy_df = self.pro.index_classify(level='L3',src='SW2021')
        print(hy_df)
        return hy_df

    def getTwoDaysNum(self,date1,date2):
        d1 = pd.to_datetime(date1)
        d2 = pd.to_datetime(date2)
        num = (d1-d2) / pd.offsets.Day(1)
        print('num:',num)

    def getIndexTest(self):
        #df = self.pro.ths_index(exchange='A')
        df = self.pro.top_list(trade_date='20220112')
        print(df)

    def getPreDateList(self, edate,count):
        preDaysArr = []
        preDaysArr.append(edate)
        for i in range(1,count):
            today = datetime.datetime.strptime(edate, "%Y-%m-%d")
            preWorkingDay = today - BDay(i)
            date = preWorkingDay.strftime('%Y-%m-%d')
            preDaysArr.append(date)
        print(preDaysArr)
        return preDaysArr

    def getPreDateListJQ(self, edate,count):
        preDaysArr = []
        preDaysArr.append(edate)
        for i in range(1,count):
            today = datetime.datetime.strptime(edate, "%Y-%m-%d")
            preWorkingDay = today - BDay(i)
            date = preWorkingDay.strftime('%Y-%m-%d')
            preDaysArr.append(date)
        s = str(preDaysArr)
        s = s.replace('[','(').replace(']',')')
        #print(s)
        return s

    def getStockDateReturn(self,code,date):
        df = self.getStockInfo(code,self.getStartByEdate2(date,30),date)
        #print(df)
        dateReturn = (df['close'].values[-1]/df['close'].values[-2] -1) * 100
        print('code:',code,'date:',date,'dateReturn:',dateReturn)
        return dateReturn

    def getStockFH(self,code):
        df = self.pro.dividend(ts_code=code,fields='ts_code,div_proc,stk_div,record_date,ex_date')
        df = df[df['div_proc']=='实施']
        if len(df) > 0:
            exDate = df['ex_date'].values[0]
            print('exDate:',exDate)
            if exDate is None:
                return False, ''
            else:
                print('1')
                return True, self.formatDateDB(df['ex_date'].values[0])
        return False,''

    #strftime('%Y-%m-%d %H:%M:%S')
    def toDate1(self,date):
        d = datetime.datetime.strptime(date, '%Y-%m-%d')
        return d
    def toDate2(self,date):
        d = datetime.datetime.strptime(date, '%Y-%m-%d %H:%M:%S')
        return d

    def toDate22(self,date):
        d = datetime.datetime.strptime(date, '%Y-%m-%d %H:%M:%S')
        d = d.strftime('%Y%m%d')
        return d
    def isFHDateBetweenZS(self,startDate,endDate,date):
        d1 = self.toDate2(startDate)
        d2 = self.toDate2(endDate)
        date = self.toDate1(date)
        return d1 <= date <= d2
    def getTradeDate(self,startDate,endDate):
        df = self.pro.trade_cal(exchange='SSE',start_date=startDate,end_date=endDate,is_open='1')
        return df['cal_date'].values

    def getTradeDateCount(self,endDate, count):
        date_arr = []
        try:
            df = self.pro.trade_cal(exchange='SSE',is_open='1',end_date=endDate)
            # print(df)
            cal_date_arr =  df['cal_date'].values
            print(cal_date_arr)
            cal_index = 0
            while(True):
                if len(date_arr) == len(cal_date_arr):
                    break
                if len(date_arr) > count:
                    break
                date_arr.append(cal_date_arr[cal_index])
                cal_index = cal_index+1
            print(date_arr)
        except Exception as e:
            print(e)
        return date_arr

    def getPreTradeDate(self,date):
        df = self.pro.trade_cal(end_date=date, is_open='1')
        # print(df)
        if len(df)>0:
            return df['pretrade_date'].values[0]
        else:
            return date

    def getLasrTradeDateNum2(self, date):
        df = self.pro.trade_cal(end_date=date, is_open='1')
        print(df)
        if len(df) > 0:
            return df['cal_date'].values[-1],df['pretrade_date'].values[-1]
        else:
            return date,''

    def getNextTradeDate(self,date):
        if len(self.tradeDateArr) == 0:
            self.tradeDateArr = self.getTradeDate('20100101', '20261231')
        # dateArr = self.getTradeDate('20100101', '20251231')
        # dateArr2 = self.getTradeDate('20100101', date)
        # cur_trade_date = dateArr2[0]
        dateArr = self.tradeDateArr
        cur_trade_date = date
        print('cur_trade_date：', date)
        next_trade_date = ''
        index = 0
        while True:
            if index + 1 > len(dateArr):
                break
            if dateArr[index] == cur_trade_date:
                if index != len(dateArr) - 1:
                    next_trade_date = dateArr[index - 1]
                    print('nex_trade_date:', next_trade_date)
                    break
            index = index + 1
        return next_trade_date

    def get_zt_limit_price_stocks(self,date):
        df = self.pro.stk_limit(trade_date=date)
        return df

    def isAOpen(self):
        isOpen = False
        # 获取当前日期和时间
        now = datetime.datetime.now()
        current_time = now.time()

        # 获取 A 股交易日历数据
        cal = self.pro.trade_cal(exchange='SSE', start_date='20200101', end_date='20251231')
        cal = cal[cal.is_open == 1]  # 筛选出开市的日期

        # 获取 A 股市场的开市和闭市时间段（以分钟为单位）
        market_open_time = datetime.time(9, 30)  # 开市时间
        market_close_time = datetime.time(15, 0)  # 闭市时间

        # 判断今天是否是交易日
        if now.strftime('%Y%m%d') in cal.cal_date.values:
            # 如果是交易日，再判断当前时间是否在开市和闭市时间段内
            if market_open_time <= current_time <= market_close_time:
                print("A 股市场当前处于开市状态！")
                isOpen = True
            else:
                print("A 股市场当前处于闭市状态。")
        else:
            print("A 股市场今天休市。")
        return isOpen


if __name__ == '__main__':
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    tss = TSDataSource()
    print(tss.getNextTradeDate(tss.getCurrentDate2()))
    # df = tss.getStockInfoFreq2(code='600217.SH',startDate='20100101',endDate='20250515',freq='1min',page=2)
    # print(df)
    # csv_name = "600217.csv"
    # df.to_csv(csv_name, index=False)
    # print(f'EXPORT: Saved DataFrame to {csv_name}')
    # tss.isAOpen()
    # next_trade_date = tss.getNextTradeDate(tss.getCurrentDate2())
    # tss.getStockInfoFreq('600436.SH','20230101','20230331','D')
    # tss.getLasrTradeDateNum2('20221206')
    # tss.getStockInfoFreqLastHeadCount('600121.SH','20221101','2022-12-03','5min',1)
    # tss.getTradeDateCount(10)
    # tss.getPreTradeDate('20221029')
    #tss.getStockFH('601101.SH')
   # tss.getAllHangYe_THS()
    #tss.getTwoDaysNum('2021-12-10','2021-12-01')
    #preDate = tss.getPreDateByEdate('2021-12-24')
    #print('preDate:',preDate)
    #tss.getWeekStockInfo('600071.sh','20200101','20211231')
    #tss.formatDateDB('2021-01-03')
    #tss.getPreDateList('2022-01-14',10)
    #tss.getStockDateReturn('600995.sh','20220118')
    #tss.findAllFundDF()
    #tss.getPreDateListJQ('2022-03-19',5)
    #tss.getStockTorRate('603327.SH','2022-06-30')
    #hasFH,fhDate = tss.getStockFH('601101.SH')
    #print('hasFH:',hasFH,'fhDate:',fhDate)
    # codeArr = tss.findMainStocks()
    # print(len(codeArr))