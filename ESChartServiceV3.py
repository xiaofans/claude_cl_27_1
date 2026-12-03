# -*- coding: utf-8 -*-
"""
chan_v3 的K线图服务（仿 ESChartService4）：取数 → chan_v3.analyze → pyecharts 图。

图上画什么：
    · K线、MA5、成交量、MACD（同 server4）
    · 各级别走势类型：颜色沿用 server4 各层线段（1min 深红、5min 蓝、30min 黄、D 绿）；
      实线 = confirmed（其后两段已结束），虚线 = ended / open（还可能变）
    · 笔、线段：默认隐藏，点图例打开；目标级别是最低一级（由线段构成）时，线段默认显示
    · 中枢：目标级别的全部中枢（蓝框 ZG/ZD、灰框 GG/DD），以及它最后一段走势类型里的次级别中枢、
      次级别最后一段里的次次级别中枢（同 server4 target=30min 的画法）；延伸到 9 段以上的中枢标“9段+”
      （原文 33 课：已构成高一级别的中枢）
    · 第三类买卖点：目标级别中枢的三买 / 三卖；回试那段还没走完的标“三买?”“三卖?”
级别：线段构成K线本周期的级别（1 分钟图上线段 → 1min 中枢），往上依次 5min、30min、D……（原文 63、64 课）。
"""
import datetime
import json
import os
import sys

import pandas as pd
import simplejson
from pyecharts import options as opts
from pyecharts.charts import Bar, Grid, Kline, Line
from pyecharts.charts.base import default as json_default
from pyecharts.commons import utils as pe_utils
from pyecharts.commons.utils import JsCode

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chan_v3 as cv                                       # noqa: E402

LEVEL_COLORS = ['#880015', '#3F48CC', '#FFF200', '#085820', '#8E44AD', '#000000']   # 第 0~5 级，前四个同 server4
LEVEL_WIDTHS = [1, 2, 3, 3, 3, 3]
PIVOT_COLORS = [('#3396ff99', '#9292D050'), ('#80790099', '#92B9D060'), ('#c8b6ffaa', '#92bbd060')]  # 目标级别 / 次级别 / 次次级别
# （色相同 server4，加了透明度，框里的K线看得见）
FREQ_ALIAS = {'15min': '5min', '60min': '30min'}           # 不在 chan_v3.LEVEL_NAMES 里的周期，按相近的叫法给级别命名
STATE_CN = {'confirmed': '已确认', 'ended': '已结束', 'open': '进行中'}


class CompactGrid(Grid):
    """pyecharts 默认输出带缩进的 JSON，几万根K线时页面有几十 MB。这里改成紧凑 JSON，
    折线系列也只留 y 值（类目轴按序号对齐），页面小一个数量级，其余与 Grid 相同。"""
    def dump_options(self):
        options = self.get_options()
        for s in options.get('series', []):
            data = s.get('data')
            if s.get('type') == 'line' and data and isinstance(data[0], (list, tuple)):
                s['data'] = [p[1] if len(p) > 1 else None for p in data]
        return pe_utils.replace_placeholder(
            simplejson.dumps(options, default=json_default, ignore_nan=True, separators=(',', ':')))


