from db.basic.DayRecordModel import get_day_record_checker
from db.basic.MissDayRecordModel import add_new_miss_date
from ts_data_source import TSDataSource
def check_date(date):
    record_cursor_d = get_day_record_checker(date=date,freq='D')
    record_cursor_60m = get_day_record_checker(date=date,freq='60min')
    record_cursor_30m = get_day_record_checker(date=date,freq='30min')
    if len(record_cursor_d) == 0 or len(record_cursor_60m) == 0 or len(record_cursor_30m) == 0:
        add_new_miss_date(missDate=date)

def check_work():
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20220701','20221231')
    for date in dateArr:
        print('checking:',date)
        check_date(tsds.formatDateDB(date))

if __name__ == "__main__":
    # check_date('2023-02-20')
    check_work()