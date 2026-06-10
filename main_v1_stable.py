#!/usr/bin/env python3
"""股票分析师AI主程序：真实A股行情版，扫描 601001-601020"""

from datetime import date
from pathlib import Path
import time

import akshare as ak

from analyzer_core import analyze_stock, sort_top_stocks
from recommender_ai import enrich_with_ai_comment
from push_to_qq import push_to_qq
from config import REPORT_DIR, MAX_STOCK_COUNT_FOR_TOP_PICKS
from a_stock_data import get_stock_daily_data

# 新增：实时资金流模块
from eastmoney_realtime_fund import (
    get_realtime_fund_flow_batch,
    realtime_fund_score,
)


SCAN_START = 601001
SCAN_END = 601020
FILTER_ST = True


# def get_stock_name_map():
#     """获取A股股票代码和名称映射表"""
#     name_map = {}

#     try:
#         df = ak.stock_info_a_code_name()

#         for _, row in df.iterrows():
#             code = str(row["code"])
#             name = str(row["name"]).strip()
#             name_map[code] = name

#     except Exception as e:
#         print(f"获取股票名称表失败：{e}")

#     return name_map

def get_stock_name_map():
    """获取A股股票代码和名称映射表：本地固定版，避免AkShare联网卡住"""
    return {
        "601001": "晋控煤业",
        "601002": "晋亿实业",
        "601003": "柳钢股份",
        "601004": "已退市或不存在",
        "601005": "重庆钢铁",
        "601006": "大秦铁路",
        "601007": "金陵饭店",
        "601008": "连云港",
        "601009": "南京银行",
        "601010": "文峰股份",
        "601011": "宝泰隆",
        "601012": "隆基绿能",
        "601013": "已退市或不存在",
        "601014": "已退市或不存在",
        "601015": "陕西黑猫",
        "601016": "节能风电",
        "601017": "已退市或不存在",
        "601018": "宁波港",
        "601019": "山东出版",
        "601020": "华钰矿业",
    }

def is_bad_stock_name(name):
    """过滤ST、退市等风险标记股票"""
    if not FILTER_ST:
        return False

    bad_keywords = ["ST", "*ST", "退市"]
    upper_name = name.upper()

    for keyword in bad_keywords:
        if keyword.upper() in upper_name:
            return True

    return False


def build_stock_pool():
    """生成 601001.SH - 601020.SH 股票池，并自动匹配真实股票名称"""
    name_map = get_stock_name_map()
    stock_pool = []

    for code_num in range(SCAN_START, SCAN_END + 1):
        pure_code = str(code_num)
        full_code = f"{pure_code}.SH"

        name = name_map.get(pure_code)

        if not name:
            print(f"跳过 {full_code}：股票代码不存在于A股名称表")
            continue

        if is_bad_stock_name(name):
            print(f"跳过 {full_code} {name}：ST或退市风险股票")
            continue

        stock_pool.append({
            "code": full_code,
            "name": name
        })

    return stock_pool


def format_money_wan(value):
    """金额格式化为万元"""
    if value is None:
        return "无数据"

    try:
        return f"{float(value) / 10000:.2f} 万元"
    except Exception:
        return "无数据"


def format_percent(value):
    """百分比格式化"""
    if value is None:
        return "无数据"

    try:
        return f"{float(value):.2f}%"
    except Exception:
        return "无数据"


