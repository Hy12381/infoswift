"""
Django管理命令：爬取新闻
"""
from django.core.management.base import BaseCommand
from services.news_crawler import NewsCrawler
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = '从配置的新闻源爬取最新新闻'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--with-ai',
            action='store_true',
            help='爬取后立即进行AI分析',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('开始爬取新闻...'))
        
        crawler = NewsCrawler()
        
        if options['with_ai']:
            stats = crawler.crawl_and_process()
        else:
            stats = crawler.crawl()
        
        # 输出统计信息
        self.stdout.write(self.style.SUCCESS('\n爬取完成！'))
        self.stdout.write(f"总共获取: {stats['total_fetched']} 篇")
        self.stdout.write(f"新增文章: {stats['new_articles']} 篇")
        self.stdout.write(f"重复跳过: {stats['duplicates']} 篇")
        self.stdout.write(f"错误数量: {stats['errors']} 个")
        
        if 'queued_for_ai' in stats:
            self.stdout.write(f"已加入AI分析队列: {stats['queued_for_ai']} 篇")
