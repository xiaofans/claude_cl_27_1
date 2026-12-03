from YQQJT2026_2 import filter_up_zs_zg_macd_stocks_by_date
from ts_data_source import TSDataSource
from YQQJT2026_4 import filter_up_zs_zg_stocks_by_date


if __name__ == "__main__":
    # filter_up_zs_zg_stocks_by_date('20260421','buy2')
    filter_up_zs_zg_macd_stocks_by_date('20260423','buy3','')
    # tsds = TSDataSource()
    # date = '20241115'
    # code = '000559.SZ'
    # freq = '1min'
    # dft = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 19200), date,
    #                                  freq, page=12)
    # dft.to_csv(code)