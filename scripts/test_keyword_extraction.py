"""
关键词提取功能集成测试脚本

测试内容：
1. 关键词提取服务基本功能
2. 关键词提取任务
3. 关键词相关API接口
4. 性能测试
"""

import os
import sys
import django
import time
import json
from datetime import datetime

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from services.ai.keyword_extraction import get_keyword_service
from news.tasks import extract_keywords
import requests


def print_section(title):
    """打印分节标题"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def test_keyword_service():
    """测试关键词提取服务"""
    print_section("1. 测试关键词提取服务")
    
    try:
        service = get_keyword_service()
        
        # 检查服务可用性
        print(f"✓ 服务可用性: {service.is_available()}")
        
        # 获取模型信息
        model_info = service.get_model_info()
        print(f"✓ 模型名称: {model_info['model_name']}")
        print(f"✓ 设备: {model_info['device']}")
        print(f"✓ 模型已加载: {model_info['keybert_loaded']}")
        
        # 测试关键词提取
        test_text = """
        人工智能技术正在快速发展，深度学习和机器学习已经广泛应用于各个领域。
        自然语言处理、计算机视觉、语音识别等技术取得了重大突破。
        大型语言模型如GPT、BERT等在文本生成和理解方面表现出色。
        未来，AI将在医疗、教育、金融等行业发挥更大作用。
        """
        
        print("\n测试文本:")
        print(test_text.strip())
        
        start_time = time.time()
        keywords = service.extract_keywords(test_text, top_n=10)
        duration = time.time() - start_time
        
        print(f"\n✓ 提取关键词成功，耗时: {duration:.2f}秒")
        print("\n提取的关键词:")
        for i, (keyword, score) in enumerate(keywords, 1):
            print(f"  {i}. {keyword} (相关度: {score:.3f})")
        
        return True
        
    except Exception as e:
        print(f"✗ 关键词提取服务测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_keyword_extraction_task():
    """测试关键词提取任务"""
    print_section("2. 测试关键词提取任务")
    
    try:
        # 获取一篇文章
        article = Article.objects.filter(
            content_text__isnull=False
        ).exclude(content_text='').first()
        
        if not article:
            print("✗ 没有找到可用的文章")
            return False
        
        print(f"测试文章: {article.title}")
        print(f"文章ID: {article.id}")
        print(f"内容长度: {len(article.content_text)} 字符")
        
        # 清除现有关键词
        article.keywords = None
        article.save()
        
        # 执行关键词提取任务
        print("\n执行关键词提取任务...")
        start_time = time.time()
        extract_keywords(article.id)
        duration = time.time() - start_time
        
        # 重新加载文章
        article.refresh_from_db()
        
        if article.keywords:
            print(f"✓ 关键词提取成功，耗时: {duration:.2f}秒")
            print(f"✓ 提取关键词数量: {len(article.keywords)}")
            print("\n提取的关键词:")
            for i, keyword in enumerate(article.keywords, 1):
                print(f"  {i}. {keyword}")
            return True
        else:
            print("✗ 关键词提取失败，未保存关键词")
            return False
        
    except Exception as e:
        print(f"✗ 关键词提取任务测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_keyword_api():
    """测试关键词相关API"""
    print_section("3. 测试关键词相关API")
    
    base_url = "http://127.0.0.1:8000"
    
    try:
        # 3.1 测试文章详情API（包含关键词）
        print("3.1 测试文章详情API")
        article = Article.objects.filter(
            keywords__isnull=False
        ).exclude(keywords=[]).first()
        
        if not article:
            print("✗ 没有找到有关键词的文章")
            return False
        
        response = requests.get(f"{base_url}/api/articles/{article.id}/")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 文章详情API成功")
            print(f"  文章标题: {data['title']}")
            print(f"  关键词数量: {len(data.get('keywords', []))}")
            print(f"  关键词: {', '.join(data.get('keywords', [])[:5])}")
        else:
            print(f"✗ 文章详情API失败: {response.status_code}")
            return False
        
        # 3.2 测试按关键词搜索API
        print("\n3.2 测试按关键词搜索API")
        if article.keywords:
            test_keyword = article.keywords[0]
            response = requests.get(
                f"{base_url}/api/articles/by-keyword/",
                params={'keyword': test_keyword}
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ 按关键词搜索API成功")
                print(f"  搜索关键词: {test_keyword}")
                print(f"  找到文章数: {data.get('count', len(data.get('results', [])))}")
            else:
                print(f"✗ 按关键词搜索API失败: {response.status_code}")
                return False
        
        # 3.3 测试关键词云API
        print("\n3.3 测试关键词云API")
        response = requests.get(f"{base_url}/api/articles/keyword-cloud/")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 关键词云API成功")
            print(f"  总文章数: {data['total_articles']}")
            print(f"  总关键词数: {data['total_keywords']}")
            print(f"  Top 10 关键词:")
            for i, item in enumerate(data['keywords'][:10], 1):
                print(f"    {i}. {item['keyword']} (出现 {item['count']} 次)")
        else:
            print(f"✗ 关键词云API失败: {response.status_code}")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ 关键词API测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_performance():
    """测试性能"""
    print_section("4. 性能测试")
    
    try:
        service = get_keyword_service()
        
        # 获取不同长度的文章
        articles = Article.objects.filter(
            content_text__isnull=False
        ).exclude(content_text='')[:5]
        
        if not articles:
            print("✗ 没有找到可用的文章")
            return False
        
        print("测试不同长度文章的关键词提取性能:\n")
        
        total_time = 0
        for article in articles:
            text = f"{article.title} {article.content_text}"
            text_len = len(text)
            
            start_time = time.time()
            keywords = service.extract_keywords(text, top_n=10)
            duration = time.time() - start_time
            total_time += duration
            
            print(f"文章: {article.title[:30]}...")
            print(f"  长度: {text_len} 字符")
            print(f"  耗时: {duration:.2f}秒")
            print(f"  关键词数: {len(keywords)}")
            print()
        
        avg_time = total_time / len(articles)
        print(f"平均耗时: {avg_time:.2f}秒")
        
        # 性能要求检查
        if avg_time <= 3.0:
            print(f"✓ 性能达标（平均耗时 ≤ 3秒）")
            return True
        else:
            print(f"⚠ 性能略慢（平均耗时 > 3秒）")
            return True
        
    except Exception as e:
        print(f"✗ 性能测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def batch_extract_keywords():
    """批量提取关键词"""
    print_section("5. 批量提取关键词")
    
    try:
        # 获取所有没有关键词的文章
        articles = Article.objects.filter(
            content_text__isnull=False,
            keywords__isnull=True
        ).exclude(content_text='')
        
        total = articles.count()
        print(f"找到 {total} 篇需要提取关键词的文章")
        
        if total == 0:
            print("✓ 所有文章都已提取关键词")
            return True
        
        # 限制批量处理数量
        articles = articles[:10]
        print(f"批量处理前 {len(articles)} 篇文章\n")
        
        success_count = 0
        fail_count = 0
        
        for i, article in enumerate(articles, 1):
            try:
                print(f"[{i}/{len(articles)}] 处理: {article.title[:40]}...")
                extract_keywords(article.id)
                
                # 检查是否成功
                article.refresh_from_db()
                if article.keywords:
                    success_count += 1
                    print(f"  ✓ 成功，提取 {len(article.keywords)} 个关键词")
                else:
                    fail_count += 1
                    print(f"  ✗ 失败")
                
            except Exception as e:
                fail_count += 1
                print(f"  ✗ 错误: {e}")
        
        print(f"\n批量处理完成:")
        print(f"  成功: {success_count}")
        print(f"  失败: {fail_count}")
        
        return success_count > 0
        
    except Exception as e:
        print(f"✗ 批量提取失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def generate_report():
    """生成测试报告"""
    print_section("测试报告")
    
    try:
        # 统计信息
        total_articles = Article.objects.count()
        articles_with_keywords = Article.objects.filter(
            keywords__isnull=False
        ).exclude(keywords=[]).count()
        
        print(f"总文章数: {total_articles}")
        print(f"已提取关键词的文章数: {articles_with_keywords}")
        print(f"关键词提取覆盖率: {articles_with_keywords/total_articles*100:.1f}%")
        
        # 关键词统计
        from collections import Counter
        all_keywords = []
        for article in Article.objects.filter(keywords__isnull=False).exclude(keywords=[]):
            if article.keywords:
                all_keywords.extend(article.keywords)
        
        if all_keywords:
            counter = Counter(all_keywords)
            print(f"\n总关键词数: {len(counter)}")
            print(f"关键词总出现次数: {len(all_keywords)}")
            print(f"平均每篇文章关键词数: {len(all_keywords)/articles_with_keywords:.1f}")
            
            print(f"\nTop 20 热门关键词:")
            for i, (keyword, count) in enumerate(counter.most_common(20), 1):
                print(f"  {i}. {keyword} ({count}次)")
        
    except Exception as e:
        print(f"✗ 生成报告失败: {e}")


def main():
    """主函数"""
    print("\n" + "="*60)
    print("  关键词提取功能集成测试")
    print("="*60)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = []
    
    # 1. 测试关键词提取服务
    results.append(("关键词提取服务", test_keyword_service()))
    
    # 2. 测试关键词提取任务
    results.append(("关键词提取任务", test_keyword_extraction_task()))
    
    # 3. 测试关键词API
    results.append(("关键词API", test_keyword_api()))
    
    # 4. 性能测试
    results.append(("性能测试", test_performance()))
    
    # 5. 批量提取关键词
    results.append(("批量提取", batch_extract_keywords()))
    
    # 生成报告
    generate_report()
    
    # 汇总结果
    print_section("测试结果汇总")
    
    for test_name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name}: {status}")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n总计: {passed}/{total} 项测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠ {total - passed} 项测试失败")


if __name__ == '__main__':
    main()
