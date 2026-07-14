#!/usr/bin/env python
"""
智能问答系统测试脚本 - 针对具体文章内容的精确问题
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


def test_qa_with_specific_questions():
    """使用针对文章内容的具体问题进行测试"""
    print("=" * 80)
    print("智能问答系统测试 - 具体问题")
    print("=" * 80)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 获取问答服务
    qa_service = get_qa_service()
    
    # 定义针对特定文章的测试用例
    test_cases = [
        {
            'article_title': '马斯克宣布SpaceX将在2025年实现火星载人登陆',
            'questions': [
                ('马斯克在哪一天宣布火星任务？', '2024年12月15日'),
                ('这次火星任务由多少名宇航员组成？', '四名'),
                ('宇航员将在火星停留多久？', '30天'),
                ('整个任务预计耗资多少？', '100亿美元'),
                ('NASA局长是谁？', '比尔·纳尔逊'),
                ('载人任务计划在什么时候启动？', '2025年6月'),
            ]
        },
        {
            'article_title': '中国科学家在量子计算领域取得重大突破',
            'questions': [
                ('潘建伟院士团队构建的量子计算机叫什么名字？', '祖冲之三号'),
                ('祖冲之三号包含多少个量子比特？', '1000个'),
                ('量子比特的相干时间达到了多少？', '500微秒'),
                ('潘建伟院士在哪里举行新闻发布会？', '合肥'),
                ('中国政府投入了多少资金支持量子计算？', '50亿元'),
                ('团队的下一个目标是在哪一年前完成？', '2026年'),
            ]
        },
        {
            'article_title': '全球气候大会在迪拜达成历史性协议',
            'questions': [
                ('第28届气候大会在哪里举行？', '迪拜'),
                ('大会在什么时候闭幕？', '2024年12月12日'),
                ('协议承诺在2030年前减少多少温室气体排放？', '43%'),
                ('发达国家每年向发展中国家提供多少气候资金？', '1000亿美元'),
                ('中国代表团团长是谁？', '解振华'),
                ('中国计划在哪一年前实现碳达峰？', '2030年'),
            ]
        }
    ]
    
    # 统计数据
    total_tests = 0
    successful_answers = 0
    correct_answers = 0
    total_response_time = 0
    response_times = []
    confidence_scores = []
    
    # 对每篇文章测试
    for test_case in test_cases:
        article_title = test_case['article_title']
        questions = test_case['questions']
        
        # 获取文章
        try:
            article = Article.objects.get(title=article_title)
        except Article.DoesNotExist:
            print(f"✗ 文章不存在: {article_title}")
            continue
        
        print(f"\n{'=' * 80}")
        print(f"测试文章: {article.title}")
        print(f"文章长度: {len(article.content_text)} 字符")
        print(f"{'=' * 80}\n")
        
        for idx, (question, expected_answer) in enumerate(questions, 1):
            print(f"问题 {idx}: {question}")
            print(f"期望答案: {expected_answer}")
            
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
                answer = result['answer']
                
                # 检查答案是否包含期望内容
                is_correct = expected_answer in answer or answer in expected_answer
                if is_correct:
                    correct_answers += 1
                    status = "✓ 正确"
                else:
                    status = "△ 部分正确"
                
                print(f"{status} 答案: {answer}")
                print(f"  置信度: {confidence:.2f}")
                print(f"  响应时间: {elapsed_time:.2f}秒")
            else:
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
    print(f"完全正确: {correct_answers} ({correct_answers/total_tests*100:.1f}%)")
    print(f"无法回答: {total_tests - successful_answers} ({(total_tests - successful_answers)/total_tests*100:.1f}%)")
    
    if response_times:
        avg_response_time = sum(response_times) / len(response_times)
        max_response_time = max(response_times)
        min_response_time = min(response_times)
        
        print(f"\n响应时间统计:")
        print(f"  平均: {avg_response_time:.2f}秒")
        print(f"  最大: {max_response_time:.2f}秒")
        print(f"  最小: {min_response_time:.2f}秒")
        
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
    
    # 计算准确率
    accuracy = successful_answers / total_tests * 100
    correct_rate = correct_answers / total_tests * 100
    
    print(f"\n准确率统计:")
    print(f"  回答率: {accuracy:.1f}% (能够给出答案的比例)")
    print(f"  正确率: {correct_rate:.1f}% (答案完全正确的比例)")
    
    # 检查是否满足要求
    if accuracy >= 70.0:
        print(f"  ✓ 回答率满足≥70%的要求")
    else:
        print(f"  ✗ 回答率未达到70%目标")
    
    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)


if __name__ == '__main__':
    try:
        test_qa_with_specific_questions()
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
