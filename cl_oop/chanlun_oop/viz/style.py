# -*- coding: utf-8 -*-
"""
可视化的统一风格：配色、字体。静态图（matplotlib）与回放页面（HTML）共用同一套颜色。

配色原则：
    · 原始K线用中性灰——L62"不分阴阳，只看高低点"，形态学里原始K线的阴阳没有意义；
    · 方向用 A 股习惯：向上红、向下青绿（参照通达信的红 / 青，比红 / 绿对色弱更友好）。
      红 / 青在色弱模拟下仍偏近，所以方向总是配有第二种编码：箭头、实线 / 虚线、空心 / 实心；
    · 分型用形状区分：顶分型 ▼ 画在高点上方，底分型 ▲ 画在低点下方；
    · 文字一律用墨色，不用数据色。
"""
LIGHT = {
    'surface': '#fcfcfb', 'page': '#f9f9f7',
    'ink': '#0b0b0b', 'ink2': '#52514e', 'muted': '#898781',
    'grid': '#e1e0d9', 'axis': '#c3c2b7',
    'up': '#e34948', 'down': '#119a6a',
    'raw': '#a9a7a0', 'raw_dark': '#6f6d68',
    'accent': '#2a78d6', 'accent2': '#eb6834', 'violet': '#6250d6',
}

DARK = {
    'surface': '#1a1a19', 'page': '#0d0d0d',
    'ink': '#f0efec', 'ink2': '#c3c2b7', 'muted': '#898781',
    'grid': '#2c2c2a', 'axis': '#383835',
    'up': '#e66767', 'down': '#199e70',
    'raw': '#6d6c66', 'raw_dark': '#a3a199',
    'accent': '#3987e5', 'accent2': '#d95926', 'violet': '#9085e9',
}

CJK_FONTS = ['Microsoft YaHei', 'SimHei', 'PingFang SC', 'Noto Sans CJK SC', 'Source Han Sans SC',
             'WenQuanYi Micro Hei', 'Arial Unicode MS', 'Noto Sans CJK JP']   # 最后一个：老 matplotlib 只认 .ttc 的第一个字面，汉字齐全

# 老版本 matplotlib 扫描字体时不认 .ttc，名字找不到时按路径补登记
CJK_FONT_FILES = [
    r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\msyh.ttf', r'C:\Windows\Fonts\simhei.ttf',
    '/System/Library/Fonts/PingFang.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
]


def setup_matplotlib():
    """选一个本机可用的中文字体，关闭负号乱码。返回 matplotlib.pyplot。"""
    import os
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    have = {f.name for f in font_manager.fontManager.ttflist}
    fonts = [f for f in CJK_FONTS if f in have]
    if not fonts and hasattr(font_manager.fontManager, 'addfont'):       # matplotlib 3.2+
        for path in CJK_FONT_FILES:
            if os.path.exists(path):
                try:
                    font_manager.fontManager.addfont(path)
                except Exception:
                    continue
        have = {f.name for f in font_manager.fontManager.ttflist}
        fonts = [f for f in CJK_FONTS if f in have]
    plt.rcParams['font.sans-serif'] = fonts + ['DejaVu Sans']
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['axes.unicode_minus'] = False
    return plt
