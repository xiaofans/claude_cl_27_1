import pandas as pd

from ESHangYe import ESHangYe
from YQTrader import ESTraderMasterSina11
from ts_data_source import TSDataSource

from ts_hx_finder_c5 import buy_sell as w_buy_sell
from push.push_mail import send_qq_mail
from db.basic.DailyOperateLogModel import create_day_record

# from db.basic.DayRecordModel import get_day_record_freq_subtype

from db.basic.TradeSignalDayRecordModel import get_trade_signal_stock_record2
import traceback

from py_ts5 import cal_stock_pz_bc_leave_zs
from py_ts5 import cal_stock_trend_bc

from db.basic.TwoLevelUniverseyqModel import get_universe_day_stock_info




def cal_stock_sell3(codeDict,date,freq,isDailySell):
    print('1')
    code = codeDict['code']
    amount = codeDict['amount']
    if int(amount) == 0:
        return
    tsds = TSDataSource()
    eshy = ESHangYe()
    if isDailySell:
        #是否跌破支撑位
        sc = get_universe_day_stock_info(code=code)
        supportPrice = 0
        for c in sc:
            supportPrice = c.supportPrice
        curPrice = eshy.getCurrentPrice(code=code)
        print('code:',code,'supportPrice:',supportPrice,'curPrice:',curPrice)
        if float(curPrice) < float(supportPrice):
            send_qq_mail('SELL AUTO:', 'code:' + code + 'LOW SUPPORT')
            if int(amount) > 0:
                sell_stocks(code=code,amount=amount)
    else:
        try:
            realdf = eshy.get_code_k_line(stockcode=code, freq=freq)
            # 盘整背驰
            is_leave_zs,bc_txt = cal_stock_pz_bc_leave_zs(code=code,date=date,isreal=True,count=0,realdf=realdf,freq=freq)
            if bc_txt == 'pz_up_bc' and is_leave_zs:
                send_qq_mail('SELL AUTO:', 'code:' + code + 'PZ_UP_BC')
                if int(amount) > 0:
                    sell_stocks(code=code, amount=amount)
            else:
                #趋势背驰
                trend_bc_txt = cal_stock_trend_bc(code=code,date=date,freq=freq,isreal=True,count=0,realdf=realdf)
                if trend_bc_txt == 'trend_up_bc':
                    send_qq_mail('SELL AUTO:', 'code:' + code + 'TREND_UP_BC')
                    if int(amount) > 0:
                        sell_stocks(code=code, amount=amount)
        except Exception as e:
            print(e)


    # if isDailySell:
    #     pre_trade_date = tsds.getPreTradeDate(date=date)
    #     #15min 向上 卖一半
    #     df_cur = tsds.getStockInfoFreq(code=code,startDate=tsds.getStartByEdate2(date),endDate=date,freq='15min')
    #     df_pre = tsds.getStockInfoFreq(code=code,startDate=tsds.getStartByEdate2(pre_trade_date),endDate=pre_trade_date,freq='15min')
    #     try:
    #         buy_list,pro_a_arr,lines_arr = w_buy_sell(code, date, df_cur, '15min')
    #         pre_buy_list, pre_pro_a_arr, pre_lines_arr = w_buy_sell(code, date, df_pre, '15min')
    #
    #         last_line = lines_arr[-1]
    #         pre_last_line = pre_lines_arr[-1]
    #         if last_line['start_price'] < last_line['end_price'] and pre_last_line['start_price'] > pre_last_line['end_price']:
    #             send_qq_mail('SELL AUTO:', 'code:' + code + '15MIN UP')
    #             if int(amount) > 0:
    #                 sell_stocks(code=code, amount=amount/2)
    #     except Exception as e:
    #         print(e)
    #
    #     # 60min 向上 卖完
    #     df_cur = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(date), endDate=date, freq='60min')
    #     df_pre = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(pre_trade_date),
    #                                    endDate=pre_trade_date, freq='60min')
    #     try:
    #         buy_list, pro_a_arr, lines_arr = w_buy_sell(code, date, df_cur, '60min')
    #         pre_buy_list, pre_pro_a_arr, pre_lines_arr = w_buy_sell(code, date, df_pre, '60min')
    #
    #         last_line = lines_arr[-1]
    #         pre_last_line = pre_lines_arr[-1]
    #         if last_line['start_price'] < last_line['end_price'] and pre_last_line['start_price'] > pre_last_line[
    #             'end_price']:
    #             send_qq_mail('SELL AUTO:', 'code:' + code + '60MIN UP')
    #             if int(amount) > 0:
    #                 sell_stocks(code=code, amount=amount)
    #     except Exception as e:
    #         print(e)



def sell_stocks(code,amount):
    for i in range(1,5):
        print('SELL LOOP >>>>>>>>>>>>>>>>>>>>>>',i)
        try:
            est11 = ESTraderMasterSina11(True)
            est11.sell(code=code,holdAmount=amount)
            break
        except Exception as e:
            print(e)
            continue

def check_hold_stocks_should_sell(date,isDailySell):
    print('2')
    for i in range(1,5):
        print('LOOP >>>>>>>>>>>>>>>>:',i)
        try:
            est11 = ESTraderMasterSina11(False)
            hold_stocks,msg = est11.getCurrenHoldStocks2()
            if msg == '':
                for hs in hold_stocks:
                    print('hs:',hs)
                    cal_stock_sell3(codeDict=hs,date=date,freq='15min',isDailySell=isDailySell)
            else:
                print('load hold stocks error:',msg)
                # check_hold_stocks_should_sell(date,isDailySell)
            break
        except Exception as e:
            print(e)
            traceback.print_exc()
            continue


if __name__ == "__main__":
    print('hello!!')
    # check_hold_stocks_should_sell(date='20240528',isDailySell=True)
    mock_dict = {}
    mock_dict['code'] = '600887.SH'
    mock_dict['amount'] = 100
    # cal_stock_sell3()