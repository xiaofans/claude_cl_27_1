from py_ts_macd_area3 import cal_stock_ld
from ts_hx_finder_c1 import buy_sell
from ts_data_source import TSDataSource
from ts_hx_finder_c5 import buy_sell as w_buy_sell
import pandas as pd
from ESHangYe import ESHangYe


def get_stock_data(code,date,freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    return df


def w_cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    buy_list, pro_a, lines = w_buy_sell(code, date, df, freq)
    return buy_list, pro_a, lines,df

def w_cl_zs_fx_with_ccount(code, date, freq,count):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreqLastHeadCount(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq,headCount=count)
    buy_list, pro_a, lines = w_buy_sell(code, date, df, freq)
    return buy_list, pro_a, lines,df

def cal_seg_bc(code,date,freq,count,isReal):
    tsds = TSDataSource()
    eshy = ESHangYe()
    if isReal:
        his_df = get_stock_data(code=code,date=date,freq=freq)
        last_date_df = eshy.get_code_k_line(stockcode=code, freq=freq)
        df = pd.concat([his_df, last_date_df], ignore_index=True)
        # buy_list, pro_a, lines_arr, df = w_cl_zs_fx(code=code, date=date, freq=freq)
        buy_list, pro_a, lines_arr = w_buy_sell(code, date, df, freq)
    else:
        if count > 0:
            buy_list, pro_a, lines_arr,df = w_cl_zs_fx_with_ccount(code=code, date=date, freq=freq,count=count)
        else:
            buy_list, pro_a, lines_arr,df = w_cl_zs_fx(code=code, date=date, freq=freq)

    if lines_arr[-1]['start_price'] > lines_arr[-1]['end_price']:
        con1 = lines_arr[-1]['end_price'] < lines_arr[-3]['end_price']
    else:
        con1 = lines_arr[-1]['end_price'] > lines_arr[-3]['end_price']
    bc_dict = {}
    if not con1:
        bc_dict['area'] = '0'
        bc_dict['diff'] = '0'
        bc_dict['is_bc'] = False
        bc_dict['con1'] = False
        return bc_dict
    macd_area, min_diff, max_diff = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-1],
                                                 data=df)
    macd_area2, min_diff2, max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq,
                                                    seg=lines_arr[-3], data=df)
    if macd_area < macd_area2:
        bc_dict['area'] = '1'
    else:
        bc_dict['area'] = '0'
    if lines_arr[-1]['start_price'] > lines_arr[-1]['end_price']:
        if min_diff < min_diff2:
            bc_dict['diff'] = '1'
        else:
            bc_dict['diff'] = '0'
    else:
        if max_diff < max_diff2:
            bc_dict['diff'] = '1'
        else:
            bc_dict['diff'] = '0'

    bc_dict['is_bc'] = macd_area < macd_area2 or max_diff < max_diff2
    bc_dict['con1'] = True
    print(bc_dict)
    return bc_dict,buy_list

if __name__ == "__main__":
    cal_seg_bc(code='601360.SH',date='2023-12-16',freq='1min',count=120,isReal=False)

