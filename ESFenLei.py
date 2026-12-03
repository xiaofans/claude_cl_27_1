import jqdatasdk as jq

from ESHangYe import ESHangYe
from ESRank import ESRank
from ts_data_source import TSDataSource
from ts_trading_s import TSTradingS
from db.basic.DayRecordModel import get_fen_lei_day_record
from db.basic.DayRecordModel import get_stock_info
import pandas as pd

# import similaritymeasures

class ESFenLei:
    def __init__(self):
        self.tsds = TSDataSource()
        self.tadings = TSTradingS()
        self.esrank = ESRank()
        self.eshangye = ESHangYe()
        jq.auth('18811797388', 'YU8162516yu')

    def getDailyOpenRise(self,code,eDate):
        pn = jq.normalize_code(code.split('.')[0])
        df = jq.get_price(pn, end_date=eDate, frequency='1d', fq='pre', count=2)
        # print(df)
        p1 = df['close'][0]
        o1 = df['open'][0]
        p2 = df['close'][1]
        o2 = df['open'][1]
        dailyReturn = round((p2 / p1 - 1) * 100, 2)
        openRate = round((o2 / p1 - 1) * 100, 2)
        return dailyReturn,openRate

    def ana_new_stocks(self,date,preDate):
        result = get_fen_lei_day_record(date,preDate,0)
        stock_dict = {}
        z = 0
        j = 0
        t = 0
        for r in result:
            d,o = self.getDailyOpenRise(r.code,date)
            print('code:', r.code, 'dailyReturn:', d, 'openRate:', o)
            t = t + d
            stock_dict[r.code] = d
            if d >=0:
                z = z+1
            if d < 0:
                j = j + 1
        sort_lists = sorted(stock_dict.items(), key=lambda e: e[1], reverse=True)
        print('up:',z,'down:',j,'total r:',t)
        print('sort:',sort_lists)

    def ana_stock(self,date,code):
        result = get_stock_info(code,date)
        typeArr = []
        freqArr = []
        for r in result:
            typeArr.append(r.subType)
            freqArr.append(r.freq)
        return typeArr,freqArr

    def anaZTStock(self,date,preDate):
        result = get_fen_lei_day_record(date, preDate, 0)
        for r in result:
            d, o = self.getDailyOpenRise(r.code, date)
            if d >= 9.5:
                typeArr,freqArr = self.ana_stock(date,r.code)
                print('code:',r.code,'typeArr:',typeArr,'freqArr:',freqArr)

if __name__ == "__main__":

    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    fl = ESFenLei()
    fl.ana_new_stocks('2021-12-09','2021-12-08')
