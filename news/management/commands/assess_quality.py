"""
批量运行质量评估任务的管理命令
"""
from django.core.management.base import BaseCommand
from django.db.models import Q
from news.models import Article, Summary
from news.tasks import assess_article_quality, assess_summary_quality
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = '批量运行质量评估任务'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            choices=['article', 'summary', 'all'],
            default='all',
            help='评估类型: article(文章), summary(摘要), all(全部)'
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=None,
            help='限制评估数量'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='强制重新评估已有质量分数的项目'
        )

    def handle(self, *args, **options):
        assess_type = options['type']
        limit = options['limit']
        force = options['force']

        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('开始批量质量评估'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write('')

        # 评估文章质量
        if assess_type in ['article', 'all']:
            self._assess_articles(limit, force)
            self.stdout.write('')

        # 评估摘要质量
        if assess_type in ['summary', 'all']:
            self._assess_summaries(limit, force)
            self.stdout.write('')

        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('批量质量评估完成'))
        self.stdout.write(self.style.SUCCESS('=' * 60))

    def _assess_articles(self, limit, force):
        """评估文章质量"""
        self.stdout.write(self.style.WARNING('评估文章质量...'))

        # 查询需要评估的文章
        if force:
            articles = Article.objects.all()
        else:
            articles = Article.objects.filter(
                Q(quality_score__isnull=True) | Q(quality_score=0)
            )

        if limit:
            articles = articles[:limit]

        total = articles.count()
        self.stdout.write(f'找到 {total} 篇文章需要评估')

        if total == 0:
            self.stdout.write(self.style.WARNING('没有文章需要评估'))
            return

        # 触发Celery任务
        success_count = 0
        for article in articles:
            try:
                assess_article_quality.delay(article.id)
                success_count += 1
                self.stdout.write(
                    f'  ✓ 已触发文章评估任务: {article.id} - {article.title[:50]}'
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'  ✗ 触发文章评估任务失败: {article.id} - {e}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'✅ 成功触发 {success_count}/{total} 个文章质量评估任务'
            )
        )

    def _assess_summaries(self, limit, force):
        """评估摘要质量"""
        self.stdout.write(self.style.WARNING('评估摘要质量...'))

        # 查询需要评估的摘要
        if force:
            summaries = Summary.objects.select_related('article').all()
        else:
            summaries = Summary.objects.select_related('article').filter(
                Q(quality_score__isnull=True) | Q(quality_score=0)
            )

        if limit:
            summaries = summaries[:limit]

        total = summaries.count()
        self.stdout.write(f'找到 {total} 条摘要需要评估')

        if total == 0:
            self.stdout.write(self.style.WARNING('没有摘要需要评估'))
            return

        # 触发Celery任务
        success_count = 0
        for summary in summaries:
            try:
                assess_summary_quality.delay(summary.id)
                success_count += 1
                self.stdout.write(
                    f'  ✓ 已触发摘要评估任务: {summary.id} - {summary.article.title[:50]}'
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'  ✗ 触发摘要评估任务失败: {summary.id} - {e}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'✅ 成功触发 {success_count}/{total} 个摘要质量评估任务'
            )
        )
