#!/usr/bin/env python
"""测试视图上下文"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import RequestFactory
from news.views import article_detail
from django.contrib.auth.models import AnonymousUser

# 创建请求
factory = RequestFactory()
request = factory.get('/articles/4/')
request.user = AnonymousUser()

# 调用视图
response = article_detail(request, pk=4)

# 检查上下文
print("=" * 60)
print("视图响应状态码:", response.status_code)
print("=" * 60)

# 获取上下文
context = response.context_data if hasattr(response, 'context_data') else {}

print("\n上下文键:")
for key in context.keys():
    print(f"  - {key}")

print("\nai_categories_list:")
ai_categories_list = context.get('ai_categories_list', 'NOT FOUND')
print(f"  类型: {type(ai_categories_list)}")
print(f"  值: {ai_categories_list}")

print("\narticle.ai_categories:")
article = context.get('article')
if article:
    print(f"  类型: {type(article.ai_categories)}")
    print(f"  值: {article.ai_categories}")

print("\n" + "=" * 60)
