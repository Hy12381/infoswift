#!/usr/bin/env python
"""
测试文章摘要关系
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Summary

def test_summary_relation():
    """测试文章4的摘要关系"""
    print("=" * 60)
    print("测试文章摘要关系")
    print("=" * 60)
    
    # 查询文章4
    try:
        article = Article.objects.select_related('summary').get(pk=4)
        print(f"\n✓ 文章ID: {article.id}")
        print(f"✓ 文章标题: {article.title}")
        
        # 检查是否有summary属性
        print(f"\n检查summary属性:")
        print(f"  - hasattr(article, 'summary'): {hasattr(article, 'summary')}")
        
        # 尝试访问summary
        try:
            summary = article.summary
            print(f"  - article.summary存在: True")
            print(f"  - Summary ID: {summary.id}")
            print(f"  - Summary方法: {summary.method}")
            print(f"  - Summary文本长度: {len(summary.summary_text)}")
            print(f"  - Upvotes: {summary.upvotes}")
            print(f"  - Downvotes: {summary.downvotes}")
            print(f"\n✓ 摘要关系正常")
            
        except Summary.DoesNotExist:
            print(f"  - article.summary不存在: Summary.DoesNotExist异常")
            print(f"\n✗ 文章没有关联的Summary对象")
            
            # 检查数据库中是否有这个summary
            summary_exists = Summary.objects.filter(article_id=4).exists()
            print(f"\n数据库检查:")
            print(f"  - Summary.objects.filter(article_id=4).exists(): {summary_exists}")
            
            if summary_exists:
                summary = Summary.objects.get(article_id=4)
                print(f"  - 数据库中存在Summary ID: {summary.id}")
                print(f"  - 但OneToOneField关系可能有问题")
        
    except Article.DoesNotExist:
        print(f"\n✗ 文章ID 4不存在")
    
    print("\n" + "=" * 60)

if __name__ == '__main__':
    test_summary_relation()
