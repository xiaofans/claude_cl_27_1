from db.basic.CLDayStockInfoModel import get_cl_day_stock_list
from ts_data_source import TSDataSource
import random

from ESHangYe import ESHangYe
from db.basic.SignalDayStockInfoModel import *

def filter_last_5min_zs(date,freq):
    tsds = TSDataSource()
    pre_work_day_date = tsds.getStartByEdate(date,1)
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    zs5_appear_code_list = []
    stock_info = get_cl_day_stock_list(date=date, freq=freq)
    print('len(stock_info)', len(stock_info))
    for si in stock_info:
        s = si.code
        pro_a_arr = eval(si.pro_a)
        lines_arr = eval(si.lines)
        tails = eval(si.tails)

        if len(pro_a_arr) < 2:
            continue
        last_pro = eval(pro_a_arr[-1])
        last_zs_time = last_pro['end_time']
        last_zs_zg_price = float(last_pro['zg'])
        enter_zs_force = float(last_pro['enter_force'])
        leave_zs_force = float(last_pro['leave_force'])
        #if leave_zs_force <enter_zs_force:
        #    continue

        last_zs_zd_price = float(last_pro['zd'])
        pre_last_zs_pro = eval(pro_a_arr[-2])
        pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
        pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
        if pre_last_zs_zg_price > last_zs_zg_price:
            continue
        if tails['end_price']<last_zs_zg_price:
            continue
        line_index = -1
        is_zs_last_line_down = False
        while (True):
            linde_dict = lines_arr[line_index]
            if linde_dict['end_time'] == last_zs_time:
                line_start_price = linde_dict['start_price']
                line_end_price = linde_dict['end_price']
                is_zs_last_line_down = line_start_price > line_end_price
                break
            line_index = line_index - 1
        print('last_zs_time:', last_zs_time)
        if pre_work_day_date in last_zs_time and is_zs_last_line_down:
            print('code:', s, '5min zs appeared')
            zs5_appear_code_list.append(s)
            create_signal_day_stock_info(code=s,date=date,freq='5min')
        else:
            print('code:', s, '5min zs not appeared')
    print(zs5_appear_code_list)
    return zs5_appear_code_list


