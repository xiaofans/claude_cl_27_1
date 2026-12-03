import pandas as pd
import talib
import numpy as np
import  tushare as ts
from sklearn.preprocessing import MinMaxScaler
from db.basic.StockMACDUniverseModel import get_universe_day_stock_macd_list2
from db.basic.StockUniverseModel import get_universe_day_stock_list2

from ts_data_source import TSDataSource
from db.basic.StockUniverseModel import update_universe_stock2
class ChatGPTSort:
    def __init__(self,date):
        self.date = date
        self.tsds = TSDataSource()
        self.tsdate = self.tsds.formatDateTS(self.date)
    def getUniverseStockList(self):
        stock_arr = get_universe_day_stock_list2(self.date)
        sorted_stock_list = []
        for s in stock_arr:
            if s.code not in sorted_stock_list:
                sorted_stock_list.append(s.code)
        print(sorted_stock_list)
        return sorted_stock_list

    def get_recent_macd_and_signal(self,ts_code):
        df = ts.pro_bar(ts_code=ts_code, adj='qfq', start_date=self.tsds.getStartByEdate2(self.tsdate,250), end_date=self.tsdate)
        df.sort_values(by='trade_date', ascending=True, inplace=True)
        macd, signal, hist = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        return macd[-5:], signal[-5:]

    def normalize(self,values):
        scaler = MinMaxScaler()
        normalized_values = scaler.fit_transform(values.values.reshape(-1, 1))
        return normalized_values.reshape(-1)

    def macd_signal_proximity(self,macd_values, signal_values):
        macd_normalized = self.normalize(macd_values)
        signal_normalized = self.normalize(signal_values)
        return np.mean(np.abs(macd_normalized - signal_normalized))

    def rank_closest_stock_list(self):
        sorted_stock_list = self.getUniverseStockList()
        stock_macd_signal_list = []
        for ts_code in sorted_stock_list:
            macd_values, signal_values = self.get_recent_macd_and_signal(ts_code)
            proximity = self.macd_signal_proximity(macd_values, signal_values)
            stock_macd_signal_list.append((ts_code, macd_values, signal_values, proximity))

        sorted_stocks_with_macd_signal = sorted(stock_macd_signal_list, key=lambda x: x[3])

        print("根据最近5日MACD线（黄线）和信号线（白线）的接近程度进行排序（考虑股价影响）：")
        rank = 0
        for ts_code, macd_values, signal_values, proximity in sorted_stocks_with_macd_signal:
            print(f"股票：{ts_code} 接近程度为：{proximity}")
            rank = rank+1
            update_universe_stock2(ts_code,rank)


if __name__ == "__main__":
    gptsort = ChatGPTSort('2023-04-21')
    gptsort.rank_closest_stock_list()