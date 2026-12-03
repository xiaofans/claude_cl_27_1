# -*- coding: UTF-8 -*-
# coding=utf-8

import time
import random
import requests
import json
import os
import base64
import ddddocr
from RSAUtil import RSAUtil
import pandas as pd
"""
get_asserts https://jywg.18.cn/Com/GetAssetsEx?validatekey=${validatekey}   我的资产
submit  https://jywg.18.cn/Trade/SubmitTradeV2?validatekey=${validatekey}   提交挂单
revoke  https://jywg.18.cn/Trade/RevokeOrders?validatekey=${validatekey}    撤单
get_stock_list  https://jywg.18.cn/Search/GetStockList?validatekey=${validatekey}   我的持仓
get_orders_data https://jywg.18.cn/Search/GetOrdersData?validatekey=${validatekey}  当日委托
get_deal_data   https://jywg.18.cn/Search/GetDealData?validatekey=${validatekey}    当日成交
get_his_deal_data   https://jywg.18.cn/Search/GetHisDealData?validatekey=${validatekey} 历史成交
get_his_orders_data https://jywg.18.cn/Search/GetHisOrdersData?validatekey=${validatekey}   历史委托
get_can_buy_new_stock_list_v3   https://jywg.18.cn/Trade/GetCanBuyNewStockListV3?validatekey=${validatekey} 查询可申购新股列表
get_convertible_bond_list_v2    https://jywg.18.cn/Trade/GetConvertibleBondListV2?validatekey=${validatekey}    查询可申购新债列表
submit_bat_trade_v2 https://jywg.18.cn/Trade/SubmitBatTradeV2?validatekey=${validatekey}    批量申购
"""

def dlog(*s):
    template = '{}';
    for arg in s:
        template = template + ' {}'

    print(template.format(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()), *s))
    return

