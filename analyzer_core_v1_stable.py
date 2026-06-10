#!/usr/bin/env python3
"""A股股票分析核心模块"""

import math


def safe_float(value, default=0.0):
    """安全转换成 float"""
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def calculate_momentum_factor(ohlc_data):
    """动量因子：计算最近几日涨幅得分"""
    if not ohlc_data or len(ohlc_data) < 6:
        return 0

    last_close = safe_float(ohlc_data[-1].get("close"))
    prev_close = safe_float(ohlc_data[-6].get("close"))

    if prev_close <= 0:
        return 0

    pct_gain = (last_close - prev_close) / prev_close * 100

    if pct_gain >= 10:
        return 35
    elif pct_gain >= 6:
        return 28
    elif pct_gain >= 3:
        return 22
    elif pct_gain >= 0:
        return 15
    else:
        return 5


def calculate_trend_strength(ohlc_data):
    """趋势强度：判断均线多头排列"""
    if not ohlc_data or len(ohlc_data) < 20:
        return 0

    closes = [safe_float(x.get("close")) for x in ohlc_data]

    ma5 = sum(closes[-5:]) / 5
    ma10 = sum(closes[-10:]) / 10
    ma20 = sum(closes[-20:]) / 20
    last_close = closes[-1]

    score = 0

    if last_close > ma5:
        score += 6
    if ma5 > ma10:
        score += 7
    if ma10 > ma20:
        score += 7

    return score


def calculate_volume_factor(ohlc_data):
    """量能因子：最近成交量是否放大"""
    if not ohlc_data or len(ohlc_data) < 10:
        return 0

    volumes = [safe_float(x.get("volume")) for x in ohlc_data]

    recent_avg = sum(volumes[-3:]) / 3
    previous_avg = sum(volumes[-8:-3]) / 5

    if previous_avg <= 0:
        return 0

    ratio = recent_avg / previous_avg

    if 1.5 <= ratio <= 4:
        return 20
    elif 1.2 <= ratio < 1.5:
        return 15
    elif 1.0 <= ratio < 1.2:
        return 10
    elif ratio > 4:
        return 8
    else:
        return 5


def calculate_rsi_score(ohlc_data, period=6):
    """RSI健康度评分"""
    if not ohlc_data or len(ohlc_data) < period + 1:
        return 0

    closes = [safe_float(x.get("close")) for x in ohlc_data]

    gains = []
    losses = []

    for i in range(-period, 0):
        diff = closes[i] - closes[i - 1]
        if diff >= 0:
            gains.append(diff)
            losses.append(0)
        else:
            gains.append(0)
            losses.append(abs(diff))

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    if avg_loss == 0:
        rsi = 100
    else:
        rs = avg_gain / avg_loss
        rsi = 100 - 100 / (1 + rs)

    if 40 <= rsi <= 70:
        return 15
    elif 30 <= rsi < 40 or 70 < rsi <= 75:
        return 10
    elif 25 <= rsi < 30:
        return 6
    else:
        return 3


def analyze_stock(code, name, ohlc_data):
    """分析单只股票并返回评分结果"""
    momentum = calculate_momentum_factor(ohlc_data)
    trend = calculate_trend_strength(ohlc_data)
    volume = calculate_volume_factor(ohlc_data)
    rsi = calculate_rsi_score(ohlc_data)

    total_score = momentum + trend + volume + rsi

    latest_close = safe_float(ohlc_data[-1].get("close")) if ohlc_data else 0

    return {
        "code": code,
        "name": name,
        "latest_close": latest_close,
        "momentum_score": momentum,
        "trend_score": trend,
        "volume_score": volume,
        "rsi_score": rsi,
        "total_score": total_score,
    }


def sort_top_stocks(results, limit=5):
    """按总分排序，取前几名"""
    return sorted(results, key=lambda x: x.get("total_score", 0), reverse=True)[:limit]
