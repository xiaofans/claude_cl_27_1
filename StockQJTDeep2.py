#MACD
#LAST DAY RATE
from db.basic.ZSSDayRecordModel import get_stock_zs_day_list
from ts_data_source import TSDataSource
from ESHangYe import ESHangYe
from db.basic.ZSSDayGXRecordModel import add_zss_gx_stock
from db.basic.ZSSDayGXRecordModel import delete_stock_gx
from db.basic.ZSSDayGXRecordModel import find_being_two_zs_stocks
from db.basic.ZSSDayGXRecordModel import find_new_two_zs_stocks
from db.basic.ZSSDayGXRecordModel import find_new_one_zs_stocks
from db.basic.ZSSNumDayRecordModel import get_stocks_zs_num_info
from ts_hx_finder_c4 import buy_sell as w_buy_sell




def cal_stock_zs_trade_date_list(date):
    tsds = TSDataSource()
    stock_list = get_stock_zs_day_list(date=date)
    cook_list = []
    stock_rise_dict = {}
    for sl in stock_list:
        if sl.code not in cook_list:
            cook_list.append(sl.code)

    for c in cook_list:
        c_r = cal_stock_date_return(code=c,date=date)
        stock_rise_dict[c] = c_r
    sort_lists = sorted(stock_rise_dict.items(), key=lambda e: e[1], reverse=True)
    print('date_return_list:',sort_lists)
    return sort_lists

def cal_stock_date_return(code,date):
    tsds = TSDataSource()
    df = tsds.getStockInfoDate(code=code,startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),endDate=tsds.formatDateTS(date))
    date_return = (df['close'].values[0] / df['close'].values[1] - 1) * 100
    print('code:',code,'date:',date,'date_return:',date_return)
    return date_return


def update_stock_gx(date):
    tsds = TSDataSource()
    eshy = ESHangYe()
    stock_list = get_stock_zs_day_list(date=date)
    cook_list = []
    stock_rise_dict = {}
    for sl in stock_list:
        if sl.code not in cook_list:
            cook_list.append(sl.code)
    for c in cook_list:
        print('c:',c)
        delete_stock_gx(code=c,date=date)
        try:
            gx  = eshy.thx_wencai_req(c)
            add_zss_gx_stock(code=c,date=date,gx=str(gx))
        except:
            add_zss_gx_stock(code=c,date=date,gx='-1')
#s1 涨停 being_new
def s1_zt_and_sub_level_being_new(date):
    tsds = TSDataSource()
    pre_trde_date = tsds.formatDateDB(tsds.getPreTradeDate(tsds.formatDateTS(date)))
    c = find_being_two_zs_stocks(date=pre_trde_date)
    canclude_stocks = []
    filter_zt_stocks = []
    for s in c:
        if s.code not in canclude_stocks:
            canclude_stocks.append(s.code)
    print(canclude_stocks)
    df_zt = get_date_zt_stocks(pre_trde_date)
    for cs in canclude_stocks:
        df = tsds.getStockInfoDate(code=cs,startDate=tsds.getStartByEdate2(tsds.formatDateTS(pre_trde_date)),endDate=tsds.formatDateTS(pre_trde_date))
        # print(df)
        zt_price = df_zt[df_zt['ts_code'] == cs]['up_limit'].values[0]
        print('code:',cs,'zt_price:',zt_price,'date:',pre_trde_date,'close_price:',df['close'].values[0])
        stock_return = cal_stock_date_return(code=cs,date=pre_trde_date)
        if df['close'].values[0] == zt_price:
        # if stock_return > 9:
            filter_zt_stocks.append(cs)
        # if cs in zt_stocks:
        #     filter_zt_stocks.append(cs)
    print(filter_zt_stocks)

#s2 收盘价高于line2 的高点
#s3 二中枢下降成立
def s2_buy1_sub_two_zs_level_new(date,freq,sub_freq):
    cl = find_new_two_zs_stocks(date=date,freq=freq,sub_freq=sub_freq)
    sub_two_zs_new_list = []
    for c in cl:
        if c.code not in sub_two_zs_new_list:
            sub_two_zs_new_list.append(c.code)
    print(sub_two_zs_new_list)
    return sub_two_zs_new_list


def s3_buy23_sub_one_zs_level_new(date,freq,sub_freq):
    cl = find_new_one_zs_stocks(date=date,freq=freq,sub_freq=sub_freq)
    sub_two_zs_new_list = []
    for c in cl:
        if c.code not in sub_two_zs_new_list:
            sub_two_zs_new_list.append(c.code)
    print(sub_two_zs_new_list)
    return sub_two_zs_new_list

def find_tl_stocks(date,l1_type,l1_freq,l2_freq,l2_type):
    total_stocks = []
    day_zs_num_stocks = get_stocks_zs_num_info(date=date,l1_type=l1_type,l1_freq=l1_freq,freq=l2_freq)
    for stock in day_zs_num_stocks:
        code = stock.code
        new_zs_num = int(stock.new_zs_num)
        if new_zs_num == 0:
            continue
        buy_list = w_cl_zs_fx(code=code,date=date,freq=l2_freq)
        if len(buy_list) >= 0:
            print(
                '########################################################################################################')
            con1 = False
            buyType = ''
            for bl in buy_list:
                buyType = bl['subType']
                if buyType == 'seg_buy':
                    continue
                con1 = buyType == l2_type
                if con1:
                    total_stocks.append(code)
    print(total_stocks)




def get_date_zt_stocks(date):
    tsds = TSDataSource()
    df = tsds.get_zt_limit_price_stocks(tsds.formatDateTS(date))
    # print(df)
    return df



def w_cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    buy_list = w_buy_sell(code, date, df, freq)
    return buy_list


if __name__ == "__main__":
    # cal_stock_date_return('600986.SH603','2023-08-18')
    # cal_stock_zs_trade_date_list('2023-07-03')
    # update_stock_gx('2023-08-18')
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20230801','20230831')
    for d in dateArr:
        print('d:', d)
        find_tl_stocks(date=tsds.formatDateDB(d),l1_type='buy3',l2_type='buy1',l1_freq='30min',l2_freq='15min')
        # r = s2_buy1_sub_two_zs_level_new(tsds.formatDateDB(d),'D','30min')
        # s3_buy23_sub_one_zs_level_new(tsds.formatDateDB(d),'D','30min')
        # s1_zt_and_sub_level_being_new(tsds.formatDateDB(d))
        # print(r)
