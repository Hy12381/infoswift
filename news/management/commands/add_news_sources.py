"""
添加真实的新闻RSS源
"""
from django.core.management.base import BaseCommand
from news.models import Source, Tag


class Command(BaseCommand):
    help = '添加真实的新闻RSS源到数据库'

    def handle(self, *args, **options):
        """执行命令"""
        self.stdout.write('开始添加新闻RSS源...')
        
        # 创建标签
        tags = {
            '科技': self.get_or_create_tag('科技', 'tech'),
            '财经': self.get_or_create_tag('财经', 'finance'),
            '综合': self.get_or_create_tag('综合', 'general'),
        }
        
        # RSS源列表
        sources_data = [
            {
                'name': '36氪',
                'rss_url': 'https://36kr.com/feed',
                'homepage': 'https://36kr.com',
                'tag': tags['科技'],
            },
            {
                'name': '爱范儿',
                'rss_url': 'https://www.ifanr.com/feed',
                'homepage': 'https://www.ifanr.com',
                'tag': tags['科技'],
            },
            {
                'name': '少数派',
                'rss_url': 'https://sspai.com/feed',
                'homepage': 'https://sspai.com',
                'tag': tags['科技'],
            },
            {
                'name': '虎嗅网',
                'rss_url': 'https://www.huxiu.com/rss/0.xml',
                'homepage': 'https://www.huxiu.com',
                'tag': tags['科技'],
            },
            {
                'name': 'IT之家',
                'rss_url': 'https://www.ithome.com/rss/',
                'homepage': 'https://www.ithome.com',
                'tag': tags['科技'],
            },
            {
                'name': '新浪科技',
                'rss_url': 'https://tech.sina.com.cn/rss/roll.xml',
                'homepage': 'https://tech.sina.com.cn',
                'tag': tags['科技'],
            },
            {
                'name': '新浪财经',
                'rss_url': 'https://finance.sina.com.cn/rss/roll.xml',
                'homepage': 'https://finance.sina.com.cn',
                'tag': tags['财经'],
            },
            {
                'name': '新浪新闻',
                'rss_url': 'https://news.sina.com.cn/rss/news.xml',
                'homepage': 'https://news.sina.com.cn',
                'tag': tags['综合'],
            },
        ]
        
        # 添加RSS源
        created_count = 0
        updated_count = 0
        
        for source_data in sources_data:
            source, created = Source.objects.update_or_create(
                rss_url=source_data['rss_url'],
                defaults={
                    'name': source_data['name'],
                    'homepage': source_data['homepage'],
                    'default_tag': source_data['tag'],
                    'is_active': True,
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'✓ 创建RSS源: {source.name}')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'○ 更新RSS源: {source.name}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n完成! 创建 {created_count} 个, 更新 {updated_count} 个RSS源'
            )
        )
        
        # 显示所有活跃的RSS源
        active_sources = Source.objects.filter(is_active=True)
        self.stdout.write(f'\n当前活跃的RSS源 ({active_sources.count()} 个):')
        for source in active_sources:
            self.stdout.write(f'  - {source.name}: {source.rss_url}')
    
    def get_or_create_tag(self, name, slug):
        """获取或创建标签"""
        tag, created = Tag.objects.get_or_create(
            slug=slug,
            defaults={'name': name}
        )
        if created:
            self.stdout.write(f'  创建标签: {name}')
        return tag
