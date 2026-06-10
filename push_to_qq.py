#!/usr/bin/env python3
"""QQ机器人推送模块"""

import requests
from config import QQ_PUSH_CONFIG


def push_to_qq(content):
    """推送内容到 QQ/飞书/钉钉 Webhook"""

    webhook_url = QQ_PUSH_CONFIG.get("webhook_url", "")

    if not webhook_url:
        print("未配置 webhook_url，跳过QQ推送。")
        return False

    try:
        payload = {
            "msgtype": "text",
            "text": {
                "content": content
            }
        }

        response = requests.post(webhook_url, json=payload, timeout=10)

        if response.status_code == 200:
            print("推送成功。")
            return True

        print(f"推送失败，状态码: {response.status_code}")
        print(response.text)
        return False

    except Exception as e:
        print(f"推送异常: {e}")
        return False


if __name__ == "__main__":
    test_content = "股票分析师AI测试推送"
    push_to_qq(test_content)
