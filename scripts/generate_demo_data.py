#!/usr/bin/env python
"""
生成演示数据
用于快速填充数据库以展示系统功能
"""
import os
import sys
import django
from datetime import datetime, timedelta
import random

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Source, Tag, Summary
from django.utils import timezone

def generate_demo_articles(count=50):
    """生成演示文章数据"""
    
    # 确保有标签
    tags = {}
    tag_names = ['科技', '财经', '体育', '娱乐', '政治', '社会', '教育', '健康']
    for tag_name in tag_names:
        tag, _ = Tag.objects.get_or_create(
            name=tag_name,
            defaults={'slug': tag_name.lower()}
        )
        tags[tag_name] = tag
    
    # 确保有源
    source, _ = Source.objects.get_or_create(
        name='演示数据源',
        defaults={
            'rss_url': 'https://demo.example.com/rss',
            'homepage': 'https://demo.example.com',
            'is_active': False  # 演示源不激活
        }
    )
    
    # 文章模板
    article_templates = [
        {
            'title': '人工智能技术在{领域}领域取得重大突破',
            'content': '近日，一项关于人工智能在{领域}的研究取得了重大突破。研究团队开发的AI系统能够准确识别多种{对象}，准确率高达95%。这项技术的应用将大大提高{领域}的效率和准确性。专家表示，人工智能技术正在改变传统{领域}行业，未来将有更多创新应用出现。',
            'tags': ['科技', '健康'],
            'sentiment': 'positive'
        },
        {
            'title': '{公司}发布最新{产品}，引领行业变革',
            'content': '{公司}今日正式发布了最新的{产品}。该产品采用了先进的技术，在性能、功能和用户体验方面都有显著提升。业内专家认为，这款产品将引领整个行业的发展方向，为用户带来全新的体验。市场反应积极，预计将取得良好的销售业绩。',
            'tags': ['科技', '财经'],
            'sentiment': 'positive'
        },
        {
            'title': '专家解读：{话题}对{领域}的影响',
            'content': '针对近期热议的{话题}，多位专家发表了看法。他们认为，这一{话题}将对{领域}产生深远影响。从短期来看，可能会带来一些挑战，但长期来看，将推动行业向更健康的方向发展。相关部门表示将密切关注事态发展，及时采取必要措施。',
            'tags': ['社会', '政治'],
            'sentiment': 'neutral'
        },
        {
            'title': '{地区}举办{活动}，吸引众多参与者',
            'content': '{地区}近日成功举办了{活动}。活动现场气氛热烈，吸引了来自各地的参与者。组织方表示，此次活动旨在促进交流、增进了解。参与者纷纷表示收获颇丰，期待未来有更多类似活动。活动取得了圆满成功，获得了广泛好评。',
            'tags': ['社会', '娱乐'],
            'sentiment': 'positive'
        },
        {
            'title': '研究发现：{发现}可能改变{领域}',
            'content': '一项最新研究发现，{发现}可能对{领域}产生重要影响。研究团队经过长期观察和实验，得出了这一结论。这一发现为{领域}的发展提供了新的思路和方向。学术界对此表示高度关注，认为这将推动相关领域的进一步研究。',
            'tags': ['科技', '教育'],
            'sentiment': 'neutral'
        },
    ]
    
    # 替换词库
    replacements = {
        '领域': ['医疗诊断', '金融分析', '教育培训', '交通管理', '环境监测', '农业生产'],
        '对象': ['疾病症状', '市场趋势', '学习模式', '交通状况', '污染源', '作物病虫害'],
        '公司': ['华为', '小米', '阿里巴巴', '腾讯', '字节跳动', '百度'],
        '产品': ['智能手机', '云服务平台', '人工智能芯片', '自动驾驶系统', '智能家居设备'],
        '话题': ['数字化转型', '绿色发展', '科技创新', '人才培养', '国际合作'],
        '地区': ['北京', '上海', '深圳', '杭州', '成都', '广州'],
        '活动': ['科技创新大会', '文化交流节', '体育赛事', '教育论坛', '创业峰会'],
        '发现': ['新型材料', '治疗方法', '学习机制', '能源技术', '生态规律'],
    }
    
    created_count = 0
    
    for i in range(count):
        # 随机选择模板
        template = random.choice(article_templates)
        
        # 替换占位符
        title = template['title']
        content = template['content']
        
        for key, values in replacements.items():
            if f'{{{key}}}' in title or f'{{{key}}}' in content:
                value = random.choice(values)
                title = title.replace(f'{{{key}}}', value)
                content = content.replace(f'{{{key}}}', value)
        
        # 生成随机时间（最近30天内）
        days_ago = random.randint(0, 30)
        published_at = timezone.now() - timedelta(days=days_ago, hours=random.randint(0, 23))
        
        # 创建文章
        article, created = Article.objects.get_or_create(
            url=f'https://demo.example.com/article/{i+1000}',
            defaults={
                'source': source,
                'title': title,
                'content_text': content,
                'published_at': published_at,
                'language': 'zh',
                'sentiment': template['sentiment'],
                'sentiment_score': random.uniform(0.6, 0.95) if template['sentiment'] == 'positive' else random.uniform(-0.3, 0.3),
            }
        )
        
        if created:
            # 添加标签
            for tag_name in template['tags']:
                if tag_name in tags:
                    article.tags.add(tags[tag_name])
            
            # 生成AI分类
            article.ai_categories = {
                random.choice(tag_names): round(random.uniform(0.4, 0.9), 2)
                for _ in range(random.randint(1, 3))
            }
            
            # 生成关键词
            article.keywords = [
                f"关键词{j+1}" for j in range(random.randint(3, 6))
            ]
            
            article.save()
            
            # 创建摘要
            Summary.objects.create(
                article=article,
                method='textrank',
                summary_text=content[:100] + '...',
                char_len=len(content[:100]),
            )
            
            created_count += 1
            if created_count % 10 == 0:
                print(f"✅ 已生成 {created_count} 篇文章...")
    
    print(f"\n📊 统计:")
    print(f"  新增文章: {created_count} 篇")
    print(f"  文章总数: {Article.objects.count()} 篇")
    print(f"\n💡 提示:")
    print(f"  演示数据已生成，可以在前端查看效果")
    print(f"  注意：这些是演示数据，不是真实新闻")

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='生成演示数据')
    parser.add_argument('--count', type=int, default=50, help='生成文章数量（默认50）')
    args = parser.parse_args()
    
    print(f"🚀 开始生成 {args.count} 篇演示文章...\n")
    generate_demo_articles(args.count)
    print("\n✅ 完成！")
