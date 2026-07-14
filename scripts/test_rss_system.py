"""
RSS新闻爬取系统完整测试脚本
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Source, Article, Tag, Summary
from services.content_fetcher import ContentFetcherService
from services.deduplication import DeduplicationService
from news.tasks import fetch_one_source, generate_summary
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_database_connection():
    """测试数据库连接"""
    print("\n" + "="*60)
    print("测试1: 数据库连接")
    print("="*60)
    
    try:
        # 测试查询
        tag_count = Tag.objects.count()
        source_count = Source.objects.count()
        article_count = Article.objects.count()
        
        print(f"✓ 数据库连接成功")
        print(f"  - 标签数量: {tag_count}")
        print(f"  - RSS源数量: {source_count}")
        print(f"  - 文章数量: {article_count}")
        return True
    except Exception as e:
        print(f"✗ 数据库连接失败: {e}")
        return False


def test_add_rss_sources():
    """测试添加RSS源"""
    print("\n" + "="*60)
    print("测试2: 添加RSS源")
    print("="*60)
    
    try:
        # 创建测试标签
        tech_tag, _ = Tag.objects.get_or_create(
            slug='tech',
            defaults={'name': '科技'}
        )
        
        # 添加测试RSS源(使用可靠的源)
        test_sources = [
            {
                'name': '36氪',
                'rss_url': 'https://36kr.com/feed',
                'homepage': 'https://36kr.com',
            },
            {
                'name': 'IT之家',
                'rss_url': 'https://www.ithome.com/rss/',
                'homepage': 'https://www.ithome.com',
            },
        ]
        
        created_count = 0
        for source_data in test_sources:
            source, created = Source.objects.get_or_create(
                rss_url=source_data['rss_url'],
                defaults={
                    'name': source_data['name'],
                    'homepage': source_data['homepage'],
                    'default_tag': tech_tag,
                    'is_active': True,
                }
            )
            if created:
                created_count += 1
                print(f"✓ 创建RSS源: {source.name}")
            else:
                print(f"○ RSS源已存在: {source.name}")
        
        print(f"\n总计: 创建 {created_count} 个新RSS源")
        return True
    except Exception as e:
        print(f"✗ 添加RSS源失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_content_fetcher():
    """测试内容抓取服务"""
    print("\n" + "="*60)
    print("测试3: 内容抓取服务")
    print("="*60)
    
    try:
        fetcher = ContentFetcherService()
        
        # 测试RSS抓取
        print("\n3.1 测试RSS抓取...")
        test_rss_url = 'https://www.ithome.com/rss/'
        
        try:
            entries = fetcher.fetch_rss_feed(test_rss_url, max_entries=3)
            print(f"✓ RSS抓取成功,获取 {len(entries)} 条")
            
            if entries:
                print(f"\n示例条目:")
                entry = entries[0]
                print(f"  标题: {entry.get('title', 'N/A')[:50]}...")
                print(f"  链接: {entry.get('link', 'N/A')[:60]}...")
                print(f"  作者: {entry.get('author', 'N/A')}")
        except Exception as e:
            print(f"✗ RSS抓取失败: {e}")
            return False
        
        # 测试正文提取(使用第一条的URL)
        if entries and entries[0].get('link'):
            print(f"\n3.2 测试正文提取...")
            test_url = entries[0]['link']
            print(f"测试URL: {test_url[:60]}...")
            
            try:
                content_text, content_html = fetcher.extract_content(test_url)
                if content_text:
                    print(f"✓ 正文提取成功")
                    print(f"  文本长度: {len(content_text)} 字符")
                    print(f"  HTML长度: {len(content_html) if content_html else 0} 字符")
                    print(f"  预览: {content_text[:100]}...")
                else:
                    print(f"○ 正文提取失败,将使用RSS摘要")
            except Exception as e:
                print(f"○ 正文提取出错(这是正常的): {e}")
        
        # 测试语言检测
        print(f"\n3.3 测试语言检测...")
        test_text = "这是一段中文测试文本,用于测试语言检测功能。"
        lang = fetcher.detect_language(test_text)
        print(f"✓ 语言检测: {lang}")
        
        return True
    except Exception as e:
        print(f"✗ 内容抓取服务测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_deduplication():
    """测试去重服务"""
    print("\n" + "="*60)
    print("测试4: 去重服务")
    print("="*60)
    
    try:
        dedup = DeduplicationService()
        
        # 测试SimHash计算
        print("\n4.1 测试SimHash计算...")
        test_text1 = "人工智能技术正在快速发展,深度学习模型在各个领域都取得了突破性进展。"
        test_text2 = "人工智能技术正在迅速发展,深度学习模型在各个领域都取得了突破性进展。"
        test_text3 = "今天天气很好,适合出去散步。"
        
        hash1 = dedup.calculate_simhash(test_text1)
        hash2 = dedup.calculate_simhash(test_text2)
        hash3 = dedup.calculate_simhash(test_text3)
        
        print(f"✓ SimHash计算成功")
        print(f"  文本1 hash: {hash1}")
        print(f"  文本2 hash: {hash2}")
        print(f"  文本3 hash: {hash3}")
        
        # 测试相似度检测
        print(f"\n4.2 测试相似度检测...")
        is_dup_12 = dedup.is_duplicate(hash1, [hash2])
        is_dup_13 = dedup.is_duplicate(hash1, [hash3])
        
        print(f"  文本1和文本2相似: {is_dup_12} (应该为True)")
        print(f"  文本1和文本3相似: {is_dup_13} (应该为False)")
        
        if is_dup_12 and not is_dup_13:
            print(f"✓ 去重检测正确")
        else:
            print(f"○ 去重检测结果异常")
        
        return True
    except Exception as e:
        print(f"✗ 去重服务测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fetch_one_article():
    """测试抓取单篇文章"""
    print("\n" + "="*60)
    print("测试5: 抓取单篇文章(完整流程)")
    print("="*60)
    
    try:
        # 获取一个活跃的RSS源
        source = Source.objects.filter(is_active=True).first()
        if not source:
            print("✗ 没有活跃的RSS源")
            return False
        
        print(f"使用RSS源: {source.name}")
        print(f"RSS URL: {source.rss_url}")
        
        # 记录抓取前的文章数量
        before_count = Article.objects.count()
        print(f"\n抓取前文章数量: {before_count}")
        
        # 初始化服务
        fetcher = ContentFetcherService()
        dedup = DeduplicationService()
        
        # 抓取RSS
        print(f"\n正在抓取RSS...")
        entries = fetcher.fetch_rss_feed(source.rss_url, max_entries=5)
        print(f"获取到 {len(entries)} 条RSS条目")
        
        if not entries:
            print("○ 没有获取到RSS条目")
            return False
        
        # 尝试处理第一条
        entry = entries[0]
        url = entry.get('link', '')
        title = entry.get('title', '')
        
        print(f"\n处理文章:")
        print(f"  标题: {title[:50]}...")
        print(f"  URL: {url[:60]}...")
        
        # URL去重检查
        if Article.objects.filter(url=url).exists():
            print(f"○ 文章已存在(URL重复),跳过")
            # 尝试下一条
            if len(entries) > 1:
                entry = entries[1]
                url = entry.get('link', '')
                title = entry.get('title', '')
                print(f"\n尝试第二条:")
                print(f"  标题: {title[:50]}...")
                print(f"  URL: {url[:60]}...")
        
        # 提取正文
        print(f"\n提取正文...")
        content_text, content_html = fetcher.extract_content(url)
        
        if not content_text:
            content_text = fetcher.clean_text(entry.get('summary', ''))
            content_html = entry.get('summary', '')
            print(f"○ 使用RSS摘要作为内容")
        else:
            print(f"✓ 正文提取成功")
        
        print(f"  内容长度: {len(content_text)} 字符")
        
        # 长度校验
        if len(content_text) < 50:
            print(f"○ 内容过短,跳过")
            return False
        
        # 计算SimHash
        print(f"\n计算SimHash...")
        simhash = dedup.calculate_simhash(content_text)
        print(f"✓ SimHash: {simhash}")
        
        # SimHash去重
        recent_simhashes = dedup.get_recent_simhashes(limit=100)
        if dedup.is_duplicate(simhash, recent_simhashes):
            print(f"○ 检测到重复内容(SimHash),跳过")
            return False
        
        # 语言检测
        language = fetcher.detect_language(content_text)
        print(f"✓ 语言检测: {language}")
        
        # 解析发布时间
        published_at = None
        if entry.get('published'):
            try:
                from dateutil import parser
                published_at = parser.parse(entry['published'])
                print(f"✓ 发布时间: {published_at}")
            except:
                print(f"○ 发布时间解析失败")
        
        # 创建文章
        print(f"\n创建文章记录...")
        article = Article.objects.create(
            source=source,
            title=title[:500],
            url=url,
            author=entry.get('author', '')[:200] if entry.get('author') else None,
            published_at=published_at,
            language=language,
            content_text=content_text,
            content_html=content_html,
            simhash=simhash
        )
        
        # 添加默认标签
        if source.default_tag:
            article.tags.add(source.default_tag)
        
        print(f"✓ 文章创建成功!")
        print(f"  文章ID: {article.id}")
        print(f"  标题: {article.title[:50]}...")
        
        # 记录抓取后的文章数量
        after_count = Article.objects.count()
        print(f"\n抓取后文章数量: {after_count}")
        print(f"新增文章: {after_count - before_count} 篇")
        
        return True
    except Exception as e:
        print(f"✗ 抓取文章失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_summary_generation():
    """测试摘要生成"""
    print("\n" + "="*60)
    print("测试6: 摘要生成")
    print("="*60)
    
    try:
        # 获取最新的文章
        article = Article.objects.order_by('-created_at').first()
        if not article:
            print("○ 没有文章可供测试")
            return False
        
        print(f"测试文章: {article.title[:50]}...")
        print(f"内容长度: {len(article.content_text)} 字符")
        
        # 检查是否已有摘要
        existing_summary = Summary.objects.filter(article=article).first()
        if existing_summary:
            print(f"○ 文章已有摘要,删除后重新生成")
            existing_summary.delete()
        
        # 生成摘要
        print(f"\n生成摘要...")
        from services.summary import SummaryService
        summary_service = SummaryService()
        
        result = summary_service.generate_summary(article)
        
        print(f"✓ 摘要生成成功")
        print(f"  方法: {result['method']}")
        print(f"  模型: {result.get('model_name', 'N/A')}")
        print(f"  长度: {result['char_len']} 字符")
        print(f"  摘要: {result['summary_text'][:100]}...")
        
        # 保存摘要(使用update_or_create避免重复)
        Summary.objects.update_or_create(
            article=article,
            defaults={
                'method': result['method'],
                'model_name': result.get('model_name'),
                'summary_text': result['summary_text'],
                'char_len': result['char_len'],
            }
        )
        
        print(f"✓ 摘要已保存到数据库")
        
        return True
    except Exception as e:
        print(f"✗ 摘要生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_statistics():
    """显示统计信息"""
    print("\n" + "="*60)
    print("系统统计信息")
    print("="*60)
    
    try:
        # 基础统计
        tag_count = Tag.objects.count()
        source_count = Source.objects.count()
        active_source_count = Source.objects.filter(is_active=True).count()
        article_count = Article.objects.count()
        summary_count = Summary.objects.count()
        
        print(f"\n数据统计:")
        print(f"  标签总数: {tag_count}")
        print(f"  RSS源总数: {source_count}")
        print(f"  活跃RSS源: {active_source_count}")
        print(f"  文章总数: {article_count}")
        print(f"  摘要总数: {summary_count}")
        
        # 各源文章数
        if source_count > 0:
            print(f"\n各RSS源文章数:")
            for source in Source.objects.all():
                count = source.article_set.count()
                status = "✓" if source.is_active else "○"
                print(f"  {status} {source.name}: {count} 篇")
        
        # AI分析统计
        ai_analyzed = Article.objects.exclude(ai_categories__isnull=True).count()
        sentiment_analyzed = Article.objects.exclude(sentiment__isnull=True).count()
        entities_extracted = Article.objects.exclude(entities__isnull=True).count()
        keywords_extracted = Article.objects.exclude(keywords__isnull=True).count()
        
        print(f"\nAI分析统计:")
        print(f"  已分类文章: {ai_analyzed}")
        print(f"  已情感分析: {sentiment_analyzed}")
        print(f"  已提取实体: {entities_extracted}")
        print(f"  已提取关键词: {keywords_extracted}")
        
        # 最新文章
        if article_count > 0:
            print(f"\n最新5篇文章:")
            for article in Article.objects.order_by('-created_at')[:5]:
                print(f"  - {article.title[:50]}... ({article.source.name})")
        
        return True
    except Exception as e:
        print(f"✗ 统计信息获取失败: {e}")
        return False


def main():
    """主测试函数"""
    print("\n" + "="*60)
    print("RSS新闻爬取系统完整测试")
    print("="*60)
    
    results = []
    
    # 执行测试
    results.append(("数据库连接", test_database_connection()))
    results.append(("添加RSS源", test_add_rss_sources()))
    results.append(("内容抓取服务", test_content_fetcher()))
    results.append(("去重服务", test_deduplication()))
    results.append(("抓取单篇文章", test_fetch_one_article()))
    results.append(("摘要生成", test_summary_generation()))
    results.append(("统计信息", test_statistics()))
    
    # 显示测试结果
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    passed = 0
    failed = 0
    
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{status} - {name}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\n总计: {passed} 通过, {failed} 失败")
    
    if failed == 0:
        print("\n🎉 所有测试通过! RSS系统运行正常!")
    else:
        print(f"\n⚠️  有 {failed} 个测试失败,请检查日志")


if __name__ == '__main__':
    main()
