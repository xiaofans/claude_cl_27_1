#做T
from ts_hx_finder_c2 import buy_sell
from ts_data_source import TSDataSource
from ESTraderMasterSina7 import ESTraderMasterSina7
from ESHangYe import  ESHangYe
import pandas as pd
from db.basic.StockTInfoModel import add_new_stock_t
from push.push_mail import send_qq_mail
from ESTraderMasterSinaPZH import ESTraderMasterSinaPZH

class THandler:

    def __init__(self):
        print('THandler start ..')
        self.tsds = TSDataSource()
        self.eshy = ESHangYe()
        self.t_amount = 100
        self.t_price_step = 1
        self.t_stock = '600436.SH'
        self.t_stock_freq = '1min'


    def get_stock_data(self):
        df = self.tsds.getStockInfoFreq(code=self.t_stock,startDate=self.tsds.getStartByEdate2(self.tsds.getCurrentDate2(),1000),endDate=self.tsds.getCurrentDate2(),freq=self.t_stock_freq)
        df_current = self.eshy.get_code_k_line(self.t_stock,self.t_stock_freq)
        df_new = pd.concat([df,df_current],ignore_index=True)
        print(df_new)
        self.t_handler_stock(df_new)

    def t_handler_stock(self,df):
        df1, lines, pro_a, trails,buy_list = buy_sell(code=self.t_stock, date=self.tsds.getCurrentDate(), dft=df, freq=self.t_stock_freq)
        last_line = lines[-1]
        last_line_start_price = last_line['start_price']
        last_line_end_price = last_line['end_price']
        last_line_end_time = last_line['end_time']
        last_line_con = last_line_start_price > last_line_end_price
        if len(buy_list) >0:
            send_qq_mail('BUY_SELL',str(buy_list))
            for signal_info in buy_list:
                pzh_trader = ESTraderMasterSinaPZH(True)
                if signal_info['type'] == 'buy' and signal_info['type'] != 'seg_buy':
                    pzh_trader.pzh_trading('BUY',self.t_stock)
                elif signal_info['type'] == 'sell' and signal_info['type'] != 'seg_sell':
                    pzh_trader.pzh_trading('SELL',self.t_stock)
                else:
                    print('11')
        # df_pre = df.tail(1).reset_index(drop=True)
        df.drop(df.tail(1).index, inplace=True)
        df1_pre, lines_pre, pro_a_pre, trails_pre,buy_list = buy_sell(code=self.t_stock, date=self.tsds.getCurrentDate(), dft=df,
                                             freq=self.t_stock_freq)
        pre_last_line =lines_pre[-1]
        pre_last_line_start_price = pre_last_line['start_price']
        pre_last_line_end_price = pre_last_line['end_price']
        pre_last_line_con = pre_last_line_start_price < pre_last_line_end_price

        if last_line_con and pre_last_line_con:
            self.start_t_process(last_line_end_price,last_line_end_time)
        else:
            print('not t...')

    def start_t_process(self,line_end_price,line_end_time):
        print('start_t_process')
        add_new_stock_t(self.t_stock,'100',line_end_time,str(line_end_price),str(line_end_price-self.t_price_step),'0')
        send_qq_mail('t start','卖价:'+str(line_end_price)+',买价:'+str(line_end_price-self.t_price_step))

    def mock_stock_date(self,date):
        for i in range(1,4*12*5):
            df = self.tsds.getStockInfoFreqLastHeadCount(self.t_stock, self.tsds.getStartByEdate2(date, 1000), date,
                                                    self.t_stock_freq, i)
            self.t_handler_stock(df)
if __name__ == "__main__":
        t_handler = THandler()
        # t_handler.get_stock_data()
        t_handler.mock_stock_date('20230204')






