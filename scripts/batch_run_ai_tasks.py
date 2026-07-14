"""
批量运行AI分析任务
"""

import os
import sys
import django
import time

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from news.tasks import analyze_sentiment, extract_entities, extract_keywords


def main():
    """主函数"""
    print("\n" + "="*70)
    print("  批量运行AI分析任务")
    print("="*70 + "\n")
    
    articles = Article.objects.all()
    total = articles.count()
    
    print(f"总文章数: {total}\n")
    
    # 1. 批量情感分析
    print("="*70)
    print("1. 批量情感分析")
    print("="*70)
    
    sentiment_articles = articles.filter(sentiment__isnull=True)
    print(f"需要分析的文章数: {sentiment_articles.count()}")
    
    for i, article in enumerate(sentiment_articles, 1):
        print(f"\n[{i}/{sentiment_articles.count()}] 分析文章: {article.title}")
        try:
            analyze_sentiment(article.id)
            print("  ✓ 完成")
        except Exception as e:
            print(f"  ✗ 失败: {e}")
        time.sleep(1)  # 避免过快
    
    # 2. 批量实体提取
    print("\n" + "="*70)
    print("2. 批量实体提取")
    print("="*70)
    
    # 查找没有实体或实体为空的文章
    from django.db.models import Q
    entities_articles = articles.filter(Q(entities__isnull=True) | Q(entities={}))
    print(f"需要提取的文章数: {entities_articles.count()}")
    
    for i, article in enumerate(entities_articles, 1):
        print(f"\n[{i}/{entities_articles.count()}] 提取文章: {article.title}")
        try:
            extract_entities(article.id)
            print("  ✓ 完成")
        except Exception as e:
            print(f"  ✗ 失败: {e}")
        time.sleep(1)
    
    # 3. 批量关键词提取
    print("\n" + "="*70)
    print("3. 批量关键词提取")
    print("="*70)
    
    # 查找没有关键词或关键词为空的文章
    keywords_articles = articles.filter(Q(keywords__isnull=True) | Q(keywords=[]))
    print(f"需要提取的文章数: {keywords_articles.count()}")
    
    for i, article in enumerate(keywords_articles, 1):
        print(f"\n[{i}/{keywords_articles.count()}] 提取文章: {article.title}")
        try:
            extract_keywords(article.id)
            print("  ✓ 完成")
        except Exception as e:
            print(f"  ✗ 失败: {e}")
        time.sleep(1)
    
    # 最终统计
    print("\n" + "="*70)
    print("最终统计")
    print("="*70 + "\n")
    
    articles = Article.objects.all()
    total = articles.count()
    
    sentiment_count = articles.filter(sentiment__isnull=False).count()
    entities_count = articles.filter(entities__isnull=False).exclude(entities={}).count()
    keywords_count = articles.filter(keywords__isnull=False).exclude(keywords=[]).count()
    
    print(f"情感分析覆盖率: {sentiment_count}/{total} ({sentiment_count/total*100:.1f}%)")
    print(f"实体提取覆盖率: {entities_count}/{total} ({entities_count/total*100:.1f}%)")
    print(f"关键词提取覆盖率: {keywords_count}/{total} ({keywords_count/total*100:.1f}%)")
    
    print("\n" + "="*70)
    print("✓ 批量AI分析任务完成！")
    print("="*70 + "\n")


if __name__ == '__main__':
    main()
