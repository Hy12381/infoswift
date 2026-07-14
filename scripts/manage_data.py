#!/usr/bin/env python
"""
智能数据管理脚本
1. 检查数据库容量，如果不足自动触发抓取
2. 清理过期数据（超过90天）
"""
import os
import sys
import time
import django
from datetime import timedelta
from django.utils import timezone

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Source
from news.tasks import fetch_one_source

def clean_old_data(days=90):
    """清理过期数据"""
    cutoff_date = timezone.now() - timedelta(days=days)
    deleted_count, _ = Article.objects.filter(published_at__lt=cutoff_date).delete()
    print(f"🧹 已清理 {deleted_count} 篇超过 {days} 天的旧文章")

def check_and_fetch(min_count=1000):
    """检查并抓取数据"""
    current_count = Article.objects.count()
    print(f"📊 当前文章数量: {current_count}")
    
    if current_count < min_count:
        print(f"⚠️ 文章数量不足 {min_count} 篇，触发自动抓取...")
        sources = Source.objects.filter(is_active=True)
        print(f"Found {sources.count()} active sources.")
        
        for source in sources:
            print(f"📥 正在抓取源: {source.name}...")
            try:
                # 使用 apply() 同步执行任务，确保测试前数据已就绪
                fetch_one_source.apply(args=[source.id])
            except Exception as e:
                print(f"❌ 抓取源 {source.name} 失败: {e}")
            
        print("✅ 增量抓取完成")
        final_count = Article.objects.count()
        print(f"📈 更新后文章数量: {final_count}")
    else:
        print("✅ 文章数量充足，无需抓取")

if __name__ == '__main__':
    print("🚀 启动智能数据管理...")
    clean_old_data()
    check_and_fetch()
    print("✨ 完成所有管理任务")
