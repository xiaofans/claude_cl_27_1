import tushare as ts
import pandas as pd
import talib
import tushare as ts
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch.nn.functional as F


from ts_data_source import TSDataSource

tsds = TSDataSource()
# 下载数据
df = tsds.getStockInfoFreq('600436.SH','20220101','20221231','D')


# 计算价格的极值点
def get_extremum(df):
    """
    计算价格的极值点
    """
    high = df['high'].values
    low = df['low'].values
    close = df['close'].values
    n = len(df)

    # 初始化极值点
    extremum = np.zeros(n)
    extremum[0] = 1
    extremum[-1] = -1

    # 判断每个点是否为极值点
    for i in range(1, n - 1):
        if (high[i] > high[i - 1] and high[i] > high[i + 1]) or \
                (low[i] < low[i - 1] and low[i] < low[i + 1]):
            extremum[i] = np.sign(close[i] - close[i - 1]) * np.sign(close[i + 1] - close[i])

    return extremum


# 计算笔的信息
def get_pen(df):
    """
    计算笔的信息
    """
    extremum = get_extremum(df)
    n = len(df)

    # 初始化笔
    pen = np.zeros(n)

    # 判断每个点是否为笔的顶底分界点
    for i in range(1, n - 1):
        if extremum[i] != 0 and extremum[i] != extremum[i - 1]:
            pen[i] = extremum[i]

    return pen


# 计算线段的信息
def get_segment(df):
    """
    计算线段的信息
    """
    pen = get_pen(df)
    n = len(df)

    # 初始化线段
    segment = np.zeros(n)

    # 判断每个点是否为线段的顶底分界点
    for i in range(1, n - 1):
        if pen[i] != 0 and pen[i] != pen[i - 1]:
            if pen[i] == 1:
                # 向上线段
                j = i + 1
                while j < n and pen[j] != -1:
                    if df['high'][j] > df['high'][i]:
                        break
                    j += 1
                if j < n:
                    segment[i:j] = 1
            else:
                # 向下线段
                j = i + 1
                while j < n and pen[j] != 1:
                    if df['low'][j] < df['low'][i]:
                        break
                    j += 1
                if j < n:
                    segment[i:j] = -1

    # 处理线段的严格性
    for i in range(1, n - 1):
        if segment[i] != 0:
            if segment[i] == 1:
                # 向上线段
                high = df['high'][i]
                j = i + 1
                while j < n and segment[j] != -1:
                    if df['high'][j] > high:
                        segment[j] = 0
                        break
                    high = max(high, df['high'][j])
                    j += 1
            else:
                # 向下线段
                low = df['low'][i]
                j = i + 1
                while j < n and segment[j] != 1:
                    if df['low'][j] < low:
                        segment[j] = 0
                        break
                    low = min(low, df['low'][j])
                    j += 1

    return segment


# 计算中枢的信息
def get_zhongshu(df):
    """
    计算中枢的信息
    """
    segment = get_segment(df)
    n = len(df)

    # 初始化中枢
    zhongshu = np.zeros(n)

    # 判断每个点是否为中枢的顶底分界点
    for i in range(2, n - 2):
        if segment[i] == 1 and segment[i - 1] == -1 and segment[i - 2] == 1:
            # 上中枢
            j = i + 1
            while j < n and segment[j] == 1:
                j += 1
            if j < n and segment[j] == -1:
                k = j + 1
                while k < n and segment[k] == -1:
                    k += 1
                if k < n and segment[k] == 1:
                    zhongshu[i:k + 1] = 1
        elif segment[i] == -1 and segment[i - 1] == 1 and segment[i - 2] == -1:
            # 下中枢
            j = i + 1
            while j < n and segment[j] == -1:
                j += 1
            if j < n and segment[j] == 1:
                k = j + 1
                while k < n and segment[k] == 1:
                    k += 1
                if k < n and segment[k] == -1:
                    zhongshu[i:k + 1] = -1

    # 处理中枢的严格性
    for i in range(2, n - 2):
        if zhongshu[i] != 0:
            if zhongshu[i] == 1:
                # 上中枢
                high = df['high'][i]
                j = i + 1
                while j < n and zhongshu[j] == 1:
                    if df['high'][j] > high:
                        zhongshu[j] = 0
                        break
                    high = max(high, df['high'][j])
                    j += 1
            else:
                # 下中枢
                low = df['low'][i]
                j = i + 1
                while j < n and zhongshu[j] == -1:
                    if df['low'][j] < low:
                        zhongshu[j] = 0
                        break
                    low = min(low, df['low'][j])
                    j += 1

    return zhongshu


