"""
批量提取文章关键词脚本
"""

import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from news.tasks import extract_keywords


def main():
    """批量提取关键词"""
    print("开始批量提取关键词...")
    
    # 获取所有没有关键词的文章
    articles = Article.objects.filter(
        content_text__isnull=False,
        keywords__isnull=True
    ).exclude(content_text='')
    
    total = articles.count()
    print(f"找到 {total} 篇需要提取关键词的文章\n")
    
    if total == 0:
        print("✓ 所有文章都已提取关键词")
        return
    
    success_count = 0
    fail_count = 0
    
    for i, article in enumerate(articles, 1):
        try:
            print(f"[{i}/{total}] 处理: {article.title}")
            extract_keywords(article.id)
            
            # 检查是否成功
            article.refresh_from_db()
            if article.keywords:
                success_count += 1
                print(f"  ✓ 成功，提取 {len(article.keywords)} 个关键词")
                print(f"  关键词: {', '.join(article.keywords[:3])}...")
            else:
                fail_count += 1
                print(f"  ✗ 失败")
            
        except Exception as e:
            fail_count += 1
            print(f"  ✗ 错误: {e}")
    
    print(f"\n批量处理完成:")
    print(f"  成功: {success_count}")
    print(f"  失败: {fail_count}")
    
    # 统计信息
    total_articles = Article.objects.count()
    articles_with_keywords = Article.objects.filter(
        keywords__isnull=False
    ).exclude(keywords=[]).count()
    
    print(f"\n总体统计:")
    print(f"  总文章数: {total_articles}")
    print(f"  已提取关键词: {articles_with_keywords}")
    print(f"  覆盖率: {articles_with_keywords/total_articles*100:.1f}%")


if __name__ == '__main__':
    main()
