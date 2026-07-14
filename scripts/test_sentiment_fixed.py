"""
测试修复后的情感分析功能
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from services.ai.sentiment import get_sentiment_service

def test_sentiment_analysis():
    """测试情感分析功能"""
    print("=" * 60)
    print("情感分析功能测试")
    print("=" * 60)
    
    # 获取情感分析服务
    sentiment_service = get_sentiment_service()
    
    # 测试文本
    test_texts = [
        {
            'text': '这是一个非常好的消息,我们取得了重大突破,团队表现优秀!',
            'expected': 'positive',
            'description': '正面情感文本'
        },
        {
            'text': '今天天气不错,适合出门散步。',
            'expected': 'neutral',
            'description': '中性情感文本'
        },
        {
            'text': '这个产品质量太差了,非常失望,完全不推荐购买。',
            'expected': 'negative',
            'description': '负面情感文本'
        },
        {
            'text': '人工智能技术在医疗领域的应用取得重大突破,为患者带来了新的希望。',
            'expected': 'positive',
            'description': '医疗新闻(正面)'
        },
        {
            'text': '经济下行压力加大,企业面临严峻挑战,失业率持续上升。',
            'expected': 'negative',
            'description': '经济新闻(负面)'
        }
    ]
    
    print(f"\n模型信息:")
    model_info = sentiment_service.get_model_info()
    print(f"  模型名称: {model_info['model_name']}")
    print(f"  设备: {model_info['device']}")
    print(f"  模型已加载: {model_info['model_loaded']}")
    
    print(f"\n开始测试 {len(test_texts)} 个文本...")
    print("-" * 60)
    
    correct_count = 0
    total_time = 0
    
    for i, test_case in enumerate(test_texts, 1):
        text = test_case['text']
        expected = test_case['expected']
        description = test_case['description']
        
        print(f"\n测试 {i}: {description}")
        print(f"文本: {text[:50]}...")
        
        # 执行情感分析
        import time
        start_time = time.time()
        sentiment, score = sentiment_service.analyze(text)
        inference_time = time.time() - start_time
        total_time += inference_time
        
        # 获取详细信息
        details = sentiment_service.analyze_with_details(text)
        
        # 判断是否正确
        is_correct = sentiment == expected
        if is_correct:
            correct_count += 1
        
        print(f"预期情感: {expected}")
        print(f"实际情感: {sentiment} {details['emoji']}")
        print(f"情感分数: {score:.4f}")
        print(f"推理时间: {inference_time:.2f}秒")
        print(f"结果: {'✓ 正确' if is_correct else '✗ 错误'}")
    
    # 统计结果
    print("\n" + "=" * 60)
    print("测试结果统计")
    print("=" * 60)
    print(f"总测试数: {len(test_texts)}")
    print(f"正确数: {correct_count}")
    print(f"准确率: {correct_count / len(test_texts) * 100:.1f}%")
    print(f"平均推理时间: {total_time / len(test_texts):.2f}秒")
    
    # 性能统计
    perf_stats = sentiment_service.get_performance_stats()
    print(f"\n性能统计:")
    print(f"  总推理次数: {perf_stats['inference_count']}")
    print(f"  总推理时间: {perf_stats['total_inference_time']:.2f}秒")
    print(f"  平均推理时间: {perf_stats['average_inference_time']:.2f}秒")
    
    # 判断是否达标
    target_accuracy = 0.60  # 60% 准确率目标(因为是零样本分类)
    target_time = 2.0  # 2秒推理时间目标
    
    accuracy = correct_count / len(test_texts)
    avg_time = total_time / len(test_texts)
    
    print("\n" + "=" * 60)
    print("达标情况")
    print("=" * 60)
    print(f"准确率目标: ≥{target_accuracy * 100:.0f}% | 实际: {accuracy * 100:.1f}% | {'✓ 达标' if accuracy >= target_accuracy else '✗ 未达标'}")
    print(f"性能目标: ≤{target_time}秒 | 实际: {avg_time:.2f}秒 | {'✓ 达标' if avg_time <= target_time else '✗ 未达标'}")
    
    if accuracy >= target_accuracy and avg_time <= target_time:
        print("\n🎉 情感分析功能测试通过!")
    else:
        print("\n⚠️ 情感分析功能需要优化")
    
    return accuracy >= target_accuracy and avg_time <= target_time

if __name__ == '__main__':
    try:
        success = test_sentiment_analysis()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
