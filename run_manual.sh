#!/bin/bash 
# 🚀A 股收盘后推荐系统 - 一键启动脚本

cd /Users/chenminfeng/.openclaw/workspace  
echo "🔍正在检查依赖安装..."


python stock_analyzer/main.py --date=$(date +"%Y-%m-%d") || true  

cat memory/ai_stock_run_$(date +%Y%m%d).log | head -30