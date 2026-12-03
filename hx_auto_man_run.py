from hx_auto_2 import  *

if __name__ == '__main__':

    #date = getCurrentDate2()
    #print('date:',date)
    date = '20220111'
    tickRun(date)
    downloadHangYeInfo(date)
    date = '2022-01-11'
    generate_date_txt(date)
    generate_date_sell_txt(date)
