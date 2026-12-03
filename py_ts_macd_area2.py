import tushare as ts
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 设置Tushare的token，需要先在Tushare官网申请
ts.set_token('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')

# 初始化Tushare对象
pro = ts.pro_api()


# 获取股票数据
def get_stock_data(stock_code, start_date, end_date, freq):
    df = ts.pro_bar(ts_code=stock_code, start_date=start_date, end_date=end_date, freq=freq)
    return df


# 计算MACD指标
def calculate_macd(df):
    df['ema12'] = df['close'].ewm(span=12, adjust=False).mean()
    df['ema26'] = df['close'].ewm(span=26, adjust=False).mean()
    df['macd'] = df['ema12'] - df['ema26']
    df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()
    df['diff'] = df['macd'] - df['signal']


# 计算指定区间内MACD的面积和diff的最值
def calculate_macd_area_and_diff(df, filter_value):
    df_filtered = df.copy()
    if filter_value == -1:
        df_filtered = df[df['macd'] < 0]
        max_diff_value = None
        min_diff_value = df_filtered['diff'].min()
        macd_area = np.trapz(df_filtered['macd'], dx=1)
    elif filter_value == 1:
        df_filtered = df[df['macd'] > 0]
        max_diff_value = df_filtered['diff'].max()
        min_diff_value = None
        macd_area = np.trapz(df_filtered['macd'], dx=1)
    else:
        min_diff_value = None
        max_diff_value = None
        macd_area = None

    return macd_area, min_diff_value, max_diff_value


if __name__ == "__main__":
    stock_code = '600186.SH'  # 替换成你要查询的股票代码
    end_date = '20231009'  # 替换成你要查询的结束日期
    start_date = (datetime.strptime(end_date, "%Y%m%d") - timedelta(days=365)).strftime("%Y%m%d")  # 计算一年前的日期
    freq = '1min'  # 替换成你要查询的频次，支持 'daily', '1min', '5min', '15min', '30min', 和 '60min'
    filter_value = 1  # -1代表只取MACD为负值，1代表只取MACD为正值

    stock_data = get_stock_data(stock_code, start_date, end_date, freq)
    calculate_macd(stock_data)

    # 指定区间的开始时间和结束时间
    interval_start_time = '2023-09-28 09:30:00'  # 替换成你的区间开始时间
    interval_end_time = '2023-09-28 15:00:00'  # 替换成你的区间结束时间

    interval_data = stock_data[
        (stock_data['trade_time'] >= interval_start_time) & (stock_data['trade_time'] <= interval_end_time)]

    macd_area, min_diff_value, max_diff_value = calculate_macd_area_and_diff(interval_data, filter_value)

    print(
        f"{stock_code} {interval_start_time} 到 {interval_end_time} 区间内的MACD{'正' if filter_value == 1 else '负'}值面积为: {macd_area}")
    print(
        f"Diff线的{'最小' if filter_value == -1 else '最大'}值为: {min_diff_value if filter_value == -1 else max_diff_value}")
