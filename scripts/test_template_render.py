#!/usr/bin/env python
"""
测试模板渲染
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.template import Template, Context
from django.shortcuts import get_object_or_404
from news.models import Article

def test_template_render():
    """测试模板渲染"""
    print("=" * 60)
    print("测试模板渲染")
    print("=" * 60)
    
    # 获取文章
    article = get_object_or_404(
        Article.objects.select_related('source', 'summary').prefetch_related('tags'),
        pk=4
    )
    
    # 创建简单的测试模板
    template_str = """
{% if article.summary %}
<div class="alert alert-info">
    <h5>AI 摘要</h5>
    <p>{{ article.summary.summary_text }}</p>
    <p>Upvotes: {{ article.summary.upvotes }}</p>
</div>
{% else %}
<div class="alert alert-warning">
    <p>没有摘要</p>
</div>
{% endif %}
    """
    
    template = Template(template_str)
    context = Context({
        'article': article,
        'user': None,
        'user_vote': None
    })
    
    rendered = template.render(context)
    
    print("\n渲染结果:")
    print(rendered)
    
    # 检查article.summary
    print("\n对象检查:")
    print(f"  - article: {article}")
    print(f"  - hasattr(article, 'summary'): {hasattr(article, 'summary')}")
    
    try:
        summary = article.summary
        print(f"  - article.summary: {summary}")
        print(f"  - summary.id: {summary.id}")
        print(f"  - summary.summary_text: {summary.summary_text[:50]}...")
    except Exception as e:
        print(f"  - 访问summary时出错: {e}")
    
    print("\n" + "=" * 60)

if __name__ == '__main__':
    test_template_render()
