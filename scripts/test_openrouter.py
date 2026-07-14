#!/usr/bin/env python
"""
测试OpenRouter API连接
"""

import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from services.ai.openrouter import get_openrouter_service


def test_openrouter_connection():
    """测试OpenRouter API连接"""
    print("=" * 80)
    print("OpenRouter API 连接测试")
    print("=" * 80)
    print()
    
    # 获取服务
    service = get_openrouter_service()
    
    # 检查配置
    print(f"API密钥: {'已配置' if service.api_key else '未配置'}")
    print(f"API基础URL: {service.api_base}")
    print(f"模型: {service.model}")
    print(f"超时时间: {service.timeout}秒")
    print()
    
    if not service.api_key:
        print("❌ API密钥未配置，请在.env文件中设置OPENROUTER_API_KEY")
        return
    
    # 测试简单对话
    print("测试1: 简单对话")
    print("-" * 80)
    
    test_message = "你好！请用一句话介绍你自己。"
    print(f"用户: {test_message}")
    print()
    
    result = service.simple_chat(
        user_message=test_message,
        system_prompt="你是一个友好的AI助手，专门帮助用户浏览和理解新闻内容。"
    )
    
    if result.get('error'):
        print(f"❌ 错误: {result['error']}")
    else:
        print(f"助手: {result['content']}")
        print()
        print(f"模型: {result.get('model', 'N/A')}")
        print(f"Token使用: {result.get('usage', {})}")
    
    print()
    print("=" * 80)
    
    # 测试多轮对话
    print("测试2: 多轮对话")
    print("-" * 80)
    
    conversation = [
        {"role": "system", "content": "你是一个新闻助手，帮助用户理解新闻内容。"},
        {"role": "user", "content": "什么是人工智能？"},
    ]
    
    print("用户: 什么是人工智能？")
    
    result1 = service.chat_completion(conversation)
    
    if result1.get('error'):
        print(f"❌ 错误: {result1['error']}")
    else:
        print(f"助手: {result1['content'][:200]}...")
        
        # 继续对话
        conversation.append({"role": "assistant", "content": result1['content']})
        conversation.append({"role": "user", "content": "它在新闻领域有什么应用？"})
        
        print()
        print("用户: 它在新闻领域有什么应用？")
        
        result2 = service.chat_completion(conversation)
        
        if result2.get('error'):
            print(f"❌ 错误: {result2['error']}")
        else:
            print(f"助手: {result2['content'][:200]}...")
    
    print()
    print("=" * 80)
    print("测试完成")
    print("=" * 80)


if __name__ == '__main__':
    try:
        test_openrouter_connection()
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
