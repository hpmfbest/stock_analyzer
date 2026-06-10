import json
import time
import subprocess
import pandas as pd


# 让 pandas 打印完整列，避免中间显示 ...
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)


def get_market_id(stock_code: str) -> str:
    """
    东方财富 secid 市场编号：
    1 = 上海
    0 = 深圳
    """
    return "1" if stock_code.startswith("6") else "0"


def get_eastmoney_realtime_fund_by_curl(stock_code: str):
    """
    使用系统 curl 获取东方财富实时资金流。

    适合这种情况：
    - 终端手动 curl 能成功
    - Python requests 容易 RemoteDisconnected
    """

    market_id = get_market_id(stock_code)
    secid = f"{market_id}.{stock_code}"

    fields = "f57,f58,f43,f62,f184"

    url = (
        "https://push2.eastmoney.com/api/qt/stock/get"
        f"?secid={secid}"
        "&ut=fa5fd1943c7b386f172d6893dbfba10b"
        f"&fields={fields}"
        f"&_={int(time.time() * 1000)}"
    )

    try:
        cmd = [
            "curl",
            "-sS",
            "-L",
            "--http1.1",
            "--noproxy",
            "*",
            "--connect-timeout",
            "10",
            "--max-time",
            "20",
            "-H",
            (
                "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "-H",
            "Accept: application/json, text/plain, */*",
            "-H",
            "Accept-Language: zh-CN,zh;q=0.9,en;q=0.8",
            "-H",
            f"Referer: https://quote.eastmoney.com/{'sh' if market_id == '1' else 'sz'}{stock_code}.html",
            url,
        ]

        print(f"使用 curl 请求东方财富实时资金流：{stock_code}")
        print("curl URL：", url)

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=25,
        )

        print("curl returncode：", result.returncode)

        if result.stdout:
            print("curl stdout：", result.stdout[:500])

        if result.stderr:
            print("curl stderr：", result.stderr[:500])

        if result.returncode != 0:
            print("curl 执行失败，返回空表")
            return pd.DataFrame()

        text = result.stdout.strip()

        if not text:
            print("curl 返回空内容")
            return pd.DataFrame()

        try:
            data = json.loads(text)
        except Exception as e:
            print("JSON 解析失败：", e)
            print("原始返回内容：", text[:500])
            return pd.DataFrame()

        if not isinstance(data, dict):
            print("东方财富返回内容不是 JSON 字典")
            return pd.DataFrame()

        body = data.get("data")
        if not body:
            print("东方财富返回 data 为空：", data)
            return pd.DataFrame()

        result_row = {
            "代码": body.get("f57"),
            "名称": body.get("f58"),
            "最新价": body.get("f43"),
            "今开": body.get("f46"),
            "最高": body.get("f44"),
            "最低": body.get("f45"),
            "成交量": body.get("f47"),
            "成交额": body.get("f48"),
            "昨收": body.get("f60"),
            "主力净流入": body.get("f62"),
            "超大单净流入": body.get("f66"),
            "超大单净流入占比": body.get("f69"),
            "大单净流入": body.get("f72"),
            "大单净流入占比": body.get("f75"),
            "中单净流入": body.get("f78"),
            "中单净流入占比": body.get("f81"),
            "小单净流入": body.get("f84"),
            "小单净流入占比": body.get("f87"),
            "主力净流入占比": body.get("f184"),
        }

        df = pd.DataFrame([result_row])

        numeric_cols = [
    "最新价",
    "主力净流入",
    "主力净流入占比",
]

        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        # 东方财富价格字段通常放大 100 倍，需要还原
        price_cols = ["最新价", "今开", "最高", "最低", "昨收"]

        for col in price_cols:
            if col in df.columns:
                df[col] = df[col] / 100

        return df

    except subprocess.TimeoutExpired:
        print("curl 执行超时，返回空表")
        return pd.DataFrame()

    except Exception as e:
        print("curl 获取东方财富实时资金流失败：", e)
        return pd.DataFrame()


def calculate_realtime_fund_score(df):
    if df is None or df.empty:
        print("实时资金流数据为空，评分：0")
        return 0

    row = df.iloc[0]

    score = 5

    main_net = row.get("主力净流入", 0)
    main_ratio = row.get("主力净流入占比", 0)

    if pd.notna(main_net):
        if main_net > 0:
            score += 3
        else:
            score -= 3

    if pd.notna(main_ratio):
        if main_ratio > 0:
            score += 2
        else:
            score -= 2

    return min(10, max(0, score))


if __name__ == "__main__":
    stock_code = "601006"

    df = get_eastmoney_realtime_fund_by_curl(stock_code)

    print("实时资金流数据：")
    print(df)

    score = calculate_realtime_fund_score(df)
    print("实时资金流评分：", score)