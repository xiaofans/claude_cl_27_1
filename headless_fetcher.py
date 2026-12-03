"""
稳定的 A 股分钟 K 线取数工具。

兼容原来的调用方式：

    fetcher = HeadlessFetcher(headless=True)
    text = fetcher.fetch(eastmoney_url)
    fetcher.close()

当前 push2his.eastmoney.com 可能直接返回 502 / ERR_EMPTY_RESPONSE。
当传入东财分钟 K 线 URL 时，本类会自动改走腾讯 mkline 接口，
并把结果转换为东财 data.klines 兼容结构，因此上层 JSON 解析代码
通常不需要修改。

只使用 Python 标准库，不需要额外安装 requests 或 Playwright。
"""

from __future__ import annotations

import json
import random
import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, build_opener


class FetchError(RuntimeError):
    """取数或数据校验失败。"""


@dataclass(frozen=True)
class EastmoneyKlineRequest:
    market: int
    code: str
    klt: int
    limit: int
    fqt: int

    @property
    def tencent_symbol(self) -> str:
        if self.market == 1:
            return f"sh{self.code}"

        # 东财 market=0 同时覆盖深市和部分北交所代码。
        if self.code.startswith(("4", "8", "92")):
            return f"bj{self.code}"

        return f"sz{self.code}"

    @property
    def tencent_period(self) -> str:
        return f"m{self.klt}"