class EastMoneyClient:
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_14_6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/106.0.0.0 Safari/536.66'
    }

    def __init__(self, accountId, password, isOcr = False):
        self.accountId = accountId
        self.password = password
        self.session = requests.Session()
        self.isOcr = isOcr

        self.__loadCookie()

    def __loadCookie(self):
        if os.path.isfile('cookie.txt'):
            with open('cookie.txt', 'r') as f:
                try:
                    self.session.cookies.update(json.loads(f.read()))
                except ValueError:
                    pass

        if os.path.isfile('validateKey.txt'):
            with open('validateKey.txt', 'r') as f:
                self.validateKey = f.read()

    def __ocr(self, filename):
        # https://market.aliyun.com/products/57124001/cmapi027426.html#sku=yuncode2142600000
        appcode = ''
        with open(filename, 'rb') as f:
            base64_data = base64.b64encode(f.read())
            headers = { 'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/48.0.2564.109 Safari/537.36',
              'Authorization': 'APPCODE ' + appcode }
            params = { "image": base64_data, "type": "1003" }

            r = requests.post('https://302307.market.alicloudapi.com/ocr/captcha', data=params, headers = headers)
            dlog(r)
            j = r.json()
            dlog(j)
            return j['data']['captcha']

    def __ocr_local(self, filename):
        # https://market.aliyun.com/products/57124001/cmapi027426.html#sku=yuncode2142600000
        ocr = ddddocr.DdddOcr()
        with open(filename, 'rb') as f:
            image = f.read()
            res = ocr.classification(image)
            print(res)
            return res

    def login(self):
        isSucc = False
        times = 0
        while times < 5:
            randNumber = '0.903' + str(int(time.time()) * 1000 + random.randint(0, 1000))

            content = requests.get(url='https://jywg.18.cn/Login/YZM?randNum=' + randNumber, headers=self.headers).content
            with open('../yzm.png', 'wb') as f:
                f.write(content)

            if self.isOcr:
                identifycode = self.__ocr_local('../yzm.png')
            else:
                identifycode = input('yzm.png, input captcha: ')
            # try:
            #     content_pwd  = requests.get(url='http://123.57.84.73/hxtrader/en?d=' + self.password, headers=self.headers).content
            #     print('content_pwd:',content_pwd)
            # except Exception as e:
            #     content_pwd= 'Zc6hzHvMQC7SM3mJaMJYQU47DgPvpYrz4tGZh9K92WiFYdug/mufGCksKf9eyM9HWxGrY40zSMTSYPRFEfHDMslapau5EVApNghxiH3R1AJuf6FHW56EnIpmukySiF9yyNa5KA3bhovEGyf/Z7vwcGiWSTbM24T4+xj/vhFH5og='
            #     print('content_pwd:', 'USE DEFAULT:')
            content_pwd = RSAUtil.encode_password("221104")
            params = {
                'userId': self.accountId,
                'password': content_pwd,
                'duration': 1800,
                'type': "Z",
                'randNumber': randNumber,
                'identifyCode': identifycode
            }

            dlog(params)

            response = self.session.post('https://jywg.18.cn/Login/Authentication', data=params, headers=self.headers)

            dlog(response.status_code)
            print(response.text)

            if response.status_code == 200:
                data = json.loads(response.text)
                if data.get('Status') == 0:
                    try:
                        with open('cookie.txt', 'w') as f:
                            f.write(json.dumps(self.session.cookies.get_dict()))

                        r = self.session.get('https://jywg.18.cn/Trade/Buy', headers=self.headers)
                        self.validateKey = r.text.split('em_validatekey', 1)[1].split('value="')[1].split('"')[0]
                        with open('validateKey.txt', 'w') as f:
                            f.write(self.validateKey)
                    except Exception as e:
                        print(e)
                    isSucc = True
                    dlog('login success')
                    break

            times = times + 1

        if times >= 10:
            print('login fail')
            isSucc = False
        return isSucc

    def submit(self, amount, price, tradetype, stockcode, zqmc):
        params = {
            'amount': amount,
            'price': price,
            'tradeType': tradetype,
            'stockCode': stockcode,
            'zqmc': zqmc,
        }
        r = self.session.post('https://jywg.18.cn/Trade/SubmitTradeV2?validatekey='+self.validateKey, data=params, headers=self.headers)
        return r.text

    def getstocklist(self):
        params = {
        }
        r = self.session.post('https://jywg.18.cn/Search/GetStockList?validatekey='+self.validateKey, data=params, headers=self.headers)
        return r.text

    def getorders(self):
        params = {}
        r = self.session.post('https://jywg.18.cn/Search/GetOrdersData?validatekey='+self.validateKey, data=params, headers=self.headers)
        return r.text

    def revoke(self):
        # https://jy.xzsec.com/Trade/RevokeOrders?validatekey='+self.validateKey
        params = { 'revokes': '20220212_委托编号' }
        return

    # {
    #     "Status": 0,
    #     "Count": 0,
    #     "Data": [
    #         {
    #             "Djzj": "0.00",
    #             "Dryk": "",
    #             "Kqzj": "12881.97", 可取资金
    #             "Kyzj": "12881.97", 可用资金
    #             "Ljyk": "0.00",
    #             "Money_type": "RMB",
    #             "RMBZzc": "12881.97",
    #             "Zjye": "12881.97",
    #             "Zxsz": "0.00",
    #             "Zzc": "12881.97", 总资金？
    #             "positions": [
    #
    #             ]
    #         }
    #     ],
    #     "Errcode": 0
    # }
    def getassets(self):
        params = {}
        r = self.session.post('https://jywg.18.cn/Com/queryAssetAndPositionV1?validatekey=' + self.validateKey, data=params,
                              headers=self.headers)
        return r.text
    def getHoldStockBuyDate(self,code):
        try:
            codearr = code.split('.')
            if codearr[1].lower() == 'sz':
                recode = '0'
            elif codearr[1].lower() == 'sh':
                recode = '1'
            else:
                recode = '2'
            r = self.session.get('https://jywg.18.cn/AccountAnalyze/Api/getHoldPositionMergeTradeList?v=1767626170119&stkCode='+codearr[0]+'&market='+recode+'&pageNo=1&pageSize=1')
            # 解析 JSON
            response_data = json.loads(r.text)
            print(response_data)
            # 获取 startDate
            start_date = str(response_data['Data'][0]['stkProfits'][0]['startDate'])
        except Exception as e:
            start_date = ''
        return start_date

    def get_code_k_line(self, stockcode, freq):
        # klt kline type
        # seid code  1=SH 0=SZ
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
        url = 'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=' + str(recode) + '&klt=' + str(
            re_freq) + '&fqt=1&lmt=250&end=20500000&iscca=1&fields1=f1,f2,f3,f4,f5,f6,f7,f8&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64&ut=f057cbcbce2a86e2866ab8877db1d059&forcect=1'
        print(url)

        r = self.session.get(url)

        html = r.text

        # print(html)
        trade_time_data = []
        open_data = []
        close_data = []
        high_data = []
        low_data = []
        vol_data = []
        amount_data = []
        respDict = eval(html)
        klines = respDict['data']['klines']
        print('klines:', len(klines))
        print(klines)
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
        d = {'trade_time': trade_time_data, 'open': open_data, 'close': close_data, 'high': high_data, 'low': low_data,
             'vol': vol_data, 'amount': amount_data}
        # df_today_pre = self.get_ts_df(code=stockcode,date=current_date,freq=freq)
        df_today = pd.DataFrame(data=d)
        df_today_copy = df_today.copy()
        df_today['datetime'] = df_today_copy.index
        print(df_today)
        return df_today
def getClient():
    return EastMoneyClient('540750045631', '221104',True)
    # return EastMoneyClient('540630170268', '221104', True)


if __name__ == "__main__":
    emc = getClient()
    isLogin = emc.login()
    if isLogin:
        #stocklist = emc.getstocklist()
        #print(stocklist)
        #orders = emc.getorders()
        #print(orders)
        # assets = emc.getstocklist()
        # print(assets)
        # resp = emc.getHoldStockBuyDate('102279.SZ')
        # print(resp)
        emc.get_code_k_line('603324.SH','1min')