# -*- coding: utf-8 -*-
"""
专题：在已经实现的结构上，按原文某一段话做的完整分析（结构 + MACD + 买卖点 + 当下性），每个专题一个模块。

专题用到的规则以后会在正式的步骤里统一（Step 6 走势类型、Step 7 背驰、Step 8 买卖点）；专题里的简化都写在模块说明里。

    two_pivot_trend   L25 第7段：标准的两个中枢的上涨（下跌）在 MACD 上的形态，入场点与背驰出场
"""
from .two_pivot_trend import (TrendParams, Point, Leg, Signal, Comparison, TrendRun, TrendSnapshot, SignalRecord,
                              TrendEvent, TrendTracker, scan_trends, find_runs, describe_now, analyze, KIND_LABEL)

__all__ = ['TrendParams', 'Point', 'Leg', 'Signal', 'Comparison', 'TrendRun', 'TrendSnapshot', 'SignalRecord',
           'TrendEvent', 'TrendTracker', 'scan_trends', 'find_runs', 'describe_now', 'analyze', 'KIND_LABEL']
