#!/usr/bin/env python3
"""A股真实行情获取模块：增强版"""

import time
from datetime import datetime, timedelta

import akshare as ak


def normalize_code(code):
    """
    把 600519.SH / 000001.SZ 转成 600519 / 000001
    """
    return str(code).split(".")[0]


def to_sina_code(code):
    """
    把 600519.SH / 000001.SZ 转成新浪格式 sh600519 / sz000001
    """
    symbol = normalize_code(code)

    if symbol.startswith("60"):
        return "sh" + symbol
    else:
        return "sz" + symbol


def get_date_range(days=120):
    """
    生成 akshare 需要的日期格式：YYYYMMDD
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days * 2)

    return start_date.strftime("%Y%m%d"), end_date.strftime("%Y%m%d")


def convert_chinese_df_to_data(df, days=60):
    """
    转换东方财富格式：日期、开盘、收盘、最高、最低、成交量
    """
    if df is None or df.empty:
        return []

    df = df.tail(days)

    data = []

    for _, row in df.iterrows():
        data.append({
            "date": str(row["日期"]),
            "open": float(row["开盘"]),
            "high": float(row["最高"]),
            "low": float(row["最低"]),
            "close": float(row["收盘"]),
            "volume": float(row["成交量"]),
        })

    return data


def convert_english_df_to_data(df, days=60):
    """
    转换新浪格式：date、open、high、low、close、volume
    """
    if df is None or df.empty:
        return []

    df = df.tail(days)

    data = []

    for _, row in df.iterrows():
        data.append({
            "date": str(row["date"]),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row["volume"]) / 100,
        })

    return data


def get_stock_daily_data_from_eastmoney(code, days=60):
    """
    东方财富日线接口
    """
    symbol = normalize_code(code)
    start_date, end_date = get_date_range(days)

    df = ak.stock_zh_a_hist(
        symbol=symbol,
        period="daily",
        start_date=start_date,
        end_date=end_date,
        adjust="qfq"
    )

    return convert_chinese_df_to_data(df, days=days)


def get_stock_daily_data_from_sina(code, days=60):
    """
    新浪日线接口，作为备用
    """
    symbol = to_sina_code(code)

    df = ak.stock_zh_a_daily(
        symbol=symbol,
        adjust="qfq"
    )

    return convert_english_df_to_data(df, days=days)


def get_stock_daily_data(code, days=60, retry=2, sleep_seconds=2):
    """
    获取单只股票最近 days 天日线数据
    优先使用新浪接口，失败后再尝试东方财富接口
    """
    last_error = None

    try:
        data = get_stock_daily_data_from_sina(code, days=days)

        if data:
            return data

    except Exception as e:
        last_error = e
        print(f"新浪获取 {code} 失败：{e}")

    print(f"新浪获取 {code} 失败，尝试东方财富接口...")

    for attempt in range(1, retry + 1):
        try:
            data = get_stock_daily_data_from_eastmoney(code, days=days)

            if data:
                return data

        except Exception as e:
            last_error = e
            print(f"东方财富获取 {code} 失败，第 {attempt}/{retry} 次：{e}")
            time.sleep(sleep_seconds)

    print(f"获取 {code} 行情最终失败：{last_error}")
    return []
