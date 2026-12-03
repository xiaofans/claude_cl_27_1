from db.basic.JQDayRecordModel import get_day_record_type

from ts_data_source import TSDataSource


def lastRiseFx():
    tsds = TSDataSource()
    buyList = get_day_record_type('buy')
    for b in buyList:
        codeArr = b.code.split('.')
        newCode = codeArr[0]
        if codeArr[1] == 'XSHE':
            newCode = newCode+'.SZ'
        else:
            newCode = newCode+'.SH'
        buyDate = tsds.formatDateTS(b.date)
        df = tsds.getStockInfoFreq(newCode,tsds.getStartByEdate2(buyDate,250),buyDate,'D')
        lastRise = (df['close'].values[-1] / df['close'].values[-2] -1)*100
        print('code:',newCode,'buyDate:',buyDate,'lastRise:',lastRise)

lastRiseFx()
