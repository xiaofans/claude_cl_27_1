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

class EastMoneyClient2:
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
        if os.path.isfile('cookie2.txt'):
            with open('cookie2.txt', 'r') as f:
                try:
                    self.session.cookies.update(json.loads(f.read()))
                except ValueError:
                    pass

        if os.path.isfile('validateKey2.txt'):
            with open('validateKey2.txt', 'r') as f:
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
            with open('../yzm2.png', 'wb') as f:
                f.write(content)

            if self.isOcr:
                identifycode = self.__ocr_local('../yzm2.png')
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
                        with open('cookie2.txt', 'w') as f:
                            f.write(json.dumps(self.session.cookies.get_dict()))

                        r = self.session.get('https://jywg.18.cn/Trade/Buy', headers=self.headers)
                        self.validateKey = r.text.split('em_validatekey', 1)[1].split('value="')[1].split('"')[0]
                        with open('validateKey2.txt', 'w') as f:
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
def getClient():
    # return EastMoneyClient('540750045631', '221104',True)
    return EastMoneyClient2('540630170268', '221104', True)


if __name__ == "__main__":
    emc = getClient()
    isLogin = emc.login()
    if isLogin:
        #stocklist = emc.getstocklist()
        #print(stocklist)
        #orders = emc.getorders()
        #print(orders)
        assets = emc.getassets()
        print(assets)