import tushare as ts
import pandas as pd
import talib
from sklearn.preprocessing import MinMaxScaler
from ts_data_source import TSDataSource

# 请在这里填写你的tushare token
TOKEN = 'e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655'
ts.set_token(TOKEN)
pro = ts.pro_api()
tsds = TSDataSource()

# 获取所有A股股票代码和名称
stock_list = pro.stock_basic(exchange='', list_status='L', fields='ts_code, name')
# stock_list = stock_list.head(1000)

# 定义一个函数计算MACD和收盘价
def get_macd_and_price(ts_code, start_date, end_date):
    df = ts.pro_bar(ts_code=ts_code, adj='qfq', start_date=start_date, end_date=end_date)
    # 对数据按照时间升序排序
    df.sort_values(by='trade_date', ascending=True, inplace=True)
    macd, signal, hist = talib.MACD(df['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
    return abs(hist[-1]*2), df['close'].iloc[-1]


# 获取所有股票的MACD和收盘价
stock_data = []
for index, row in stock_list.iterrows():
    ts_code = row['ts_code']
    stock_name = row['name']
    try:
        macd, close_price = get_macd_and_price(ts_code, start_date='20230101', end_date='20230331')
        stock_data.append([ts_code, stock_name, macd, close_price])
    except Exception as e:
        print(f"股票：{stock_name}（{ts_code}）获取数据失败，错误信息：{e}")

# 将股票数据转换为DataFrame
stock_data_df = pd.DataFrame(stock_data, columns=['ts_code', 'stock_name', 'macd', 'close_price'])

# 使用MinMaxScaler对MACD和收盘价进行归一化处理
scaler = MinMaxScaler()
stock_data_df[['norm_macd', 'norm_close_price']] = scaler.fit_transform(stock_data_df[['macd', 'close_price']])

# 计算归一化后的MACD与0轴的接近程度，并添加到DataFrame
stock_data_df['macd_distance'] = abs(stock_data_df['norm_macd'])

# 对股票按照接近程度进行排序
sorted_stocks = stock_data_df.sort_values(by='macd_distance', ascending=True)

print("按照MACD接近0轴程度排序的股票：")
for index, row in sorted_stocks.iterrows():
    print(f"股票：{row['stock_name']}（{row['ts_code']}）的MACD值为：{row['macd']}，归一化后的MACD值为：{row['norm_macd']}")
