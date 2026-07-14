"""
批量提取所有文章的实体
"""

import os
import sys
import django
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

# 配置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from news.tasks import extract_entities


def main():
    """批量提取实体"""
    print("开始批量提取实体...")
    
    # 获取所有没有实体的文章
    articles = Article.objects.filter(
        entities__isnull=True
    ) | Article.objects.filter(entities={})
    
    total = articles.count()
    print(f"找到 {total} 篇文章需要提取实体")
    
    for i, article in enumerate(articles, 1):
        print(f"\n[{i}/{total}] 处理文章: {article.title}")
        
        try:
            extract_entities(article.id)
            print(f"  ✓ 提取成功")
        except Exception as e:
            print(f"  ✗ 提取失败: {e}")
    
    print("\n批量提取完成！")


if __name__ == '__main__':
    main()