# 计算MACD指标
def get_macd(df, fast=12, slow=26, signal=9):
    """
    计算MACD指标
    """
    close = df['close'].values
    ema_fast = pd.Series(close).ewm(span=fast).mean().values
    ema_slow = pd.Series(close).ewm(span=slow).mean().values
    diff = ema_fast - ema_slow
    dea = pd.Series(diff).ewm(span=signal).mean().values
    macd = (diff - dea) * 2

    return macd


# 计算背驰信号
def get_divergence(df):
    """
    计算背驰信号
    """
    macd = get_macd(df)
    n = len(df)

    # 初始化背驰信号
    divergence = np.zeros(n)

    # 计算背离
    for i in range(1, n - 1):
        if macd[i] > macd[i - 1] and df['close'][i] < df['close'][i - 1]:
            # 正背离
            j = i + 1
            while j < n and macd[j] <= macd[i]:
                j += 1
            if j < n and df['close'][j] < df['close'][i]:
                divergence[i] = 1
        elif macd[i] < macd[i - 1] and df['close'][i] > df['close'][i - 1]:
            # 负背离
            j = i + 1
            while j < n and macd[j] >= macd[i]:
                j += 1
            if j < n and df['close'][j] > df['close'][i]:
                divergence[i] = -1

    return divergence


# 计算买卖点
def get_signal(df):
    """
    计算买卖点
    """
    zhongshu = get_zhongshu(df)
    divergence = get_divergence(df)
    n = len(df)

    # 初始化买卖点
    signal = np.zeros(n)

    # 根据背驰和中枢判断买卖点
    for i in range(2, n - 2):
        if zhongshu[i] == 1 and zhongshu[i - 1] == -1 and divergence[i] == 1:
            # 第一类买点
            signal[i] = 1
        elif zhongshu[i] == -1 and zhongshu[i - 1] == 1 and divergence[i] == -1:
            # 第一类卖点
            signal[i] = -1
        elif zhongshu[i] == 1 and zhongshu[i - 1] == -1 and divergence[i] == -1:
            # 第二类买点
            j = i - 1
            while j >= 0 and zhongshu[j] != -1:
                j -= 1
            if j >= 0 and zhongshu[j] == -1:
                signal[j] = 1
        elif zhongshu[i] == -1 and zhongshu[i - 1] == 1 and divergence[i] == 1:
            # 第二类卖点
            j = i - 1
            while j >= 0 and zhongshu[j] != 1:
                j -= 1
            if j >= 0 and zhongshu[j] == 1:
                signal[j] = -1
        elif zhongshu[i] == 1 and zhongshu[i - 1] == 1 and divergence[i] == -1:
            # 第三类买点
            j = i - 1
            while j >= 0 and zhongshu[j] != -1:
                j -= 1
            if j >= 0 and zhongshu[j] == -1:
                signal[j] = 1
        elif zhongshu[i] == -1 and zhongshu[i - 1] == -1 and divergence[i] == 1:
            # 第三类卖点
            j = i - 1
            while j >= 0 and zhongshu[j] != 1:
                j -= 1
            if j >= 0 and zhongshu[j] == 1:
                signal[j] = -1

    return signal


# 绘制走势图
def plot_trend(df):
    """
    绘制走势图
    """
    segment = get_segment(df)
    zhongshu = get_zhongshu(df)
    signal = get_signal(df)

    plt.figure(figsize=(16, 8))
    plt.plot(df['close'], color='black', linewidth=1)

    # 标记线段
    for i in range(1, len(df) - 1):
        if segment[i] != 0:
            if segment[i] == 1:
                plt.plot([i, i + 1], [df['high'][i], df['high'][i + 1]], color='red', linewidth=2)
            else:
                plt.plot([i, i + 1], [df['low'][i], df['low'][i + 1]], color='green', linewidth=2)

    # 标记中枢
    for i in range(2, len(df) - 2):
        if zhongshu[i] != 0:
            if zhongshu[i] == 1:
                plt.plot([i - 2, i + 3], [df['high'][i], df['high'][i]], color='red', linewidth=2)
            else:
                plt.plot([i - 2, i + 3], [df['low'][i], df['low'][i]], color='green', linewidth=2)

    # 标记买卖点
    for i in range(len(df)):
        if signal[i] == 1:
            plt.scatter(i, df['low'][i], color='blue', marker='^', s=100)
        elif signal[i] == -1:
            plt.scatter(i, df['high'][i], color='blue', marker='v', s=100)

    plt.grid(True)
    plt.show()


# 测试代码
plot_trend(df)