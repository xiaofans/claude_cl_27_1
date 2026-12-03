
import tushare as ts
import datetime
def isAOpen():
    # 获取当前日期和时间
    now = datetime.datetime.now()
    current_time = now.time()

    # 初始化 tushare
    ts.set_token('e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655')  # 请替换成你自己的 token
    pro = ts.pro_api()

    # 获取 A 股交易日历数据
    cal = pro.trade_cal(exchange='SSE', start_date='20200101', end_date='20251231')
    cal = cal[cal.is_open == 1]  # 筛选出开市的日期

    # 获取 A 股市场的开市和闭市时间段（以分钟为单位）
    market_open_time = datetime.time(9, 30)  # 开市时间
    market_close_time = datetime.time(15, 0)  # 闭市时间

    # 判断今天是否是交易日
    if now.strftime('%Y-%m-%d') in cal.cal_date.values:
        # 如果是交易日，再判断当前时间是否在开市和闭市时间段内
        if market_open_time <= current_time <= market_close_time:
            print("A 股市场当前处于开市状态！")
        else:
            print("A 股市场当前处于闭市状态。")
    else:
        print("A 股市场今天休市。")