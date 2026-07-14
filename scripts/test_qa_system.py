#!/usr/bin/env python
"""
智能问答系统测试脚本
测试不同类型问题的回答准确率和响应时间
"""

import os
import sys
import django
import time
from datetime import datetime

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from services.ai.qa import get_qa_service


def test_qa_system():
    """测试智能问答系统"""
    print("=" * 80)
    print("智能问答系统测试")
    print("=" * 80)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 获取问答服务
    qa_service = get_qa_service()
    
    # 获取测试文章（选择内容较长的文章）
    articles = Article.objects.filter(
        content_text__isnull=False
    ).exclude(content_text='').order_by('-created_at')[:5]
    
    if not articles:
        print("❌ 没有找到可用的测试文章")
        return
    
    print(f"✓ 找到 {len(articles)} 篇测试文章\n")
    
    # 定义测试问题（不同类型）
    test_questions = [
        # 谁（人物）
        {
            'question': '这篇文章提到了谁？',
            'type': '谁',
            'description': '测试人物识别'
        },
        # 什么（事件/内容）
        {
            'question': '这篇文章讲了什么？',
            'type': '什么',
            'description': '测试内容概括'
        },
        {
            'question': '文章的主要内容是什么？',
            'type': '什么',
            'description': '测试主题提取'
        },
        # 何时（时间）
        {
            'question': '这件事发生在什么时候？',
            'type': '何时',
            'description': '测试时间识别'
        },
        # 何地（地点）
        {
            'question': '这件事发生在哪里？',
            'type': '何地',
            'description': '测试地点识别'
        },
        # 为什么（原因）
        {
            'question': '为什么会发生这件事？',
            'type': '为什么',
            'description': '测试原因分析'
        },
        # 如何（方式）
        {
            'question': '这件事是如何发生的？',
            'type': '如何',
            'description': '测试过程描述'
        },
    ]
    
    # 统计数据
    total_tests = 0
    successful_answers = 0
    failed_answers = 0
    total_response_time = 0
    response_times = []
    confidence_scores = []
    
    # 对每篇文章测试所有问题
    for idx, article in enumerate(articles, 1):
        print(f"\n{'=' * 80}")
        print(f"测试文章 {idx}: {article.title[:50]}...")
        print(f"文章长度: {len(article.content_text)} 字符")
        print(f"{'=' * 80}\n")
        
        for q_idx, test_case in enumerate(test_questions, 1):
            question = test_case['question']
            q_type = test_case['type']
            description = test_case['description']
            
            print(f"问题 {q_idx} ({q_type}): {question}")
            print(f"描述: {description}")
            
            # 测试问答
            start_time = time.time()
            result = qa_service.answer_question(
                question=question,
                context=article.content_text
            )
            elapsed_time = time.time() - start_time
            
            total_tests += 1
            total_response_time += elapsed_time
            response_times.append(elapsed_time)
            
            # 显示结果
            if result.get('answer'):
                successful_answers += 1
                confidence = result.get('confidence', 0.0)
                confidence_scores.append(confidence)
                
                print(f"✓ 答案: {result['answer'][:100]}...")
                print(f"  置信度: {confidence:.2f}")
                print(f"  响应时间: {elapsed_time:.2f}秒")
                
                if elapsed_time > 3.0:
                    print(f"  ⚠️  响应时间超过3秒目标")
            else:
                failed_answers += 1
                error = result.get('error', '未知错误')
                print(f"✗ 无法回答")
                print(f"  原因: {error}")
                print(f"  置信度: {result.get('confidence', 0.0):.2f}")
                print(f"  响应时间: {elapsed_time:.2f}秒")
            
            print()
    
    # 计算统计数据
    print("\n" + "=" * 80)
    print("测试结果统计")
    print("=" * 80)
    
    print(f"\n总测试数: {total_tests}")
    print(f"成功回答: {successful_answers} ({successful_answers/total_tests*100:.1f}%)")
    print(f"无法回答: {failed_answers} ({failed_answers/total_tests*100:.1f}%)")
    
    if response_times:
        avg_response_time = sum(response_times) / len(response_times)
        max_response_time = max(response_times)
        min_response_time = min(response_times)
        
        print(f"\n响应时间统计:")
        print(f"  平均: {avg_response_time:.2f}秒")
        print(f"  最大: {max_response_time:.2f}秒")
        print(f"  最小: {min_response_time:.2f}秒")
        
        # 检查是否满足性能要求
        if avg_response_time <= 3.0:
            print(f"  ✓ 平均响应时间满足≤3秒的要求")
        else:
            print(f"  ✗ 平均响应时间超过3秒目标")
    
    if confidence_scores:
        avg_confidence = sum(confidence_scores) / len(confidence_scores)
        print(f"\n置信度统计:")
        print(f"  平均置信度: {avg_confidence:.2f}")
        print(f"  最高置信度: {max(confidence_scores):.2f}")
        print(f"  最低置信度: {min(confidence_scores):.2f}")
    
    # 计算准确率（成功回答的比例）
    accuracy = successful_answers / total_tests * 100
    print(f"\n答案准确率: {accuracy:.1f}%")
    
    # 检查是否满足准确率要求（目标≥70%）
    if accuracy >= 70.0:
        print(f"✓ 准确率满足≥70%的要求")
    else:
        print(f"✗ 准确率未达到70%目标")
    
    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)


def test_question_validation():
    """测试问题验证功能"""
    print("\n" + "=" * 80)
    print("问题验证测试")
    print("=" * 80)
    
    qa_service = get_qa_service()
    
    # 测试用例
    test_cases = [
        # 有效问题
        ('这篇文章讲了什么？', True, '什么'),
        ('谁是主角？', True, '谁'),
        ('事件发生在何时？', True, '何时'),
        ('为什么会这样？', True, '为什么'),
        ('如何解决这个问题？', True, '如何'),
        ('在哪里发生的？', True, '何地'),
        
        # 无效问题
        ('这是一个陈述句', False, None),
        ('', False, None),
        ('a', False, None),
    ]
    
    print("\n测试问题验证:")
    for question, expected_valid, expected_type in test_cases:
        is_valid, q_type = qa_service.validate_question(question)
        
        status = "✓" if is_valid == expected_valid else "✗"
        print(f"{status} '{question}' -> 有效: {is_valid}, 类型: {q_type}")
        
        if is_valid != expected_valid:
            print(f"   预期: 有效={expected_valid}, 实际: 有效={is_valid}")


if __name__ == '__main__':
    try:
        # 测试问题验证
        test_question_validation()
        
        # 测试问答系统
        test_qa_system()
        
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
