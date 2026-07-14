"""
检查 MySQL 数据库中的数据
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Tag, Source, Summary, Profile
from django.contrib.auth.models import User

def check_database():
    """检查数据库中的数据"""
    print("=" * 60)
    print("MySQL 数据库数据检查")
    print("=" * 60)
    
    # 检查各个模型的数据量
    print(f"\n用户数: {User.objects.count()}")
    print(f"用户配置数: {Profile.objects.count()}")
    print(f"文章数: {Article.objects.count()}")
    print(f"标签数: {Tag.objects.count()}")
    print(f"RSS源数: {Source.objects.count()}")
    print(f"摘要数: {Summary.objects.count()}")
    
    # 显示最近的文章
    recent_articles = Article.objects.order_by('-created_at')[:5]
    if recent_articles:
        print(f"\n最近的 {len(recent_articles)} 篇文章:")
        for article in recent_articles:
            print(f"  - {article.title[:50]}... (创建时间: {article.created_at})")
    else:
        print("\n暂无文章数据")
    
    print("\n" + "=" * 60)
    print("MySQL 数据库连接正常,迁移已应用")
    print("=" * 60)

if __name__ == '__main__':
    check_database()
