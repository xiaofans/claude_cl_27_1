"""
Demonstrates how to use the blocking scheduler to schedule a job that executes on 3 second
intervals.
"""
# https://medium.com/codex/setup-a-python-script-as-a-service-through-systemctl-systemd-f0cc55a42267
# https://www.cnblogs.com/leffss/p/11912364.html
# https://unix.stackexchange.com/questions/225401/how-to-see-full-log-from-systemctl-status-service

# 定时任务 https://www.cnblogs.com/gcgc/p/11594467.html

import calendar
import random
from multiprocessing import Pool

from ESHangYe import ESHangYe
from db.basic.DailyStockHangYeModel import create_day_record as hy_create_day_record
from db.basic.DailyStockHangYeModel import delete_hangye_code_date as hy_delete_hangye_code_date
from db.basic.FundDayRecordModel  import get_sorted_day_record
from ts_hx_fund_finder import *
from ts_main import TSMain
from ts_data_source import  TSDataSource


def tickRun(date):
    tsds = TSDataSource()
    stocks = tsds.findAllFund()
    random.shuffle(stocks)
    split_list = np.array_split(stocks, 20)
    p = Pool(20)
    print('split_list:', split_list)
    process_list = []
    tsmain = TSMain()
    for s in split_list:
        p.apply_async(t1, args=(s,date,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def t1(x,date):
    tsds = TSDataSource()
    date_for_db = tsds.formatDateDB(date)
    print('date:',date,'formtDateDB:',date_for_db)
    fund_df = tsds.findAllFundDF()
    for i in x:
        try:
            if str(i).startswith('300'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue
            name_df = fund_df[fund_df['ts_code']==i]
            #print('name_df',name_df['name'].values[0])
            if len(name_df) > 0:
                name = name_df['name'].values[0]
                if 'ETF' not in name:
                   print('------------------------不是ETF类型，不处理', i)
                   continue
            print('processing:', i, 'freq:', '******************************************************************15min')
            df15min = tsds.getFundInfoFreq(i, tsds.getStartByEdate2(date,250), date,
                                            '15min')
            # print(df15min)
            buy_sell(i, date_for_db, df15min, '15min')

            print('processing:', i, 'freq:', '*******************************************************************30min')
            df30min = tsds.getFundInfoFreq(i, tsds.getStartByEdate2(date,250 * 2), date,
                                            '30min')
            buy_sell(i, date_for_db, df30min, '30min')

            print('processing:', i, 'freq:', '*******************************************************************60min')
            df60min = tsds.getFundInfoFreq(i, tsds.getStartByEdate2(date,250 * 2 * 2), date,

                                            '60min')
            buy_sell(i, date_for_db, df60min, '60min')

            # print('processing:', i, 'freq:', '***********************************************************************120min')
            # df120min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2*2), self.tsds.getPreDate(),
            #                                      '120min')
            # buy_sell(i, self.tsds.getCurrentDate(), df120min)

            print('processing:', i, 'freq:',
                  '******************************************************************************D')
            df1d = tsds.getFundInfoFreq(i, tsds.getStartByEdate2(date,250 * 2 * 2 * 2 * 2), date,
                                         'D')
            buy_sell(i, date_for_db, df1d, 'D')

            print('processing:', i, 'freq:',
                  '******************************************************************************WEEK')
            dfWeek = tsds.getFundInfoFreq(i, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2 * 2 * 2), date,
                                          'W')
            buy_sell(i, date_for_db, dfWeek, 'WEEK')

        except Exception as e:
            print('error:',e)


def getWorkDaysByRange(year,month):
    daysArr = []
    cal = calendar.Calendar()
    for week in cal.monthdayscalendar(year, month):
        for i, day in enumerate(week):
            # not this month's day or a weekend
            if day == 0 or i >= 5:
                continue
            dayStr = str(year)+'-'
            if month < 10:
                dayStr = dayStr + '0'+str(month)+'-'
            else:
                dayStr = dayStr + str(month)+'-'
            if day < 10:
                dayStr = dayStr + '0' + str(day)
            else:
                dayStr = dayStr  + str(day)
            #print(dayStr)
            daysArr.append(dayStr)
    return daysArr

def getCurrentDate():
    cDate = time.strftime('%Y-%m-%d')
    # print(cDate)
    return cDate


def getCurrentDate2():
    cDate = time.strftime('%Y%m%d')
    # print(cDate)
    return cDate


def downloadHangYeInfo():
    tsds = TSDataSource()
    code_list  = get_sorted_day_record(tsds.getCurrentDate())
    eshangye = ESHangYe()
    hy_delete_hangye_code_date(tsds.getCurrentDate())
    recode_arr = []
    for cl in code_list:
        if cl.code.lower() not in recode_arr:
            recode_arr.append(cl.code.lower())
    for code in recode_arr:
        kcode, kname = eshangye.getHangYeBasic(code)
        hy_create_day_record(code, tsds.getCurrentDate(), kcode, kname)
        time.sleep(2)


def generate_date_txt(date):
    result = get_sorted_day_record(date)
    file_path = 'D:\selected_stocks\\'+date+'_fund.txt'
    f = open(file_path, 'w')
    for r in result:
        code = r.code
        f.write(code)
        f.write('\n')
    f.close()


def generate_date_sell_txt(date):
    result = get_sorted_day_record_sell(date)
    file_path = 'D:\selected_stocks\\'+date+'_fund_sell.txt'
    f = open(file_path, 'w')
    for r in result:
        code = r.code
        f.write(code)
        f.write('\n')
    f.close()


if __name__ == '__main__':
    daysArr = getWorkDaysByRange(2021,8)
    index = daysArr.index('2021-08-17')
    for i in range(index,len(daysArr)):
    #for date in daysArr:
        date = daysArr[i]
        print('processing date:',date)
        tickRun(date)
