import tushare as ts
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from ts_data_source import  TSDataSource

# 设置Tushare的token，需要先在Tushare官网申请
# ts.set_token('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')
#
# 初始化Tushare对象
# pro = ts.pro_api()


# 获取股票数据
# def get_stock_data(stock_code, start_date, end_date, freq):
#     df = ts.pro_bar(ts_code=stock_code, start_date=start_date, end_date=end_date, freq=freq)
#     # 将数据按时间降序排列
#     df = df.sort_values(by='trade_time', ascending=True)
#     return df


# 计算MACD指标
# def calculate_macd(df):
#     df['ema12'] = df['close'].ewm(span=12, adjust=False).mean()
#     df['ema26'] = df['close'].ewm(span=26, adjust=False).mean()
#     df['macd'] = df['ema12'] - df['ema26']
#     df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()
#     df['diff'] = df['macd'] - df['signal']

# 计算MACD指标中的DIFF和DEA
def calculate_macd(df):
    df['ema12'] = df['close'].ewm(span=12, adjust=False).mean()
    df['ema26'] = df['close'].ewm(span=26, adjust=False).mean()
    df['diff'] = df['ema12'] - df['ema26']  # DIFF是快速EMA减去慢速EMA
    df['dea'] = df['diff'].ewm(span=9, adjust=False).mean()  # DEA是DIFF的9日EMA
    df['macd'] = 2 * (df['diff'] - df['dea'])  # MACD是DIFF和DEA的差值，并且通常会乘以2


# 计算指定区间内MACD的面积和diff的最值以及时间
def calculate_macd_area_and_diff(df, filter_value):
    df_filtered = df.copy()
    if filter_value == -1:
        df_filtered = df[df['macd'] < 0]
        min_diff_value = df_filtered['diff'].min()
        min_diff_time = df_filtered[df_filtered['diff'] == min_diff_value]['trade_time'].iloc[0]
        macd_area = np.trapz(df_filtered['macd'], dx=1)
        max_diff_value = None
        max_diff_time = None
    elif filter_value == 1:
        df_filtered = df[df['macd'] > 0]
        max_diff_value = df_filtered['diff'].max()
        max_diff_time = df_filtered[df_filtered['diff'] == max_diff_value]['trade_time'].iloc[0]
        macd_area = np.trapz(df_filtered['macd'], dx=1)
        min_diff_value = None
        min_diff_time = None
    else:
        min_diff_value = None
        min_diff_time = None
        max_diff_value = None
        max_diff_time = None
        macd_area = None

    return macd_area, min_diff_value, min_diff_time, max_diff_value, max_diff_time

def cal_stock_ld(code,date,freq,seg,data):
    print('seg:',seg)
    stock_code = code
    end_date = date
    start_date = (datetime.strptime(end_date, "%Y%m%d") - timedelta(days=365)).strftime("%Y%m%d")  # 计算一年前的日期
    filter_value = 1  # -1代表只取MACD为负值，1代表只取MACD为正值
    if seg['start_price'] > seg['end_price']:
        filter_value = -1

    stock_data = data
    print(stock_data)
    calculate_macd(stock_data)

    # 指定区间的开始时间和结束时间
    interval_start_time = seg['start_time']  # 替换成你的区间开始时间
    interval_end_time = seg['end_time']  # 替换成你的区间结束时间


    interval_data = stock_data[
        (stock_data['trade_time'] >= interval_start_time) & (stock_data['trade_time'] <= interval_end_time)]

    print(interval_data)
    macd_area, min_diff_value, min_diff_time, max_diff_value, max_diff_time = calculate_macd_area_and_diff(
        interval_data, filter_value)

    print(
        f"{stock_code} {interval_start_time} 到 {interval_end_time} 区间内的MACD{'正' if filter_value == 1 else '负'}值面积为: {macd_area}")

    if filter_value == -1:
        print(f"Diff线的最小值为: {min_diff_value}，时间为: {min_diff_time}")
    elif filter_value == 1:
        print(f"Diff线的最大值为: {max_diff_value}，时间为: {max_diff_time}")


    return round(macd_area,2),min_diff_value,max_diff_value


