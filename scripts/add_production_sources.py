#!/usr/bin/env python
"""
添加生产环境的优质 RSS 源
用于快速填充新闻数据库
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Source, Tag

def add_production_sources():
    """添加生产环境的 RSS 源"""
    
    # 确保标签存在
    tags = {}
    tag_names = ['科技', '财经', '体育', '娱乐', '政治', '社会', '教育', '健康']
    for tag_name in tag_names:
        tag, created = Tag.objects.get_or_create(
            name=tag_name,
            defaults={'slug': tag_name.lower()}
        )
        tags[tag_name] = tag
        if created:
            print(f"✅ 创建标签: {tag_name}")
    
    # 优质中文 RSS 源列表
    sources = [
        # === 权威官媒 ===
        {
            'name': '人民网',
            'rss_url': 'http://www.people.com.cn/rss/politics.xml',
            'homepage': 'http://www.people.com.cn',
            'tag': '政治',
            'description': '人民网时政频道'
        },
        {
            'name': '新华网',
            'rss_url': 'http://www.xinhuanet.com/politics/news_politics.xml',
            'homepage': 'http://www.xinhuanet.com',
            'tag': '政治',
            'description': '新华网时政频道'
        },

        # === 门户网站 ===
        {
            'name': '新浪新闻',
            'rss_url': 'http://rss.sina.com.cn/news/china/focus15.xml',
            'homepage': 'https://news.sina.com.cn',
            'tag': '社会',
            'description': '新浪国内要闻'
        },
        {
            'name': '网易新闻',
            'rss_url': 'http://news.163.com/special/00011K6L/rss_newstop.xml',
            'homepage': 'https://news.163.com',
            'tag': '社会',
            'description': '网易新闻中心'
        },
        {
            'name': '腾讯新闻',
            'rss_url': 'https://news.qq.com/newsgn/rss_newsgn.xml',
            'homepage': 'https://news.qq.com',
            'tag': '社会',
            'description': '腾讯新闻国内资讯'
        },

        # === 科技类 ===
        {
            'name': '36氪',
            'rss_url': 'https://36kr.com/feed',
            'homepage': 'https://36kr.com',
            'tag': '科技',
            'description': '科技创业资讯'
        },
        {
            'name': 'IT之家',
            'rss_url': 'https://www.ithome.com/rss/',
            'homepage': 'https://www.ithome.com',
            'tag': '科技',
            'description': 'IT科技新闻'
        },
        {
            'name': '少数派',
            'rss_url': 'https://sspai.com/feed',
            'homepage': 'https://sspai.com',
            'tag': '科技',
            'description': '数字生活方式'
        },
        {
            'name': '虎嗅网',
            'rss_url': 'https://www.huxiu.com/rss/0.xml',
            'homepage': 'https://www.huxiu.com',
            'tag': '科技',
            'description': '科技商业资讯'
        },
        
        # 财经类
        {
            'name': '新浪财经',
            'rss_url': 'https://finance.sina.com.cn/roll/index.d.html',
            'homepage': 'https://finance.sina.com.cn',
            'tag': '财经',
            'description': '财经新闻'
        },
        {
            'name': '华尔街见闻',
            'rss_url': 'https://wallstreetcn.com/news/global',
            'homepage': 'https://wallstreetcn.com',
            'tag': '财经',
            'description': '全球财经资讯'
        },
        
        # 综合类
        {
            'name': '知乎日报',
            'rss_url': 'https://daily.zhihu.com/rss',
            'homepage': 'https://daily.zhihu.com',
            'tag': '社会',
            'description': '知乎精选内容'
        },
        {
            'name': 'BBC中文网',
            'rss_url': 'https://feeds.bbci.co.uk/zhongwen/simp/rss.xml',
            'homepage': 'https://www.bbc.com/zhongwen/simp',
            'tag': '社会',
            'description': '国际新闻'
        },
        {
            'name': '澎湃新闻',
            'rss_url': 'https://www.thepaper.cn/rss.jsp',
            'homepage': 'https://www.thepaper.cn',
            'tag': '社会',
            'description': '时政与思想'
        },
        
        # 科学类
        {
            'name': '果壳网',
            'rss_url': 'https://www.guokr.com/rss/',
            'homepage': 'https://www.guokr.com',
            'tag': '科技',
            'description': '科学传播'
        },
        
        # 设计类
        {
            'name': '优设网',
            'rss_url': 'https://www.uisdc.com/feed',
            'homepage': 'https://www.uisdc.com',
            'tag': '科技',
            'description': '设计师学习平台'
        },
    ]
    
    added_count = 0
    updated_count = 0
    
    for source_data in sources:
        tag_name = source_data.pop('tag')
        description = source_data.pop('description')
        
        source, created = Source.objects.update_or_create(
            rss_url=source_data['rss_url'],
            defaults={
                'name': source_data['name'],
                'homepage': source_data.get('homepage'),
                'default_tag': tags.get(tag_name),
                'is_active': True
            }
        )
        
        if created:
            print(f"✅ 添加源: {source.name} ({description})")
            added_count += 1
        else:
            print(f"🔄 更新源: {source.name}")
            updated_count += 1
    
    print(f"\n📊 统计:")
    print(f"  新增: {added_count} 个")
    print(f"  更新: {updated_count} 个")
    print(f"  总计: {Source.objects.filter(is_active=True).count()} 个激活的RSS源")
    
    print(f"\n💡 提示:")
    print(f"  1. 运行抓取任务: python manage.py crawl_news")
    print(f"  2. 或等待定时任务自动执行（每小时一次）")
    print(f"  3. 建议首次运行后等待5-10分钟让AI分析完成")

if __name__ == '__main__':
    print("🚀 开始添加生产环境 RSS 源...\n")
    add_production_sources()
    print("\n✅ 完成！")