def build_report(stocks, total_count, valid_count, skipped_count):
    """生成Markdown报告"""
    today = date.today().strftime("%Y-%m-%d")

    lines = []
    lines.append(f"# 📊 {today} A股收盘后推荐报告")
    lines.append("")
    lines.append("> 本报告由本地股票分析师AI生成，行情来自公开数据接口，仅供学习和研究，不构成投资建议。")
    lines.append("")
    lines.append("## 扫描范围")
    lines.append("")
    lines.append(f"- 扫描代码区间：{SCAN_START}.SH - {SCAN_END}.SH")
    lines.append(f"- 股票池数量：{total_count}")
    lines.append(f"- 有效分析数量：{valid_count}")
    lines.append(f"- 跳过数量：{skipped_count}")
    lines.append("")
    lines.append("## 今日优选股票")
    lines.append("")

    if not stocks:
        lines.append("今日没有筛选出合适股票。")
        lines.append("")
    else:
        for index, stock in enumerate(stocks, 1):
            fund_data = stock.get("realtime_fund_data") or {}

            lines.append(f"### {index}. {stock['code']} {stock['name']}")
            lines.append("")
            lines.append(f"- 最新价：{stock['latest_close']}")
            lines.append(f"- 综合评分：{stock['total_score']}")
            lines.append(f"- 排序分：{stock.get('rank_score', stock['total_score'])}")
            lines.append(f"- 动量分：{stock['momentum_score']}")
            lines.append(f"- 趋势分：{stock['trend_score']}")
            lines.append(f"- 量能分：{stock['volume_score']}")
            lines.append(f"- RSI分：{stock['rsi_score']}")

            # 新增：实时资金流信息
            lines.append(f"- 实时资金流分：{stock.get('realtime_fund_score', 0)}")
            lines.append(f"- 实时主力净流入：{format_money_wan(fund_data.get('main_net'))}")
            lines.append(f"- 实时主力净占比：{format_percent(fund_data.get('main_ratio'))}")
            lines.append(f"- 超大单净流入：{format_money_wan(fund_data.get('super_net'))}")
            lines.append(f"- 超大单净占比：{format_percent(fund_data.get('super_ratio'))}")

            display_level = stock.get("recommend_level", "普通观察")
            fund_risk_note = stock.get("fund_risk_note", "")

            fund_data = stock.get("realtime_fund_data") or {}
            main_net = fund_data.get("main_net")
            main_ratio = fund_data.get("main_ratio")

            if main_net is not None and main_ratio is not None:
                if main_ratio <= -10 and main_net <= -30_000_000:
                    display_level = "资金流风险，谨慎观察"
                    fund_risk_note = "实时主力资金大幅流出，短线存在资金撤离风险。"

                elif main_ratio <= -5 and main_net <= -10_000_000:
                    display_level = "普通观察"
                    fund_risk_note = "实时主力资金流出较明显，暂不宜盲目追高。"

                elif main_ratio >= 5 and main_net > 10_000_000:
                    fund_risk_note = "实时主力资金呈净流入，对短线表现有一定支撑。"

            if stock.get("realtime_fund_score", 0) >= 6 and display_level == "暂不推荐":
                display_level = "资金流关注，技术待确认"
                fund_risk_note = "实时资金流较强，但技术结构尚未完全走强，适合继续跟踪。"
            lines.append(f"- 推荐级别：{display_level}")

            if fund_risk_note:
                lines.append(f"- 资金流提示：{fund_risk_note}")

            lines.append(f"- 推荐理由：{stock['recommend_reason']}")
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("⚠️ 免责声明：股市有风险，入市需谨慎。本报告不构成任何投资建议。")

    return "\n".join(lines)


