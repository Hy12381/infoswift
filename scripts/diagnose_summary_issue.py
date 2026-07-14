#!/usr/bin/env python
"""
诊断摘要显示问题的脚本
检查数据库中的Summary数据和Article-Summary关联
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Summary
from django.db import connection

def diagnose_summary_issue():
    """诊断摘要显示问题"""
    print("=" * 80)
    print("摘要显示问题诊断报告")
    print("=" * 80)
    
    # 1. 检查Summary表中的数据
    print("\n1. 检查Summary表数据:")
    print("-" * 80)
    summary_count = Summary.objects.count()
    print(f"   Summary表总记录数: {summary_count}")
    
    if summary_count > 0:
        print(f"\n   前5条Summary记录:")
        for summary in Summary.objects.all()[:5]:
            print(f"   - ID: {summary.id}, Article ID: {summary.article_id}, "
                  f"Method: {summary.method}, Upvotes: {summary.upvotes}, "
                  f"Downvotes: {summary.downvotes}")
            print(f"     Text: {summary.summary_text[:100]}...")
    
    # 2. 检查Article表中有summary的文章
    print("\n2. 检查Article-Summary关联:")
    print("-" * 80)
    articles_with_summary = Article.objects.filter(summary__isnull=False).count()
    total_articles = Article.objects.count()
    print(f"   总文章数: {total_articles}")
    print(f"   有摘要的文章数: {articles_with_summary}")
    print(f"   覆盖率: {articles_with_summary/total_articles*100:.2f}%")
    
    # 3. 测试select_related查询
    print("\n3. 测试select_related查询:")
    print("-" * 80)
    test_article_id = 4  # 测试报告中使用的文章ID
    
    try:
        article = Article.objects.select_related('summary').get(pk=test_article_id)
        print(f"   文章ID {test_article_id} 查询成功")
        print(f"   文章标题: {article.title}")
        
        # 检查summary属性
        print(f"\n   检查summary属性:")
        print(f"   - hasattr(article, 'summary'): {hasattr(article, 'summary')}")
        
        try:
            summary = article.summary
            print(f"   - article.summary 访问成功")
            print(f"   - Summary ID: {summary.id}")
            print(f"   - Summary Method: {summary.method}")
            print(f"   - Summary Text: {summary.summary_text[:100]}...")
            print(f"   - Upvotes: {summary.upvotes}, Downvotes: {summary.downvotes}")
        except Summary.DoesNotExist:
            print(f"   - article.summary 抛出 DoesNotExist 异常")
        except AttributeError as e:
            print(f"   - article.summary 抛出 AttributeError: {e}")
            
    except Article.DoesNotExist:
        print(f"   ❌ 文章ID {test_article_id} 不存在")
    
    # 4. 检查数据库外键约束
    print("\n4. 检查数据库外键约束:")
    print("-" * 80)
    with connection.cursor() as cursor:
        # 检查Summary表结构
        cursor.execute("DESCRIBE news_summary")
        columns = cursor.fetchall()
        print("   Summary表结构:")
        for col in columns:
            print(f"   - {col[0]}: {col[1]} {col[2]} {col[3]}")
        
        # 检查孤立的Summary记录（article_id不存在）
        cursor.execute("""
            SELECT COUNT(*) FROM news_summary s
            LEFT JOIN news_article a ON s.article_id = a.id
            WHERE a.id IS NULL
        """)
        orphan_count = cursor.fetchone()[0]
        print(f"\n   孤立的Summary记录数（article_id不存在）: {orphan_count}")
        
        # 检查重复的Summary记录（同一article_id有多条）
        cursor.execute("""
            SELECT article_id, COUNT(*) as cnt
            FROM news_summary
            GROUP BY article_id
            HAVING cnt > 1
        """)
        duplicates = cursor.fetchall()
        if duplicates:
            print(f"\n   ⚠️ 发现重复的Summary记录:")
            for article_id, count in duplicates:
                print(f"   - Article ID {article_id}: {count} 条Summary记录")
        else:
            print(f"\n   ✅ 没有重复的Summary记录")
    
    # 5. 模拟视图上下文
    print("\n5. 模拟视图上下文:")
    print("-" * 80)
    try:
        article = Article.objects.select_related('summary').get(pk=test_article_id)
        context = {
            'article': article,
        }
        
        print(f"   context['article']: {context['article']}")
        print(f"   context['article'].id: {context['article'].id}")
        print(f"   context['article'].title: {context['article'].title}")
        
        # 模拟模板条件判断
        print(f"\n   模拟模板条件判断:")
        if hasattr(article, 'summary'):
            try:
                summary = article.summary
                print(f"   ✅ {{% if article.summary %}} 应该为 True")
                print(f"   - Summary存在: {summary}")
            except Summary.DoesNotExist:
                print(f"   ❌ {{% if article.summary %}} 会抛出 DoesNotExist")
        else:
            print(f"   ❌ article没有summary属性")
            
    except Exception as e:
        print(f"   ❌ 模拟失败: {e}")
    
    # 6. 建议修复方案
    print("\n6. 建议修复方案:")
    print("-" * 80)
    print("   基于诊断结果，建议以下修复方案:")
    print("   1. 在视图中显式检查summary是否存在")
    print("   2. 将summary数据显式传递到模板上下文")
    print("   3. 添加try-except处理Summary.DoesNotExist异常")
    print("   4. 添加详细的日志记录")
    print("   5. 考虑使用prefetch_related代替select_related")
    
    print("\n" + "=" * 80)
    print("诊断完成")
    print("=" * 80)

if __name__ == '__main__':
    diagnose_summary_issue()
