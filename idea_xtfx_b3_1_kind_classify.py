from db.basic.SignalDayStockInfoModel import get_signal_day_stock_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
from db.basic.ClassifySignalDayStockInfoModel import create_signal_day_stock_kind_info
import talib as ta
from db.basic.StockReturnDayStockInfoModel import create_stock_return_stock_kind_info
from db.basic.ClassifySignalDayStockInfoModel import get_signal_day_stock_kind_list

from db.basic.StockReturnDayStockInfoModel import get_stock_return_all
from db.basic.StockMACDUniverseModel import get_universe_day_stock_macd_list2
from db.basic.StockMACDUniverseModel import get_universe_day_stock_macd_list

CLASS_BUY2 = 'buy2'
CLASS_BUY3_TREND = 'buy3_trend'
CLASS_BUY3 = 'buy3'
CLASS_UNKNOWN = 'unknown'
TARGET_FREQ = '30min'


def classify_signal_stock(date, freq, type):
    print('classify signal stock..')
    total_stock_c = get_signal_day_stock_list(date=date, freq=freq, type=type)
    total_stock_arr = []
    for s in total_stock_c:
        if s.code not in total_stock_arr:
            total_stock_arr.append(s.code)
    print(total_stock_arr)
    tsds = TSDataSource()
    edate_ts = tsds.formatDateTS(date)
    for code in total_stock_arr:
        dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(edate_ts, 500), edate_ts,
                                    'D')
        macd, macdsignal, macdhist = ta.MACD(dft_day['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        if macdhist[-1] < 0:
            continue
        try:
            dft = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(edate_ts, 500), edate_ts,
                                        TARGET_FREQ)
            df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft, freq=TARGET_FREQ)
            kind = buy_kind_process(lines,pro_a,trails)
            create_signal_day_stock_kind_info(code=code,date=date,freq=TARGET_FREQ,kind=kind)
        except Exception as e:
            print(e)


def buy_kind_process(lines, pro_a, tails):
    kind = CLASS_UNKNOWN
    if len(pro_a) < 2:
        return kind
    last_pro = eval(pro_a[-1])
    last_zs_time = last_pro['end_time']
    last_zs_zg_price = float(last_pro['zg'])
    last_zs_size = int(last_pro['size'])
    last_zs_zd_price = float(last_pro['zd'])

    pre_last_zs_pro = eval(pro_a[-2])
    pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
    pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
    pre_last_zs_size = int(pre_last_zs_pro['size'])

    two_zs_up = pre_last_zs_zd_price < last_zs_zd_price and pre_last_zs_zg_price < last_zs_zg_price
    line_zs = lines[-2]
    line_zs_con = line_zs['end_time'] == last_zs_time
    line_xia = lines[-1]
    line_xia_con = line_xia['start_price'] > line_xia['end_price']

    if two_zs_up and line_zs_con and line_xia_con:
        kind = CLASS_BUY2

    two_zs_down = pre_last_zs_zd_price > last_zs_zd_price and pre_last_zs_zg_price > last_zs_zg_price
    line_zs = lines[-2]
    line_zs_con = line_zs['end_time'] == last_zs_time
    line_shang = lines[-1]
    line_shang_con = line_shang['start_price'] < line_shang['end_price']

    if two_zs_down and line_zs_con and line_shang_con:
        kind = CLASS_BUY3_TREND

    two_zs_down = pre_last_zs_zd_price > last_zs_zd_price and pre_last_zs_zg_price > last_zs_zg_price
    line_zs = lines[-3]
    line_zs_con = line_zs['end_time'] == last_zs_time

    line_shang = lines[-2]
    line_shang_con = line_shang['start_price'] < line_shang['end_price']

    line_xia = lines[-1]
    line_xia_con_1 = line_xia['start_price'] > line_xia['end_price']
    line_xia_con_2 = line_xia['end_price'] >= last_zs_zg_price
    if two_zs_down and line_zs_con and line_shang_con and line_xia_con_1 and line_xia_con_2:
        kind = CLASS_BUY3


    return  kind


