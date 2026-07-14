"""
直接测试AI聊天助手服务（不通过HTTP API）
"""

import os
import sys
import django
from datetime import datetime

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from services.ai.chatbot import get_chatbot_service


def test_chatbot_service():
    """测试聊天助手服务"""
    print("="*60)
    print("AI聊天助手服务直接测试")
    print("="*60)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 获取聊天助手服务
    chatbot = get_chatbot_service()
    print("\n✅ 聊天助手服务初始化成功")
    
    # 测试用例
    test_cases = [
        {
            'name': '搜索新闻',
            'message': '搜索关于人工智能的新闻'
        },
        {
            'name': '推荐新闻',
            'message': '推荐一些科技类的新闻给我'
        },
        {
            'name': '获取帮助',
            'message': '你能帮我做什么？'
        },
        {
            'name': '闲聊',
            'message': '你好，今天天气怎么样？'
        }
    ]
    
    results = []
    conversation_history = []
    
    print("\n" + "="*60)
    print("开始测试")
    print("="*60)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {test_case['name']}")
        print(f"用户消息: {test_case['message']}")
        
        try:
            # 生成回复
            response = chatbot.generate_response(
                user_message=test_case['message'],
                conversation_history=conversation_history
            )
            
            print(f"✅ 成功生成回复")
            print(f"助手回复: {response['message'][:200]}...")
            print(f"识别意图: {response.get('intent')}")
            print(f"置信度: {response.get('confidence', 0):.2f}")
            
            if response.get('action'):
                print(f"需要执行的操作: {response['action'].get('action')}")
                print(f"操作参数: {response['action'].get('parameters')}")
            
            # 更新对话历史
            conversation_history.append({
                'role': 'user',
                'content': test_case['message']
            })
            conversation_history.append({
                'role': 'assistant',
                'content': response['message']
            })
            
            results.append({
                'name': test_case['name'],
                'status': 'success',
                'intent': response.get('intent'),
                'confidence': response.get('confidence', 0)
            })
            
        except Exception as e:
            print(f"❌ 异常: {e}")
            import traceback
            traceback.print_exc()
            results.append({
                'name': test_case['name'],
                'status': 'error',
                'error': str(e)
            })
    
    # 生成测试报告
    print("\n" + "="*60)
    print("测试报告")
    print("="*60)
    
    total_tests = len(results)
    success_tests = sum(1 for r in results if r['status'] == 'success')
    failed_tests = total_tests - success_tests
    
    print(f"\n总测试数: {total_tests}")
    print(f"成功: {success_tests}")
    print(f"失败: {failed_tests}")
    print(f"成功率: {success_tests/total_tests*100:.1f}%")
    
    # 意图识别统计
    print(f"\n意图识别结果:")
    intent_counts = {}
    for result in results:
        if result['status'] == 'success':
            intent = result.get('intent', 'unknown')
            intent_counts[intent] = intent_counts.get(intent, 0) + 1
    
    for intent, count in intent_counts.items():
        print(f"  {intent}: {count}次")
    
    # 置信度统计
    confidences = [r.get('confidence', 0) for r in results if r['status'] == 'success']
    if confidences:
        avg_confidence = sum(confidences) / len(confidences)
        print(f"\n平均置信度: {avg_confidence:.2f}")
    
    # 总体评估
    print(f"\n总体评估:")
    if success_tests == total_tests:
        print("  ✅ 所有测试通过！AI聊天助手服务正常。")
    else:
        print("  ⚠️ 部分测试失败，请检查错误信息。")
    
    print("\n" + "="*60)


if __name__ == '__main__':
    test_chatbot_service()
