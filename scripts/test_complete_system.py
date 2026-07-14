"""
完整系统测试 - 基于AI的个性化新闻推荐系统
测试所有AI功能的集成
"""
import os
import sys
import django
import json

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Tag, Source, Summary
from services.ai.classification import get_classification_service
from services.ai.sentiment import get_sentiment_service
from services.summary import SummaryService

def test_complete_system():
    """测试完整的AI新闻推荐系统"""
    print("=" * 80)
    print("基于AI的个性化新闻推荐系统 - 完整测试")
    print("=" * 80)
    
    # 1. 检查数据库中的文章
    print("\n【1. 数据库状态检查】")
    print("-" * 80)
    article_count = Article.objects.count()
    print(f"文章总数: {article_count}")
    
    if article_count == 0:
        print("⚠️ 数据库中没有文章,创建测试文章...")
        create_test_article()
    
    # 获取最新的文章进行测试
    article = Article.objects.order_by('-created_at').first()
    
    if not article:
        print("❌ 无法获取测试文章")
        return False
    
    print(f"\n测试文章:")
    print(f"  标题: {article.title}")
    print(f"  内容长度: {len(article.content_text)} 字符")
    print(f"  创建时间: {article.created_at}")
    
    # 2. 测试文章分类功能
    print("\n【2. AI文章分类测试】")
    print("-" * 80)
    test_classification(article)
    
    # 3. 测试情感分析功能
    print("\n【3. AI情感分析测试】")
    print("-" * 80)
    test_sentiment_analysis(article)
    
    # 4. 测试摘要生成功能
    print("\n【4. AI摘要生成测试】")
    print("-" * 80)
    test_summary_generation(article)
    
    # 5. 显示完整的AI分析结果
    print("\n【5. 完整AI分析结果】")
    print("-" * 80)
    display_complete_analysis(article)
    
    # 6. 测试个性化推荐
    print("\n【6. 个性化推荐测试】")
    print("-" * 80)
    test_personalized_recommendation()
    
    print("\n" + "=" * 80)
    print("✅ 完整系统测试完成!")
    print("=" * 80)
    
    return True


def create_test_article():
    """创建测试文章"""
    # 确保有标签和源
    tag, _ = Tag.objects.get_or_create(
        slug='technology',
        defaults={'name': '科技'}
    )
    
    source, _ = Source.objects.get_or_create(
        name='测试新闻源',
        defaults={
            'rss_url': 'https://example.com/rss',
            'homepage': 'https://example.com',
            'default_tag': tag,
            'is_active': True
        }
    )
    
    # 创建测试文章
    article = Article.objects.create(
        source=source,
        title='人工智能技术在医疗领域的应用取得重大突破',
        url='https://example.com/ai-medical-breakthrough',
        content_text='''
        人工智能技术在医疗领域的应用取得重大突破,为患者带来了新的希望。
        
        近日,一项由国际顶尖研究团队开发的AI诊断系统在临床试验中表现出色,
        其诊断准确率达到95%以上,超过了传统诊断方法。该系统利用深度学习技术,
        能够快速分析医学影像,识别早期病变,为医生提供精准的诊断建议。
        
        这项技术的成功应用标志着医疗AI进入了新的发展阶段。专家表示,
        AI技术不仅能够提高诊断效率,还能减轻医生的工作负担,让更多患者
        获得及时有效的治疗。未来,随着技术的不断进步,AI将在更多医疗场景中
        发挥重要作用,推动医疗行业的数字化转型。
        
        业内人士认为,这一突破将为医疗行业带来革命性的变化,提升整体医疗
        服务质量,造福广大患者。
        ''',
        language='zh',
        simhash=12345678901234567890
    )
    
    article.tags.add(tag)
    print(f"✓ 创建测试文章: {article.title}")
    
    return article


def test_classification(article):
    """测试文章分类"""
    import time
    
    classification_service = get_classification_service()
    
    if not classification_service.is_available():
        print("⚠️ 文章分类服务未配置")
        return
    
    print(f"模型: {classification_service.model_name}")
    print(f"设备: {classification_service.device}")
    
    # 执行分类
    start_time = time.time()
    categories = classification_service.classify(article.content_text)
    duration = time.time() - start_time
    
    print(f"\n分类结果:")
    for category in categories:
        print(f"  - {category}")
    
    print(f"\n性能: {duration:.2f}秒")
    
    # 保存到数据库
    article.ai_categories = json.dumps(categories, ensure_ascii=False)
    article.save(update_fields=['ai_categories'])
    
    # 性能检查
    if duration <= 2.0:
        print(f"✓ 性能达标 (≤2秒)")
    else:
        print(f"⚠️ 性能未达标 (>{duration:.2f}秒)")


