import json
import pandas as pd
from curl_cffi import requests as cffi_requests    # 必须安装: pip install curl_cffi


def get_code_k_line(self, stockcode, freq):
    """
    东方财富 K 线自动获取（无需手动 Cookie）
    :param stockcode: '000001.SZ' 或 '600000.SH'
    :param freq: '1min','5min','15min','30min','60min','D'
    """
    # ---------- 1. 转换代码和市场 ----------
    codearr = stockcode.split('.')
    market = codearr[1].lower()
    if market == 'sz':
        secid_prefix = '0'
    elif market == 'sh':
        secid_prefix = '1'
    else:
        secid_prefix = '2'
    secid = f"{secid_prefix}.{codearr[0]}"

    # ---------- 2. 周期映射 ----------
    freq_map = {
        '1min': 1, '5min': 5, '15min': 15,
        '30min': 30, '60min': 60, 'D': 101
    }
    klt = freq_map.get(freq, 1)

    # ---------- 3. K 线接口 URL ----------
    url = (
        "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        f"?secid={secid}"
        f"&klt={klt}"
        "&fqt=1&lmt=250&end=20500000&iscca=1"
        "&fields1=f1,f2,f3,f4,f5,f6,f7,f8"
        "&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64"
        "&ut=f057cbcbce2a86e2866ab8877db1d059&forcect=1"
    )

    # ---------- 4. 请求头（模仿最新 Chrome）----------
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Referer": "https://quote.eastmoney.com/",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
    }

    # ---------- 5. 创建 curl_cffi Session（自动处理 Cookie）----------
    session = cffi_requests.Session()
    try:
        # 第一步：访问东方财富首页，让服务器种下 Cookie
        # impersonate="chrome124" 可以完美模拟最新 Chrome 指纹
        home_resp = session.get(
            "https://quote.eastmoney.com/",
            headers=headers,
            timeout=10,
            impersonate="chrome124"
        )
        print(f"首页状态: {home_resp.status_code}")

        # 第二步：用同一个 session 获取 K 线数据（会自动携带刚拿到的 Cookie）
        kline_resp = session.get(
            url,
            headers=headers,
            timeout=10,
            impersonate="chrome124"
        )
        print(f"K线状态: {kline_resp.status_code}")
        kline_resp.raise_for_status()

    except Exception as e:
        print(f"请求失败: {e}")
        return pd.DataFrame()

    # ---------- 6. 解析 JSON ----------
    try:
        data = json.loads(kline_resp.text)
    except json.JSONDecodeError as e:
        print(f"JSON 解析失败: {e}")
        print(f"返回内容前300字符: {kline_resp.text[:300]}")
        return pd.DataFrame()

    if data.get('data') is None or data['data'].get('klines') is None:
        print("接口无 K 线数据，可能参数错误")
        return pd.DataFrame()

    klines = data['data']['klines']
    print(f"获取到 {len(klines)} 条原始 K 线")

    # ---------- 7. 过滤当日数据 ----------
    current_date = self.tsds.getCurrentDate()  # 你的交易日方法，如 "2026-06-04"
    records = []
    for kl in klines:
        parts = kl.split(',')
        trade_time = parts[0]
        if current_date in trade_time:
            records.append({
                'trade_time': trade_time + ':00',
                'open': float(parts[1]),
                'close': float(parts[2]),
                'high': float(parts[3]),
                'low': float(parts[4]),
                'vol': float(parts[5]),
                'amount': float(parts[6])
            })

    # ---------- 8. 输出 DataFrame ----------
    df_today = pd.DataFrame(records)
    if not df_today.empty:
        df_today['datetime'] = df_today.index
        print(df_today.head())
    else:
        print("当日无数据")
    return df_today

get_code_k_line('')