#!/usr/bin/env python
"""
手动触发RSS新闻抓取
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.tasks import fetch_rss_feeds

if __name__ == '__main__':
    print("🚀 开始抓取RSS新闻...")
    print("⚠️  注意：这将触发异步任务，需要Celery worker运行")
    print("   如果Celery未运行，任务将被加入队列等待执行\n")
    
    # 触发抓取任务
    result = fetch_rss_feeds.delay()
    
    print(f"✅ 抓取任务已触发")
    print(f"   任务ID: {result.id}")
    print(f"\n💡 提示:")
    print(f"   1. 确保Celery worker正在运行: celery -A config worker -l info")
    print(f"   2. 查看任务状态: python manage.py shell")
    print(f"      >>> from celery.result import AsyncResult")
    print(f"      >>> result = AsyncResult('{result.id}')")
    print(f"      >>> result.status")
    print(f"   3. 等待5-10分钟让所有AI分析任务完成")
