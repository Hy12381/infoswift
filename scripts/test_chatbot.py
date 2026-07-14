"""
测试AI聊天助手功能
"""

import os
import sys
import django
import requests
import json
from datetime import datetime

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

# API基础URL
BASE_URL = 'http://127.0.0.1:8000'


def test_chat_message():
    """测试发送聊天消息"""
    print("\n" + "="*60)
    print("测试1: 发送聊天消息")
    print("="*60)
    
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
        },
        {
            'name': '按标签筛选',
            'message': '显示所有科技类的新闻'
        },
        {
            'name': '按情感筛选',
            'message': '找一些正面的新闻'
        }
    ]
    
    session_id = None
    results = []
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {test_case['name']}")
        print(f"用户消息: {test_case['message']}")
        
        try:
            # 构建请求数据
            data = {
                'message': test_case['message']
            }
            
            # 如果有session_id，继续使用同一个会话
            if session_id:
                data['session_id'] = session_id
            
            # 发送请求
            response = requests.post(
                f'{BASE_URL}/api/chat/',
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # 保存session_id用于后续请求
                if not session_id:
                    session_id = result.get('session_id')
                
                print(f"✅ 状态码: {response.status_code}")
                print(f"助手回复: {result.get('message', '')[:200]}...")
                print(f"识别意图: {result.get('intent')}")
                print(f"置信度: {result.get('confidence', 0):.2f}")
                print(f"会话ID: {result.get('session_id')}")
                
                if result.get('action'):
                    print(f"需要执行的操作: {result['action'].get('action')}")
                    print(f"操作参数: {result['action'].get('parameters')}")
                
                results.append({
                    'name': test_case['name'],
                    'status': 'success',
                    'intent': result.get('intent'),
                    'confidence': result.get('confidence', 0)
                })
            else:
                print(f"❌ 状态码: {response.status_code}")
                print(f"错误信息: {response.text}")
                results.append({
                    'name': test_case['name'],
                    'status': 'failed',
                    'error': response.text
                })
        
        except requests.exceptions.Timeout:
            print(f"❌ 请求超时")
            results.append({
                'name': test_case['name'],
                'status': 'timeout'
            })
        except Exception as e:
            print(f"❌ 异常: {e}")
            results.append({
                'name': test_case['name'],
                'status': 'error',
                'error': str(e)
            })
    
    return results, session_id


def test_chat_history(session_id):
    """测试获取聊天历史"""
    print("\n" + "="*60)
    print("测试2: 获取聊天历史")
    print("="*60)
    
    if not session_id:
        print("❌ 没有可用的session_id")
        return None
    
    try:
        print(f"会话ID: {session_id}")
        
        # 发送请求
        response = requests.get(
            f'{BASE_URL}/api/chat/history/',
            params={'session_id': session_id, 'limit': 20},
            timeout=5
        )
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"✅ 状态码: {response.status_code}")
            print(f"历史记录数量: {result.get('count', 0)}")
            
            # 显示前5条记录
            history = result.get('history', [])
            print(f"\n前5条历史记录:")
            for i, record in enumerate(history[:5], 1):
                role = '用户' if record['role'] == 'user' else '助手'
                message = record['message'][:100]
                print(f"{i}. [{role}] {message}...")
            
            return {
                'status': 'success',
                'count': result.get('count', 0)
            }
        else:
            print(f"❌ 状态码: {response.status_code}")
            print(f"错误信息: {response.text}")
            return {
                'status': 'failed',
                'error': response.text
            }
    
    except Exception as e:
        print(f"❌ 异常: {e}")
        return {
            'status': 'error',
            'error': str(e)
        }


def test_multi_turn_conversation():
    """测试多轮对话"""
    print("\n" + "="*60)
    print("测试3: 多轮对话")
    print("="*60)
    
    conversation = [
        "你好",
        "我想了解一些科技新闻",
        "有关于人工智能的吗？",
        "谢谢"
    ]
    
    session_id = None
    
    for i, message in enumerate(conversation, 1):
        print(f"\n第{i}轮对话")
        print(f"用户: {message}")
        
        try:
            data = {'message': message}
            if session_id:
                data['session_id'] = session_id
            
            response = requests.post(
                f'{BASE_URL}/api/chat/',
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if not session_id:
                    session_id = result.get('session_id')
                
                print(f"助手: {result.get('message', '')[:200]}...")
                print(f"意图: {result.get('intent')}")
            else:
                print(f"❌ 请求失败: {response.status_code}")
                break
        
        except Exception as e:
            print(f"❌ 异常: {e}")
            break
    
    return session_id


def generate_report(chat_results, history_result):
    """生成测试报告"""
    print("\n" + "="*60)
    print("测试报告")
    print("="*60)
    
    # 统计聊天消息测试结果
    total_tests = len(chat_results)
    success_tests = sum(1 for r in chat_results if r['status'] == 'success')
    failed_tests = total_tests - success_tests
    
    print(f"\n聊天消息测试:")
    print(f"  总测试数: {total_tests}")
    print(f"  成功: {success_tests}")
    print(f"  失败: {failed_tests}")
    print(f"  成功率: {success_tests/total_tests*100:.1f}%")
    
    # 意图识别统计
    print(f"\n意图识别结果:")
    intent_counts = {}
    for result in chat_results:
        if result['status'] == 'success':
            intent = result.get('intent', 'unknown')
            intent_counts[intent] = intent_counts.get(intent, 0) + 1
    
    for intent, count in intent_counts.items():
        print(f"  {intent}: {count}次")
    
    # 置信度统计
    confidences = [r.get('confidence', 0) for r in chat_results if r['status'] == 'success']
    if confidences:
        avg_confidence = sum(confidences) / len(confidences)
        print(f"\n平均置信度: {avg_confidence:.2f}")
    
    # 聊天历史测试结果
    if history_result:
        print(f"\n聊天历史测试:")
        if history_result['status'] == 'success':
            print(f"  ✅ 成功获取 {history_result.get('count', 0)} 条历史记录")
        else:
            print(f"  ❌ 失败: {history_result.get('error', 'Unknown error')}")
    
    # 总体评估
    print(f"\n总体评估:")
    if success_tests == total_tests and history_result and history_result['status'] == 'success':
        print("  ✅ 所有测试通过！AI聊天助手功能正常。")
    else:
        print("  ⚠️ 部分测试失败，请检查错误信息。")
    
    print("\n" + "="*60)


def main():
    """主函数"""
    print("="*60)
    print("AI聊天助手功能测试")
    print("="*60)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"API地址: {BASE_URL}")
    
    # 测试1: 发送聊天消息
    chat_results, session_id = test_chat_message()
    
    # 测试2: 获取聊天历史
    history_result = test_chat_history(session_id)
    
    # 测试3: 多轮对话
    test_multi_turn_conversation()
    
    # 生成测试报告
    generate_report(chat_results, history_result)


if __name__ == '__main__':
    main()
