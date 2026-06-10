#!/usr/bin/env python3
"""股票分析师AI主程序"""

from datetime import date
from pathlib import Path

from analyzer_core import analyze_stock, sort_top_stocks
from recommender_ai import enrich_with_ai_comment
from push_to_qq import push_to_qq
from config import REPORT_DIR, MAX_STOCK_COUNT_FOR_TOP_PICKS


def mock_stock_data(base_price):
    """临时模拟行情数据，后续替换为真实A股数据"""
    data = []

    for i in range(30):
        close = base_price + i * 0.12
        volume = 1000000 + i * 25000

        data.append({
            "date": f"2026-06-{i+1:02d}",
            "open": close - 0.2,
            "high": close + 0.4,
            "low": close - 0.4,
            "close": close,
            "volume": volume,
        })

    return data


def build_report(stocks):
    """生成Markdown报告"""
    today = date.today().strftime("%Y-%m-%d")

    lines = []
    lines.append(f"# 📊 {today} A股收盘后推荐报告")
    lines.append("")
    lines.append("> 本报告由本地股票分析师AI生成，仅供学习和研究，不构成投资建议。")
    lines.append("")
    lines.append("## 今日优选股票")
    lines.append("")

    for index, stock in enumerate(stocks, 1):
        lines.append(f"### {index}. {stock['code']} {stock['name']}")
        lines.append("")
        lines.append(f"- 最新价：{stock['latest_close']}")
        lines.append(f"- 综合评分：{stock['total_score']}")
        lines.append(f"- 动量分：{stock['momentum_score']}")
        lines.append(f"- 趋势分：{stock['trend_score']}")
        lines.append(f"- 量能分：{stock['volume_score']}")
        lines.append(f"- RSI分：{stock['rsi_score']}")
        lines.append(f"- 推荐级别：{stock['recommend_level']}")
        lines.append(f"- 推荐理由：{stock['recommend_reason']}")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("⚠️ 免责声明：股市有风险，入市需谨慎。本报告不构成任何投资建议。")

    return "\n".join(lines)


def main():
    print("A股收盘后推荐系统启动中...")

    stock_pool = [
        {"code": "600519.SH", "name": "贵州茅台", "base_price": 1500},
        {"code": "600036.SH", "name": "招商银行", "base_price": 35},
        {"code": "000001.SZ", "name": "平安银行", "base_price": 10},
        {"code": "000333.SZ", "name": "美的集团", "base_price": 65},
        {"code": "000651.SZ", "name": "格力电器", "base_price": 40},
    ]

    results = []

    for stock in stock_pool:
        ohlc_data = mock_stock_data(stock["base_price"])
        result = analyze_stock(stock["code"], stock["name"], ohlc_data)
        results.append(result)

    top_stocks = sort_top_stocks(results, limit=MAX_STOCK_COUNT_FOR_TOP_PICKS)
    top_stocks = enrich_with_ai_comment(top_stocks)

    report = build_report(top_stocks)

    Path(REPORT_DIR).mkdir(exist_ok=True)

    today = date.today().strftime("%Y-%m-%d")
    report_path = Path(REPORT_DIR) / f"A_stock_report_{today}.md"

    report_path.write_text(report, encoding="utf-8")

    print("")
    print("分析完成。")
    print(f"报告已生成：{report_path}")
    print("")

    print(report)

    push_to_qq(report)


if __name__ == "__main__":
    main()
