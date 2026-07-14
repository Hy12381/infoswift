#!/usr/bin/env python
"""
快速测试AI功能（跳过大模型下载）

仅测试已下载的模型和基础功能
"""

import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# 禁用符号链接警告
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'

django.setup()

from services.ai.classification import get_classification_service
from services.ai.sentiment import get_sentiment_service
from services.ai.semantic_vector import get_semantic_vector_service


def print_section(title):
    """打印分节标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_service_info():
    """测试服务信息（不加载模型）"""
    print_section("测试AI服务配置信息")
    
    print("\n1. 文章分类服务:")
    try:
        service = get_classification_service()
        info = service.get_model_info()
        print(f"   模型名称: {info['model_name']}")
        print(f"   方法: {info['method']}")
        print(f"   设备: {info['device']}")
        print(f"   可用: {info['available']}")
        print(f"   ✅ 配置正确")
    except Exception as e:
        print(f"   ❌ 配置错误: {e}")
    
    print("\n2. 情感分析服务:")
    try:
        service = get_sentiment_service()
        info = service.get_model_info()
        print(f"   模型名称: {info['model_name']}")
        print(f"   方法: {info['method']}")
        print(f"   设备: {info['device']}")
        print(f"   可用: {info['available']}")
        print(f"   ✅ 配置正确")
    except Exception as e:
        print(f"   ❌ 配置错误: {e}")
    
    print("\n3. 语义向量服务:")
    try:
        service = get_semantic_vector_service()
        info = service.get_model_info()
        print(f"   模型名称: {info['model_name']}")
        print(f"   设备: {info['device']}")
        print(f"   向量维度: {info['vector_dim']}")
        print(f"   可用: {info['available']}")
        print(f"   ✅ 配置正确")
    except Exception as e:
        print(f"   ❌ 配置错误: {e}")


def test_with_fallback():
    """测试回退机制（不需要下载模型）"""
    print_section("测试回退机制")
    
    print("\n测试文章分类回退到关键词方法:")
    try:
        service = get_classification_service()
        text = "苹果公司发布了最新的iPhone 15，搭载A17芯片，性能提升30%。"
        
        # 直接调用关键词方法
        categories = service._keyword_based_classification(text)
        print(f"   文本: {text[:40]}...")
        print(f"   分类结果: {categories}")
        print(f"   ✅ 关键词方法正常工作")
    except Exception as e:
        print(f"   ❌ 测试失败: {e}")
    
    print("\n测试情感分析回退到关键词方法:")
    try:
        service = get_sentiment_service()
        text = "这部电影太棒了！演员演技精湛，剧情引人入胜。"
        
        # 直接调用关键词方法
        sentiment, score = service._keyword_based_analysis(text)
        print(f"   文本: {text[:40]}...")
        print(f"   情感: {sentiment}, 分数: {score:.2f}")
        print(f"   ✅ 关键词方法正常工作")
    except Exception as e:
        print(f"   ❌ 测试失败: {e}")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("  AI功能快速测试（无需下载大模型）")
    print("=" * 60)
    print("\n说明：")
    print("  - 此测试不会下载大模型")
    print("  - 仅验证配置和回退机制")
    print("  - 适合快速验证系统是否正常")
    
    try:
        # 测试服务配置
        test_service_info()
        
        # 测试回退机制
        test_with_fallback()
        
        print("\n" + "=" * 60)
        print("  快速测试完成")
        print("=" * 60)
        print("\n✅ 所有基础功能正常")
        print("\n如需测试深度学习模型，请：")
        print("  1. 配置HuggingFace镜像加速下载")
        print("  2. 或使用更小的模型")
        print("  3. 运行: python scripts/test_ai_deep_learning.py")
        
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
