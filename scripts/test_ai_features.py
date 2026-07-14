"""
测试AI功能脚本
"""
import os
import sys
import django

# 添加项目根目录到路径
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Source, Tag, Summary
from django.utils import timezone


def create_test_article():
    """创建测试文章"""
    print("=== 创建测试文章 ===")
    
    # 创建或获取标签
    tag, _ = Tag.objects.get_or_create(
        slug='tech',
        defaults={'name': '科技'}
    )
    
    # 创建或获取RSS源
    source, _ = Source.objects.get_or_create(
        name='测试源',
        defaults={
            'rss_url': 'https://example.com/rss',
            'homepage': 'https://example.com',
            'default_tag': tag
        }
    )
    
    # 创建测试文章
    article = Article.objects.create(
        source=source,
        title='人工智能技术在医疗领域的应用取得重大突破',
        url='https://example.com/article/1',
        content_text='''
        近日，一项关于人工智能在医疗诊断领域的研究取得了重大突破。
        研究团队开发的AI系统能够准确识别多种疾病的早期症状，准确率高达95%。
        这项技术的应用将大大提高医疗诊断的效率和准确性，为患者提供更好的医疗服务。
        专家表示，人工智能技术正在改变传统医疗行业，未来将有更多创新应用出现。
        该系统已经在多家医院进行试点，获得了医生和患者的一致好评。
        研究团队计划在未来一年内将这项技术推广到更多医疗机构。
        ''',
        language='zh',
        published_at=timezone.now(),
        simhash=123456789012345
    )
    
    article.tags.add(tag)
    
    print(f"✓ 创建文章: {article.title} (ID: {article.id})")
    return article


def test_classification(article):
    """测试文章分类"""
    print("\n=== 测试文章分类 ===")
    
    try:
        from services.ai.classification import get_classification_service
        
        service = get_classification_service()
        
        if not service.is_available():
            print("⚠ 文章分类服务未配置")
            return
        
        categories = service.classify(article.content_text)
        print(f"✓ 分类结果: {categories}")
        
        # 保存到数据库
        import json
        article.ai_categories = json.dumps(categories, ensure_ascii=False)
        article.save()
        print(f"✓ 分类已保存到数据库")
        
    except Exception as e:
        print(f"✗ 分类测试失败: {e}")


def test_sentiment(article):
    """测试情感分析"""
    print("\n=== 测试情感分析 ===")
    
    try:
        from services.ai.sentiment import get_sentiment_service
        
        service = get_sentiment_service()
        
        if not service.is_available():
            print("⚠ 情感分析服务未配置")
            return
        
        sentiment, score = service.analyze(article.content_text)
        print(f"✓ 情感分析结果: {sentiment}, 分数: {score:.2f}")
        
        # 保存到数据库
        article.sentiment = sentiment
        article.sentiment_score = score
        article.save()
        print(f"✓ 情感分析结果已保存到数据库")
        
    except Exception as e:
        print(f"✗ 情感分析测试失败: {e}")


def test_summary(article):
    """测试摘要生成"""
    print("\n=== 测试摘要生成 ===")
    
    try:
        from services.summary import SummaryService
        
        service = SummaryService()
        result = service.generate_summary(article)
        
        print(f"✓ 摘要方法: {result['method']}")
        print(f"✓ 摘要长度: {result['char_len']}字符")
        print(f"✓ 摘要内容: {result['summary_text'][:100]}...")
        
        # 保存到数据库
        Summary.objects.update_or_create(
            article=article,
            defaults={
                'method': result['method'],
                'model_name': result['model_name'],
                'summary_text': result['summary_text'],
                'char_len': result['char_len'],
            }
        )
        print(f"✓ 摘要已保存到数据库")
        
    except Exception as e:
        print(f"✗ 摘要生成测试失败: {e}")


def main():
    """主函数"""
    print("=" * 60)
    print("AI功能测试")
    print("=" * 60)
    
    # 创建测试文章
    article = create_test_article()
    
    # 测试各项AI功能
    test_classification(article)
    test_sentiment(article)
    test_summary(article)
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
    
    # 显示最终结果
    article.refresh_from_db()
    print(f"\n文章ID: {article.id}")
    print(f"标题: {article.title}")
    print(f"AI分类: {article.ai_categories}")
    print(f"情感: {article.sentiment} ({article.sentiment_score:.2f})")
    
    try:
        summary = article.summary
        print(f"摘要方法: {summary.method}")
        print(f"摘要: {summary.summary_text[:100]}...")
    except:
        print("摘要: 未生成")


if __name__ == '__main__':
    main()