#filter_last_5min_zs('2022-06-28','5min')
def fenxi_today_rise():
    total_arr = ['002905.SZ', '002201.SZ', '002529.SZ', '002927.SZ', '002284.SZ', '603939.SH', '600483.SH', '000501.SZ', '002176.SZ', '605086.SH', '603936.SH', '603456.SH', '002715.SZ', '601788.SH', '002317.SZ', '600371.SH', '603668.SH', '603967.SH', '002824.SZ', '603166.SH', '603920.SH', '301229.SZ', '002163.SZ', '002415.SZ', '003029.SZ', '002545.SZ', '600754.SH', '603799.SH', '601069.SH', '301026.SZ', '301206.SZ', '301049.SZ', '001317.SZ', '603272.SH', '600749.SH', '600309.SH', '600900.SH', '003026.SZ', '002353.SZ', '601456.SH', '002709.SZ', '600066.SH', '002460.SZ', '000550.SZ', '605365.SH', '600733.SH', '603168.SH']
    total_arr=['002529.SZ', '002284.SZ', '600483.SH', '000501.SZ', '605086.SH', '603936.SH', '002715.SZ', '601788.SH', '002317.SZ', '600371.SH', '603668.SH', '603967.SH', '002824.SZ', '301229.SZ', '002163.SZ', '002415.SZ', '603799.SH', '601069.SH', '603272.SH', '600309.SH', '601456.SH', '002460.SZ', '000550.SZ', '603168.SH']
    #0628
    total_arr = ['002892.SZ', '600416.SH', '000422.SZ', '600546.SH', '603730.SH', '002906.SZ', '002531.SZ', '002156.SZ', '600372.SH', '002357.SZ', '002811.SZ', '603025.SH', '002932.SZ', '002841.SZ', '000584.SZ', '000408.SZ', '002735.SZ', '601020.SH', '601898.SH', '002202.SZ', '600328.SH', '600873.SH', '002733.SZ', '001234.SZ', '002765.SZ', '301107.SZ', '002534.SZ', '600686.SH', '301133.SZ', '301218.SZ', '605007.SH', '002311.SZ', '600256.SH', '301200.SZ', '600641.SH', '603335.SH', '603132.SH', '301136.SZ', '301162.SZ', '000983.SZ', '605389.SH', '603908.SH', '000960.SZ', '000913.SZ', '603578.SH', '601882.SH', '002475.SZ', '002444.SZ', '002938.SZ', '600765.SH', '600062.SH', '002674.SZ', '601100.SH', '603897.SH', '002840.SZ', '603179.SH', '301004.SZ', '002657.SZ', '000625.SZ', '001313.SZ', '002795.SZ', '600481.SH', '301045.SZ', '603611.SH', '301193.SZ', '600006.SH', '002268.SZ', '002265.SZ', '600171.SH', '600760.SH', '600976.SH', '002487.SZ', '600549.SH', '603612.SH', '603588.SH', '603070.SH', '605288.SH', '000800.SZ', '002955.SZ', '600085.SH', '301259.SZ', '000572.SZ', '600835.SH', '605168.SH', '601168.SH', '002997.SZ', '603115.SH', '000622.SZ', '605133.SH', '301178.SZ', '301120.SZ', '603380.SH', '603728.SH', '002771.SZ', '002346.SZ', '301268.SZ', '002192.SZ', '603995.SH', '603985.SH', '603819.SH', '603085.SH', '601633.SH', '603938.SH', '605319.SH', '603048.SH', '600418.SH', '603602.SH', '600986.SH', '002009.SZ', '000729.SZ', '600206.SH', '003009.SZ', '603993.SH', '601601.SH', '603365.SH', '605258.SH', '002708.SZ', '002559.SZ', '600196.SH', '301199.SZ', '600283.SH', '600421.SH', '002095.SZ', '600758.SH', '600063.SH', '600975.SH', '605068.SH', '603997.SH', '003021.SZ', '301198.SZ', '002324.SZ', '000997.SZ', '301122.SZ', '002544.SZ', '603171.SH']
    total_arr = ['600416.SH', '603730.SH', '002906.SZ', '002531.SZ', '002156.SZ', '600372.SH', '002811.SZ', '603025.SH', '000584.SZ', '000408.SZ', '601020.SH', '002202.SZ', '600328.SH', '600873.SH', '002733.SZ', '002765.SZ', '002534.SZ', '600686.SH', '301133.SZ', '301218.SZ', '605007.SH', '301200.SZ', '600641.SH', '603335.SH', '603132.SH', '301162.SZ', '603908.SH', '000913.SZ', '603578.SH', '601882.SH', '002444.SZ', '002938.SZ', '600765.SH', '600062.SH', '002674.SZ', '601100.SH', '603897.SH', '002840.SZ', '603179.SH', '301004.SZ', '002657.SZ', '000625.SZ', '001313.SZ', '600481.SH', '301045.SZ', '603611.SH', '301193.SZ', '002268.SZ', '600171.SH', '600760.SH', '002487.SZ', '600549.SH', '603612.SH', '603070.SH', '000800.SZ', '002955.SZ', '600085.SH', '000572.SZ', '600835.SH', '603115.SH', '000622.SZ', '605133.SH', '301120.SZ', '603380.SH', '603728.SH', '301268.SZ', '002192.SZ', '603985.SH', '603819.SH', '603085.SH', '601633.SH', '605319.SH', '603048.SH', '600418.SH', '603602.SH', '600986.SH', '002009.SZ', '000729.SZ', '600206.SH', '603993.SH', '601601.SH', '605258.SH', '002559.SZ', '301199.SZ', '600283.SH', '600421.SH', '002095.SZ', '600063.SH', '600975.SH', '605068.SH', '603997.SH', '003021.SZ', '002324.SZ', '000997.SZ', '301122.SZ', '002544.SZ', '603171.SH']
    total_arr = ['600416.SH', '603730.SH', '002906.SZ', '002531.SZ', '603025.SH', '000584.SZ', '000408.SZ', '601020.SH', '600328.SH', '600873.SH', '002765.SZ', '002534.SZ', '301200.SZ', '600641.SH', '603132.SH', '301162.SZ', '603908.SH', '000913.SZ', '601882.SH', '002444.SZ', '600765.SH', '600062.SH', '601100.SH', '603179.SH', '301004.SZ', '002657.SZ', '000625.SZ', '001313.SZ', '600481.SH', '301045.SZ', '603611.SH', '002268.SZ', '600171.SH', '002487.SZ', '600549.SH', '603612.SH', '000800.SZ', '000572.SZ', '600835.SH', '603115.SH', '301120.SZ', '603728.SH', '002192.SZ', '601633.SH', '603048.SH', '600418.SH', '603602.SH', '600986.SH', '002009.SZ', '000729.SZ', '600206.SH', '603993.SH', '002559.SZ', '600283.SH', '600421.SH', '600063.SH', '600975.SH', '605068.SH', '002324.SZ', '000997.SZ', '002544.SZ', '603171.SH']
    total_arr = ['603730.SH', '002906.SZ', '002531.SZ', '002156.SZ', '002811.SZ', '000584.SZ', '000408.SZ', '601020.SH', '002202.SZ', '600873.SH', '002733.SZ', '002534.SZ', '301133.SZ', '301218.SZ', '605007.SH', '301200.SZ', '603335.SH', '301162.SZ', '603908.SH', '000913.SZ', '601882.SH', '600765.SH', '600062.SH', '601100.SH', '603897.SH', '002840.SZ', '603179.SH', '301004.SZ', '002657.SZ', '301045.SZ', '301193.SZ', '002268.SZ', '600171.SH', '600760.SH', '002487.SZ', '603612.SH', '000572.SZ', '600835.SH', '603115.SH', '000622.SZ', '301120.SZ', '603380.SH', '603728.SH', '301268.SZ', '002192.SZ', '603985.SH', '601633.SH', '603048.SH', '600418.SH', '000729.SZ', '600206.SH', '603993.SH', '002559.SZ', '301199.SZ', '600421.SH', '002095.SZ', '600063.SH', '600975.SH', '003021.SZ', '002324.SZ', '000997.SZ', '301122.SZ']
    es_hy = ESHangYe()
    sort_code_arr = es_hy.getCurrentPriceStockSortedArr2(total_arr)
    up_count = 0
    total_rise = 0
    down_count = 0
    for sca in sort_code_arr:
        if sca[1] >= 0:
            up_count = up_count+1
        else:
            down_count = down_count+1
        total_rise = total_rise+ sca[1]
    print('上涨：',up_count,'下降',down_count,'收益和：',total_rise)
#fenxi_today_rise()