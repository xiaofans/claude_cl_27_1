from hx_auto_2 import  tickRun as stockTickRun
from hx_auto_2 import  downloadHangYeInfo as stockDownloadHangYeInfo
from hx_auto_2 import  generate_date_txt as stock_generate_date_txt
from hx_auto_2 import  generate_date_txt_buy3 as stock_generate_date_txt_buy3
from hx_auto_2 import  generate_date_sell_txt as stock_generate_date_sell_txt

from hx_auto_fund import  tickRun as fundTickRun
from hx_auto_fund import  generate_date_txt as fund_generate_date_txt
from hx_auto_fund import  generate_date_sell_txt as fund_generate_date_sell_txt

from ts_data_source import TSDataSource

from hx_auto_2 import  download_candidate_stock_date_diff

from hx_daily_run_timer import tick_find_stocks
from hx_auto_2 import  download_candidate_stock_date_diff_multi_process

if __name__ == '__main__':
    #tick_find_stocks()
    download_candidate_stock_date_diff_multi_process('20220624')
    # date = '20220402'
    # tsds = TSDataSource()
    # date_db = tsds.formatDateDB(date)
    #
    # #股票
    # stockTickRun(date)
    # stockDownloadHangYeInfo(date_db)
    # stock_generate_date_txt(date_db)
    # stock_generate_date_txt_buy3(date_db)
    # stock_generate_date_sell_txt(date_db)
    #
    # download_candidate_stock_date_diff(date)
    #
    # #基金
    # fundTickRun(date)
    # fund_generate_date_txt(date_db)
    # fund_generate_date_sell_txt(date_db)
