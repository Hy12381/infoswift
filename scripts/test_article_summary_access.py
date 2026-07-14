#!/usr/bin/env python
"""测试文章4的summary访问"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Summary

# 查询文章4
article = Article.objects.select_related('summary').get(id=4)
print(f"文章ID: {article.id}")
print(f"文章标题: {article.title}")

# 测试不同的访问方式
print("\n=== 测试1: 直接访问 article.summary ===")
try:
    summary = article.summary
    print(f"✅ 成功: {type(summary)}")
    print(f"  - 摘要文本: {summary.summary_text[:50]}...")
    print(f"  - 方法: {summary.method}")
    print(f"  - 赞: {summary.upvotes}")
    print(f"  - 踩: {summary.downvotes}")
except Summary.DoesNotExist:
    print("❌ Summary.DoesNotExist")
except AttributeError as e:
    print(f"❌ AttributeError: {e}")

print("\n=== 测试2: hasattr检查 ===")
print(f"hasattr(article, 'summary'): {hasattr(article, 'summary')}")

print("\n=== 测试3: 条件判断 ===")
if article.summary:
    print("✅ if article.summary: True")
else:
    print("❌ if article.summary: False")

print("\n=== 测试4: 查询Summary表 ===")
summary_exists = Summary.objects.filter(article_id=4).exists()
print(f"Summary.objects.filter(article_id=4).exists(): {summary_exists}")

if summary_exists:
    summary = Summary.objects.get(article_id=4)
    print(f"  - ID: {summary.id}")
    print(f"  - Article ID: {summary.article_id}")
    print(f"  - 摘要: {summary.summary_text[:50]}...")
