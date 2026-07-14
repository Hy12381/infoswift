#!/usr/bin/env python
"""
情感分析集成测试脚本

测试内容:
1. 情感分析任务执行
2. 情感筛选API
3. 情感统计API
4. 性能测试
"""

import os
import sys
import django
import time
import json

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from news.tasks import analyze_sentiment
from services.ai.sentiment import get_sentiment_service


def test_sentiment_analysis():
    """测试情感分析功能"""
    print("=" * 80)
    print("情感分析集成测试")
    print("=" * 80)
    
    # 1. 测试情感分析服务
    print("\n1. 测试情感分析服务")
    print("-" * 80)
    
    sentiment_service = get_sentiment_service()
    
    if not sentiment_service.is_available():
        print("❌ 情感分析服务未配置")
        return False
    
    print(f"✓ 情感分析服务已配置")
    print(f"  模型: {sentiment_service.model_name}")
    print(f"  设备: {sentiment_service.device}")
    
    # 2. 测试不同情感的文本
    print("\n2. 测试不同情感的文本")
    print("-" * 80)
    
    test_texts = [
        {
            'text': '这是一个非常好的消息！科技创新取得重大突破，为人类带来福音。',
            'expected': 'positive'
        },
        {
            'text': '今天天气不错，气温适宜，适合外出活动。',
            'expected': 'neutral'
        },
        {
            'text': '严重的安全事故导致多人伤亡，令人痛心。',
            'expected': 'negative'
        },
        {
            'text': '经济持续增长，就业率提高，人民生活水平不断改善。',
            'expected': 'positive'
        },
        {
            'text': '环境污染问题日益严重，威胁人类健康和生存。',
            'expected': 'negative'
        }
    ]
    
    correct_count = 0
    total_time = 0
    
    for i, test_case in enumerate(test_texts, 1):
        text = test_case['text']
        expected = test_case['expected']
        
        start_time = time.time()
        sentiment, score = sentiment_service.analyze(text)
        inference_time = time.time() - start_time
        total_time += inference_time
        
        is_correct = sentiment == expected
        if is_correct:
            correct_count += 1
            status = "✓"
        else:
            status = "✗"
        
        print(f"\n测试 {i}:")
        print(f"  文本: {text[:50]}...")
        print(f"  预期情感: {expected}")
        print(f"  实际情感: {sentiment}")
        print(f"  情感分数: {score:.2f}")
        print(f"  推理时间: {inference_time:.2f}秒")
        print(f"  结果: {status}")
    
    accuracy = correct_count / len(test_texts) * 100
    avg_time = total_time / len(test_texts)
    
    print(f"\n准确率: {accuracy:.1f}% ({correct_count}/{len(test_texts)})")
    print(f"平均推理时间: {avg_time:.2f}秒")
    
    # 3. 测试数据库中的文章
    print("\n3. 测试数据库中的文章")
    print("-" * 80)
    
    # 获取没有情感分析的文章
    articles_without_sentiment = Article.objects.filter(sentiment__isnull=True)[:5]
    
    if not articles_without_sentiment:
        print("✓ 所有文章都已完成情感分析")
        
        # 显示已分析的文章统计
        from django.db.models import Count
        sentiment_stats = Article.objects.filter(
            sentiment__isnull=False
        ).values('sentiment').annotate(count=Count('id'))
        
        print("\n情感分布:")
        for stat in sentiment_stats:
            sentiment = stat['sentiment']
            count = stat['count']
            emoji = {
                'positive': '😊',
                'neutral': '😐',
                'negative': '😞'
            }.get(sentiment, '❓')
            print(f"  {emoji} {sentiment}: {count}篇")
    else:
        print(f"发现 {articles_without_sentiment.count()} 篇未分析的文章，开始分析...")
        
        for article in articles_without_sentiment:
            print(f"\n分析文章: {article.title[:50]}...")
            
            start_time = time.time()
            analyze_sentiment(article.id)
            analysis_time = time.time() - start_time
            
            # 重新加载文章
            article.refresh_from_db()
            
            print(f"  情感: {article.sentiment}")
            print(f"  分数: {article.sentiment_score:.2f}")
            print(f"  耗时: {analysis_time:.2f}秒")
    
    # 4. 测试批量分析性能
    print("\n4. 测试批量分析性能")
    print("-" * 80)
    
    articles = Article.objects.all()[:10]
    texts = [article.content_text[:500] for article in articles]
    
    if texts:
        start_time = time.time()
        results = sentiment_service.analyze_batch(texts)
        batch_time = time.time() - start_time
        
        avg_time_per_article = batch_time / len(texts)
        
        print(f"批量分析 {len(texts)} 篇文章:")
        print(f"  总耗时: {batch_time:.2f}秒")
        print(f"  平均耗时: {avg_time_per_article:.2f}秒/篇")
        
        # 显示结果分布
        sentiment_counts = {}
        for sentiment, score in results:
            sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1
        
        print(f"\n情感分布:")
        for sentiment, count in sentiment_counts.items():
            emoji = {
                'positive': '😊',
                'neutral': '😐',
                'negative': '😞'
            }.get(sentiment, '❓')
            print(f"  {emoji} {sentiment}: {count}篇")
    
    # 5. 性能统计
    print("\n5. 性能统计")
    print("-" * 80)
    
    stats = sentiment_service.get_performance_stats()
    print(f"推理次数: {stats['inference_count']}")
    print(f"总推理时间: {stats['total_inference_time']:.2f}秒")
    print(f"平均推理时间: {stats['average_inference_time']:.2f}秒")
    
    # 6. 评估结果
    print("\n6. 评估结果")
    print("=" * 80)
    
    # 准确率要求: ≥80%
    accuracy_pass = accuracy >= 80
    print(f"准确率: {accuracy:.1f}% {'✓ 达标' if accuracy_pass else '✗ 未达标'} (要求≥80%)")
    
    # 性能要求: ≤1秒
    performance_pass = avg_time <= 1.0
    print(f"平均推理时间: {avg_time:.2f}秒 {'✓ 达标' if performance_pass else '✗ 未达标'} (要求≤1秒)")
    
    # 总体评估
    all_pass = accuracy_pass and performance_pass
    
    if all_pass:
        print("\n✓ 所有测试通过！情感分析功能正常工作。")
        return True
    else:
        print("\n✗ 部分测试未通过，需要优化。")
        return False


