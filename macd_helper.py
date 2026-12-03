import tushare as ts
import pandas as pd
from datetime import datetime, timedelta

# 设置Tushare的token
ts.set_token('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')
pro = ts.pro_api()


# 获取股票数据函数
def get_stock_data(stock_code, start_date, end_date, buffer_days=250):
    start_date_buffered = (datetime.strptime(start_date, '%Y%m%d') - timedelta(days=buffer_days)).strftime('%Y%m%d')
    df = pro.daily(ts_code=stock_code, start_date=start_date_buffered, end_date=end_date)
    df['trade_date'] = pd.to_datetime(df['trade_date'])
    df.set_index('trade_date', inplace=True)
    df = df.sort_index()
    return df


# 计算MACD函数
def calculate_macd(df):
    short_ema = df['close'].ewm(span=12, adjust=False).mean()
    long_ema = df['close'].ewm(span=26, adjust=False).mean()
    df['macd'] = short_ema - long_ema
    df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()
    df['histogram'] = df['macd'] - df['signal']
    return df


# 计算MACD正周期个数及其详细信息
def count_macd_positive_cycles_with_details(df, start_date):
    df = df[start_date:]
    macd_positive_cycles = 0
    is_positive = False
    positive_periods = []

    start_time = None
    period_data = []

    for i in range(1, len(df)):
        if df['histogram'].iloc[i - 1] <= 0 and df['histogram'].iloc[i] > 0:
            is_positive = True
            start_time = df.index[i]
            period_data = [(df.index[i], df['macd'].iloc[i], df['signal'].iloc[i], df['histogram'].iloc[i])]
        elif df['histogram'].iloc[i - 1] > 0 and df['histogram'].iloc[i] <= 0:
            if is_positive:
                macd_positive_cycles += 1
                end_time = df.index[i]
                period_data.append((df.index[i], df['macd'].iloc[i], df['signal'].iloc[i], df['histogram'].iloc[i]))
                positive_periods.append((start_time, end_time, period_data))
                is_positive = False
        elif is_positive:
            period_data.append((df.index[i], df['macd'].iloc[i], df['signal'].iloc[i], df['histogram'].iloc[i]))

    return macd_positive_cycles, positive_periods


# 主程序
def cal_macd_z_num(stock_code, start_date, end_date):
    z_num = 0
    df = get_stock_data(stock_code, start_date, end_date)
    df = calculate_macd(df)

    # 截断数据以确保从start_date开始查找第一次死叉
    df_after_start = df[start_date:]

    # 查找第一次死叉
    first_dead_cross_date = None
    for i in range(1, len(df_after_start)):
        if df_after_start['histogram'].iloc[i - 1] > 0 and df_after_start['histogram'].iloc[i] <= 0:
            first_dead_cross_date = df_after_start.index[i]
            break

    if first_dead_cross_date:
        print(f"第一次死叉日期: {first_dead_cross_date}")
        macd_positive_cycles, positive_periods = count_macd_positive_cycles_with_details(df, first_dead_cross_date)
        print(f"MACD正周期个数: {macd_positive_cycles}")
        z_num = macd_positive_cycles
        for start, end, period_data in positive_periods:
            print(f"正周期开始时间: {start}, 结束时间: {end}")
            for date, macd, signal, histogram in period_data:
                print(f"日期: {date}, MACD: {macd}, Signal: {signal}, Histogram: {histogram}")
    else:
        print("指定日期之后没有发现死叉")

    return z_num

# # 示例调用
# stock_code = '000550.SZ'  # 请替换为你关注的股票代码
# start_date = '20231117'  # 指定开始日期
# end_date = '20240111'  # 指定结束日期
#
# main(stock_code, start_date, end_date)
