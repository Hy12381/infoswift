"""
检查AI功能覆盖率
"""

import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article


def main():
    """主函数"""
    print("\n" + "="*70)
    print("  AI功能覆盖率检查")
    print("="*70 + "\n")
    
    articles = Article.objects.all()
    total = articles.count()
    
    print(f"总文章数: {total}\n")
    
    # 情感分析
    sentiment_count = articles.filter(sentiment__isnull=False).count()
    print(f"情感分析覆盖率: {sentiment_count}/{total} ({sentiment_count/total*100:.1f}%)")
    
    # 实体提取
    entities_count = articles.filter(entities__isnull=False).exclude(entities={}).count()
    print(f"实体提取覆盖率: {entities_count}/{total} ({entities_count/total*100:.1f}%)")
    
    # 关键词提取
    keywords_count = articles.filter(keywords__isnull=False).exclude(keywords=[]).count()
    print(f"关键词提取覆盖率: {keywords_count}/{total} ({keywords_count/total*100:.1f}%)")
    
    # AI分类
    classification_count = articles.exclude(ai_categories__in=["", "[]", None]).count()
    print(f"AI分类覆盖率: {classification_count}/{total} ({classification_count/total*100:.1f}%)")
    
    # 语义向量
    vector_count = articles.filter(semantic_vector__isnull=False).count()
    print(f"语义向量覆盖率: {vector_count}/{total} ({vector_count/total*100:.1f}%)")
    
    print("\n" + "="*70)
    
    # 列出未分析的文章
    print("\n未完成情感分析的文章:")
    for article in articles.filter(sentiment__isnull=True):
        print(f"  - [{article.id}] {article.title}")
    
    print("\n未完成实体提取的文章:")
    for article in articles.filter(entities__isnull=True):
        print(f"  - [{article.id}] {article.title}")
    
    print("\n未完成关键词提取的文章:")
    for article in articles.filter(keywords__isnull=True):
        print(f"  - [{article.id}] {article.title}")
    
    print("\n未完成AI分类的文章:")
    for article in articles.filter(ai_categories__in=["", "[]", None]):
        print(f"  - [{article.id}] {article.title}")


if __name__ == '__main__':
    main()
