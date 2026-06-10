#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
东方财富实时资金流模块：批量版

特点：
1. 支持一次获取多只股票资金流
2. 支持分组请求，降低接口限制风险
3. 支持多个 push2 节点自动切换
4. 使用 curl，绕开 requests 容易被断开的问题
5. 保留 get_realtime_fund_flow 单只股票函数，兼容旧代码
"""

import json
import random
import subprocess
import time
from datetime import date
from pathlib import Path


FIELDS = "f12,f14,f2,f3,f62,f184,f66,f69,f72,f75,f78,f81,f84,f87"

HOSTS = [
    "https://82.push2.eastmoney.com/api/qt/ulist.np/get",
    "https://push2.eastmoney.com/api/qt/ulist.np/get",
    "https://63.push2.eastmoney.com/api/qt/ulist.np/get",
    "https://64.push2.eastmoney.com/api/qt/ulist.np/get",
]

CACHE_DIR = Path("memory")
CACHE_FILE = CACHE_DIR / f"realtime_fund_{date.today().strftime('%Y-%m-%d')}.json"


def normalize_stock_code(stock_code: str) -> str:
    """把 601006.SH / 601006 / 000001.SZ 统一成纯代码"""
    return (
        str(stock_code)
        .replace(".SH", "")
        .replace(".SZ", "")
        .replace(".BJ", "")
        .strip()
    )


def get_market_prefix(stock_code: str) -> str:
    """
    东方财富 secid 规则：
    上海主板：1.xxxxxx
    深圳、创业板：0.xxxxxx
    北交所暂按 0.xxxxxx 处理，后续可单独测试
    """
    pure_code = normalize_stock_code(stock_code)

    if pure_code.startswith("6"):
        return f"1.{pure_code}"

    return f"0.{pure_code}"


def to_full_code(pure_code: str) -> str:
    """把纯代码转成 601006.SH / 000001.SZ"""
    pure_code = normalize_stock_code(pure_code)

    if pure_code.startswith("6"):
        return f"{pure_code}.SH"

    return f"{pure_code}.SZ"


def parse_fund_item(item: dict) -> dict:
    """把东方财富返回字段转成更好读的字段"""
    return {
        "code": item.get("f12"),
        "name": item.get("f14"),
        "price": item.get("f2"),
        "pct_chg": item.get("f3"),

        "main_net": item.get("f62"),
        "main_ratio": item.get("f184"),

        "super_net": item.get("f66"),
        "super_ratio": item.get("f69"),

        "big_net": item.get("f72"),
        "big_ratio": item.get("f75"),

        "mid_net": item.get("f78"),
        "mid_ratio": item.get("f81"),

        "small_net": item.get("f84"),
        "small_ratio": item.get("f87"),
    }


def load_cache() -> dict:
    """读取当天缓存"""
    if not CACHE_FILE.exists():
        return {}

    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_cache(data: dict):
    """保存当天缓存"""
    try:
        CACHE_DIR.mkdir(exist_ok=True)
        CACHE_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception as e:
        print(f"实时资金流缓存保存失败：{e}")


def request_by_curl(url: str, timeout: int = 25) -> dict | None:
    """用 curl 请求，成功返回 JSON dict，失败返回 None"""

    cmd = [
        "curl",
        "-4",
        "--http1.1",
        "-L",
        "-A",
        "Mozilla/5.0",
        "-H",
        "Accept: application/json,text/plain,*/*",
        "-H",
        "Referer: https://quote.eastmoney.com/",
        "-H",
        "Connection: close",
        "--compressed",
        "--connect-timeout",
        "8",
        "--max-time",
        "20",
        "-sS",
        url,
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    text = result.stdout.strip()

    if not text:
        if result.stderr.strip():
            print(f"curl 无返回：{result.stderr.strip()}")
        return None

    try:
        return json.loads(text)
    except Exception:
        print(f"返回不是合法 JSON：{text[:200]}")
        return None


def build_url(host: str, secids: list[str]) -> str:
    """拼接批量请求 URL"""
    secids_text = ",".join(secids)

    return (
        f"{host}"
        f"?ut=fa5fd1943c7b386f172d6893dbfba10b"
        f"&fltt=2"
        f"&invt=2"
        f"&secids={secids_text}"
        f"&fields={FIELDS}"
    )


def split_list(items: list, size: int):
    """列表分组"""
    for i in range(0, len(items), size):
        yield items[i:i + size]


def get_realtime_fund_flow_batch(
    stock_codes,
    group_size: int = 6,
    retry: int = 3,
    use_cache: bool = True,
):
    """
    批量获取实时资金流。

    参数：
    stock_codes: ["601001.SH", "601002.SH", ...]
    group_size: 每组请求几只，建议 5 - 8
    retry: 每组失败重试次数
    use_cache: 是否使用当天缓存

    返回：
    {
        "601006.SH": {
            "code": "601006",
            "name": "大秦铁路",
            "price": 5.1,
            "main_net": 39632641.0,
            ...
        }
    }
    """

    stock_codes = list(stock_codes)

    cache_data = load_cache() if use_cache else {}
    result_map = {}

    need_fetch_codes = []

    for code in stock_codes:
        full_code = to_full_code(code)

        if use_cache and full_code in cache_data:
            result_map[full_code] = cache_data[full_code]
        else:
            need_fetch_codes.append(full_code)

    if not need_fetch_codes:
        print(f"实时资金流：全部读取缓存，共 {len(result_map)} 只")
        return result_map

    print(
        f"实时资金流：缓存命中 {len(result_map)} 只，"
        f"需要请求 {len(need_fetch_codes)} 只"
    )

    for group_index, group_codes in enumerate(split_list(need_fetch_codes, group_size), 1):
        secids = [get_market_prefix(code) for code in group_codes]

        print(
            f"实时资金流批量请求第 {group_index} 组："
            f"{', '.join(group_codes)}"
        )

        group_success = False

        for attempt in range(retry):
            host = HOSTS[attempt % len(HOSTS)]
            url = build_url(host, secids)

            data = request_by_curl(url)

            if not data:
                wait_sec = 2 * (attempt + 1)
                print(f"第 {attempt + 1} 次失败，等待 {wait_sec} 秒后重试")
                time.sleep(wait_sec)
                continue

            if data.get("rc") != 0:
                wait_sec = 2 * (attempt + 1)
                print(f"实时资金流返回异常：{data}")
                print(f"等待 {wait_sec} 秒后重试")
                time.sleep(wait_sec)
                continue

            diff = data.get("data", {}).get("diff", [])

            if not diff:
                wait_sec = 2 * (attempt + 1)
                print("实时资金流 diff 为空")
                print(f"等待 {wait_sec} 秒后重试")
                time.sleep(wait_sec)
                continue

            for item in diff:
                pure_code = item.get("f12")
                full_code = to_full_code(pure_code)
                result_map[full_code] = parse_fund_item(item)

            print(f"第 {group_index} 组成功获取 {len(diff)} 只")
            group_success = True
            break

        if not group_success:
            print(f"第 {group_index} 组最终失败：{', '.join(group_codes)}")

        # 组与组之间随机等待，避免连续请求太快
        time.sleep(random.uniform(3.0, 5.0))

    if use_cache:
        merged_cache = cache_data.copy()
        merged_cache.update(result_map)
        save_cache(merged_cache)

    return result_map


def get_realtime_fund_flow(stock_code: str, retry: int = 3, sleep_sec: float = 2.0):
    """
    单只股票获取函数。
    为了兼容旧 main.py 保留。
    内部实际调用批量函数。
    """
    result = get_realtime_fund_flow_batch(
        [stock_code],
        group_size=1,
        retry=retry,
        use_cache=True,
    )

    return result.get(to_full_code(stock_code))


def realtime_fund_score(fund_data):
    """
    实时资金流评分：-10 到 +10 分。

    正分：主力资金流入、超大单流入
    负分：主力资金流出、超大单流出
    """

    if not fund_data:
        return 0

    score = 0

    main_net = fund_data.get("main_net") or 0
    main_ratio = fund_data.get("main_ratio") or 0
    super_net = fund_data.get("super_net") or 0
    super_ratio = fund_data.get("super_ratio") or 0
    small_net = fund_data.get("small_net") or 0

    # 主力净流入金额评分
    if main_net > 100_000_000:
        score += 4
    elif main_net > 50_000_000:
        score += 3
    elif main_net > 10_000_000:
        score += 2
    elif main_net > 0:
        score += 1
    elif main_net < -100_000_000:
        score -= 4
    elif main_net < -50_000_000:
        score -= 3
    elif main_net < -10_000_000:
        score -= 2
    elif main_net < 0:
        score -= 1

    # 主力净占比评分
    if main_ratio > 10:
        score += 3
    elif main_ratio > 5:
        score += 2
    elif main_ratio > 0:
        score += 1
    elif main_ratio < -10:
        score -= 3
    elif main_ratio < -5:
        score -= 2
    elif main_ratio < 0:
        score -= 1

    # 超大单评分
    if super_net > 0 and super_ratio > 5:
        score += 2
    elif super_net > 0:
        score += 1
    elif super_net < 0 and super_ratio < -5:
        score -= 2
    elif super_net < 0:
        score -= 1

    # 散户小单结构
    if small_net < 0 and main_net > 0:
        score += 1
    elif small_net > 0 and main_net < 0:
        score -= 1

    return max(-10, min(score, 10))