def test_sentiment_analysis(article):
    """测试情感分析"""
    import time
    
    sentiment_service = get_sentiment_service()
    
    if not sentiment_service.is_available():
        print("⚠️ 情感分析服务未配置")
        return
    
    print(f"模型: {sentiment_service.model_name}")
    print(f"设备: {sentiment_service.device}")
    
    # 执行情感分析
    start_time = time.time()
    sentiment, score = sentiment_service.analyze(article.content_text)
    duration = time.time() - start_time
    
    # 获取详细信息
    details = sentiment_service.analyze_with_details(article.content_text)
    
    print(f"\n情感分析结果:")
    print(f"  情感类型: {sentiment} {details['emoji']}")
    print(f"  情感分数: {score:.4f}")
    print(f"  中文标签: {details['label']}")
    
    print(f"\n性能: {duration:.2f}秒")
    
    # 保存到数据库
    article.sentiment = sentiment
    article.sentiment_score = score
    article.save(update_fields=['sentiment', 'sentiment_score'])
    
    # 性能检查
    if duration <= 2.0:
        print(f"✓ 性能达标 (≤2秒)")
    else:
        print(f"⚠️ 性能未达标 (>{duration:.2f}秒)")


def test_summary_generation(article):
    """测试摘要生成"""
    import time
    
    summary_service = SummaryService()
    
    # 检查是否已有摘要
    existing_summary = Summary.objects.filter(article=article).first()
    if existing_summary:
        print(f"已存在摘要:")
        print(f"  方法: {existing_summary.method}")
        print(f"  长度: {existing_summary.char_len} 字符")
        print(f"  内容: {existing_summary.summary_text}")
        return
    
    # 生成摘要
    start_time = time.time()
    result = summary_service.generate_summary(article)
    duration = time.time() - start_time
    
    print(f"摘要生成结果:")
    print(f"  方法: {result['method']}")
    print(f"  模型: {result.get('model_name', 'N/A')}")
    print(f"  长度: {result['char_len']} 字符")
    print(f"  内容: {result['summary_text']}")
    
    print(f"\n性能: {duration:.2f}秒")
    
    # 保存摘要
    Summary.objects.create(
        article=article,
        method=result['method'],
        model_name=result['model_name'],
        summary_text=result['summary_text'],
        char_len=result['char_len']
    )


def display_complete_analysis(article):
    """显示完整的AI分析结果"""
    # 重新加载文章以获取最新数据
    article.refresh_from_db()
    
    print(f"文章: {article.title}")
    print(f"\n1. AI分类:")
    if article.ai_categories:
        categories = json.loads(article.ai_categories)
        for cat in categories:
            print(f"   - {cat}")
    else:
        print("   未分类")
    
    print(f"\n2. 情感分析:")
    if article.sentiment:
        sentiment_emoji = {
            'positive': '[正面]',
            'neutral': '[中性]',
            'negative': '[负面]'
        }
        print(f"   情感: {article.sentiment} {sentiment_emoji.get(article.sentiment, '')}")
        print(f"   分数: {article.sentiment_score:.4f}")
    else:
        print("   未分析")
    
    print(f"\n3. 摘要:")
    summary = Summary.objects.filter(article=article).first()
    if summary:
        print(f"   方法: {summary.method}")
        print(f"   内容: {summary.summary_text}")
    else:
        print("   未生成")
    
    print(f"\n4. 其他信息:")
    print(f"   语言: {article.language}")
    print(f"   标签: {', '.join([tag.name for tag in article.tags.all()])}")


def test_personalized_recommendation():
    """测试个性化推荐"""
    from django.contrib.auth.models import User
    from news.models import Profile
    
    # 检查是否有用户
    user = User.objects.first()
    if not user:
        print("⚠️ 没有用户,跳过个性化推荐测试")
        return
    
    # 获取用户偏好
    try:
        profile = Profile.objects.get(user=user)
        preferred_tags = profile.preferred_tags.all()
        
        print(f"用户: {user.username}")
        print(f"偏好标签: {', '.join([tag.name for tag in preferred_tags])}")
        
        # 根据偏好推荐文章
        if preferred_tags.exists():
            recommended_articles = Article.objects.filter(
                tags__in=preferred_tags
            ).distinct()[:5]
            
            print(f"\n个性化推荐文章 ({recommended_articles.count()} 篇):")
            for i, article in enumerate(recommended_articles, 1):
                print(f"  {i}. {article.title}")
                if article.sentiment:
                    print(f"     情感: {article.sentiment}")
                if article.ai_categories:
                    cats = json.loads(article.ai_categories)
                    print(f"     分类: {', '.join(cats[:2])}")
        else:
            print("用户未设置偏好标签")
            
    except Profile.DoesNotExist:
        print("⚠️ 用户配置不存在")


if __name__ == '__main__':
    try:
        success = test_complete_system()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
