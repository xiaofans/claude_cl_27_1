import tushare as ts
import pandas as pd
import datetime
import numpy as np
import talib

from ts_data_source import TSDataSource
from db.basic.StockUniverseModel import get_universe_day_stock_list2
tsds = TSDataSource()
# 设置 Tushare 的 token
ts.set_token('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')
pro = ts.pro_api()



# 定义函数计算 MACD
def calculate_macd(data, fastperiod=12, slowperiod=26, signalperiod=9):
    macd, signal, hist = talib.MACDEXT(data['close'], fastperiod=fastperiod, fastmatype=1, slowperiod=slowperiod,
                                       slowmatype=1, signalperiod=signalperiod, signalmatype=1)
    data['macd'] = macd
    data['signal'] = signal
    data['hist'] = hist
    return data


# 获取当下连续在0轴附近的天数及开始和结束时间
def get_current_days_around_zero(data, window=20, threshold_multiplier=0.5):
    zero_days = 0
    start_date = None
    end_date = None
    for i in range(len(data) - 1, -1, -1):  # 从数据的最后一行开始向前遍历
        row = data.iloc[i]
        hist = row['hist']

        if i - window < 0:
            hist_std = data['hist'].iloc[0:i + 1].std()
        else:
            hist_std = data['hist'].iloc[i - window:i + 1].std()

        dynamic_threshold = hist_std * threshold_multiplier

        if abs(hist) <= dynamic_threshold:
            zero_days += 1
            end_date = row['trade_date'] if end_date is None else end_date
            start_date = row['trade_date']
        else:
            break
    return zero_days, start_date, end_date


results = []
s_list = get_universe_day_stock_list2('2023-04-25')
for s in s_list:
    ts_code = s.code
    print('processing:',ts_code)

    # 获取历史行情数据
    # hist_data = ts.pro_bar(ts_code=ts_code, adj='qfq', start_date=start_date, end_date=end_date)
    hist_data = tsds.getStockInfoFreq(code=ts_code,startDate='20230101',endDate='20230425',freq='D')
    if hist_data is None or hist_data.empty:
        continue

    # hist_data = hist_data.sort_values(by='trade_date', ascending=True)
    print(hist_data)

    # 计算 MACD
    macd_data = calculate_macd(hist_data)

    # 获取当下连续在 0 轴附近的天数及开始和结束时间
    zero_days, start_date, end_date = get_current_days_around_zero(macd_data)

    if zero_days > 0:
        results.append((ts_code, '', zero_days, start_date, end_date))

# 根据当下连续在 0 轴附近的天数排序
sorted_results = sorted(results, key=lambda x: x[2], reverse=True)

print('股票代码, 股票名称, 当下连续在0轴附近的天数, 开始时间, 结束时间')
for result in sorted_results:
    print(f'{result[0]}, {result[1]}, {result[2]}, {result[3]}, {result[4]}')