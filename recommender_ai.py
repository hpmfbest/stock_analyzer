#!/usr/bin/env python3
"""AI推荐器：根据评分生成推荐理由"""


def generate_recommend_reason(stock):
    """生成简单推荐理由"""

    total = stock.get("total_score", 0)
    momentum = stock.get("momentum_score", 0)
    trend = stock.get("trend_score", 0)
    volume = stock.get("volume_score", 0)
    rsi = stock.get("rsi_score", 0)

    reasons = []

    if momentum >= 22:
        reasons.append("短期动量较强，近期涨幅表现优于普通个股")
    else:
        reasons.append("短期动量一般，需要继续观察")

    if trend >= 14:
        reasons.append("均线结构较好，趋势强度较高")
    else:
        reasons.append("趋势结构尚未完全走强")

    if volume >= 15:
        reasons.append("近期量能有所放大，市场关注度提升")
    else:
        reasons.append("量能表现一般，暂未出现明显放量")

    if rsi >= 10:
        reasons.append("RSI处于相对健康区间，暂未明显超买")
    else:
        reasons.append("RSI状态偏弱或偏热，需要注意波动风险")

    if total >= 75:
        level = "强烈关注"
    elif total >= 60:
        level = "重点观察"
    elif total >= 45:
        level = "普通观察"
    else:
        level = "暂不推荐"

    return {
        "level": level,
        "reason": "；".join(reasons) + "。",
    }


def enrich_with_ai_comment(stocks):
    """给股票列表增加AI点评"""
    enriched = []

    for stock in stocks:
        comment = generate_recommend_reason(stock)
        stock["recommend_level"] = comment["level"]
        stock["recommend_reason"] = comment["reason"]
        enriched.append(stock)

    return enriched