class ESChartServiceV3:
    def __init__(self, code, date, freq='1min', current='0', current_count='-1', target=None,
                 bi='old', src='ts'):
        self.code, self.freq = code, freq
        self.date = date or ('' if src == 'local' else datetime.date.today().strftime('%Y%m%d'))
        self.current, self.current_count, self.src = current, current_count, src
        self.df = self.load_bars()
        if not self.date:                                      # 本地数据没给日期：画到数据最后一天
            self.date = self.df['trade_time'].iloc[-1][:10].replace('-', '')
        self.res = cv.analyze(self.df, freq=freq if freq in cv.LEVEL_NAMES else FREQ_ALIAS.get(freq, '1min'), bi=bi)
        names = [lv.name for lv in self.res.levels]
        self.asked = target
        if target not in names:                                # 没指定或数据不够：默认 30min，没有就取最高级别
            target = '30min' if '30min' in names else (names[-1] if names else None)
        self.target = target
        self.data = self.split_data(self.df)

    # ------------------------------------------------------------------ 取数
    def load_bars(self):
        if self.src == 'local':                                # 离线：clfree/cl_testdata 下的 1 分钟数据
            df = pd.read_csv(os.path.join(HERE, 'cl_testdata', self.code + '.csv.gz'))
            df['trade_time'] = df['trade_time'].astype(str)
            if self.date:
                end = '%s-%s-%s 23:59:59' % (self.date[:4], self.date[4:6], self.date[6:8])
                df = df[df['trade_time'] <= end]
            if self.freq != '1min':                           # 其它周期由 1 分钟合成
                sys.path.insert(0, os.path.join(HERE, 'cl_verify'))
                from resample_lv import resample
                df = resample(df, self.freq)
        else:                                                  # 与 ESChartService4 相同：tushare 历史 + （current=1 时）当天实时
            from ts_data_source import TSDataSource
            tsds = TSDataSource()
            df = tsds.getStockInfoFreq(self.code, tsds.getStartByEdate2(self.date, 250 * 2 * 2), self.date,
                                       self.freq, page=12)
            if self.current == '1':
                try:
                    from ESHangYe import ESHangYe
                    today = ESHangYe().get_code_k_line(self.code, self.freq)
                    if self.current_count != '-1':
                        today = today.head(int(self.current_count))
                    df = pd.concat([df, today], ignore_index=True)
                except Exception as e:
                    print(e)
        if df is None or len(df) == 0:
            raise ValueError('没有取到 %s %s 的K线数据' % (self.code, self.freq))
        if 'vol' not in df:
            df['vol'] = 0
        df = df[['trade_time', 'open', 'close', 'low', 'high', 'vol']].copy()
        df['trade_time'] = df['trade_time'].astype(str)
        df = df.dropna(subset=['open', 'close', 'low', 'high'])
        return df.drop_duplicates('trade_time', keep='last').reset_index(drop=True)

    def split_data(self, df):
        close = df['close'].astype(float)
        dif = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
        dea = dif.ewm(span=9, adjust=False).mean()
        ma5 = close.rolling(5).mean().round(2)
        return {
            'times': df['trade_time'].tolist(),
            'datas': df[['open', 'close', 'low', 'high']].astype(float).round(3).values.tolist(),
            'vols': df['vol'].fillna(0).astype(float).round(0).astype(int).tolist(),
            'up': (df['close'] >= df['open']).astype(int).tolist(),
            'macds': (dif - dea).round(4).tolist(),
            'difs': dif.round(4).tolist(),
            'deas': dea.round(4).tolist(),
            'ma5': [None if pd.isna(x) else x for x in ma5.tolist()],
        }

    # ------------------------------------------------------------------ 结构 → 图元
    def level_index(self, name):
        return [lv.name for lv in self.res.levels].index(name)

    @staticmethod
    def segment_items(points, dashed_last=0):
        """一串转折点 → markLine 数据；最后 dashed_last 段画虚线。"""
        items = []
        for k, (a, b) in enumerate(zip(points, points[1:])):
            start = {'xAxis': a.time, 'yAxis': a.price, 'name': '%s→%s' % (a.price, b.price)}
            if k >= len(points) - 1 - dashed_last:
                start['lineStyle'] = {'type': 'dashed'}
            items.append([start, {'xAxis': b.time, 'yAxis': b.price}])
        return items

    @staticmethod
    def trend_items(lv, with_kind=False):
        items = []
        for t in lv.trends:
            a, b = t.move.start, t.move.end
            name = '%s→%s' % (a.price, b.price)
            if with_kind:
                name = '%s %s' % (t.kind, name)
            start = {'xAxis': a.time, 'yAxis': a.price, 'name': name}
            if t.grouped:                                    # 极值前只有一段、按 f+g+h 取三段（或五段）的走势类型
                start['lineStyle'] = {'type': 'dotted', 'opacity': 0.8}
            elif t.state != 'confirmed':
                start['lineStyle'] = {'type': 'dashed'}
            items.append([start, {'xAxis': b.time, 'yAxis': b.price}])
        if lv.tail is not None:                               # 进行中那段之后，价格已越过它的起点
            a, b = lv.trends[-1].move.end, lv.tail
            items.append([{'xAxis': a.time, 'yAxis': a.price, 'name': '越过起点 %s→%s' % (a.price, b.price),
                           'lineStyle': {'type': 'dotted', 'opacity': 0.4}}, {'xAxis': b.time, 'yAxis': b.price}])
        return items

    def shown_pivots(self):
        """目标级别的全部中枢 + 它最后一段走势类型里的次级别中枢 + 再往下一级。返回 [(级别名, 中枢, 颜色序号)]。"""
        if self.target is None:
            return []
        t = self.level_index(self.target)
        out = [(self.target, p, 0) for p in self.res.levels[t].pivots]
        since = self.res.levels[t].trends[-1].move.start.time
        for depth in (1, 2):
            if t - depth < 0:
                break
            lv = self.res.levels[t - depth]
            out += [(lv.name, p, depth) for p in lv.pivots if p.start.time >= since]
            since = lv.trends[-1].move.start.time
        return out

    def pivot_areas(self):
        areas = []
        for name, p, depth in self.shown_pivots():
            core, wave = PIVOT_COLORS[depth]
            x0, x1 = p.parts[0].end.time, p.end.time          # 从第一次转折画到离开段的起点
            areas.append([{'xAxis': x0, 'yAxis': p.zd, 'itemStyle': {'color': core}},
                          {'xAxis': x1, 'yAxis': p.zg, 'itemStyle': {'color': core}}])
            wave_start = {'xAxis': x0, 'yAxis': p.dd, 'itemStyle': {'color': wave},
                          'name': '%s ZG %.2f  ZD %.2f\nGG %.2f  DD %.2f%s'
                                  % (name, p.zg, p.zd, p.gg, p.dd, '  9段+' if p.upgraded else '')}
            if depth:                                          # 次级别的框不标字，免得挤成一团
                wave_start['label'] = {'show': False}
            areas.append([wave_start, {'xAxis': x1, 'yAxis': p.gg, 'itemStyle': {'color': wave}}])
        return areas

    def third_points(self):
        if self.target is None:
            return []
        lv = self.res.levels[self.level_index(self.target)]
        marks = []
        for p in lv.pivots:
            tp = cv.third_point(p, lv.moves)
            if tp is not None:
                buy = p.side == 1                               # 离开到了中枢上方（离开段本身可能是向下的）
                sure = cv.third_point(p, lv.moves, final=True) is not None
                marks.append({'coord': [tp.time, tp.price], 'value': ('三买' if buy else '三卖') + ('' if sure else '?'),
                              'name': '%s %s' % (self.target, tp.time),
                              'itemStyle': {'color': '#d62728' if buy else '#2ca02c', 'opacity': 1 if sure else 0.55}})
        return marks

    def summary(self):
        lines = []
        if self.target is not None:
            lv = self.res.levels[self.level_index(self.target)]
            t = lv.trends[-1]
            note = '' if self.asked in (None, '', self.target) else '（%s 级别数据不够，改看 %s）' % (self.asked, self.target)
            inside = t.move.low < min(t.move.start.price, t.move.end.price) or t.move.high > max(t.move.start.price, t.move.end.price)
            lines.append('目标级别 %s%s：最近走势类型 %s（%s）%.2f → %.2f%s，%d 段次级别走势，%d 个中枢%s%s'
                         % (self.target, note, t.kind, STATE_CN[t.state], t.move.start.price, t.move.end.price,
                            '（段内区间 %.2f~%.2f）' % (t.move.low, t.move.high) if inside else '',
                            len(t.parts), len(t.pivots),
                            '（重叠的并成 %d 组）' % len(t.centers) if len(t.centers) < len(t.pivots) else '',
                            '；之后价格已越过起点，到 %.2f（这段还没被确认结束）' % lv.tail.price if lv.tail is not None else ''))
            if lv.pivots:
                p = lv.pivots[-1]
                tp = cv.third_point(p, lv.moves)
                sure = cv.third_point(p, lv.moves, final=True) is not None
                lines.append('最近中枢 ZD %.2f  ZG %.2f  DD %.2f  GG %.2f（%d 段，%s%s）  第三类买卖点：%s'
                             % (p.zd, p.zg, p.dd, p.gg, len(p.swings), ('向上离开' if p.side == 1 else '向下离开') if p.left else '仍在延伸',
                                '，已构成高一级别中枢' if p.upgraded else '',
                                ('%s%s %s %.2f' % ('三买' if p.side == 1 else '三卖', '' if sure else '（回试未走完）',
                                                  tp.time, tp.price)) if tp else '无'))
        lines.append('各级别走势类型数：' + ' · '.join('%s %d' % (lv.name, len(lv.trends)) for lv in self.res.levels)
                     + '    实线=已确认  虚线=未确认（ended / open）  点线=极值前只有一段、从背驰点取三段构成的走势类型'
                       '  淡点线=进行中那段之后越过起点的价格')
        return '\n'.join(lines)

    def zoom_start(self):
        """默认把视窗放在目标级别最近两段走势类型上。"""
        if self.target is None:
            return 80
        trends = self.res.levels[self.level_index(self.target)].trends
        t0 = trends[-2].move.start.time if len(trends) >= 2 else trends[-1].move.start.time
        times = self.data['times']
        idx = times.index(t0) if t0 in times else 0
        return max(0.0, 100.0 * (idx - 0.03 * (len(times) - idx)) / len(times))

    # ------------------------------------------------------------------ 画图
    def draw_chart(self, data=None):
        d = data or self.data
        zoom = self.zoom_start()
        kline = (
            Kline()
            .add_xaxis(xaxis_data=d['times'])
            .add_yaxis(
                series_name='K线',
                y_axis=d['datas'],
                itemstyle_opts=opts.ItemStyleOpts(color='#ef232a', color0='#14b143',
                                                  border_color='#ef232a', border_color0='#14b143'),
                markpoint_opts=opts.MarkPointOpts(data=self.third_points(),
                                                  label_opts=opts.LabelOpts(position='inside', color='#fff', font_size=10)),
            )
            .set_series_opts(                                  # 此时只有 K线 一个系列，中枢框只挂在它上面
                markarea_opts=opts.MarkAreaOpts(is_silent=True, data=self.pivot_areas(),
                                                label_opts=opts.LabelOpts(position='insideTopLeft', color='#1a1a6e',
                                                                          font_size=11)))
            .set_global_opts(
                title_opts=opts.TitleOpts(title='%s-%s-%s  chan_v3' % (self.date, self.code, self.freq),
                                          subtitle=self.summary(), pos_left='0'),
                legend_opts=opts.LegendOpts(pos_right='1%', pos_top='0'),
                xaxis_opts=opts.AxisOpts(type_='category', is_scale=True, boundary_gap=False,
                                         axisline_opts=opts.AxisLineOpts(is_on_zero=False),
                                         splitline_opts=opts.SplitLineOpts(is_show=False),
                                         split_number=20, min_='dataMin', max_='dataMax'),
                yaxis_opts=opts.AxisOpts(is_scale=True, splitline_opts=opts.SplitLineOpts(is_show=True)),
                tooltip_opts=opts.TooltipOpts(trigger='axis', axis_pointer_type='line'),
                axispointer_opts=opts.AxisPointerOpts(is_show=None, link=[{'xAxisIndex': 'all'}]),    # 三个子图的竖线联动
                datazoom_opts=[
                    opts.DataZoomOpts(is_show=False, type_='inside', xaxis_index=[0, 1, 2], range_start=zoom, range_end=100),
                    opts.DataZoomOpts(is_show=True, xaxis_index=[0, 1, 2], pos_top='97%', range_start=zoom, range_end=100),
                ],
            )
        )

        lines = Line().add_xaxis(xaxis_data=d['times'])
        series = [('笔', self.segment_items(self.res.strokes, 1), '#9a9a9a', 1, False),
                  ('线段', self.segment_items(self.res.segments, 1), '#555555', 1, False)]
        target_i = self.level_index(self.target) if self.target else 0
        for i, lv in enumerate(self.res.levels):
            series.append(('%s走势' % lv.name, self.trend_items(lv, with_kind=(i == target_i)),
                           LEVEL_COLORS[i % len(LEVEL_COLORS)], LEVEL_WIDTHS[i % len(LEVEL_WIDTHS)], i >= target_i))
        lowest = self.res.levels[0].name if self.res.levels else None
        for name, items, color, width, show_label in series:
            shown = name != '笔' and (name != '线段' or self.target == lowest)
            lines.add_yaxis(
                series_name=name, y_axis=[], is_selected=shown, is_symbol_show=False, color=color,
                markline_opts=opts.MarkLineOpts(
                    data=items, symbol=['circle', 'none'], symbol_size=2 + width,
                    label_opts=opts.LabelOpts(is_show=show_label, position='middle', formatter='{b}',
                                              color='blue', font_size=10),
                    linestyle_opts=opts.LineStyleOpts(color=color, width=width, opacity=0.95)),
            )
        lines.add_yaxis(series_name='MA5', y_axis=d['ma5'], is_smooth=True, is_symbol_show=False, color='#999999',
                        linestyle_opts=opts.LineStyleOpts(opacity=0.5), label_opts=opts.LabelOpts(is_show=False))
        main = kline.overlap(lines)

        vol = (
            Bar()
            .add_xaxis(xaxis_data=d['times'])
            .add_yaxis(series_name='成交量', y_axis=d['vols'], xaxis_index=1, yaxis_index=1,
                       label_opts=opts.LabelOpts(is_show=False),
                       itemstyle_opts=opts.ItemStyleOpts(color=JsCode(
                           "function(params) { return clUp[params.dataIndex] ? '#ef232a' : '#14b143'; }")))
            .set_global_opts(xaxis_opts=opts.AxisOpts(type_='category', grid_index=1, axislabel_opts=opts.LabelOpts(is_show=False)),
                             yaxis_opts=opts.AxisOpts(grid_index=1, split_number=2, axislabel_opts=opts.LabelOpts(
                                 is_show=True, formatter=JsCode(
                                     "function(v) { return v >= 1e8 ? (v / 1e8).toFixed(1) + '亿' : "
                                     "v >= 1e4 ? (v / 1e4).toFixed(0) + '万' : v; }"))),
                             legend_opts=opts.LegendOpts(is_show=False))
        )
        macd = (
            Bar()
            .add_xaxis(xaxis_data=d['times'])
            .add_yaxis(series_name='MACD', y_axis=d['macds'], xaxis_index=2, yaxis_index=2,
                       label_opts=opts.LabelOpts(is_show=False),
                       itemstyle_opts=opts.ItemStyleOpts(color=JsCode(
                           "function(params) { return params.data >= 0 ? '#ef232a' : '#14b143'; }")))
            .set_global_opts(xaxis_opts=opts.AxisOpts(type_='category', grid_index=2, axislabel_opts=opts.LabelOpts(is_show=False)),
                             yaxis_opts=opts.AxisOpts(grid_index=2, split_number=4, axislabel_opts=opts.LabelOpts(is_show=True)),
                             legend_opts=opts.LegendOpts(is_show=False))
        )
        dif_dea = (
            Line()
            .add_xaxis(xaxis_data=d['times'])
            .add_yaxis(series_name='DIF', y_axis=d['difs'], xaxis_index=2, yaxis_index=2, is_symbol_show=False,
                       label_opts=opts.LabelOpts(is_show=False))
            .add_yaxis(series_name='DEA', y_axis=d['deas'], xaxis_index=2, yaxis_index=2, is_symbol_show=False,
                       label_opts=opts.LabelOpts(is_show=False))
            .set_global_opts(legend_opts=opts.LegendOpts(is_show=False))
        )

        grid = CompactGrid(init_opts=opts.InitOpts(page_title='CHAN V3 CHART', width='1920px', height='900px', bg_color='#e4e4e4'))
        grid.add_js_funcs('var clUp = %s;' % json.dumps(d['up']))
        grid.add(main, grid_opts=opts.GridOpts(pos_left='3%', pos_right='1%', pos_top='12%', height='56%'))
        grid.add(vol, grid_opts=opts.GridOpts(pos_left='3%', pos_right='1%', pos_top='71%', height='9%'))
        grid.add(macd.overlap(dif_dea), grid_opts=opts.GridOpts(pos_left='3%', pos_right='1%', pos_top='82%', height='12%'))
        return grid
