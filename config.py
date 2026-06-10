"""股票分析配置"""

# 市场范围：只分析 A 股 60 和 00 开头股票
MARKET = "A"

# 股票池文件
STOCK_LIST_FILE = "memory/A_stock_pools.json"

# 报告目录
REPORT_DIR = "memory"

# 最少推荐数量
MIN_STOCK_COUNT_FOR_TOP_PICKS = 3

# 最多推荐数量
MAX_STOCK_COUNT_FOR_TOP_PICKS = 5

# QQ 推送配置
QQ_PUSH_CONFIG = {
    "webhook_url": "",
    "channel_type": "webhook",
}

# 本地大模型配置，后续接 Ollama 用
OLLAMA_CONFIG = {
    "enabled": False,
    "model": "qwen2.5:7b",
    "url": "http://localhost:11434/api/generate",
}
