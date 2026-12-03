
from db.basic.FilterKindStockModel import get_filter_lind_list
from db.basic.FilterKindStockModel import get_filter_stock_info_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
import time
import datetime

class TwoLevelFilterStock:
    def __init__(self,date,freql1,freql2,typel1,typel2):
        print('TwoLevelFilterStock')
        self.date = date
        self.freql1 = freql1
        self.freql2 = freql2
        self.typel1 = typel1
        self.typel2 = typel2
        self.tsds = TSDataSource()


    def filter_stocks(self):
        # l1 not grow
        stock_l1_cursor = get_filter_lind_list(date=self.date,kind='not_grow',freq=self.freql1,type=self.typel1)
        stock_l1_dict = self.cook_cursor(stock_l1_cursor)
        for dict in stock_l1_dict:
            print('l1_info:',dict)
            code = dict['code']
            # if code!='600785.SH':
                # continue
            stock_info_cursor = get_filter_stock_info_list(date=self.date, code=code, freq=self.freql1,
                                                           type=self.typel1)
            stock_l1_info_dict = self.cook_cursor(stock_info_cursor)
            re_dict = stock_l1_info_dict[0]
            l1_last_date = re_dict['date']
            print('re_dict_l1:',re_dict)

            stock_info_cursor = get_filter_stock_info_list(date=self.date,code=code,freq=self.freql2,type=self.typel2)
            stock_l2_dict = self.cook_cursor(stock_info_cursor)
            last_l2_info = {}
            if len(stock_l2_dict) == 0:
                continue
            last_l2_info = stock_l2_dict[0]
            print('last_l2_info:',last_l2_info)

            l1_date = re_dict['date']
            l1_compare_date_ts = self.strToDate2(l1_date)
            l2_date = last_l2_info['date']
            l2_compare_date_ts = self.strToDate2(l2_date)
            #查找中枢
            new_l2_lines,new_l2_zss = self.cl_zs_fx(code=code,date=self.date,freq=self.freql2)
            if len(new_l2_zss) < 2:
                continue
            #找出中枢之间的差值
            index = -1
            l1_zs_count = 0
            l2_zs_count = 0
            while(True):
                if abs(index) >= len(new_l2_zss):
                    break
                zs = eval(new_l2_zss[index])
                print('zs:',zs)
                zs_start_datets = self.strToDate(zs['start_time'])
                zs_end_datets = self.strToDate(zs['end_time'])
                if zs_start_datets > l1_compare_date_ts and zs_end_datets > l1_compare_date_ts:
                    l1_zs_count = l1_zs_count + 1
                if zs_start_datets > l2_compare_date_ts and zs_end_datets > l2_compare_date_ts:
                    l2_zs_count = l2_zs_count + 1
                index = index - 1
                print('l1_zs_count:',l1_zs_count)
                print('l2_zs_count:',l2_zs_count)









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
    tls = TwoLevelFilterStock(date='2023-06-08',freql1='60min',freql2='15min',typel1='buy3',typel2='buy1')
    tls.filter_stocks()