#!/usr/bin/env python3
"""A股收盘后推荐系统演示版"""

from analyzer_core import analyze_stock, sort_top_stocks
from recommender_ai import enrich_with_ai_comment


def mock_stock_data(base_price):
    """生成模拟行情数据"""
    data = []

    for i in range(30):
        close = base_price + i * 0.15
        volume = 1000000 + i * 30000

        data.append({
            "date": f"2026-06-{i+1:02d}",
            "open": close - 0.2,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": volume,
        })

    return data


def main():
    print("A股收盘后推荐系统演示版启动中...")

    stock_pool = [
        {"code": "600519.SH", "name": "贵州茅台", "base_price": 1500},
        {"code": "000001.SZ", "name": "平安银行", "base_price": 10},
        {"code": "000333.SZ", "name": "美的集团", "base_price": 65},
        {"code": "600036.SH", "name": "招商银行", "base_price": 35},
        {"code": "000651.SZ", "name": "格力电器", "base_price": 40},
    ]

    results = []

    for stock in stock_pool:
        ohlc_data = mock_stock_data(stock["base_price"])
        result = analyze_stock(stock["code"], stock["name"], ohlc_data)
        results.append(result)

    top_stocks = sort_top_stocks(results, limit=3)
    top_stocks = enrich_with_ai_comment(top_stocks)

    print("")
    print("今日推荐股票：")
    print("-" * 50)

    for index, stock in enumerate(top_stocks, 1):
        print(f"{index}. {stock['code']} {stock['name']}")
        print(f"   最新价: {stock['latest_close']}")
        print(f"   总分: {stock['total_score']}")
        print(f"   级别: {stock['recommend_level']}")
        print(f"   理由: {stock['recommend_reason']}")
        print("")


if __name__ == "__main__":
    main()
