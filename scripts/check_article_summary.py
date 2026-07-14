#!/usr/bin/env python
"""检查文章4是否有摘要"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Summary

# 查询文章4
article = Article.objects.get(id=4)
print(f"文章ID: {article.id}")
print(f"文章标题: {article.title}")

# 检查是否有摘要
try:
    summary = article.summary
    print(f"\n✅ 有摘要:")
    print(f"  - 摘要文本: {summary.summary_text[:100]}...")
    print(f"  - 方法: {summary.method}")
    print(f"  - 赞: {summary.upvotes}")
    print(f"  - 踩: {summary.downvotes}")
except Summary.DoesNotExist:
    print("\n❌ 没有摘要")
