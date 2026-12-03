import tushare as ts
import pandas as pd
import datetime
import numpy as np
import talib
from concurrent.futures import ThreadPoolExecutor
import time
from ratelimiter import RateLimiter



class StockAnalyzer:
    def __init__(self, token):
        ts.set_token(token)
        self.pro = ts.pro_api()
        self.start_date = '20200101'
        self.end_date = datetime.datetime.now().strftime('%Y%m%d')
        self.rate_limiter = RateLimiter(max_calls=200, period=60)


    def get_stock_list(self):
        with self.rate_limiter:
            stock_list = self.pro.stock_basic(exchange='', list_status='L', market='主板', fields='ts_code,symbol,name,area,industry,list_date')
        return stock_list

    def get_hist_data(self, ts_code):
        with self.rate_limiter:
            hist_data = ts.pro_bar(ts_code=ts_code, adj='qfq', start_date=self.start_date, end_date=self.end_date)
        if hist_data is not None and not hist_data.empty:
            hist_data = hist_data.sort_values(by='trade_date', ascending=True)
        return hist_data

    def get_pe_data(self, ts_code):
        with self.rate_limiter:
            pe_data = self.pro.daily_basic(ts_code=ts_code, start_date=self.start_date, end_date=self.end_date,
                                           fields='trade_date,pe_ttm')
        return pe_data

    def calculate_macd(self, data, fastperiod=12, slowperiod=26, signalperiod=9):
        macd, signal, hist = talib.MACDEXT(data['close'], fastperiod=fastperiod, fastmatype=1, slowperiod=slowperiod,
                                           slowmatype=1, signalperiod=signalperiod, signalmatype=1)
        data['macd'] = macd
        data['signal'] = signal
        data['hist'] = hist
        return data

    def get_current_days_around_zero(self, data, window=20, threshold_multiplier=0.5):
        zero_days = 0
        start_date = None
        end_date = None
        for i in range(len(data) - 1, -1, -1):
            row = data.iloc[i]
            hist = row['hist']
            macd = row['macd']
            signal = row['signal']

            if i - window < 0:
                hist_std = data['hist'].iloc[0:i + 1].std()
            else:
                hist_std = data['hist'].iloc[i - window:i + 1].std()

            dynamic_threshold = hist_std * threshold_multiplier

            if abs(hist) <= dynamic_threshold and macd >= 0 and signal >= 0:
                zero_days += 1
                end_date = row['trade_date'] if end_date is None else end_date
                start_date = row['trade_date']
            else:
                break
        return zero_days, start_date, end_date

    def analyze_single_stock(self, stock):
        ts_code = stock['ts_code']
        print('processing:',ts_code)
        pe_data = self.get_pe_data(ts_code)
        pe = pe_data.sort_values(by='trade_date', ascending=False).iloc[0]['pe_ttm']

        time.sleep(self.api_interval)
        if pe is None or pe <= 0:
            return None

        hist_data = self.get_hist_data(ts_code)

        if hist_data is None or hist_data.empty:
            return None

        macd_data = self.calculate_macd(hist_data)
        zero_days, start_date, end_date = self.get_current_days_around_zero(macd_data)

        if zero_days >0:
            return ts_code, stock['name'], zero_days, start_date, end_date
        else:
            return None

    def analyze_stocks(self):
        stock_list = self.get_stock_list()
        results = []

        with ThreadPoolExecutor() as executor:
            futures = [executor.submit(self.analyze_single_stock, stock) for _, stock in stock_list.iterrows()]

        for future in futures:
            result = future.result()
            if result is not None:
                results.append(result)

        sorted_results = sorted(results, key=lambda x: x[2], reverse=True)
        return sorted_results

if __name__ == '__main__':
    analyzer = StockAnalyzer('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')
    sorted_results = analyzer.analyze_stocks()

    print('股票代码, 股票名称, 当下连续在0轴附近的天数, 开始时间, 结束时间')
    for result in sorted_results:
        print(f'{result[0]}, {result[1]}, {result[2]}, {result[3]}, {result[4]}')