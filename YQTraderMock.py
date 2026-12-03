from YQTrader import YQTrader
from YQQJT2026 import filter_up_zs_zg_stocks_by_date
from datetime import datetime, timedelta, date
def mock_stock(date):
    yqTrader = YQTrader(False)
    stocks = filter_up_zs_zg_stocks_by_date(date=date,type='buy3')
    # yqTrader.checkStockShouldSell(code='002279.SZ', buyDate='20260105', curDate='20260106')
    mockdays = get_workdays_between(date,'20260124')
    print('mockdays',mockdays)
    # stocks = ['002279.SZ']
    for code in stocks:
        for trade_date in mockdays:
            isSell,sellReason = yqTrader.checkStockShouldSell(code=code,buyDate=date,curDate=trade_date)
            print('################################################################################code:',code,'trade_date:',trade_date,'isSell',isSell,'sellReason:',sellReason)
            if isSell:
                continue




def get_workdays_between(start_date: str, end_date: str):
    """
    计算 start_date 到 end_date 之间的工作日字符串列表（YYYYMMDD）

    :param start_date: 起始日期 YYYYMMDD
    :param end_date: 结束日期 YYYYMMDD
    :return: ['20260101', '20260102', ...]
    """

    start = datetime.strptime(start_date, "%Y%m%d").date()
    end = datetime.strptime(end_date, "%Y%m%d").date()

    if start > end:
        return []

    workdays = []
    cur = start

    while cur <= end:
        if cur.weekday() < 5:
            workdays.append(cur.strftime("%Y%m%d"))
        cur += timedelta(days=1)

    return workdays

if __name__ == "__main__":
    mock_stock('20260105')