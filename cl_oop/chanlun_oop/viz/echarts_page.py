# -*- coding: utf-8 -*-
"""
多级别K线图的页面：templates/echarts_page.html + 数据（echarts_model.build_model 的结果）。

    html = render_page(model, state={'target': '30min'})          # 完整页面（服务返回的就是它）
    save_page('600188_多级别.html', model)                        # 存成文件，浏览器直接打开（ECharts 从 CDN 取）

页面上切换目标级别、MACD 周期、买卖点、笔、价格标注都在浏览器里做，不用重算；换股票、日期、周期、数据源要经过服务
（echarts_server.py）。
"""
import json
import os
from typing import Iterable, Optional

from .echarts_model import model_json

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates', 'echarts_page.html')
ECHARTS_VERSION = '5.4.3'
ECHARTS_CDN = ('https://cdn.jsdelivr.net/npm/echarts@%s/dist/echarts.min.js' % ECHARTS_VERSION,
               'https://unpkg.com/echarts@%s/dist/echarts.min.js' % ECHARTS_VERSION,
               'https://assets.pyecharts.org/assets/v5/echarts.min.js')
"""ECharts 的来源，依次试：第一个取不到（没网、被墙）就用下一个。本地有 echarts.min.js 时由服务放在最前面。"""


def echarts_tags(local: Optional[str] = None) -> str:
    """同步加载 ECharts 的 <script>：先 local（服务里的 /static/echarts.min.js），取不到再依次试 CDN。"""
    urls = ([local] if local else []) + list(ECHARTS_CDN)
    tags = ['<script src="%s"></script>' % urls[0]]
    for u in urls[1:]:
        tags.append('<script>window.echarts || document.write(\'<script src="%s"><\\/script>\')</script>' % u)
    tags.append('<script>window.echarts || document.write(\'<p style="padding:16px">ECharts 没有加载成功：'
                '没有网络时把 echarts.min.js 放进 clfree/templates，再启动服务。</p>\')</script>')
    return '\n'.join(tags)


def page_title(model: dict) -> str:
    m = model['meta']
    return '%s 多级别K线图' % (m.get('name') or m.get('code') or '')


def render_page(model: dict, state: Optional[dict] = None, params: Optional[dict] = None, codes: Iterable[str] = (),
                server: bool = False, echarts_local: Optional[str] = None, full: bool = True,
                title: Optional[str] = None) -> str:
    """state：页面初始的显示设置（target 目标级别、macd 'bar'/'level'、bsp 'live'/'all'/'none'、strokes、labels、zoom）；
    params：工具栏里预填的取数参数；codes：代码下拉框；server：是否有服务（没有时取数那一组变灰）；
    full：带 <!doctype html> 和 <head>（False 时只有正文，给外部套壳用）。"""
    with open(TEMPLATE, encoding='utf-8') as fh:
        tpl = fh.read()
    boot = {'server': bool(server), 'params': params or {}, 'codes': list(codes), 'state': state or {}}
    boot_text = json.dumps(boot, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    t = (title or page_title(model)).replace('<', '&lt;')
    body = (tpl.replace('__TITLE__', t).replace('__ECHARTS__', echarts_tags(echarts_local))
            .replace('__BOOT__', boot_text).replace('__MODEL__', model_json(model)))
    if not full:
        return body
    return ('<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + body + '\n</html>\n')


def save_page(path: str, model: dict, **kw) -> str:
    """存成单个 HTML 文件（数据嵌在页面里，ECharts 从 CDN 取）。"""
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(render_page(model, **kw))
    return path
