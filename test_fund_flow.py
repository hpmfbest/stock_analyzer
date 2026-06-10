import akshare as ak
import time

def test_fund_flow(stock_code="601006", market="sh"):
    for i in range(3):
        try:
            print(f"第 {i+1} 次尝试获取资金流...")
            df = ak.stock_individual_fund_flow(stock=stock_code, market=market)
            print(df.tail())
            return df
        except Exception as e:
            print("获取失败：", e)
            time.sleep(3)

    print("连续 3 次失败，可能是东方财富接口暂时断开或限制访问。")
    return None

test_fund_flow()
