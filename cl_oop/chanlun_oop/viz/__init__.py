# -*- coding: utf-8 -*-
"""可视化：静态图（matplotlib，文档用）、算法回放页面（HTML；Step 9 的多级别联立数据由 MultiLevelReplay 准备），
在页面里输入代码看回放的本地服务，以及仿 ESChartService4 的多级别K线图服务（ECharts，echarts_server.py）。"""
from .style import LIGHT, DARK, setup_matplotlib
from .player import AlgorithmPlayer, build_player, render_page, QUOTES
from .ml_player import MultiLevelReplay, LevelSnapshot
from .replay import make_player, normalize_code, ReplayInfo
from .server import ReplayService, make_server, serve
from .echarts_model import build_model, model_from
from .echarts_page import render_page as render_chart_page, save_page as save_chart_page
from .echarts_server import ChartService

__all__ = ['LIGHT', 'DARK', 'setup_matplotlib', 'AlgorithmPlayer', 'build_player', 'render_page', 'QUOTES',
           'MultiLevelReplay', 'LevelSnapshot',
           'make_player', 'normalize_code', 'ReplayInfo', 'ReplayService', 'make_server', 'serve',
           'build_model', 'model_from', 'render_chart_page', 'save_chart_page', 'ChartService']
