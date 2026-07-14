#!/usr/bin/env python
"""
测试模板上下文中的article.summary
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.shortcuts import get_object_or_404
from news.models import Article

def test_template_context():
    """模拟article_detail视图的上下文"""
    print("=" * 60)
    print("测试模板上下文")
    print("=" * 60)
    
    # 模拟视图查询
    article = get_object_or_404(
        Article.objects.select_related('source', 'summary').prefetch_related('tags'),
        pk=4
    )
    
    print(f"\n文章对象:")
    print(f"  - ID: {article.id}")
    print(f"  - 标题: {article.title}")
    
    # 测试在模板中会如何判断
    print(f"\n模板条件测试:")
    print(f"  - article.summary 存在: {hasattr(article, 'summary')}")
    
    # 尝试访问summary
    try:
        summary = article.summary
        print(f"  - article.summary 值: {summary}")
        print(f"  - bool(article.summary): {bool(summary)}")
        print(f"  - if article.summary 会通过: True")
        
        # 检查summary的属性
        print(f"\nSummary属性:")
        print(f"  - ID: {summary.id}")
        print(f"  - method: {summary.method}")
        print(f"  - summary_text: {summary.summary_text[:50]}...")
        print(f"  - upvotes: {summary.upvotes}")
        print(f"  - downvotes: {summary.downvotes}")
        
    except Exception as e:
        print(f"  - 访问article.summary时出错: {type(e).__name__}: {e}")
        print(f"  - if article.summary 会通过: False")
    
    # 检查_state
    print(f"\n对象状态:")
    print(f"  - article._state.db: {article._state.db}")
    
    print("\n" + "=" * 60)

if __name__ == '__main__':
    test_template_context()
