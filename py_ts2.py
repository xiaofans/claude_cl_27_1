import tushare as ts
from ts_data_source import TSDataSource
def calculate_macd_near_zero_with_dates(token, stock_code, start_date, end_date):
    ts.set_token(token)
    pro = ts.pro_api()

    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=stock_code,startDate=start_date,endDate=end_date,freq='D')
    # df = pro.daily(ts_code=stock_code, start_date=start_date, end_date=end_date)
    # df.sort_values(by="trade_date", inplace=True)
    print(df)

    short_window = 12
    long_window = 26
    signal_window = 9

    df['ema_short'] = df['close'].ewm(span=short_window, adjust=False).mean()
    df['ema_long'] = df['close'].ewm(span=long_window, adjust=False).mean()

    df['dif'] = df['ema_short'] - df['ema_long']
    df['dea'] = df['dif'].ewm(span=signal_window, adjust=False).mean()
    df['macd'] = 2 * (df['dif'] - df['dea'])

    print(df)
    macd_std = df['macd'].std()  # 计算MACD的标准差
    tolerance_ratio = get_dynamic_tolerance_ratio(df)
    print('tolerance_ratio:',tolerance_ratio)
    tolerance = round(macd_std * tolerance_ratio,2)  # 使用MACD标准差的10%作为tolerance
    print('tolerance:',tolerance)
    near_zero_df = df[round(df['macd'].abs(),2) <= tolerance]
    near_zero_days = len(near_zero_df)
    near_zero_dates = near_zero_df['trade_date'].tolist()

    return near_zero_days, near_zero_dates


def get_dynamic_tolerance_ratio(df):
    volatility = df['close'].pct_change().std()

    if volatility < 0.01:  # 1% daily change
        return 0.05  # 5% tolerance ratio for low volatility stocks
    elif volatility < 0.03:  # 3% daily change
        return 0.10  # 10% tolerance ratio for medium volatility stocks
    else:
        return 0.20  # 20% tolerance ratio for high volatility stocks


token = 'e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655'
stock_code = '600479.SH'
start_date = '20220101'
end_date = '20230821'

days, dates = calculate_macd_near_zero_with_dates(token, stock_code, start_date, end_date)
print(f"股票{stock_code}在{start_date}到{end_date}期间，MACD 0轴附近的天数为: {days}天")
print(f"具体日期为: {', '.join(dates)}")
