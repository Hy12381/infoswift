import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Tag, Source

# 创建标签
tags_data = [
    {'name': '科技', 'slug': 'tech'},
    {'name': '财经', 'slug': 'finance'},
    {'name': '体育', 'slug': 'sports'},
    {'name': '娱乐', 'slug': 'entertainment'},
    {'name': '国际', 'slug': 'international'},
]

for tag_data in tags_data:
    tag, created = Tag.objects.get_or_create(
        slug=tag_data['slug'],
        defaults={'name': tag_data['name']}
    )
    if created:
        print(f'✓ 创建标签: {tag.name}')
    else:
        print(f'  标签已存在: {tag.name}')

# 创建 RSS 源
tech_tag = Tag.objects.get(slug='tech')

sources_data = [
    {
        'name': '36氪',
        'rss_url': 'https://36kr.com/feed',
        'homepage': 'https://36kr.com',
        'default_tag': tech_tag,
    },
]

for source_data in sources_data:
    source, created = Source.objects.get_or_create(
        rss_url=source_data['rss_url'],
        defaults={
            'name': source_data['name'],
            'homepage': source_data['homepage'],
            'default_tag': source_data['default_tag'],
        }
    )
    if created:
        print(f'✓ 创建 RSS 源: {source.name}')
    else:
        print(f'  RSS 源已存在: {source.name}')

print('\n✓ 测试数据创建完成')