def test_sentiment_api():
    """测试情感分析API"""
    print("\n" + "=" * 80)
    print("情感分析API测试")
    print("=" * 80)
    
    from django.test import RequestFactory
    from news.views import ArticleViewSet
    from rest_framework.test import force_authenticate
    from django.contrib.auth.models import User
    
    factory = RequestFactory()
    
    # 1. 测试按情感筛选API
    print("\n1. 测试按情感筛选API")
    print("-" * 80)
    
    for sentiment in ['positive', 'neutral', 'negative']:
        request = factory.get(f'/api/articles/by-sentiment/?sentiment={sentiment}')
        view = ArticleViewSet.as_view({'get': 'by_sentiment'})
        response = view(request)
        
        if response.status_code == 200:
            data = response.data
            if isinstance(data, dict) and 'results' in data:
                count = len(data['results'])
            else:
                count = len(data)
            
            emoji = {
                'positive': '😊',
                'neutral': '😐',
                'negative': '😞'
            }.get(sentiment, '❓')
            
            print(f"  {emoji} {sentiment}: {count}篇文章")
        else:
            print(f"  ✗ {sentiment}: API调用失败 (状态码: {response.status_code})")
    
    # 2. 测试情感统计API
    print("\n2. 测试情感统计API")
    print("-" * 80)
    
    request = factory.get('/api/articles/sentiment-stats/?days=7')
    view = ArticleViewSet.as_view({'get': 'sentiment_stats'})
    response = view(request)
    
    if response.status_code == 200:
        stats = response.data
        print(f"✓ 情感统计API正常")
        print(f"  统计周期: {stats['period']['days']}天")
        print(f"  情感分布:")
        for item in stats['summary']:
            sentiment = item['sentiment']
            count = item['count']
            avg_score = item.get('avg_score', 0)
            emoji = {
                'positive': '😊',
                'neutral': '😐',
                'negative': '😞'
            }.get(sentiment, '❓')
            print(f"    {emoji} {sentiment}: {count}篇 (平均分数: {avg_score:.2f})")
    else:
        print(f"✗ 情感统计API调用失败 (状态码: {response.status_code})")
    
    print("\n✓ API测试完成")


if __name__ == '__main__':
    try:
        # 测试情感分析功能
        success = test_sentiment_analysis()
        
        # 测试API
        test_sentiment_api()
        
        if success:
            print("\n" + "=" * 80)
            print("✓ 情感分析集成测试全部通过！")
            print("=" * 80)
            sys.exit(0)
        else:
            print("\n" + "=" * 80)
            print("✗ 部分测试未通过")
            print("=" * 80)
            sys.exit(1)
            
    except Exception as e:
        print(f"\n✗ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
