from db.basic.CLDayStockInfoModel import get_cl_day_stock_list
from db.basic.CLDayStockInfoModel import get_cl_day_stock_info
from ts_data_source import TSDataSource
import random

from ESHangYe import ESHangYe
from db.basic.SignalDayStockInfoModel import *

#2中枢下跌 并在昨天生成向下的线段
# 5min -> 1min
# 30min -> 5min
def filter_last_5min_zs(date,freq,sub_freq):
    tsds = TSDataSource()
    pre_work_day_date = tsds.getStartByEdate(date,1)
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    zs5_appear_code_list = []
    stock_info = get_cl_day_stock_list(date=date, freq=freq)
    #stock_info = get_cl_day_stock_info(date=date, freq=freq,code='601101.SH')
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

        last_zs_zd_price = float(last_pro['zd'])
        pre_last_zs_pro = eval(pro_a_arr[-2])
        pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
        pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])

        #二中枢下降
        two_zs_down_con = pre_last_zs_zd_price>last_zs_zd_price and pre_last_zs_zg_price>last_zs_zg_price
        #形态为下上下，在这之前是中枢
        line_zs = lines_arr[-4]
        line_zs_con = line_zs['end_time'] == last_zs_time
        line_xia = lines_arr[-3]
        line_xia_con = line_xia['start_price'] > line_xia['end_price']
        line_shang = lines_arr[-2]
        line_shang_con = line_shang['start_price'] < line_shang['end_price']
        line_xia2 = lines_arr[-1]
        line_xia2_con = line_xia2['start_price'] > line_xia2['end_price']
        line_xia2_time_con = pre_work_day_date in line_xia2['end_time']
        last_xingtai_con = line_zs_con and line_xia_con and line_shang_con and line_xia2_con and line_xia2_time_con
        if two_zs_down_con and last_xingtai_con:
            # 期间有分红 不考虑
            is_fh, fh_date = tsds.getStockFH(s)
            if is_fh:
                zs_1_start = pre_last_zs_pro['start_time']
                zs_2_end = last_pro['end_time']
                is_fh_in_2zs = tsds.isFHDateBetweenZS(zs_1_start, zs_2_end, fh_date)
                print('s:', s, 'fh:', is_fh, 'is_fh_in_2zs:', is_fh_in_2zs)
                if is_fh_in_2zs:
                    continue
            score = filter_last_1min_stock_score(date=date,code=s,freq=sub_freq)
            zs5_appear_code_list.append(s)
            force_rate = float(pre_last_zs_pro['leave_force']) / float(last_pro['leave_force'])
            create_signal_day_stock_info(code=s, date=date, freq=freq,score=score,line_start=str(line_xia2['start_price']),line_end=str(line_xia2['end_price']),force_rate=str(force_rate),type='s1')
            print('code:', str(s), 'freq:', freq, 'zs  appeared')

        else:
            print('code:', s, 'freq:',freq, 'zs not appeared')

    print(zs5_appear_code_list)
    return zs5_appear_code_list



#区间套定理 1min 区间分析
def filter_last_1min_stock_score(date,freq,code):
    tsds = TSDataSource()
    pre_work_day_date = tsds.getStartByEdate(date,1)
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    zs1_appear_code_list = []
    stock_info = get_cl_day_stock_info(date=date, freq=freq,code=code)
    #stock_info = get_cl_day_stock_info(date=date, freq=freq,code='600622.SH')1
    print('len(stock_info)', len(stock_info))
    stock_score = 0
    for si in stock_info:
        score = 0
        s = si.code
        pro_a_arr = eval(si.pro_a)
        lines_arr = eval(si.lines)
        tails = eval(si.tails)

        #没有中枢 会报异常
        if len(pro_a_arr) < 2:
            continue

        last_pro = eval(pro_a_arr[-1])
        last_zs_time = last_pro['end_time']
        last_zs_zg_price = float(last_pro['zg'])
        last_zs_zd_price = float(last_pro['zd'])
        last_zs_size = int(last_pro['size'])

        pre_last_zs_pro = eval(pro_a_arr[-2])
        pre_last_zs_zg_price = float(pre_last_zs_pro['zg'])
        pre_last_zs_zd_price = float(pre_last_zs_pro['zd'])
        pre_last_zs_size = int(pre_last_zs_pro['size'])
        if last_zs_size != pre_last_zs_size:
            continue

        #1m产生中枢 +1分
        if pre_work_day_date in last_zs_time:
            score = score+1
            #最后一笔向下+1分
            if tails['state'] ==-1:
                score = score+1
                #1min是二中枢上涨+1
                if last_zs_zd_price > pre_last_zs_zd_price and last_zs_zg_price > pre_last_zs_zg_price:
                    score = score+1
        else:
            #即将产生中枢
            # 形态为下上下，在这之前是中枢
            line_zs = lines_arr[-4]
            line_zs_con = line_zs['end_time'] == last_zs_time
            line_xia = lines_arr[-3]
            line_xia_con = line_xia['start_price'] > line_xia['end_price']
            line_shang = lines_arr[-2]
            line_shang_con = line_shang['start_price'] < line_shang['end_price']
            line_xia2 = lines_arr[-1]
            line_xia2_con = line_xia2['start_price'] > line_xia2['end_price']
            last_xingtai_con = line_zs_con and line_xia_con and line_shang_con and line_xia2_con
            if last_xingtai_con:
                score = 2
                # 1min是二中枢上涨+1
                if last_zs_zd_price > pre_last_zs_zd_price and last_zs_zg_price > pre_last_zs_zg_price:
                    score = score + 1
        stock_score = score
    return stock_score


