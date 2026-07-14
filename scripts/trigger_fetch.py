#!/usr/bin/env python
"""手动触发RSS抓取（同步执行）"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Source, Article, Summary
from services.content_fetcher import ContentFetcherService
from services.deduplication import DeduplicationService
from services.summary import SummaryService
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# 初始化服务
fetcher = ContentFetcherService()
dedup = DeduplicationService()
summarizer = SummaryService()

print("开始抓取RSS源...")

# 获取所有活跃的RSS源
sources = Source.objects.filter(is_active=True)
print(f"找到 {sources.count()} 个活跃的RSS源")

for source in sources:
    print(f"\n正在抓取: {source.name} ({source.rss_url})")
    
    try:
        # 抓取RSS
        entries = fetcher.fetch_rss_feed(source.rss_url, max_entries=10)
        
        if not entries:
            print(f"  未找到文章条目")
            continue
            
        print(f"  找到 {len(entries)} 篇文章")
        
        # 处理文章
        for entry in entries:
            try:
                title = entry.get('title', '无标题')
                url = entry.get('link', '')
                
                if not url:
                    continue
                
                # 检查URL是否已存在
                if Article.objects.filter(url=url).exists():
                    print(f"  跳过（已存在）: {title[:30]}...")
                    continue
                
                print(f"  处理: {title[:30]}...")
                
                # 抓取正文
                content_text, content_html = fetcher.extract_content(url)
                
                if not content_text or len(content_text) < 50:
                    print(f"    无法获取正文或内容过短")
                    continue
                
                # 检测语言
                language = fetcher.detect_language(content_text)
                
                # 检查去重
                simhash_value = dedup.calculate_simhash(content_text)
                if dedup.is_duplicate(simhash_value):
                    print(f"    跳过（重复内容）")
                    continue
                
                # 创建文章
                article = Article.objects.create(
                    source=source,
                    title=title,
                    url=url,
                    author=entry.get('author', ''),
                    published_at=datetime.now(),
                    language=language,
                    content_text=content_text,
                    content_html=content_html or '',
                    simhash=simhash_value
                )
                
                # 添加默认标签
                if source.default_tag:
                    article.tags.add(source.default_tag)
                
                print(f"    ✓ 文章已保存 (ID: {article.id})")
                
                # 生成摘要
                try:
                    summary_text, method, model_name = summarizer.generate_summary(
                        content_text, language
                    )
                    
                    Summary.objects.create(
                        article=article,
                        method=method,
                        model_name=model_name or '',
                        summary_text=summary_text,
                        char_len=len(summary_text)
                    )
                    print(f"    ✓ 摘要已生成 ({method})")
                except Exception as e:
                    print(f"    摘要生成失败: {e}")
                
            except Exception as e:
                print(f"  处理文章失败: {e}")
                import traceback
                traceback.print_exc()
                continue
        
        # 更新最后抓取时间
        source.last_fetched_at = datetime.now()
        source.save()
        
    except Exception as e:
        print(f"  抓取失败: {e}")
        import traceback
        traceback.print_exc()
        continue

print("\n抓取完成!")
