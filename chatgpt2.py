import pandas as pd
import numpy as np
from ts_data_source import TSDataSource
from pyecharts import options as opts
from pyecharts.charts import Kline, Line, Scatter
from pyecharts.commons.utils import JsCode

class Chan():
    def __init__(self, df):
        self.df = df
        self.fractal_up, self.fractal_down = self.find_fractal()
        self.bi = self.find_bi()
        self.segments = self.find_segments()
        self.pivot = self.find_pivot()
        self._analyze()

    def _analyze(self):
        # 查找笔
        self.bi = self._find_bi(self.df, self.bi_threshold)
        # 查找线段
        self.segments = self._find_segments(self.bi, self.segments_threshold)
        # 查找中枢
        self.pivot = self._find_pivot(self.segments, self.pivot_threshold)

        self.buy_signal = []
        self.sell_signal = []

        # 判断买卖点
        for i in range(1, len(self.segments) - 1):
            segment1 = self.segments.iloc[i - 1]
            segment2 = self.segments.iloc[i]
            segment3 = self.segments.iloc[i + 1]

            if segment1.trend == "down" and segment2.trend == "up" and segment3.trend == "down" and segment2.high > segment1.high and segment2.high > segment3.high:
                # 买一
                self.buy_signal.append((segment2.end, segment2.high, "买一"))
            elif segment1.trend == "up" and segment2.trend == "down" and segment3.trend == "up" and segment2.low < segment1.low and segment2.low < segment3.low:
                # 卖一
                self.sell_signal.append((segment2.end, segment2.low, "卖一"))
            elif segment1.trend == "down" and segment2.trend == "up" and segment3.trend == "up" and segment2.high > segment1.high:
                # 买二
                self.buy_signal.append((segment2.end, segment2.high, "买二"))
            elif segment1.trend == "up" and segment2.trend == "down" and segment3.trend == "down" and segment2.low < segment1.low:
                # 卖二
                self.sell_signal.append((segment2.end, segment2.low, "卖二"))
            elif segment1.trend == "up" and segment2.trend == "up" and segment3.trend == "down" and segment2.high > segment1.high and segment2.low > segment3.low:
                # 买三
                self.buy_signal.append((segment2.end, segment2.high, "买三"))
            elif segment1.trend == "down" and segment2.trend == "down" and segment3.trend == "up" and segment2.low < segment1.low and segment2.high < segment3.high:
                # 卖三
                self.sell_signal.append((segment2.end, segment2.low, "卖三"))

    def find_fractal(self):
        fractal_up = []
        fractal_down = []

        for i in range(1, len(self.df) - 1):
            if self.df['low'][i - 1] > self.df['low'][i] < self.df['low'][i + 1]:
                fractal_down.append(i)
            if self.df['high'][i - 1] < self.df['high'][i] > self.df['high'][i + 1]:
                fractal_up.append(i)

        return fractal_up, fractal_down

    def find_bi(self):
        bi = []
        i = 0

        while i < len(self.fractal_up) and i < len(self.fractal_down):
            if self.fractal_up[i] < self.fractal_down[i]:
                bi.append(('up', self.fractal_up[i]))
                next_down = [j for j in self.fractal_down if j > self.fractal_up[i]]
                if not next_down:
                    break
                next_down = next_down[0]

                next_up = [j for j in self.fractal_up if j > next_down]
                if not next_up:
                    break
                next_up = next_up[0]

                if self.df['high'][self.fractal_up[i]] < self.df['high'][next_up]:
                    i = self.fractal_up.index(next_up)
                else:
                    i += 1
            else:
                bi.append(('down', self.fractal_down[i]))
                next_up = [j for j in self.fractal_up if j > self.fractal_down[i]]
                if not next_up:
                    break
                next_up = next_up[0]

                next_down = [j for j in self.fractal_down if j > next_up]
                if not next_down:
                    break
                next_down = next_down[0]

                if self.df['low'][self.fractal_down[i]] > self.df['low'][next_down]:
                    i = self.fractal_down.index(next_down)
                else:
                    i += 1

        return bi

    def find_segments(self):
        segments = []
        for i in range(len(self.bi) - 1):
            start = self.bi[i][1]
            end = self.bi[i + 1][1]
            if self.bi[i][0] == 'up':
                min_index = self.df['low'][start:end].idxmin()
                segments.append(('up', min_index))
            else:
                max_index = self.df['high'][start:end].idxmax()
                segments.append(('down', max_index))

        return segments

    def find_pivot(self):
        pivot = []
        for i in range(len(self.segments) - 1):
            start = self.segments[i][1]
            end = self.segments[i + 1][1]
            if self.segments[i][0] == 'up':
                max_index = self.df['high'][start:end].idxmax()
                pivot.append(('up', max_index))
            else:
                min_index = self.df['low'][start:end].idxmin()
                pivot.append(('down', min_index))

        return pivot

    def find_backlash(self):
        backlash = []
        for i in range(1, len(self.pivot) - 1):
            current_pivot = self.pivot[i]
            previous_pivot = self.pivot[i - 1]
            next_pivot = self.pivot[i + 1]
            if current_pivot[0] == 'down' and previous_pivot[0] == 'up' and next_pivot[0] == 'up':
                if self.df['low'][current_pivot[1]] > self.df['low'][previous_pivot[1]]:
                    backlash.append(('down', current_pivot[1]))
            elif current_pivot[0] == 'up' and previous_pivot[0] == 'down' and next_pivot[0] == 'down':
                if self.df['high'][current_pivot[1]] < self.df['high'][previous_pivot[1]]:
                    backlash.append(('up', current_pivot[1]))
                return backlash

    def find_trade_points(self):
        trade_points = []
        for i in range(1, len(self.backlash)):
            current_backlash = self.backlash[i]
            previous_backlash = self.backlash[i - 1]
            if current_backlash[0] == 'up':
                trade_points.append(('buy1', current_backlash[1]))
            elif current_backlash[0] == 'down':
                trade_points.append(('sell1', current_backlash[1]))
            if previous_backlash[0] == 'down' and current_backlash[0] == 'up':
                trade_points.append(('buy2', current_backlash[1]))
            elif previous_backlash[0] == 'up' and current_backlash[0] == 'down':
                trade_points.append(('sell2', current_backlash[1]))
        return trade_points

    def find_third_class_trade_points(self):
        third_class_trade_points = []
        for i in range(1, len(self.backlash) - 1):
            current_backlash = self.backlash[i]
            previous_backlash = self.backlash[i - 1]
            next_backlash = self.backlash[i + 1]

            if current_backlash[0] == 'down' and previous_backlash[0] == 'up' and next_backlash[0] == 'up':
                if self.df['low'][current_backlash[1]] > self.df['low'][previous_backlash[1]] and \
                        self.df['low'][next_backlash[1]] < self.df['low'][current_backlash[1]]:
                    third_class_trade_points.append(('buy3', current_backlash[1]))
            elif current_backlash[0] == 'up' and previous_backlash[0] == 'down' and next_backlash[0] == 'down':
                if self.df['high'][current_backlash[1]] < self.df['high'][previous_backlash[1]] and \
                        self.df['high'][next_backlash[1]] > self.df['high'][current_backlash[1]]:
                    third_class_trade_points.append(('sell3', current_backlash[1]))

        return third_class_trade_points

    def plot(self, width: str = "1600px", height: str = "800px"):
        name_to_symbol = {
            "买一": "circle",
            "卖一": "circle",
            "买二": "triangle",
            "卖二": "triangle",
            "买三": "rect",
            "卖三": "rect",
        }
        name_to_color = {
            "买一": "green",
            "卖一": "red",
            "买二": "green",
            "卖二": "red",
            "买三": "green",
            "卖三": "red",
        }

        kline_data = self.df[['open', 'close', 'low', 'high']].values.tolist()
        xaxis_data = self.df.index.tolist()

        def _line_data(series):
            data = [None] * len(series)
            for idx, value in series.items():
                data[idx] = value
            return data

        scatter_data = {
            "买一": [(x, y) for x, y, mark in self.buy_signal if mark == "买一"],
            "卖一": [(x, y) for x, y, mark in self.sell_signal if mark == "卖一"],
            "买二": [(x, y) for x, y, mark in self.buy_signal if mark == "买二"],
            "卖二": [(x, y) for x, y, mark in self.sell_signal if mark == "卖二"],
            "买三": [(x, y) for x, y, mark in self.buy_signal if mark == "买三"],
            "卖三": [(x, y) for x, y, mark in self.sell_signal if mark == "卖三"],
        }
        kline_chart = (
            Kline()
            .add_xaxis(xaxis_data)
            .add_yaxis("KLine", kline_data)
            .set_global_opts(
                xaxis_opts=opts.AxisOpts(is_scale=True, type_="category"),
                yaxis_opts=opts.AxisOpts(is_scale=True),
                datazoom_opts=[opts.DataZoomOpts(range_start=0, range_end=100)],
                title_opts=opts.TitleOpts(title="缠论走势分析"),
            )
        )

        # 连接笔和线段的直线
        line_chart = (
            Line()
            .add_xaxis(xaxis_data)
            .add_yaxis("笔", _line_data(self.bi), is_connect_nones=True, linestyle_opts=opts.LineStyleOpts(width=2))
            .add_yaxis("线段", _line_data(self.segments), is_connect_nones=True,
                       linestyle_opts=opts.LineStyleOpts(width=2))
            .set_series_opts(label_opts=opts.LabelOpts(is_show=False))
        )

        # 用矩形显示中枢
        rect_chart = (
            Kline()
            .add_xaxis(xaxis_data)
            .set_global_opts(
                xaxis_opts=opts.AxisOpts(is_scale=True, type_="category", split_number=20),
                yaxis_opts=opts.AxisOpts(is_scale=True),
            )
        )

        for i in range(len(self.pivot) - 1):
            x_start, x_end = self.pivot[i][1], self.pivot[i + 1][1]
            y_min = min(self.df['low'][x_start:x_end].min(), self.df['low'][x_start:x_end].min())
            y_max = max(self.df['high'][x_start:x_end].max(), self.df['high'][x_start:x_end].max())
            rect_chart.add_markarea(
                x_index=[x_start, x_end],
                y_index=[y_min, y_max],
                itemstyle_opts=opts.ItemStyleOpts(color="rgba(128, 128, 128, 0.1)"),
            )

        scatter_chart = Scatter().add_xaxis(xaxis_data)
        for name, data in scatter_data.items():
            if data:
                scatter_chart.add_yaxis(
                    name,
                    data,
                    symbol=name_to_symbol[name],
                    itemstyle_opts=opts.ItemStyleOpts(color=name_to_color[name]),
                )

        chart = kline_chart.overlap(line_chart).overlap(rect_chart).overlap(scatter_chart)
        chart.width = width
        chart.height = height
        return chart

def main():
    # 假设我们已经有了一个 DataFrame，包含股票的历史价格数据，数据包括 'high' 和 'low' 列
    # df = ...

    tsds = TSDataSource()
    # 下载数据
    df = tsds.getStockInfoFreq('600436.SH', '20200101', '20221231', '30min')
    print(df)
    chan = Chan(df)
    chan.backlash = chan.find_backlash()
    chan.trade_points = chan.find_trade_points()
    chan.third_class_trade_points = chan.find_third_class_trade_points()

    print("笔：", chan.bi)
    print("线段：", chan.segments)
    print("中枢：", chan.pivot)
    print("背驰：", chan.backlash)
    print("第一、二类买卖点：", chan.trade_points)
    print("第三类买卖点：", chan.third_class_trade_points)

    chart = chan.plot()
    chart.render("缠论走势分析.html")

if __name__ == "__main__":
    main()