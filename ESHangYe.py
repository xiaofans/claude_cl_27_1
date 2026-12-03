##获取股票行业数据
import requests
from bs4 import BeautifulSoup
import random
import json
from db.basic.DailyStockHangYeModel import create_day_record as hy_create_day_record
from db.basic.DailyStockHangYeModel import delete_hangye_code_date as hy_delete_hangye_code_date
from db.basic.DayRecordModel import get_day_record3
from db.basic.HangYeModel import  create_hangye

from ts_data_source import TSDataSource
from ts_trading_s import TSTradingS
import  time
import re
import pandas as pd
# import pywencai
from headless_fetcher import HeadlessFetcher
class ESHangYe:


    def __init__(self):  # 你原有的参数
        print('es hangye')
        self.tsds = TSDataSource()
        self.fetcher = HeadlessFetcher(headless=True)



    def getHangYeInfo(self,code):
        reCode = code.split('.')[1].lower() + code.split('.')[0]
        print('recode:',reCode)
        reCodeUrl = 'http://quote.eastmoney.com/'+reCode+'.html'
        print('recodeUrl:',reCodeUrl)
        r = requests.get(reCodeUrl)
        html = r.text
        #print(html)
        soup = BeautifulSoup(html,features='html.parser')
        findResut  = soup.find(attrs={"class":"mt9 title1"}).find_all(attrs={"class":"a039"})[-1]
        ahref = findResut['href']
        print(ahref)
        atext = findResut.text
        print(atext)

        #https://push2.eastmoney.com/api/qt/stock/get?secid=90.BK0545
        # f43

        k = ahref.split('#')[1]
        k = k.split('-')[1].lower()
        hangqing_url = 'https://push2.eastmoney.com/api/qt/stock/get?secid='+k
        print(hangqing_url)
        r = requests.get(hangqing_url)
        resp = json.loads(r.text)
        print(resp)
        today_open = resp['data']['f46']
        yestorday_close = resp['data']['f60']
        print('today_open:',today_open,'yestorday_close:',yestorday_close)
        hangye_open_rate = (today_open / yestorday_close - 1) * 100
        print('hangye_open_rate:',hangye_open_rate)
        return  hangye_open_rate,k


    #Aria2 安装
    #https://www.cnblogs.com/banxiancode/p/12604034.html
    # 0：”大秦铁路”，股票名字；
    # 1：”27.55″，今日开盘价；
    # 2：”27.25″，昨日收盘价；
    # 3：”26.91″，当前价格；
    # 4：”27.55″，今日最高价；
    # 5：”26.20″，今日最低价；
    # 6：”26.91″，竞买价，即“买一”报价；
    # 7：”26.92″，竞卖价，即“卖一”报价；
    # 8：”22114263″，成交的股票数，由于股票交易以一百股为基本单位，所以在使用时，通常把该值除以一百；
    # 9：”589824680″，成交金额，单位为“元”，为了一目了然，通常以“万元”为成交金额的单位，所以通常把该值除以一万；
    def getCurrentPrice(self,code):
        headers = {
         'Referer': 'https://stock.finance.sina.com.cn/',
         'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36'
        }
        reCode = code.split('.')[1].lower() + code.split('.')[0]
        print('recode:', reCode)
        reCodeUrl = 'https://hq.sinajs.cn/list=' + reCode
        print('cpurl:', reCodeUrl)
        r = requests.get(reCodeUrl,headers=headers)
        html = r.text
        print('html:',html)
        arr = html.split(',')
        current_price =  arr[3]
        print(current_price)
        return current_price


    def getCurrentPriceStockArr(self,stockArr):
        headers = {
         'Referer': 'https://stock.finance.sina.com.cn/',
         'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36'
        }
        codePriceDict = {}
        reCodeStr = ""
        for code in stockArr:
            #print('code:',code)
            reCodeStr +=  code.split('.')[1].lower() + code.split('.')[0]
            reCodeStr+= ','
        reCodeUrl = 'https://hq.sinajs.cn/list=' + reCodeStr
        print('cpurl:', reCodeUrl)
        r = requests.get(reCodeUrl,headers=headers)
        html = r.text
        #print('html:', html)
        htmlArr = html.split(';')
        for ha in htmlArr:
            try:
                #print('ha:',ha)
                arr = ha.split(',')
                if len(arr) < 3:
                    break
                infoDict = {}
                infoDict['last_close'] = float(arr[2])
                infoDict['today_open'] = float(arr[1])
                infoDict['today_current'] = float(arr[3])
                infoDict['today_high'] = float(arr[4])
                infoDict['today_low'] = float(arr[5])
                ha_1  =  ha.split('=')[0].split('_')[-1]
                code = ha_1
                #print('ha_1',ha_1)
                codePriceDict[code] = infoDict
            except Exception as e:
                print(e)
        print(codePriceDict)
        return codePriceDict


    def getCurrentPriceStockSortedArr(self,stockArr):
        headers = {
         'Referer': 'https://stock.finance.sina.com.cn/',
         'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36'
        }
        codePriceDict = {}
        reCodeStr = ""
        for code in stockArr:
            #print('code:',code)
            reCodeStr +=  code.split('.')[1].lower() + code.split('.')[0]
            reCodeStr+= ','
        reCodeUrl = 'https://hq.sinajs.cn/list=' + reCodeStr
        print('cpurl:', reCodeUrl)
        r = requests.get(reCodeUrl,headers=headers)
        html = r.text
        #print('html:', html)
        htmlArr = html.split(';')
        for ha in htmlArr:
            try:
                #print('ha:',ha)
                arr = ha.split(',')
                if len(arr) < 3:
                    break
                code = ha.split('=')[0].split('_')[2]
                code=code[2:len(code)]+'.'+code[0:2]
                lastClose = float(arr[2])
                todayCurrent = float(arr[3])
                currentRiseRate  = (todayCurrent/lastClose - 1)*100
                print('code:', code,'currentRiseRate:',currentRiseRate)
                codePriceDict[code] = currentRiseRate
            except Exception as e:
                print(e)
        print(codePriceDict)
        sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)
        sort_code_arr = []
        for s in sort_lists:
            sort_code_arr.append(s[0].upper())
        print('sort_code_arr:', sort_code_arr)
        return sort_code_arr

    def getCurrentPriceStockSortedArr2(self, stockArr):
        headers = {
            'Referer': 'https://stock.finance.sina.com.cn/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36'
        }
        codePriceDict = {}
        reCodeStr = ""
        for code in stockArr:
            # print('code:',code)
            reCodeStr += code.split('.')[1].lower() + code.split('.')[0]
            reCodeStr += ','
        reCodeUrl = 'https://hq.sinajs.cn/list=' + reCodeStr
        print('cpurl:', reCodeUrl)
        r = requests.get(reCodeUrl, headers=headers)
        html = r.text
        # print('html:', html)
        htmlArr = html.split(';')
        for ha in htmlArr:
            try:
                # print('ha:',ha)
                arr = ha.split(',')
                if len(arr) < 3:
                    break
                code = ha.split('=')[0].split('_')[2]
                code = code[2:len(code)] + '.' + code[0:2]
                lastClose = float(arr[2])
                todayCurrent = float(arr[3])
                currentRiseRate = (todayCurrent / lastClose - 1) * 100
                if currentRiseRate == -100:
                    currentRiseRate = 0
                print('code:', code, 'currentRiseRate:', currentRiseRate)
                codePriceDict[code] = currentRiseRate
            except Exception as e:
                print(e)
        print(codePriceDict)
        sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)
        return sort_lists




    def getHangYeBasic(self,code):
        reCode = code.split('.')[1].lower() + code.split('.')[0]
        print('recode:', reCode)
        reCodeUrl = 'http://quote.eastmoney.com/' + reCode + '.html'
        print('recodeUrl:', reCodeUrl)
        r = requests.get(reCodeUrl)
        html = r.text
        # print(html)
        soup = BeautifulSoup(html, features='html.parser')
        findResut = soup.find(attrs={"class": "mt9 title1"}).find_all(attrs={"class": "a039"})[-1]
        ahref = findResut['href']
        #print(ahref)
        atext = findResut.text
        #print(atext)

        # https://push2.eastmoney.com/api/qt/stock/get?secid=90.BK0545
        # f43

        k = ahref.split('#')[1]
        k = k.split('-')[1].lower()
        return k,atext

    def downloadHangYeInfo(self,date):
        code_list = get_day_record3(date,'buy')
        eshangye = ESHangYe()
        hy_delete_hangye_code_date(date)
        recode_arr = []
        for cl in code_list:
            if cl.code.lower() not in recode_arr:
                recode_arr.append(cl.code.lower())
        for code in recode_arr:
            kcode, kname = eshangye.getHangYeBasic(code)
            hy_create_day_record(code, date, kcode, kname)
            time.sleep(1)

    def get_hangye_k_line(self,hangyecode):
        url = 'http://30.push2his.eastmoney.com/api/qt/stock/kline/get?cb=jQuery33109761992596487439_1636715132174&secid='+hangyecode+'&ut=fa5fd1943c7b386f172d6893dbfba10b&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&beg=0&end=20500101&smplmt=1415&lmt=1000000&_=1636715132178'
        r = requests.get(url)
        html = r.text
        p1 = re.compile(r'[(](.*?)[)]', re.S)
        m_list = re.findall(p1,html)
        respDict = eval(m_list[0])
        print('respDict:',respDict)
        print(len(respDict['data']['klines']))

    def get_code_k_line(self, stockcode, freq):
        # klt kline type
        # secid code  1=SH 0=SZ
        # lmt kline 数量
        codearr = stockcode.split('.')
        if codearr[1].lower() == 'sz':
            recode = '0'
        elif codearr[1].lower() == 'sh':
            recode = '1'
        else:
            recode = '2'
        recode = recode + '.' + codearr[0]

        re_freq = 1
        if freq == '1min':
            re_freq = 1
        elif freq == '5min':
            re_freq = 5
        elif freq == '15min':
            re_freq = 15
        elif freq == '30min':
            re_freq = 30
        elif freq == '60min':
            re_freq = 60
        elif freq == 'D':
            re_freq = 101

        url = ('https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=' + str(recode) +
               '&klt=' + str(re_freq) +
               '&fqt=1&lmt=250&end=20500000&iscca=1'
               '&fields1=f1,f2,f3,f4,f5,f6,f7,f8'
               '&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64'
               '&ut=f057cbcbce2a86e2866ab8877db1d059&forcect=1')
        print(url)

        html = self.fetcher.fetch(url)
        if html is None:
            print('取数失败:', stockcode)
            return pd.DataFrame()

        respDict = json.loads(html)
        data = respDict.get('data')
        if not data or not data.get('klines'):
            print('data 为空:', stockcode)
            return pd.DataFrame()

        klines = data['klines']
        print('klines:', len(klines))
        print(klines)

        trade_time_data = []
        open_data = []
        close_data = []
        high_data = []
        low_data = []
        vol_data = []
        amount_data = []

        current_date = self.tsds.getCurrentDate()
        for kl in klines:
            kl_arr = kl.split(',')
            trade_time_str = kl_arr[0]
            if current_date in trade_time_str:
                trade_time_data.append(kl_arr[0] + ':00')
                open_data.append(float(kl_arr[1]))
                close_data.append(float(kl_arr[2]))
                high_data.append(float(kl_arr[3]))
                low_data.append(float(kl_arr[4]))
                vol_data.append(float(kl_arr[5]))
                amount_data.append(float(kl_arr[6]))

        d = {'trade_time': trade_time_data, 'open': open_data, 'close': close_data,
             'high': high_data, 'low': low_data, 'vol': vol_data, 'amount': amount_data}
        df_today = pd.DataFrame(data=d)
        df_today_copy = df_today.copy()
        df_today['datetime'] = df_today_copy.index
        print(df_today)
        # df_today = pd.DataFrame(data=d)
        # df_today['datetime'] = pd.to_datetime(df_today['trade_time'])
        # print(df_today)
        self.fetcher.close()
        return df_today

    def get_code_k_line2(self, stockcode,freq):
        #klt kline type
        #seid code  1=SH 0=SZ
        #lmt kline 数量
        codearr = stockcode.split('.')
        if codearr[1].lower() == 'sz':
            recode = '0'
        elif codearr[1].lower()=='sh':
            recode = '1'
        else:
            recode = '2'
        recode = recode+'.'+codearr[0]
        re_freq = 1
        if freq=='1min':
            re_freq = 1
        elif freq=='5min':
            re_freq=5
        elif freq=='15min':
            re_freq=15
        elif freq=='30min':
            re_freq=30
        elif freq=='60min':
            re_freq=60
        elif freq=='D':
            re_freq=101
        url = 'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid='+str(recode)+'&klt='+str(re_freq)+'&fqt=1&lmt=250&end=2&iscca=1&fields1=f1,f2,f3,f4,f5,f6,f7,f8&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64&ut=f057cbcbce2a86e2866ab8877db1d059&forcect=1'
        r = requests.get(url)
        html = r.text
        print(html)
        trade_time_data = []
        open_data = []
        close_data = []
        high_data = []
        low_data = []
        vol_data = []
        tor_data = []
        amount_data = []
        respDict = eval(html)
        klines = respDict['data']['klines']
        print(klines)
        current_date = self.tsds.getCurrentDate()
        for kl in klines:
            kl_arr = kl.split(',')
            trade_time_str = kl_arr[0]
            if current_date not in trade_time_str:
                trade_time_data.append(kl_arr[0])
                open_data.append(float(kl_arr[1]))
                close_data.append(float(kl_arr[2]))
                high_data.append(float(kl_arr[3]))
                low_data.append(float(kl_arr[4]))
                vol_data.append(float(kl_arr[5]))
                amount_data.append(float(kl_arr[6]))
                tor_data.append(float(kl_arr[10]))
        d = {'trade_time':trade_time_data,'open':open_data,'close':close_data,'high':high_data,'low':low_data,'vol':vol_data,'amount':amount_data,'turnover_rate':tor_data}
        #df_today_pre = self.get_ts_df(code=stockcode,date=current_date,freq=freq)
        df_today = pd.DataFrame(data=d)
        df_today_copy = df_today.copy()
        df_today['datetime'] = df_today_copy.index
        #print(df_today)
        return df_today

    def get_kline_data(self,stock_code: str, market: str = "SH", klt: int = 101, fqt: int = 1,
                       beg: str = "20000101", end: str = None) -> list:
        """
        获取东方财富网的股票K线数据

        :param stock_code: 股票代码，如 '600519'
        :param market: 市场代码，'SH' 表示上交所，'SZ' 表示深交所
        :param klt: K线周期类型，默认日K（101）
            1=1分钟，5=5分钟，15=15分钟，30=30分钟，60=60分钟
            101=日K，102=周K，103=月K
        :param fqt: 复权方式，0=不复权，1=前复权（默认），2=后复权
        :param beg: 开始日期，格式如 '20200101'
        :param end: 结束日期，默认今天
        :return: K线数据列表，每项如 '2023-01-01,开盘,收盘,最低,最高,成交量'
        """
        market_prefix = {"SH": "1", "SZ": "0"}
        secid = f"{market_prefix.get(market.upper(), '1')}.{stock_code}"
        if not end:
            end = time.strftime("%Y%m%d")

        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "secid": secid,
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56",
            "klt": klt,
            "fqt": fqt,
            "beg": beg,
            "end": end,
            "_": int(time.time() * 1000)
        }

        headers = {
            "Referer": "https://quote.eastmoney.com/",
            "User-Agent": "Mozilla/5.0"
        }

        response = requests.get(url, params=params, headers=headers)
        if response.status_code == 200:
            try:
                data = response.json()
                return data['data']['klines']
            except (KeyError, TypeError):
                print("解析返回数据失败")
                return []
        else:
            print(f"请求失败，状态码：{response.status_code}")
            return []

    def get_sina_kline(self,symbol: str = "sh600519", scale: int = 5, datalen: int = 100) -> list:
        """
        获取新浪财经的K线数据（仅限分钟级别）
        :param symbol: 股票代码，必须带 sh/sz 前缀
        :param scale: K线周期（1=1分钟，5=5分钟，15=15分钟，30=30分钟，60=60分钟）
        :param datalen: 获取的K线数量
        :return: 每条记录为 dict，包括 day、open、high、low、close、volume
        """
        url = (
            f"http://stock.finance.sina.com.cn/stock/api/json.php/"
            f"StockService.getKLineData?symbol={symbol}&scale={scale}&ma=5&datalen={datalen}"
        )
        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        try:
            resp = requests.get(url, headers=headers)
            resp.encoding = 'utf-8'
            # 新浪返回的是 JS 格式的 list of dict，但非标准 JSON，要用 eval 解析（注意安全）
            data = eval(resp.text)
            return data
        except Exception as e:
            print(f"解析新浪数据失败: {e}")
            return []

    def get_ts_df(self,code,date,freq):
        df = self.tsds.getStockInfoFreq(code, self.tsds.getStartByEdate2(date), date, freq)
        print(df)
        return df

    def get_all_hang_ye(self):
        ts_hy_df = self.tsds.getAllHangYe_THS()
        for i in range(1,6):
            # pn 代表page
            print('page:',i)
            pn = i
            url = 'http://36.push2.eastmoney.com/api/qt/clist/get?cb=jQuery112407352654671854548_1639998699877&pn='+str(pn)+'&pz=20&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&fid=f3&fs=m:90+t:2+f:!50&fields=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152,f124,f107,f104,f105,f140,f141,f207,f208,f209,f222&_=1639998699891'
            r = requests.get(url)
            html = r.text
            p1 = re.compile(r'[(](.*?)[)]', re.S)
            m_list = re.findall(p1, html)
            respDict = eval(m_list[0])
            #print('respDict:', respDict)
            #print(len(respDict['data']['diff']))
            hang_ye_list =respDict['data']['diff']
            print('hang_ye_list:',hang_ye_list)
            for hy in hang_ye_list:
                hangyecode_pref = hy['f13']
                hangyecode = hy['f12']
                hangyecode = str(hangyecode_pref)+'.'+hangyecode
                hangyename = hy['f14']
                ts_df = ts_hy_df[ts_hy_df['name'] == hangyename]
                print('ts_df:',ts_df)
                if len(ts_df) > 0:
                    tshangyecode = ts_df['ts_code'].values[-1]
                else:
                    tshangyecode=''
                print('hangyecode:', hangyecode, 'hangyename:', hangyename,'tshangyecode:',tshangyecode)
                create_hangye(hangyecode=hangyecode,hangyename=hangyename,tshangyecode=tshangyecode)
            time.sleep(5)

    def get_qs_stock_date(self,date):
        url = 'https://push2ex.eastmoney.com/getTopicQSPool?cb=callbackdata1977213&ut=7eea3edcaed734bea9cbfc24409ed989&dpt=wz.ztzt&Pageindex=0&pagesize=670&sort=zdp%3Adesc&date='+date+'&_=1642402422960'
        r = requests.get(url)
        html = r.text
        p1 = re.compile(r'[(](.*?)[)]', re.S)
        m_list = re.findall(p1, html)
        respDict = eval(m_list[0])
        print('respDict:', respDict)
        #print(len(respDict['data']['klines']))
        return respDict

    def get_stock_macd_gloden(self):
        url = 'https://data.eastmoney.com/dataapi/xuangu/list?st=CHANGE_RATE&sr=-1&ps=200&p=1&sty=SECUCODE%2CSECURITY_CODE%2CSECURITY_NAME_ABBR%2CNEW_PRICE%2CCHANGE_RATE%2CVOLUME_RATIO%2CHIGH_PRICE%2CLOW_PRICE%2CPRE_CLOSE_PRICE%2CVOLUME%2CDEAL_AMOUNT%2CTURNOVERRATE%2CMACD_GOLDEN_FORK&filter=(MACD_GOLDEN_FORK%3D%221%22)&source=SELECT_SECURITIES&client=WEB'
        r = requests.get(url)
        html = r.text
        print(html)
        resp = json.loads(html)
        data_list = resp['result']['data']
        total_list = []
        for data in data_list:
           total_list.append(data['SECUCODE'])
        return  total_list
    def get_stock_cal_info(self,stockcode):
        codearr = stockcode.split('.')
        if codearr[1].lower() == 'sz':
            recode = '0'
        elif codearr[1].lower() == 'sh':
            recode = '1'
        else:
            recode = '2'
        recode = recode + '.' + codearr[0]
        url = 'http://push2.eastmoney.com/api/qt/stock/get?invt=2&fltt=1&cb=jQuery35107226961243640828_1675568022546&fields=f58,f734,f107,f57,f43,f59,f169,f170,f152,f177,f111,f46,f60,f44,f45,f47,f260,f48,f261,f279,f277,f278,f288,f19,f17,f531,f15,f13,f11,f20,f18,f16,f14,f12,f39,f37,f35,f33,f31,f40,f38,f36,f34,f32,f211,f212,f213,f214,f215,f210,f209,f208,f207,f206,f161,f49,f171,f50,f86,f84,f85,f168,f108,f116,f167,f164,f162,f163,f92,f71,f117,f292,f51,f52,f191,f192,f262,f294,f295,f269,f270,f256,f257,f285,f286&secid='+recode+'&ut=fa5fd1943c7b386f172d6893dbfba10b&wbp2u=|0|0|0|web&_=1675568022547'
        r = requests.get(url)
        html = r.text
        p1 = re.compile(r'[(](.*?)[)]', re.S)
        m_list = re.findall(p1, html)
        respDict = json.loads(m_list[0])
        print('respDict:', respDict)
        # 总市值
        market_value = respDict['data']['f116']
        print('market_value:',market_value)
        #换手率
        tor_rate = respDict['data']['f168']
        print('tor_rate:',tor_rate)
        return market_value,tor_rate

    def thx_wencai_req(self,code):
        code1 = code.split('.')[0]
        req_str = code1+'股性排名'
        # res = pywencai.get(query='退市股票')
        # reuslt = getPage(question=req_str)
        # r1 = json.loads(reuslt['data']['answer'][0]['txt'][0]['content'])['components'][0]['data']['datas'][0]['股性排名']
        # rank = r1.split('/')[0]
        # print(rank)
        # return rank
        # print(res)
        return 0

if __name__ == "__main__":
    pd.set_option('display.max_rows', 2500)
    pd.set_option('display.max_columns', 2500)
    esh = ESHangYe()
    esh.get_code_k_line('600775.SH','1min')
    # data = esh.get_sina_kline("sh600519", scale=30, datalen=50)
    # print(data)
    # esh.get_code_k_line('002900.SZ','30min')
    # esh.thx_wencai_req('003020.SZ')
    # esh.get_stock_basic('600436.SH')
    # esh.get_stock_macd_gloden()
    # df = esh.get_code_k_line2('600763.SH','D')
    # print(df)