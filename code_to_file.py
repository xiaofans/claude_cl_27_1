from db.basic.SignalDayStockInfoModel import get_signal_day_stock_list

def generate_date_sell_txt(date,freq,type):
    result = get_signal_day_stock_list(date,freq,type)
    file_path = 'D:\selected_stocks\\'+date+'_'+freq+'_'+type+'.txt'
    f = open(file_path, 'w')
    for r in result:
        code = r.code
        f.write(code)
        f.write('\n')
    f.close()

if __name__ == '__main__':
    generate_date_sell_txt('2022-08-06','5min','s2')
    generate_date_sell_txt('2022-08-06', '15min', 's2')
    generate_date_sell_txt('2022-08-06', '30min', 's2')
    generate_date_sell_txt('2022-08-06', '60min', 's2')