def main():
    print("A股收盘后推荐系统启动中...")
    print("当前版本：真实A股行情 + 实时资金流版")
    print(f"扫描范围：{SCAN_START}.SH - {SCAN_END}.SH")
    print("")

    stock_pool = build_stock_pool()
    stock_codes = [stock["code"] for stock in stock_pool]
    realtime_fund_map = get_realtime_fund_flow_batch(
    stock_codes,
    group_size=2,
    retry=5,
    use_cache=True,
)
    print(f"批量实时资金流获取数量：{len(realtime_fund_map)}")
    results = []
    skipped_count = 0

    print("")
    print(f"实际进入分析股票数量：{len(stock_pool)}")
    print("")

    for stock in stock_pool:
        code = stock["code"]
        name = stock["name"]

        print(f"正在获取行情并分析：{code} {name}")

        ohlc_data = get_stock_daily_data(code, days=60)

        if not ohlc_data or len(ohlc_data) < 20:
            print(f"跳过 {code} {name}：行情数据不足")
            skipped_count += 1
            continue

        result = analyze_stock(code, name, ohlc_data)

        # 新增：获取实时资金流
        fund_data = realtime_fund_map.get(code)
        fund_score = realtime_fund_score(fund_data)

        result["realtime_fund_data"] = fund_data
        result["realtime_fund_score"] = fund_score

        # 新增：把实时资金流分加入综合评分
        old_total_score = result.get("total_score", 0)
        result["total_score"] = round(old_total_score + fund_score, 2)
                # 排序分：用于最终排名，和报告里的综合评分分开
        rank_score = result["total_score"]

        if fund_data:
            main_net = fund_data.get("main_net") or 0
            main_ratio = fund_data.get("main_ratio") or 0
            super_net = fund_data.get("super_net") or 0
            super_ratio = fund_data.get("super_ratio") or 0

            # 主力大幅流出：排序额外降权
            if main_ratio <= -10 and main_net <= -30_000_000:
                rank_score -= 10

            # 主力明显流出：排序轻度降权
            elif main_ratio <= -5 and main_net <= -10_000_000:
                rank_score -= 5

            # 超大单大幅流出：再降权
            if super_ratio <= -8 and super_net <= -20_000_000:
                rank_score -= 5

            # 主力明显流入：排序加一点权重
            if main_ratio >= 5 and main_net >= 10_000_000:
                rank_score += 3

            # 超大单明显流入：再加一点
            if super_ratio >= 5 and super_net >= 10_000_000:
                rank_score += 2
            # 趋势太弱，排序降权
            if result.get("trend_score", 0) <= 0:
                rank_score -= 5
        result["rank_score"] = round(rank_score, 2)
                # 资金流风险降级：主力明显流出时，降低推荐级别
        result["fund_risk_note"] = ""

        if fund_data:
            main_net = fund_data.get("main_net") or 0
            main_ratio = fund_data.get("main_ratio") or 0

            if main_ratio <= -10 and main_net <= -30_000_000:
                result["recommend_level"] = "资金流风险，谨慎观察"
                result["fund_risk_note"] = "实时主力资金大幅流出，短线存在资金撤离风险。"

            elif main_ratio <= -5 and main_net <= -10_000_000:
                result["recommend_level"] = "普通观察"
                result["fund_risk_note"] = "实时主力资金流出较明显，暂不宜盲目追高。"

            elif main_ratio >= 5 and main_net > 10_000_000:
                result["fund_risk_note"] = "实时主力资金呈净流入，对短线表现有一定支撑。"

        if fund_data:
            print(
                f"实时资金流：主力净流入 {fund_data.get('main_net', 0) / 10000:.2f} 万元，"
                f"主力占比 {fund_data.get('main_ratio', 0):.2f}%，"
                f"资金流分 {fund_score}"
            )
        else:
            print("实时资金流：获取失败，资金流分 0")

        results.append(result)

        # 新增：防止东方财富接口请求过快
        time.sleep(0.5)

    top_stocks = sorted(
    results,
    key=lambda x: x.get("rank_score", x.get("total_score", 0)),
    reverse=True
    )[:MAX_STOCK_COUNT_FOR_TOP_PICKS]
    top_stocks = enrich_with_ai_comment(top_stocks)

    total_count = SCAN_END - SCAN_START + 1
    valid_count = len(results)

    report = build_report(
        stocks=top_stocks,
        total_count=total_count,
        valid_count=valid_count,
        skipped_count=total_count - valid_count
    )

    Path(REPORT_DIR).mkdir(exist_ok=True)

    today = date.today().strftime("%Y-%m-%d")
    report_path = Path(REPORT_DIR) / f"A_stock_report_{today}.md"

    report_path.write_text(report, encoding="utf-8")

    print("")
    print("分析完成。")
    print(f"扫描代码数量：{total_count}")
    print(f"有效分析股票数量：{valid_count}")
    print(f"报告已生成：{report_path}")
    print("")
    print(report)

    push_to_qq(report)


if __name__ == "__main__":
    main()