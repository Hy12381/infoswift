#!/usr/bin/env python
"""检查文章数据格式"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article

# 获取文章4
article = Article.objects.get(id=4)

print("=" * 60)
print("文章ID:", article.id)
print("标题:", article.title)
print("=" * 60)

print("\n1. AI分类 (ai_categories):")
print("  类型:", type(article.ai_categories))
print("  值:", article.ai_categories)
print("  是否为列表:", isinstance(article.ai_categories, list))

print("\n2. 命名实体 (entities):")
print("  类型:", type(article.entities))
print("  值:", article.entities)
print("  是否为字典:", isinstance(article.entities, dict))

if isinstance(article.entities, dict):
    print("\n  实体详情:")
    for entity_type, entity_list in article.entities.items():
        print(f"    {entity_type}: {entity_list}")

print("\n3. 关键词 (keywords):")
print("  类型:", type(article.keywords))
print("  数量:", len(article.keywords) if article.keywords else 0)
if article.keywords:
    print("  前3个:", article.keywords[:3])

print("\n" + "=" * 60)
