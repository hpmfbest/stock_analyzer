#!/bin/bash 
# 🚀A 股推荐系统 -一键依赖安装

set -e 


echo "🔧 正在安装 A 股票分析所需 Python 库..."


pip install requests pandas numpy beautifulsoup4 aiohttp python-dotenv >/dev/null 

echo "✅ 所有 Python 依赖已安装！"  
