#!/usr/bin/env python
"""
测试深度学习文章分类功能
包括：多标签分类准确性、性能测试、准确率评估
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

from services.ai.classification import ClassificationService
from news.models import Article

def test_classification_accuracy():
    """测试分类准确性"""
    print("\n" + "=" * 60)
    print("1. 测试多标签分类准确性")
    print("=" * 60)
    
    service = ClassificationService()
    
    # 测试用例：不同主题的文章
    test_cases = [
        {
            "text": "苹果公司发布了最新的iPhone 15系列手机，搭载A17芯片，性能提升显著。新款手机采用钛合金边框，支持USB-C接口。",
            "expected": ["科技"],
            "description": "科技新闻"
        },
        {
            "text": "中国股市今日大涨，上证指数上涨2.5%，创业板指数上涨3.2%。分析师认为这是政策利好带来的积极影响。",
            "expected": ["财经"],
            "description": "财经新闻"
        },
        {
            "text": "中国男足在世界杯预选赛中以2:1战胜对手，取得关键胜利。球迷们欢呼雀跃，期待球队能够晋级世界杯。",
            "expected": ["体育"],
            "description": "体育新闻"
        },
        {
            "text": "著名演员张三获得金像奖最佳男主角奖，他在电影《追梦》中的精彩表演征服了评委和观众。",
            "expected": ["娱乐"],
            "description": "娱乐新闻"
        },
        {
            "text": "教育部发布新政策，要求中小学减轻学生作业负担，提高教育质量。家长和老师对此表示欢迎。",
            "expected": ["教育"],
            "description": "教育新闻"
        },
        {
            "text": "研究发现，每天运动30分钟可以显著降低心血管疾病风险。专家建议保持健康的生活方式。",
            "expected": ["健康"],
            "description": "健康新闻"
        },
        {
            "text": "人工智能技术在医疗诊断领域取得突破，AI系统能够准确识别早期癌症。这项技术将改变医疗行业。",
            "expected": ["科技", "健康"],
            "description": "科技+健康新闻"
        },
    ]
    
    correct = 0
    total = len(test_cases)
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n测试 {i}/{total}: {case['description']}")
        print(f"文本: {case['text'][:50]}...")
        
        start_time = time.time()
        result = service.classify(case['text'])
        elapsed = time.time() - start_time
        
        # 处理返回结果（可能是字典或列表）
        if isinstance(result, dict):
            categories = result.get('categories', [])
            confidence = result.get('confidence', 0.0)
        else:
            # 回退到关键词方法时返回列表
            categories = result if isinstance(result, list) else []
            confidence = 0.0
        
        print(f"预期分类: {', '.join(case['expected'])}")
        print(f"实际分类: {', '.join(categories)}")
        print(f"置信度: {confidence:.3f}")
        print(f"耗时: {elapsed:.3f}秒")
        
        # 检查是否至少包含一个预期分类
        is_correct = any(cat in categories for cat in case['expected'])
        if is_correct:
            correct += 1
            print("✅ 正确")
        else:
            print("❌ 错误")
    
    accuracy = correct / total * 100
    print(f"\n📊 准确率: {correct}/{total} = {accuracy:.1f}%")
    print(f"目标准确率: ≥85%")
    
    if accuracy >= 85:
        print("✅ 达到目标准确率")
    else:
        print("⚠️  未达到目标准确率")
    
    return accuracy

def test_classification_performance():
    """测试分类性能"""
    print("\n" + "=" * 60)
    print("2. 测试分类性能")
    print("=" * 60)
    
    service = ClassificationService()
    
    # 测试不同长度的文本
    test_texts = [
        "短文本测试：苹果发布新iPhone。" * 5,  # 短文本
        "中等长度文本测试：" + "人工智能技术正在改变我们的生活。" * 20,  # 中等文本
        "长文本测试：" + "科技发展日新月异，各种新技术层出不穷。" * 50,  # 长文本
    ]
    
    text_lengths = ["短文本", "中文本", "长文本"]
    times = []
    
    for length_type, text in zip(text_lengths, test_texts):
        print(f"\n测试 {length_type} ({len(text)} 字符):")
        
        # 预热
        service.classify(text)
        
        # 测试5次取平均
        test_times = []
        for _ in range(5):
            start_time = time.time()
            service.classify(text)
            elapsed = time.time() - start_time
            test_times.append(elapsed)
        
        avg_time = sum(test_times) / len(test_times)
        min_time = min(test_times)
        max_time = max(test_times)
        
        times.append(avg_time)
        
        print(f"  平均耗时: {avg_time:.3f}秒")
        print(f"  最快: {min_time:.3f}秒")
        print(f"  最慢: {max_time:.3f}秒")
        
        if avg_time <= 2.0:
            print(f"  ✅ 满足性能要求 (≤2秒)")
        else:
            print(f"  ⚠️  超过性能要求 (>{avg_time:.3f}秒)")
    
    avg_overall = sum(times) / len(times)
    print(f"\n📊 总体平均耗时: {avg_overall:.3f}秒")
    print(f"目标: ≤2秒")
    
    if avg_overall <= 2.0:
        print("✅ 达到性能目标")
    else:
        print("⚠️  未达到性能目标")
    
    return avg_overall

def test_batch_inference():
    """测试批量推理"""
    print("\n" + "=" * 60)
    print("3. 测试批量推理优化")
    print("=" * 60)
    
    service = ClassificationService()
    
    texts = [
        "苹果公司发布新产品",
        "股市今日大涨",
        "足球比赛精彩纷呈",
        "新电影票房破纪录",
        "教育改革新政策",
    ]
    
    print(f"\n测试批量分类 {len(texts)} 篇文章:")
    
    # 单篇分类
    print("\n单篇分类:")
    start_time = time.time()
    for text in texts:
        service.classify(text)
    single_time = time.time() - start_time
    print(f"  总耗时: {single_time:.3f}秒")
    print(f"  平均每篇: {single_time/len(texts):.3f}秒")
    
    # 批量分类
    print("\n批量分类:")
    start_time = time.time()
    results = service.classify_batch(texts)
    batch_time = time.time() - start_time
    print(f"  总耗时: {batch_time:.3f}秒")
    print(f"  平均每篇: {batch_time/len(texts):.3f}秒")
    
    speedup = single_time / batch_time
    print(f"\n📊 加速比: {speedup:.2f}x")
    
    if speedup > 1.0:
        print(f"✅ 批量推理有效提升性能")
    else:
        print(f"⚠️  批量推理未提升性能")
    
    return speedup

def test_real_articles():
    """测试真实文章分类"""
    print("\n" + "=" * 60)
    print("4. 测试真实文章分类")
    print("=" * 60)
    
    articles = Article.objects.all()[:10]
    
    if not articles:
        print("⚠️  数据库中没有文章，跳过测试")
        return
    
    print(f"\n测试 {len(articles)} 篇真实文章:")
    
    service = ClassificationService()
    total_time = 0
    
    for i, article in enumerate(articles, 1):
        print(f"\n文章 {i}: {article.title[:40]}...")
        
        start_time = time.time()
        result = service.classify(article.content_text or article.title)
        elapsed = time.time() - start_time
        total_time += elapsed
        
        print(f"  分类: {', '.join(result['categories'])}")
        print(f"  置信度: {result['confidence']:.3f}")
        print(f"  耗时: {elapsed:.3f}秒")
        
        # 更新文章分类（如果需要）
        if not article.ai_categories:
            article.ai_categories = json.dumps(result['categories'], ensure_ascii=False)
            article.save()
            print(f"  ✅ 已更新数据库")
    
    avg_time = total_time / len(articles)
    print(f"\n📊 平均耗时: {avg_time:.3f}秒")
    
    if avg_time <= 2.0:
        print("✅ 满足性能要求")
    else:
        print("⚠️  超过性能要求")

def test_performance_stats():
    """测试性能统计功能"""
    print("\n" + "=" * 60)
    print("5. 测试性能统计功能")
    print("=" * 60)
    
    service = ClassificationService()
    
    # 执行一些分类操作
    test_texts = [
        "科技新闻测试",
        "财经新闻测试",
        "体育新闻测试",
    ]
    
    for text in test_texts:
        service.classify(text)
    
    # 获取性能统计
    stats = service.get_performance_stats()
    
    print(f"\n📊 性能统计:")
    print(f"  推理次数: {stats['inference_count']}")
    print(f"  总耗时: {stats['total_time']:.3f}秒")
    print(f"  平均耗时: {stats['avg_time']:.3f}秒")
    
    if stats['avg_time'] <= 2.0:
        print("✅ 平均性能满足要求")
    else:
        print("⚠️  平均性能超过要求")

def main():
    """主测试函数"""
    print("=" * 60)
    print("深度学习文章分类功能测试")
    print("=" * 60)
    
    try:
        # 1. 测试准确性
        accuracy = test_classification_accuracy()
        
        # 2. 测试性能
        avg_time = test_classification_performance()
        
        # 3. 测试批量推理
        speedup = test_batch_inference()
        
        # 4. 测试真实文章
        test_real_articles()
        
        # 5. 测试性能统计
        test_performance_stats()
        
        # 总结
        print("\n" + "=" * 60)
        print("测试总结")
        print("=" * 60)
        print(f"✅ 分类准确率: {accuracy:.1f}% (目标: ≥85%)")
        print(f"✅ 平均耗时: {avg_time:.3f}秒 (目标: ≤2秒)")
        print(f"✅ 批量加速比: {speedup:.2f}x")
        
        if accuracy >= 85 and avg_time <= 2.0:
            print("\n🎉 所有测试通过！深度学习分类功能正常工作。")
        else:
            print("\n⚠️  部分测试未达标，需要优化。")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