######################################2025 计算macd 面积 ################################################################
def cal_macd_area(stock_code,line,cal_freq,date):
    tsds = TSDataSource()
    ts_date = date  # tsds.formatDateTS(date)
    start_date = '20210101'
    print('start_date:', start_date, 'end_date:', ts_date)

    df = tsds.getStockInfoFreq(code=stock_code, startDate=start_date, endDate=ts_date, freq=cal_freq)

    df['trade_time_old'] = df['trade_time'].copy()
    df['trade_time'] = pd.to_datetime(df['trade_time'])

    df_merged = merge_first_bar(df)
    print(df_merged.tail(100))

    # 计算 MACD
    short_window = 12
    long_window = 26
    signal_window = 9

    df_merged['ema_short'] = df_merged['close'].ewm(span=short_window, adjust=False).mean()
    df_merged['ema_long'] = df_merged['close'].ewm(span=long_window, adjust=False).mean()
    df_merged['dif'] = df_merged['ema_short'] - df_merged['ema_long']
    df_merged['dea'] = df_merged['dif'].ewm(span=signal_window, adjust=False).mean()
    df_merged['macd'] = 2 * (df_merged['dif'] - df_merged['dea'])


    line_start_date = line['start_time']
    line_end_date = line['end_time']
    line_start_date_ts = tsds.formatDate4(line_start_date)
    line_end_date_ts = tsds.formatDate4(line_end_date)
    is_line_down = line['start_price'] > line['end_price']
    macd_area = 0

    for idx, row in df_merged.iterrows():
        if df_merged['trade_time_old'].values[idx] is None:
            continue
        bar_start_date_ts = tsds.formatDate4(df_merged['trade_time_old'].values[idx])
        if line_start_date_ts <= bar_start_date_ts <= line_end_date_ts:
            bar_macd = df_merged['macd'].values[idx]
            if is_line_down:
                if bar_macd < 0:
                    macd_area += bar_macd
            else:
                if bar_macd >= 0:
                    macd_area += bar_macd

    last_macd_value = df_merged['macd'].values[-1]
    print('stock:',stock_code,'macd_area:',macd_area,'last_macd_value:',last_macd_value)

    return macd_area,last_macd_value


def cal_dif_cross_zero_times(stock_code,line,cal_freq,date):
    tsds = TSDataSource()
    ts_date = date  # tsds.formatDateTS(date)
    start_date = '20210101'
    print('start_date:', start_date, 'end_date:', ts_date)

    df = tsds.getStockInfoFreq(code=stock_code, startDate=start_date, endDate=ts_date, freq=cal_freq)
    df['trade_time_old'] = df['trade_time'].copy()
    df['trade_time'] = pd.to_datetime(df['trade_time'])

    df_merged = merge_first_bar(df)
    print(df_merged)

    # 计算 MACD
    short_window = 12
    long_window = 26
    signal_window = 9

    df_merged['ema_short'] = df_merged['close'].ewm(span=short_window, adjust=False).mean()
    df_merged['ema_long'] = df_merged['close'].ewm(span=long_window, adjust=False).mean()
    df_merged['dif'] = df_merged['ema_short'] - df_merged['ema_long']
    df_merged['dea'] = df_merged['dif'].ewm(span=signal_window, adjust=False).mean()
    df_merged['macd'] = 2 * (df_merged['dif'] - df_merged['dea'])


    line_start_date = line['start_time']
    line_end_date = line['end_time']
    line_start_date_ts = tsds.formatDate4(line_start_date)
    line_end_date_ts = tsds.formatDate4(df_merged['trade_time_old'].values[-1])
    dif_cross_zero_times = 0
    dif_cross_zero_last_time_arr = []
    macd_gold_cross_dif_above_zero_times = 0
    macd_gold_cross_diff_above_zero_time_arr = []

    for idx, row in df_merged.iterrows():
        if pd.isna(df_merged['trade_time_old'].values[idx]):
            continue
        # print('idx:::::' + str(idx))
        # print('trade_time_old:::::'+df_merged['trade_time_old'].values[idx])
        bar_start_date_ts = tsds.formatDate4(df_merged['trade_time_old'].values[idx])
        if line_start_date_ts <= bar_start_date_ts <= line_end_date_ts:
            #dif上穿0轴次数
            # print('time:'+df_merged['trade_time_old'].values[idx]+'dif:'+str(df_merged['dif'].values[idx]))
            if idx == len(df_merged)-1:
                break
            else:
                if df_merged['dif'].values[idx] <=0 and df_merged['dif'].values[idx+1] > 0:
                    # print('IN_CROSS_ZERO|||||||||||||||||||||||||||||||||||||||||||||||||||||||')
                    dif_cross_zero_times += 1
                    dif_cross_zero_last_time_arr.append(df_merged['trade_time_old'].values[idx+1])
                if df_merged['macd'].values[idx] <= 0 and  df_merged['macd'].values[idx+1] > 0 and df_merged['dif'].values[idx] >=0 and df_merged['dif'].values[idx+1] >0:
                    macd_gold_cross_dif_above_zero_times += 1
                    macd_gold_cross_diff_above_zero_time_arr.append(df_merged['trade_time_old'].values[idx+1])
    print('stock:'+stock_code+' dif_cross_zero_times: '+str(dif_cross_zero_times)+' dif_cross_zero_last_time: '+str(dif_cross_zero_last_time_arr))
    print('stock:' + stock_code + ' macd_gold_cross_dif_above_zero_times: ' + str(
        macd_gold_cross_dif_above_zero_times) + ' macd_gold_cross_diff_above_zero_time_arr: ' + str(macd_gold_cross_diff_above_zero_time_arr))
    return dif_cross_zero_times,dif_cross_zero_last_time_arr,macd_gold_cross_dif_above_zero_times,macd_gold_cross_diff_above_zero_time_arr

