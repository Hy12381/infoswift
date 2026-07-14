"""
直接抓取脚本 - 绕过 Celery/Redis，同步执行 RSS 抓取
用法: python run_fetch_now.py [--source-id ID] [--limit N]
"""

import argparse
import os
import sys
import traceback
from datetime import datetime

import django

# ── 在 Django setup 前覆盖 Celery 结果后端，避免 Redis 连接 ──
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# 先初始化 Django，然后再 patch 设置
django.setup()

# Patch 掉 Redis result backend，改用内存后端（仅本次运行有效）
from django.conf import settings

settings.CELERY_RESULT_BACKEND = "cache+memory://"
settings.CELERY_BROKER_URL = "memory://"

# 重新配置 Celery app
from config.celery import app as celery_app

celery_app.conf.result_backend = "cache+memory://"
celery_app.conf.broker_url = "memory://"

# ── 正式导入业务模块 ──
from news.models import Article, Source
from services.content_fetcher import ContentFetcherService


def fetch_source_directly(source: Source, verbose: bool = True) -> dict:
    """
    直接调用 ContentFetcherService 抓取单个源，完全不经过 Celery
    """
    result = {
        "source_id": source.id,
        "source_name": source.name,
        "rss_url": source.rss_url,
        "success": False,
        "new_articles": 0,
        "total_fetched": 0,
        "error": None,
    }

    try:
        fetcher = ContentFetcherService()
        articles_data = fetcher.fetch_rss(source.rss_url)
        result["total_fetched"] = len(articles_data)

        saved = 0
        for item in articles_data:
            # 去重：已存在相同 URL 则跳过
            if Article.objects.filter(url=item.get("url", "")).exists():
                continue

            try:
                Article.objects.create(
                    source=source,
                    title=item.get("title", "无标题")[:500],
                    url=item.get("url", ""),
                    content=item.get("content", ""),
                    summary=item.get("summary", "")[:500],
                    published_at=item.get("published_at"),
                    author=item.get("author", "")[:200],
                    image_url=item.get("image_url", "")[:500]
                    if item.get("image_url")
                    else "",
                )
                saved += 1
            except Exception as e:
                if verbose:
                    print(f"    ⚠ 保存文章失败: {e}")
                continue

        result["new_articles"] = saved
        result["success"] = True

    except Exception as e:
        result["error"] = str(e)
        if verbose:
            traceback.print_exc()

    return result


def run(source_id: int = None, limit: int = None, verbose: bool = True):
    """
    主入口：遍历所有活跃 RSS 源并抓取
    """
    start_time = datetime.now()
    print("=" * 60)
    print(f"  InfoSwift RSS 手动抓取")
    print(f"  开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 查询要抓取的源
    qs = Source.objects.filter(is_active=True).exclude(name="测试源")
    if source_id:
        qs = qs.filter(id=source_id)
    if limit:
        qs = qs[:limit]

    sources = list(qs)
    if not sources:
        print("⚠ 没有找到符合条件的活跃 RSS 源")
        return

    print(f"\n共找到 {len(sources)} 个 RSS 源待抓取\n")

    before_total = Article.objects.count()

    total_new = 0
    total_fetched = 0
    success_count = 0
    failed_sources = []

    for i, source in enumerate(sources, 1):
        print(f"[{i}/{len(sources)}] 抓取: {source.name}")
        print(f"       URL: {source.rss_url}")

        result = fetch_source_directly(source, verbose=verbose)

        if result["success"]:
            success_count += 1
            total_fetched += result["total_fetched"]
            total_new += result["new_articles"]
            print(
                f"       ✅ 获取 {result['total_fetched']} 条 | 新增 {result['new_articles']} 篇"
            )
        else:
            failed_sources.append(source.name)
            print(f"       ❌ 失败: {result['error']}")

        print()

    after_total = Article.objects.count()
    end_time = datetime.now()
    elapsed = (end_time - start_time).total_seconds()

    print("=" * 60)
    print(f"  抓取完成！耗时: {elapsed:.1f} 秒")
    print(f"  成功: {success_count} 个源 | 失败: {len(failed_sources)} 个源")
    print(f"  RSS 条目总获取: {total_fetched} 条")
    print(
        f"  数据库文章: {before_total} → {after_total} (新增 {after_total - before_total} 篇)"
    )
    if failed_sources:
        print(f"\n  失败的源:")
        for name in failed_sources:
            print(f"    - {name}")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="手动触发 RSS 抓取（不需要 Celery/Redis）"
    )
    parser.add_argument(
        "--source-id", type=int, default=None, help="只抓取指定 ID 的源"
    )
    parser.add_argument("--limit", type=int, default=None, help="限制最多抓取几个源")
    parser.add_argument("--quiet", action="store_true", help="减少输出信息")
    args = parser.parse_args()

    run(
        source_id=args.source_id,
        limit=args.limit,
        verbose=not args.quiet,
    )
