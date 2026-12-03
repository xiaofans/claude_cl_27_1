
from db.basic.FilterKindStockModel import get_filter_stock_two_level_list
from db.basic.FilterKindStockModel import get_filter_stock_info_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
import time
import datetime
from db.basic.TwoLevelUniverseModel import *
class TwoLevelFilterStockQuick:
    def __init__(self,date,freql1,freql2,typel1,typel2,wfreq):
        print('TwoLevelFilterStock')
        self.date = date
        self.freql1 = freql1
        self.freql2 = freql2
        self.typel1 = typel1
        self.typel2 = typel2
        self.wfreq = wfreq
        self.tsds = TSDataSource()


    def filter_stocks(self):
        # l1 not grow
        stock_l1_cursor = get_filter_stock_two_level_list(date=self.date,freq1=self.freql1,type1=self.typel1,freq2=self.freql2,type2=self.typel2)
        stock_l1_dict = self.cook_cursor(stock_l1_cursor)
        for dict in stock_l1_dict:
            # print('l1_info:',dict)
            code = dict['code']
            stock_info_cursor = get_filter_stock_info_list(date=self.date, code=code, freq=self.freql1,
                                                           type=self.typel1)
            stock_l1_info_dict = self.cook_cursor(stock_info_cursor)
            re_dict = stock_l1_info_dict[0]
            # print('re_dict_l1:',re_dict)

            stock_info_cursor = get_filter_stock_info_list(date=self.date,code=code,freq=self.freql2,type=self.typel2)
            stock_l2_dict = self.cook_cursor(stock_info_cursor)
            last_l2_info = {}
            if len(stock_l2_dict) == 0:
                continue
            last_l2_info = stock_l2_dict[0]
            # print('last_l2_info:',last_l2_info)

            l1_date = re_dict['date']
            l2_date = last_l2_info['date']
            print('code:',code,'l1_date:',l1_date,'l2_date:',l2_date)
            l2_lines,l2_zss = self.cl_zs_fx(code=code,date=l2_date,freq=self.freql2)
            if len(l2_lines) == 0:
                continue
            if len(l2_zss) == 0:
                continue
            l2_last_line = l2_lines[-1]
            l2_last_zs = eval(l2_zss[-1])
            l2_support_price = l2_last_line['end_price']
            l2zszg = l2_last_zs['zg']
            l2zszd = l2_last_zs['zd']
            l2zsdd = l2_last_zs['dd']
            l2zsgg = l2_last_zs['gg']
            wstate =self.watching_freq_level_changed(code=code)

            remove_universe_stock(code=str(code),date=str(self.date))
            create_stock_universe_item(code=str(code),date=str(self.date),l1date=str(l1_date),l2date=str(l2_date),l1freq=str(self.freql1),l2freq=str(self.freql2),l1type=str(self.typel1),l2type=str(self.typel2),l2SupportPrice=str(l2_support_price),l2zszg=str(l2zszg),l2zszd=str(l2zszd),l2zsdd=str(l2zsdd),l2zsgg=str(l2zsgg),wfreq=str(self.wfreq),wstate=str(wstate))


    def watching_freq_level_changed(self,code):
        #new_zs_up
        #new_zs_down
        #extend_zs_up
        #extend_zs_down
        #trend_up
        #trend_down
        #trend_up_v
        #trend_down_v
        #un_changed
        #un_known
        trade_date = self.date
        trade_date_ts = self.tsds.formatDateTS(trade_date)
        pre_trade_date_ts = self.tsds.getPreTradeDate(trade_date_ts)
        freq_lines,freq_zss = self.cl_zs_fx(code=code, date=self.tsds.formatDateDB(pre_trade_date_ts), freq=self.wfreq)
        new_freq_lines, new_freq_zss = self.cl_zs_fx(code=code, date=self.date, freq=self.wfreq)
        if len(freq_zss) == 0:
            return 'unknown'
        #对比中枢变化
        last_zs = eval(freq_zss[-1])
        new_last_zs = eval(new_freq_zss[-1])
        last_line = freq_lines[-1]
        new_last_line = new_freq_lines[-1]
        if self.is_zs_equals(last_zs,new_last_zs):
            if self.is_line_equals(last_line,new_last_line):
                return 'un_changed'
            else:
                if self.get_line_trend(last_line) == self.get_line_trend(new_last_line):
                    return self.get_line_trend(new_last_line)
                else:
                    if self.get_line_trend(new_last_line) == 'trend_up':
                        return 'trend_up_v'
                    else:
                        return 'trend_down_v'
        else:
            if self.is_zs_not_equals(last_zs,new_last_zs):
                if self.get_line_trend(new_last_line) == 'trend_up':
                    return 'new_zs_up'
                else:
                    return 'new_zs_down'
            else:
                if self.get_line_trend(new_last_line) == 'trend_up':
                    return 'extend_zs_up'
                else:
                    return 'extend_zs_down'


    def get_line_trend(self,line):
        if line['start_price'] > line['end_price']:
            return 'trend_down'
        else:
            return 'trend_up'
    def is_line_equals(self,line1,line2):
        if line1['start_price'] == line2['start_price'] and \
                line1['end_price'] == line2['end_price'] and \
                line1['start_time'] == line2['start_time'] and \
                line1['end_time'] == line2['end_time']:
            return True
        else:
            return False

    def is_zs_equals(self,zs1,zs2):
        if zs1['zg'] == zs2['zg'] and \
                zs1['gg'] == zs2['gg'] and \
                zs1['dd'] == zs2['dd'] and\
                zs1['zd'] == zs2['zd'] and \
                zs1['start_time'] == zs2['start_time'] and \
                zs1['end_time'] == zs2['end_time']:
            return True
        else:
            return False

    def is_zs_not_equals(self,zs1,zs2):
        if zs1['zg'] != zs2['zg'] and \
                zs1['gg'] != zs2['gg'] and \
                zs1['dd'] != zs2['dd'] and\
                zs1['zd'] != zs2['zd'] and \
                zs1['start_time'] != zs2['start_time'] and \
                zs1['end_time'] != zs2['end_time']:
            return True
        else:
            return False


    def cl_zs_fx(self,code,date,freq):
        df = self.tsds.getStockInfoFreq(code=code, startDate=self.tsds.getStartByEdate2(self.tsds.formatDateTS(date)),
                                   endDate=self.tsds.formatDateTS(date), freq=freq)
        df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
        return lines_arr,pro_a_arr



    def cook_cursor(self,cursor):
        code_arr = []
        dict_arr = []
        for c in cursor:
            if c.code not in code_arr:
                code_arr.append(c.code)
                dict  = {}
                dict['code'] = c.code
                dict['date'] = c.date
                dict['filter_kind_date'] = c.filter_kind_date
                dict['kind'] = c.kind
                dict['freq'] = c.freq
                dict['type'] = c.type
                dict_arr.append(dict)
        return dict_arr

    def strToDate(self,dateStr):
        datets = time.mktime(datetime.datetime.strptime(dateStr, "%Y-%m-%d %H:%M:%S").timetuple())
        return datets

    def strToDate2(self,dateStr):
        datets = time.mktime(datetime.datetime.strptime(dateStr, "%Y-%m-%d").timetuple())
        return datets

if __name__ == "__main__":
    tls = TwoLevelFilterStockQuick(date='2023-06-27', freql1='60min', freql2='15min', typel1='buy3',
                                   typel2='buy1',
                                   wfreq='5min')
    tls.filter_stocks()
    # tsds = TSDataSource()
    # dateArr = tsds.getTradeDateCount('20230531',90)
    # print(dateArr)
    # for date in dateArr:
    #     print('processing date:',date)
    #     tls = TwoLevelFilterStockQuick(date=tsds.formatDateDB(date), freql1='60min', freql2='15min', typel1='buy3', typel2='buy1',
    #                                wfreq='5min')
    #     tls.filter_stocks()