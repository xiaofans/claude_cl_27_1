#短线反弹策略
from db.basic.FilterKindStockModel import get_filter_lind_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
from db.basic.VDaysStockUniverseModel import create_stock_universe_item

class ShortV:
    def __init__(self,date):
        print('ShortV')
        self.date = date
        self.type = 'buy3'
        self.freqArr = ['D','60min','30min']
        self.tsds = TSDataSource()
        self.pre_trade_date = self.tsds.getPreTradeDate(self.tsds.formatDateTS(date))
        self.date_ts = self.tsds.formatDateTS(self.date)

    def pre_processing_stock(self,freq):
        v_stock_arr = []
        stock_arr = get_filter_lind_list(date=self.date,kind='not_grow',freq=freq,type=self.type)
        cook_stock_arr = []
        for stock in stock_arr:
            if stock.code not in cook_stock_arr:
                cook_stock_arr.append(stock.code)
        cook_stock_arr = ['002494.SZ','002065.SZ','002560.SZ','002772.SZ','600963.SH','600089.SH']
        for code in cook_stock_arr:
            pre_df = self.tsds.getStockInfoFreq(code=code,startDate=self.tsds.getStartByEdate2(eDate=self.pre_trade_date,count=250*8*8),endDate=self.pre_trade_date,freq='5min')
            pre_df1, pre_lines, pre_pro_a, pre_trails = buy_sell(code=code, date=self.date, dft=pre_df, freq=freq)

            if len(pre_pro_a) < 2:
                continue
            last_pro = eval(pre_pro_a[-1])
            last_zs_time = last_pro['end_time']
            last_zs_zg_price = float(last_pro['zg'])
            last_zs_dd_price = float(last_pro['dd'])
            last_zs_size = int(last_pro['size'])

            last_zs_zd_price = float(last_pro['zd'])
            pre_last_zs_pro = eval(pre_pro_a[-2])
            pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
            pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
            pre_last_zs_size = int(pre_last_zs_pro['size'])
            # 二中枢下降
            two_zs_down = pre_last_zs_zd_price > last_zs_zd_price and pre_last_zs_zg_price > last_zs_zg_price
            if not two_zs_down:
                print('CON1:two_zs_down ### not fit')
                continue

            last_line = pre_lines[-1]
            if last_line['end_price'] * 1.01 > last_zs_zg_price:
                print('CON2:below zg ### not fit')
                continue

            df = self.tsds.getStockInfoFreq(code=code,startDate=self.tsds.getStartByEdate2(eDate=self.date_ts,count=250*8*8),endDate=self.date_ts,freq='5min')
            df1, lines, pro_a, trails  = buy_sell(code=code,date=self.date,dft=df,freq=freq)

            last_line = lines[-1]
            v_con1 = last_line['start_price'] < last_line['end_price']
            v_con2 = last_line['end_price']*1.01 > last_zs_zg_price
            if v_con1 and v_con2:
                if code not in v_stock_arr:
                    v_stock_arr.append(code)
                    create_stock_universe_item(code=code,name='',date=self.date)
        print('v_stock_arr:',v_stock_arr)




if __name__ == "__main__":
    shortv = ShortV('2023-05-30')
    shortv.pre_processing_stock('D')
    shortv.pre_processing_stock('60min')
    shortv.pre_processing_stock('30min')