def merge_first_bar(df: pd.DataFrame) -> pd.DataFrame:
    """
    将 df 中每天的 09:30 和 10:00 两根 30min K 线合并成一根（标记为 10:00），
    其它时间点的 K 线保持原样。
    要求 df 包含列：['trade_time','open','high','low','close','vol','amount']，
    且 'trade_time' 已经是 pd.Timestamp。
    返回新的 df，按时间排序。
    """
    # 拆分日期、时间
    df['date'] = df['trade_time'].dt.date
    df['time'] = df['trade_time'].dt.time

    merged_rows = []
    for date, grp in df.groupby('date'):
        grp = grp.sort_values('trade_time')

        bar_930 = grp[grp['time'] == pd.to_datetime('09:30').time()]
        bar_1000 = grp[grp['time'] == pd.to_datetime('10:00').time()]

        if len(bar_930) == 1 and len(bar_1000) == 1:
            b9 = bar_930.iloc[0]
            b10 = bar_1000.iloc[0]
            merged = {
                'trade_time': b10['trade_time'],       # 标记为 10:00
                'open'      : b9['open'],              # 首根开盘
                'high'      : max(b9['high'], b10['high']),
                'low'       : min(b9['low'], b10['low']),
                'close'     : b10['close'],            # 以第二根收盘
                'vol'       : b9['vol'] + b10['vol'],
                'amount'    : b9['amount'] + b10['amount'],
                'date'      : date,
                'time'      : b10['time'],
                'trade_time_old': b10['trade_time'].strftime("%Y-%m-%d %H:%M:%S")
            }
            # 直接追加 dict
            merged_rows.append(merged)
        else:
            # 如果缺少任意一根，则保留当天 10:00 的原始
            row1000 = grp[grp['time'] == pd.to_datetime('10:00').time()]
            if not row1000.empty:
                merged_rows.append(row1000.iloc[0].to_dict())

        # 保留 10:30 及之后所有原始行
        rest = grp[grp['time'] >= pd.to_datetime('10:30').time()].copy()
        merged_rows.extend(rest.to_dict('records'))

    # 统一用 dict 列表构造 DataFrame
    df2 = pd.DataFrame(merged_rows)
    df2 = df2.sort_values('trade_time').reset_index(drop=True)
    return df2

# 使用示例
def test_macd_merged():
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(
        code='000559.SZ',
        startDate='20210101',
        endDate='20250719',
        freq='30min'
    )
    df['trade_time_old'] = df['trade_time'].copy()

    df['trade_time'] = pd.to_datetime(df['trade_time'])

    df_merged = merge_first_bar(df)
    tt_old = df['trade_time_old'].values[-1]
    print('tt_old:',tsds.formatDate4(tt_old))
    # 计算 MACD
    short_window = 12
    long_window = 26
    signal_window = 9

    df_merged['ema_short'] = df_merged['close'].ewm(span=short_window, adjust=False).mean()
    df_merged['ema_long']  = df_merged['close'].ewm(span=long_window, adjust=False).mean()
    df_merged['dif']       = df_merged['ema_short'] - df_merged['ema_long']
    df_merged['dea']       = df_merged['dif'].ewm(span=signal_window, adjust=False).mean()
    df_merged['macd']      = 2 * (df_merged['dif'] - df_merged['dea'])

    print(df_merged.tail(10))




if __name__ == "__main__":
    # print('1111')
    # cal_macd_area(stock_code='000988.SZ',line=[],cal_freq='30min',date='20250616')
    # 设置显示选项 - 核心配置

    pd.set_option('display.max_rows', None)  # 显示所有行
    pd.set_option('display.max_columns', None)  # 显示所有列
    pd.set_option('display.width', None)  # 自动调整列宽
    pd.set_option('display.max_colwidth', None)  # 显示完整列内容
    pd.set_option('display.expand_frame_repr', False)  # 禁止换行显示
    # test_macd_merged()
    line={}
    line['start_time'] = '2025-07-01 13:00:00'
    line['end_time'] = '2025-07-15 11:09:00'
    line['start_price'] = 6.15
    line['end_price'] = 5.18
    cal_macd_area(stock_code='002424.SZ',line=line,cal_freq='30min',date='20250731')