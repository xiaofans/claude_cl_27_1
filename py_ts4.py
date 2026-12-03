import tushare as ts
import talib


def get_macd_data_with_talib(token, stock_code, start_date, end_date):
    ts.set_token(token)
    pro = ts.pro_api()

    # 从Tushare获取数据
    df = pro.daily(ts_code=stock_code, start_date=start_date, end_date=end_date)
    df.sort_values(by="trade_date", inplace=True)

    # 使用TA-Lib计算MACD
    df['macd'], df['signal'], df['histogram'] = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)

    return df


token = 'e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655'
stock_code = '605588.SH'
start_date = '20230116'
end_date = '20230831'

macd_df = get_macd_data_with_talib(token, stock_code, start_date, end_date)
print(macd_df[['trade_date', 'close', 'macd', 'signal', 'histogram']])