def cal_stock_should_sell(code,buy_date,cur_date):
    should_sell = False
    trade_return = 0
    sell_code = 0
    tsds = TSDataSource()
    buy_date_ts = tsds.formatDateTS(buy_date)
    dft_buy = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(buy_date_ts, 500), buy_date_ts,TARGET_FREQ)
    df1_buy, lines_buy, pro_a_buy, trails_buy = buy_sell(code=code, date=buy_date, dft=dft_buy, freq=TARGET_FREQ)

    cur_date_ts = tsds.formatDateTS(cur_date)
    dft_cur = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts, TARGET_FREQ)
    df1_cur, lines_cur, pro_a_cur, trails_cur = buy_sell(code=code, date=cur_date, dft=dft_cur, freq=TARGET_FREQ)

    buy_last_line = lines_buy[-1]
    buy_last_line_con = buy_last_line['start_price'] > buy_last_line['end_price']
    cur_last_line = lines_cur[-1]
    cur_last_line_con = cur_last_line['start_price'] < cur_last_line['end_price']

    cur_last_pro = eval(pro_a_cur[-1])
    cur_pro_dd = float(cur_last_pro['dd'])


    buy_price = dft_buy['close'].values[-1]
    cur_price = dft_cur['close'].values[-1]
    hold_return = (cur_price/buy_price -1) * 100
    print('code:',code,'buy_price:',buy_price,'cur_price',cur_price,'hold_return:',hold_return)

    dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                    'D')
    macd, macdsignal, macdhist = ta.MACD(dft_day['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
    if macdhist[-1] < 0:
        should_sell = True
        trade_return  = hold_return
        sell_code = 222

    if buy_last_line_con and cur_last_line_con:
        should_sell = True
        trade_return = hold_return
        sell_code = 111

    # if dft_cur['close'].values[-1] * 0.998 < cur_pro_dd:
    #     should_sell = True
    #     trade_return = hold_return
    #     sell_code = 222

    return should_sell,trade_return,sell_code

def mock_stock_test(stock,buy_date):
    tsds = TSDataSource()
    start_date_ts = tsds.formatDateTS(buy_date)
    dateArr = tsds.getTradeDate(start_date_ts, '20230405')
    print(dateArr)
    for date in dateArr:
        cur_date = tsds.formatDateDB(date)
        if buy_date == cur_date:
            continue
        shouldSell,stockReturn,sellCode = cal_stock_should_sell(stock,buy_date,cur_date)
        if shouldSell:
            print('stock:',stock,'操作完成','收益:',stockReturn,'buy_date:',buy_date,'sell_date:',cur_date,'sellCode:',sellCode)
            create_stock_return_stock_kind_info(code=stock,buydate=buy_date,selldate=cur_date,freq=TARGET_FREQ,kind='buy2',tradereturn=str(stockReturn))
            break

def mock_stock_patch():
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20230301','20230310')
    for date in dateArr:
        date_db = tsds.formatDateDB(date)
        # stockarr = get_universe_day_stock_macd_list2(date=date_db,freq='30min',kind='buy2')
        stockarr = get_universe_day_stock_macd_list2(date=date_db)
        for stock in stockarr:
            mock_stock_test(stock.code,date_db)

def mock_total_analysis():
    all = get_stock_return_all('buy2')
    up = 0
    down = 0
    total_return = 0
    for s in all:
        stock_return = float(s.tradereturn)
        if stock_return >=0:
            up = up +1
        else:
            down = down +1
        total_return += stock_return
    print('up:',up,'down:',down,'total_return:',total_return)


if __name__ == "__main__":
    # classify_signal_stock('2023-01-13','5min','s3')
    # mock_stock_test('600287.SH','2022-05-26')
    mock_stock_patch()
    # mock_total_analysis()