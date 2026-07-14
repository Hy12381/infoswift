#!/usr/bin/env python
"""
测试AI分类过滤功能
"""
import os
import sys
import django
import json

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article

def test_classification_filter():
    """测试AI分类过滤功能"""
    print("=" * 60)
    print("测试 AI 分类过滤功能")
    print("=" * 60)
    
    # 1. 统计已分类文章
    total_articles = Article.objects.count()
    categorized_articles = Article.objects.exclude(
        ai_categories__isnull=True
    ).exclude(ai_categories='')
    categorized_count = categorized_articles.count()
    
    print(f"\n📊 文章统计:")
    print(f"  总文章数: {total_articles}")
    print(f"  已分类文章数: {categorized_count}")
    print(f"  分类覆盖率: {categorized_count/total_articles*100:.1f}%" if total_articles > 0 else "  分类覆盖率: 0%")
    
    # 2. 统计各分类的文章数
    print(f"\n📈 分类分布:")
    category_stats = {}
    for article in categorized_articles:
        try:
            categories = json.loads(article.ai_categories)
            for category in categories:
                category_stats[category] = category_stats.get(category, 0) + 1
        except:
            pass
    
    if category_stats:
        sorted_stats = sorted(category_stats.items(), key=lambda x: x[1], reverse=True)
        for category, count in sorted_stats:
            percentage = count / categorized_count * 100
            print(f"  {category}: {count} 篇 ({percentage:.1f}%)")
    else:
        print("  暂无分类数据")
    
    # 3. 测试按分类过滤
    if category_stats:
        print(f"\n🔍 测试分类过滤:")
        test_category = sorted_stats[0][0]  # 选择文章数最多的分类
        filtered_articles = Article.objects.filter(
            ai_categories__icontains=test_category
        )
        print(f"  测试分类: {test_category}")
        print(f"  过滤结果: {filtered_articles.count()} 篇文章")
        
        # 显示前3篇
        print(f"\n  前3篇文章:")
        for i, article in enumerate(filtered_articles[:3], 1):
            categories = json.loads(article.ai_categories) if article.ai_categories else []
            print(f"    {i}. [{article.id}] {article.title[:40]}...")
            print(f"       分类: {', '.join(categories)}")
    
    # 4. 测试API过滤参数
    print(f"\n🌐 API 过滤测试:")
    if category_stats:
        test_category = sorted_stats[0][0]
        print(f"  测试 URL: /api/articles/?ai_category={test_category}")
        print(f"  预期结果: 返回包含 '{test_category}' 分类的文章")
    
    print("\n" + "=" * 60)
    print("✅ 测试完成")
    print("=" * 60)

if __name__ == '__main__':
    test_classification_filter()
