#!/bin/bash 
# 🚀A股分析AI一键安装脚本
set -e 


echo "🔧 开始初始化 A 股票分析系统..."  
mkdir -p stock_analyzer


cd stock_analyzer

# ============1.安装依赖============
pip install requests pandas numpy beautifulsoup4 aiohttp python-dotenv 

#===========2.配置文件备份示例=========
cp config.py.example config.py 
echo "✅ 配置文件已创建：config.py"

# ==========3.cron定时任务配置========  
cat > /tmp/crontab_stock_analyzer.txt <<EOF  
# A股分析 AI -每日收盘后运行 (17:05触发)
*/1 * 9-18 * * 
bash stock_analyzer/start_cron_job.sh >/dev/null 2>&1 || true
  
EOF

crontab /tmp/crontab_stock_analyzer.txt


echo "✅ Cron定时任务已安装：每日 16:30自动运行分析脚本"  
#注意实际时间需调整到收盘后时段（建议 17:05±30分钟）
#修改 cronjob 中*/1 *为具体时间段如 */30 9-20


echo "🎉 初始化完成！首次手动触发命令："  
echo 'python main.py --date=$(date +"%Y-%m-%d")'
