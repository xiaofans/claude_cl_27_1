from db.basic.StockMACDUniverseModel import get_universe_day_stock_macd_list2
from ts_hx_finder_c1 import buy_sell
from ts_data_source import TSDataSource
def con_buy3_like(date,freq):
    cursor = get_universe_day_stock_macd_list2(date=date)
    con_arr = []
    for c in cursor:
        stock = c.code
        lines,zss = cl_zs_fx(code=stock,date=date,freq=freq)
        if len(lines) < 4 or len(zss) == 0:
            continue
        last_line = lines[-1]
        last_zs = eval(zss[-1])
        pre_same_fx_line = lines[-3]
        force_rate = float(last_zs['leave_force']) / float(last_zs['prev2_leave_force'])
        if float(last_line['end_price']) > float(last_zs['zg']) * 0.998:
            if stock not in con_arr:
                print('code:', stock, 'force_rate:', force_rate)
                con_arr.append(stock)
    print(con_arr)


def seg_force(seg):
    return 1000 * abs(seg['end_price'] / seg['start_price'] - 1) / (seg['end_index'] - seg['start_index'])


def cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    return lines_arr, pro_a_arr

if __name__ == "__main__":
    con_buy3_like('2023-06-28','1min')