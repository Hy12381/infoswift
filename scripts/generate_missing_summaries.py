#!/usr/bin/env python
"""
为所有缺少摘要的文章生成摘要
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Summary
from services.summary import SummaryService

def generate_missing_summaries():
    """为缺少摘要的文章生成摘要"""
    print("=" * 80)
    print("为缺少摘要的文章生成摘要")
    print("=" * 80)
    
    # 查找没有摘要的文章
    articles_without_summary = Article.objects.filter(summary__isnull=True)
    total = articles_without_summary.count()
    
    print(f"\n找到 {total} 篇没有摘要的文章")
    
    if total == 0:
        print("所有文章都已有摘要!")
        return
    
    service = SummaryService()
    success_count = 0
    fail_count = 0
    
    for i, article in enumerate(articles_without_summary, 1):
        print(f"\n[{i}/{total}] 处理文章 ID={article.id}: {article.title[:50]}...")
        
        try:
            # 生成摘要 - generate_summary接受Article对象
            result = service.generate_summary(article)
            
            # 保存到数据库
            Summary.objects.create(
                article=article,
                method=result.get('method', 'textrank'),
                model_name=result.get('model_name'),
                summary_text=result['summary_text'],
                char_len=len(result['summary_text']),
                upvotes=0,
                downvotes=0
            )
            
            print(f"   ✅ 摘要生成成功 (方法: {result.get('method')}, 长度: {len(result['summary_text'])} 字符)")
            success_count += 1
            
        except Exception as e:
            print(f"   ❌ 摘要生成失败: {e}")
            fail_count += 1
    
    print("\n" + "=" * 80)
    print(f"摘要生成完成: 成功 {success_count} 篇, 失败 {fail_count} 篇")
    print("=" * 80)

if __name__ == '__main__':
    generate_missing_summaries()
