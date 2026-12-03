from db.basic.DayRecordModel import get_day_record

from db_web.basic.WebDayRecordModel import web_create_day_record


import time

def auto_import_task(date):
    stocks = get_day_record(date)
    for s in stocks:
        print('importing..',s.code)
        web_create_day_record(s.code,date,s.type,s.subType,s.freq,s.weiInfo)
        time.sleep(1)


if __name__ == "__main__":
    auto_import_task('2022-02-16')