class HeadlessFetcher:
    """
    进程内单例取数器。

    名称保留 HeadlessFetcher，是为了兼容原项目；东财分钟线降级到腾讯时
    不再需要启动浏览器。

    支持的腾讯分钟周期：1、5、15、30、60 分钟。
    腾讯 mkline 单次最多返回 320 根。
    """

    _instance = None
    _instance_lock = threading.Lock()

    TENCENT_KLINE_URL = (
        "https://ifzq.gtimg.cn/appstock/app/kline/mkline"
    )

    SUPPORTED_MINUTE_PERIODS = {1, 5, 15, 30, 60}
    MAX_TENCENT_LIMIT = 320

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._inited = False

        return cls._instance

    def __init__(
        self,
        headless: bool = True,
        warmup_url: str = "https://www.eastmoney.com/",
        request_timeout: int = 20,
    ):
        # headless、warmup_url 参数保留，兼容原来的实例化代码。
        del headless, warmup_url

        if self._inited:
            return

        self._request_timeout = request_timeout
        self._request_lock = threading.RLock()
        self._opener = None
        self._closed = False
        self._inited = True

    def _ensure_opener(self):
        if self._opener is None or self._closed:
            # build_opener 会自动遵循系统的 HTTP_PROXY/HTTPS_PROXY 设置。
            self._opener = build_opener()
            self._closed = False

        return self._opener

    @staticmethod
    def _default_headers(referer: str) -> Dict[str, str]:
        return {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/148.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json,text/plain,*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": referer,
            "Connection": "close",
        }

    def _http_get_text(
        self,
        url: str,
        *,
        params: Optional[Dict[str, str]] = None,
        referer: str,
    ) -> str:
        if params:
            separator = "&" if "?" in url else "?"
            url = f"{url}{separator}{urlencode(params)}"

        request = Request(
            url,
            headers=self._default_headers(referer),
            method="GET",
        )

        opener = self._ensure_opener()

        try:
            with opener.open(
                request,
                timeout=self._request_timeout,
            ) as response:
                status = getattr(response, "status", 200)
                body = response.read()
                content_type = response.headers.get_content_charset()
                encoding = content_type or "utf-8"
                text = body.decode(encoding, errors="replace")

                if status < 200 or status >= 300:
                    raise FetchError(
                        f"HTTP {status}：{' '.join(text[:200].split())}"
                    )

                return text

        except HTTPError as exc:
            try:
                body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                body = ""

            raise FetchError(
                f"HTTP {exc.code}：{' '.join(body[:200].split())}"
            ) from exc

        except URLError as exc:
            raise FetchError(f"网络错误：{exc.reason!r}") from exc

    @staticmethod
    def _parse_int(
        query: Dict[str, List[str]],
        key: str,
        default: int,
    ) -> int:
        value = query.get(key, [str(default)])[0]

        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    @classmethod
    def _parse_eastmoney_kline_url(
        cls,
        url: str,
    ) -> Optional[EastmoneyKlineRequest]:
        """
        识别东财分钟 K 线 URL。

        不能转换的 URL 返回 None，随后按普通 HTTP 地址处理。
        """
        parsed = urlparse(url)

        if parsed.hostname != "push2his.eastmoney.com":
            return None

        if not parsed.path.endswith("/api/qt/stock/kline/get"):
            return None

        query = parse_qs(parsed.query)
        secid = query.get("secid", [""])[0]
        match = re.fullmatch(r"([01])\.(\d{6})", secid)

        if match is None:
            return None

        market = int(match.group(1))
        code = match.group(2)
        klt = cls._parse_int(query, "klt", 1)

        if klt not in cls.SUPPORTED_MINUTE_PERIODS:
            return None

        requested_limit = cls._parse_int(query, "lmt", 250)
        limit = max(1, min(requested_limit, cls.MAX_TENCENT_LIMIT))
        fqt = cls._parse_int(query, "fqt", 0)

        return EastmoneyKlineRequest(
            market=market,
            code=code,
            klt=klt,
            limit=limit,
            fqt=fqt,
        )

    @staticmethod
    def _safe_float(value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _format_number(value: float, digits: int = 2) -> str:
        return f"{value:.{digits}f}"

    @staticmethod
    def _format_tencent_time(value: Any) -> str:
        raw = str(value)

        if not re.fullmatch(r"\d{12}", raw):
            raise FetchError(f"腾讯K线时间格式异常：{raw!r}")

        return (
            f"{raw[0:4]}-{raw[4:6]}-{raw[6:8]} "
            f"{raw[8:10]}:{raw[10:12]}"
        )

    @classmethod
    def _validate_tencent_payload(
        cls,
        payload: Dict[str, Any],
        request: EastmoneyKlineRequest,
    ) -> Dict[str, Any]:
        if payload.get("code") != 0:
            raise FetchError(
                "腾讯接口返回失败："
                f"code={payload.get('code')}, msg={payload.get('msg')}"
            )

        symbol = request.tencent_symbol
        stock_data = payload.get("data", {}).get(symbol)

        if not isinstance(stock_data, dict):
            raise FetchError(f"腾讯响应中不存在股票：{symbol}")

        rows = stock_data.get(request.tencent_period)

        if not isinstance(rows, list) or not rows:
            raise FetchError(
                f"腾讯响应中不存在 {request.tencent_period} K线：{symbol}"
            )

        quote = stock_data.get("qt", {}).get(symbol)

        if not isinstance(quote, list) or len(quote) < 6:
            raise FetchError(f"腾讯响应缺少股票信息：{symbol}")

        returned_code = str(quote[2])

        if returned_code != request.code:
            raise FetchError(
                f"股票代码校验失败：请求={request.code}，"
                f"返回={returned_code}"
            )

        last_time = ""

        for index, row in enumerate(rows):
            if not isinstance(row, list) or len(row) < 6:
                raise FetchError(
                    f"第{index + 1}根腾讯K线字段不足：{row!r}"
                )

            raw_time = str(row[0])

            if not re.fullmatch(r"\d{12}", raw_time):
                raise FetchError(
                    f"第{index + 1}根腾讯K线时间异常：{raw_time!r}"
                )

            if last_time and raw_time <= last_time:
                raise FetchError(
                    f"腾讯K线时间未严格递增：{last_time} -> {raw_time}"
                )

            open_price = cls._safe_float(row[1])
            close_price = cls._safe_float(row[2])
            high_price = cls._safe_float(row[3])
            low_price = cls._safe_float(row[4])

            if min(open_price, close_price, high_price, low_price) <= 0:
                raise FetchError(
                    f"第{index + 1}根腾讯K线价格异常：{row!r}"
                )

            if high_price < max(open_price, close_price, low_price):
                raise FetchError(
                    f"第{index + 1}根腾讯K线最高价异常：{row!r}"
                )

            if low_price > min(open_price, close_price, high_price):
                raise FetchError(
                    f"第{index + 1}根腾讯K线最低价异常：{row!r}"
                )

            last_time = raw_time

        return stock_data

    @classmethod
    def _convert_tencent_to_eastmoney(
        cls,
        payload: Dict[str, Any],
        request: EastmoneyKlineRequest,
    ) -> Dict[str, Any]:
        """
        把腾讯 mkline 转换成东财 data.klines 兼容结构。

        klines 每行字段：
            时间,开盘,收盘,最高,最低,成交量,成交额,
            振幅,涨跌幅,涨跌额,换手率

        腾讯未直接提供每根 K 线的成交额，成交额使用：
            OHLC 平均价 × 成交量(手) × 100
        进行估算。MACD 等基于价格的计算不受影响。
        """
        stock_data = cls._validate_tencent_payload(payload, request)
        symbol = request.tencent_symbol
        rows = stock_data[request.tencent_period]
        quote = stock_data["qt"][symbol]

        name = str(quote[1])
        previous_day_close = cls._safe_float(quote[4])
        previous_close: Optional[float] = None
        klines: List[str] = []

        for row in rows:
            time_text = cls._format_tencent_time(row[0])
            open_price = cls._safe_float(row[1])
            close_price = cls._safe_float(row[2])
            high_price = cls._safe_float(row[3])
            low_price = cls._safe_float(row[4])
            volume = cls._safe_float(row[5])

            # 腾讯第8项是换手率基点，转换为百分比。
            turnover_basis_points = (
                cls._safe_float(row[7]) if len(row) > 7 else 0.0
            )
            turnover_percent = turnover_basis_points / 100.0

            average_price = (
                open_price + close_price + high_price + low_price
            ) / 4.0
            estimated_amount = average_price * volume * 100.0

            base_price = previous_close or open_price

            if base_price > 0:
                amplitude = (high_price - low_price) / base_price * 100.0
                change = close_price - base_price
                change_percent = change / base_price * 100.0
            else:
                amplitude = 0.0
                change = 0.0
                change_percent = 0.0

            kline = ",".join(
                [
                    time_text,
                    cls._format_number(open_price),
                    cls._format_number(close_price),
                    cls._format_number(high_price),
                    cls._format_number(low_price),
                    cls._format_number(volume, 0),
                    cls._format_number(estimated_amount),
                    cls._format_number(amplitude),
                    cls._format_number(change_percent),
                    cls._format_number(change),
                    cls._format_number(turnover_percent, 4),
                ]
            )

            klines.append(kline)
            previous_close = close_price

        return {
            "rc": 0,
            "rt": 4,
            "svr": 0,
            "lt": 1,
            "full": 1,
            "dlmkts": "",
            "data": {
                "code": request.code,
                "market": request.market,
                "name": name,
                "decimal": 2,
                "dktotal": len(klines),
                "preKPrice": previous_day_close,
                "prePrice": previous_day_close,
                "qtMiscType": 0,
                "version": 2,
                "klines": klines,
                # 额外元数据不会影响原有 data.klines 解析。
                "fallbackSource": "tencent_mkline",
                "fallbackSymbol": symbol,
                "fallbackPeriod": request.tencent_period,
                "fallbackFqtRequested": request.fqt,
                "amountEstimated": True,
                "timeSemantics": "tencent_native",
            },
        }

    def _request_tencent_payload(
        self,
        request: EastmoneyKlineRequest,
    ) -> Dict[str, Any]:
        text = self._http_get_text(
            self.TENCENT_KLINE_URL,
            params={
                "param": (
                    f"{request.tencent_symbol},"
                    f"{request.tencent_period},,{request.limit}"
                )
            },
            referer="https://gu.qq.com/",
        )

        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            preview = " ".join(text[:200].split())
            raise FetchError(
                f"腾讯接口没有返回JSON：{preview}"
            ) from exc

        if not isinstance(payload, dict):
            raise FetchError(
                f"腾讯接口JSON类型异常：{type(payload).__name__}"
            )

        return payload

    def _fetch_eastmoney_kline_via_tencent(
        self,
        request: EastmoneyKlineRequest,
        retry: int,
    ) -> Optional[str]:
        last_error: Optional[BaseException] = None

        for attempt in range(retry + 1):
            try:
                payload = self._request_tencent_payload(request)
                result = self._convert_tencent_to_eastmoney(
                    payload,
                    request,
                )

                data = result["data"]
                print(
                    "[HeadlessFetcher] 腾讯分钟K线取数成功："
                    f"{data['name']}({data['code']})，"
                    f"周期={request.klt}分钟，"
                    f"数量={len(data['klines'])}"
                )

                return json.dumps(
                    result,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )

            except Exception as exc:
                last_error = exc

                if attempt >= retry:
                    break

                delay = min(
                    10.0,
                    1.0 * (2 ** attempt),
                ) + random.uniform(0.2, 0.8)

                print(
                    f"[HeadlessFetcher] 腾讯线路第{attempt + 1}次失败："
                    f"{exc!r}；{delay:.1f}秒后重试..."
                )

                time.sleep(delay)

        print(
            "[HeadlessFetcher] 腾讯分钟K线最终失败：",
            repr(last_error),
        )
        return None

    def _fetch_normal_url(
        self,
        url: str,
        retry: int,
    ) -> Optional[str]:
        """
        非东财分钟 K 线 URL 使用普通 HTTP 请求。
        """
        last_error: Optional[BaseException] = None

        for attempt in range(retry + 1):
            try:
                text = self._http_get_text(
                    url,
                    referer="https://www.eastmoney.com/",
                )

                if not text.strip():
                    raise FetchError("HTTP响应内容为空")

                return text

            except Exception as exc:
                last_error = exc

                if attempt >= retry:
                    break

                delay = min(
                    10.0,
                    1.0 * (2 ** attempt),
                ) + random.uniform(0.2, 0.8)

                print(
                    f"[HeadlessFetcher] 第{attempt + 1}次失败："
                    f"{exc!r}；{delay:.1f}秒后重试..."
                )
                time.sleep(delay)

        print("[HeadlessFetcher] 最终失败：", repr(last_error))
        return None

    def fetch(self, url: str, retry: int = 2) -> Optional[str]:
        """
        请求 URL 并返回文本，失败返回 None。

        对 push2his 东财分钟 K 线 URL 自动使用腾讯兼容降级；
        其他 URL 使用普通 HTTP GET。
        """
        if retry < 0:
            raise ValueError("retry不能小于0")

        with self._request_lock:
            eastmoney_request = self._parse_eastmoney_kline_url(url)

            if eastmoney_request is not None:
                return self._fetch_eastmoney_kline_via_tencent(
                    eastmoney_request,
                    retry,
                )

            return self._fetch_normal_url(url, retry)

    def close(self):
        """释放 HTTP 会话。"""
        with self._request_lock:
            self._opener = None
            self._closed = True


if __name__ == "__main__":
    test_url = (
        "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        "?secid=0.002979"
        "&klt=1"
        "&fqt=1"
        "&lmt=250"
        "&end=20500000"
        "&iscca=1"
        "&fields1=f1,f2,f3,f4,f5,f6,f7,f8"
        "&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64"
        "&ut=f057cbcbce2a86e2866ab8877db1d059"
        "&forcect=1"
    )

    fetcher = HeadlessFetcher(request_timeout=20)

    try:
        text = fetcher.fetch(test_url, retry=2)

        if text is None:
            raise SystemExit("取数失败：002979.SZ")

        result = json.loads(text)
        data = result["data"]
        klines = data["klines"]

        print("[测试] 数据源：", data["fallbackSource"])
        print("[测试] 股票：", data["name"], data["code"])
        print("[测试] K线数量：", len(klines))
        print("[测试] 第一根：", klines[0])
        print("[测试] 最后一根：", klines[-1])

        assert result["rc"] == 0
        assert data["code"] == "002979"
        assert data["name"] == "雷赛智能"
        assert len(klines) == 250

        print("[测试] 全部校验通过")

    finally:
        fetcher.close()