def seg_force(seg):
    return 1000 * abs(seg['end_price'] / seg['start_price'] - 1) / (seg['end_index'] - seg['start_index'])





filter_last_5min_zs('2022-08-04','5min','1min')
# filter_last_5min_zs('2022-07-04','5min','1min')
# filter_last_5min_zs('2022-07-05','5min','1min')
# filter_last_5min_zs('2022-07-06','5min','1min')
# filter_last_5min_zs('2022-07-07','5min','1min')
# filter_last_5min_zs('2022-07-08','5min','1min')
# filter_last_5min_zs('2022-07-09','5min','1min')
#filter_last_5min_zs('2022-07-14','60min','5min')
def fenxi_today_rise():
    total_arr = ['002905.SZ', '002201.SZ', '002529.SZ', '002927.SZ', '002284.SZ', '603939.SH', '600483.SH', '000501.SZ', '002176.SZ', '605086.SH', '603936.SH', '603456.SH', '002715.SZ', '601788.SH', '002317.SZ', '600371.SH', '603668.SH', '603967.SH', '002824.SZ', '603166.SH', '603920.SH', '301229.SZ', '002163.SZ', '002415.SZ', '003029.SZ', '002545.SZ', '600754.SH', '603799.SH', '601069.SH', '301026.SZ', '301206.SZ', '301049.SZ', '001317.SZ', '603272.SH', '600749.SH', '600309.SH', '600900.SH', '003026.SZ', '002353.SZ', '601456.SH', '002709.SZ', '600066.SH', '002460.SZ', '000550.SZ', '605365.SH', '600733.SH', '603168.SH']
    total_arr=['002529.SZ', '002284.SZ', '600483.SH', '000501.SZ', '605086.SH', '603936.SH', '002715.SZ', '601788.SH', '002317.SZ', '600371.SH', '603668.SH', '603967.SH', '002824.SZ', '301229.SZ', '002163.SZ', '002415.SZ', '603799.SH', '601069.SH', '603272.SH', '600309.SH', '601456.SH', '002460.SZ', '000550.SZ', '603168.SH']
    #0628
    total_arr = ['002892.SZ', '600416.SH', '000422.SZ', '600546.SH', '603730.SH', '002906.SZ', '002531.SZ', '002156.SZ', '600372.SH', '002357.SZ', '002811.SZ', '603025.SH', '002932.SZ', '002841.SZ', '000584.SZ', '000408.SZ', '002735.SZ', '601020.SH', '601898.SH', '002202.SZ', '600328.SH', '600873.SH', '002733.SZ', '001234.SZ', '002765.SZ', '301107.SZ', '002534.SZ', '600686.SH', '301133.SZ', '301218.SZ', '605007.SH', '002311.SZ', '600256.SH', '301200.SZ', '600641.SH', '603335.SH', '603132.SH', '301136.SZ', '301162.SZ', '000983.SZ', '605389.SH', '603908.SH', '000960.SZ', '000913.SZ', '603578.SH', '601882.SH', '002475.SZ', '002444.SZ', '002938.SZ', '600765.SH', '600062.SH', '002674.SZ', '601100.SH', '603897.SH', '002840.SZ', '603179.SH', '301004.SZ', '002657.SZ', '000625.SZ', '001313.SZ', '002795.SZ', '600481.SH', '301045.SZ', '603611.SH', '301193.SZ', '600006.SH', '002268.SZ', '002265.SZ', '600171.SH', '600760.SH', '600976.SH', '002487.SZ', '600549.SH', '603612.SH', '603588.SH', '603070.SH', '605288.SH', '000800.SZ', '002955.SZ', '600085.SH', '301259.SZ', '000572.SZ', '600835.SH', '605168.SH', '601168.SH', '002997.SZ', '603115.SH', '000622.SZ', '605133.SH', '301178.SZ', '301120.SZ', '603380.SH', '603728.SH', '002771.SZ', '002346.SZ', '301268.SZ', '002192.SZ', '603995.SH', '603985.SH', '603819.SH', '603085.SH', '601633.SH', '603938.SH', '605319.SH', '603048.SH', '600418.SH', '603602.SH', '600986.SH', '002009.SZ', '000729.SZ', '600206.SH', '003009.SZ', '603993.SH', '601601.SH', '603365.SH', '605258.SH', '002708.SZ', '002559.SZ', '600196.SH', '301199.SZ', '600283.SH', '600421.SH', '002095.SZ', '600758.SH', '600063.SH', '600975.SH', '605068.SH', '603997.SH', '003021.SZ', '301198.SZ', '002324.SZ', '000997.SZ', '301122.SZ', '002544.SZ', '603171.SH']
    total_arr = ['600416.SH', '603730.SH', '002906.SZ', '002531.SZ', '002156.SZ', '600372.SH', '002811.SZ', '603025.SH', '000584.SZ', '000408.SZ', '601020.SH', '002202.SZ', '600328.SH', '600873.SH', '002733.SZ', '002765.SZ', '002534.SZ', '600686.SH', '301133.SZ', '301218.SZ', '605007.SH', '301200.SZ', '600641.SH', '603335.SH', '603132.SH', '301162.SZ', '603908.SH', '000913.SZ', '603578.SH', '601882.SH', '002444.SZ', '002938.SZ', '600765.SH', '600062.SH', '002674.SZ', '601100.SH', '603897.SH', '002840.SZ', '603179.SH', '301004.SZ', '002657.SZ', '000625.SZ', '001313.SZ', '600481.SH', '301045.SZ', '603611.SH', '301193.SZ', '002268.SZ', '600171.SH', '600760.SH', '002487.SZ', '600549.SH', '603612.SH', '603070.SH', '000800.SZ', '002955.SZ', '600085.SH', '000572.SZ', '600835.SH', '603115.SH', '000622.SZ', '605133.SH', '301120.SZ', '603380.SH', '603728.SH', '301268.SZ', '002192.SZ', '603985.SH', '603819.SH', '603085.SH', '601633.SH', '605319.SH', '603048.SH', '600418.SH', '603602.SH', '600986.SH', '002009.SZ', '000729.SZ', '600206.SH', '603993.SH', '601601.SH', '605258.SH', '002559.SZ', '301199.SZ', '600283.SH', '600421.SH', '002095.SZ', '600063.SH', '600975.SH', '605068.SH', '603997.SH', '003021.SZ', '002324.SZ', '000997.SZ', '301122.SZ', '002544.SZ', '603171.SH']
    total_arr = ['600416.SH', '603730.SH', '002906.SZ', '002531.SZ', '603025.SH', '000584.SZ', '000408.SZ', '601020.SH', '600328.SH', '600873.SH', '002765.SZ', '002534.SZ', '301200.SZ', '600641.SH', '603132.SH', '301162.SZ', '603908.SH', '000913.SZ', '601882.SH', '002444.SZ', '600765.SH', '600062.SH', '601100.SH', '603179.SH', '301004.SZ', '002657.SZ', '000625.SZ', '001313.SZ', '600481.SH', '301045.SZ', '603611.SH', '002268.SZ', '600171.SH', '002487.SZ', '600549.SH', '603612.SH', '000800.SZ', '000572.SZ', '600835.SH', '603115.SH', '301120.SZ', '603728.SH', '002192.SZ', '601633.SH', '603048.SH', '600418.SH', '603602.SH', '600986.SH', '002009.SZ', '000729.SZ', '600206.SH', '603993.SH', '002559.SZ', '600283.SH', '600421.SH', '600063.SH', '600975.SH', '605068.SH', '002324.SZ', '000997.SZ', '002544.SZ', '603171.SH']
    total_arr = ['603730.SH', '002906.SZ', '002531.SZ', '002156.SZ', '002811.SZ', '000584.SZ', '000408.SZ', '601020.SH', '002202.SZ', '600873.SH', '002733.SZ', '002534.SZ', '301133.SZ', '301218.SZ', '605007.SH', '301200.SZ', '603335.SH', '301162.SZ', '603908.SH', '000913.SZ', '601882.SH', '600765.SH', '600062.SH', '601100.SH', '603897.SH', '002840.SZ', '603179.SH', '301004.SZ', '002657.SZ', '301045.SZ', '301193.SZ', '002268.SZ', '600171.SH', '600760.SH', '002487.SZ', '603612.SH', '000572.SZ', '600835.SH', '603115.SH', '000622.SZ', '301120.SZ', '603380.SH', '603728.SH', '301268.SZ', '002192.SZ', '603985.SH', '601633.SH', '603048.SH', '600418.SH', '000729.SZ', '600206.SH', '603993.SH', '002559.SZ', '301199.SZ', '600421.SH', '002095.SZ', '600063.SH', '600975.SH', '003021.SZ', '002324.SZ', '000997.SZ', '301122.SZ']
    total_arr = ['605289.SH', '600278.SH', '002034.SZ', '600505.SH', '301101.SZ', '600198.SH', '600720.SH', '603357.SH', '000056.SZ', '600622.SH', '301109.SZ', '603208.SH', '000911.SZ', '603766.SH', '600767.SH']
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

def fenxi_stock_score():
    codearr = ['605289.SH', '600278.SH', '002034.SZ', '600505.SH', '301101.SZ', '600198.SH', '600720.SH', '603357.SH',
     '000056.SZ', '600622.SH', '301109.SZ', '603208.SH', '000911.SZ', '603766.SH', '600767.SH']
    #codearr = ['600622.SH']
    for code in codearr:
       score =  filter_last_1min_stock_score('2022-06-29','1min',code)
       print('code:',code,'score:',score)

#   fenxi_stock_score()