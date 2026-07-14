#!/usr/bin/env python
"""
测试深度学习AI功能

测试升级后的文章分类、情感分析和语义向量服务
"""

import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from services.ai.classification import get_classification_service
from services.ai.sentiment import get_sentiment_service
from services.ai.semantic_vector import get_semantic_vector_service


def print_section(title):
    """打印分节标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_classification():
    """测试文章分类服务"""
    print_section("测试文章分类服务（零样本分类）")
    
    service = get_classification_service()
    
    # 打印模型信息
    info = service.get_model_info()
    print(f"\n模型信息:")
    print(f"  模型名称: {info['model_name']}")
    print(f"  方法: {info['method']}")
    print(f"  设备: {info['device']}")
    print(f"  置信度阈值: {info['confidence_threshold']}")
    print(f"  分类类别: {', '.join(info['categories'])}")
    
    # 测试文本
    test_texts = [
        {
            'text': '苹果公司发布了最新的iPhone 15，搭载A17芯片，性能提升30%，支持5G网络和AI功能。',
            'expected': ['科技']
        },
        {
            'text': '中国股市今日大涨，上证指数上涨2.5%，创业板指数上涨3.2%，投资者信心增强。',
            'expected': ['财经']
        },
        {
            'text': 'NBA总决赛第七场，湖人队以108:105险胜勇士队，詹姆斯砍下40分10篮板8助攻。',
            'expected': ['体育']
        },
        {
            'text': '新冠疫情防控措施优化，专家建议加强个人防护，保持社交距离，及时接种疫苗。',
            'expected': ['健康', '社会']
        }
    ]
    
    print(f"\n开始测试 {len(test_texts)} 个样本...")
    
    success_count = 0
    for i, test_case in enumerate(test_texts, 1):
        text = test_case['text']
        expected = test_case['expected']
        
        print(f"\n测试 {i}:")
        print(f"  文本: {text[:50]}...")
        print(f"  期望分类: {expected}")
        
        try:
            # 测试分类
            categories = service.classify(text)
            print(f"  实际分类: {categories}")
            
            # 测试带分数的分类
            categories_with_scores = service.classify_with_scores(text)
            print(f"  详细结果:")
            for cat in categories_with_scores:
                print(f"    - {cat['label']}: {cat['score']:.3f}")
            
            # 检查是否匹配期望
            if any(cat in expected for cat in categories):
                print(f"  ✅ 分类正确")
                success_count += 1
            else:
                print(f"  ⚠️ 分类不完全匹配期望")
                
        except Exception as e:
            print(f"  ❌ 分类失败: {e}")
    
    accuracy = success_count / len(test_texts) * 100
    print(f"\n分类准确率: {accuracy:.1f}% ({success_count}/{len(test_texts)})")


def test_sentiment():
    """测试情感分析服务"""
    print_section("测试情感分析服务（BERT模型）")
    
    service = get_sentiment_service()
    
    # 打印模型信息
    info = service.get_model_info()
    print(f"\n模型信息:")
    print(f"  模型名称: {info['model_name']}")
    print(f"  方法: {info['method']}")
    print(f"  设备: {info['device']}")
    print(f"  情感类型: {', '.join(info['sentiment_types'])}")
    
    # 测试文本
    test_texts = [
        {
            'text': '这部电影太棒了！演员演技精湛，剧情引人入胜，强烈推荐大家去看！',
            'expected': 'positive'
        },
        {
            'text': '今天天气不错，气温适中，适合外出活动。',
            'expected': 'neutral'
        },
        {
            'text': '这家餐厅的服务太差了，菜品质量也不好，价格还很贵，非常失望。',
            'expected': 'negative'
        },
        {
            'text': '公司宣布裁员计划，员工们感到担忧和不安，未来充满不确定性。',
            'expected': 'negative'
        },
        {
            'text': '科技创新推动经济发展，人工智能技术取得重大突破，前景广阔。',
            'expected': 'positive'
        }
    ]
    
    print(f"\n开始测试 {len(test_texts)} 个样本...")
    
    success_count = 0
    for i, test_case in enumerate(test_texts, 1):
        text = test_case['text']
        expected = test_case['expected']
        
        print(f"\n测试 {i}:")
        print(f"  文本: {text[:50]}...")
        print(f"  期望情感: {expected}")
        
        try:
            # 测试情感分析
            sentiment, score = service.analyze(text)
            print(f"  实际情感: {sentiment}")
            print(f"  情感分数: {score:.3f}")
            
            # 测试详细信息
            details = service.analyze_with_details(text)
            print(f"  Emoji: {details['emoji']}")
            print(f"  标签: {details['label']}")
            
            # 检查是否匹配期望
            if sentiment == expected:
                print(f"  ✅ 情感分析正确")
                success_count += 1
            else:
                print(f"  ⚠️ 情感分析不匹配期望")
                
        except Exception as e:
            print(f"  ❌ 情感分析失败: {e}")
    
    accuracy = success_count / len(test_texts) * 100
    print(f"\n情感分析准确率: {accuracy:.1f}% ({success_count}/{len(test_texts)})")


def test_semantic_vector():
    """测试语义向量服务"""
    print_section("测试语义向量服务（Sentence-BERT）")
    
    service = get_semantic_vector_service()
    
    # 打印模型信息
    info = service.get_model_info()
    print(f"\n模型信息:")
    print(f"  模型名称: {info['model_name']}")
    print(f"  设备: {info['device']}")
    print(f"  向量维度: {info['vector_dim']}")
    print(f"  相似度阈值: {info['similarity_threshold']}")
    
    # 测试文本
    test_texts = [
        '人工智能技术正在改变我们的生活',
        'AI技术正在革新人类社会',
        '今天天气很好，适合出去玩',
        '机器学习是人工智能的重要分支'
    ]
    
    print(f"\n开始测试语义向量编码...")
    
    try:
        # 测试单个文本编码
        print(f"\n测试单个文本编码:")
        text = test_texts[0]
        print(f"  文本: {text}")
        embedding = service.encode(text)
        if embedding is not None:
            print(f"  ✅ 编码成功，向量形状: {embedding.shape}")
            print(f"  向量前5个值: {embedding[:5]}")
        else:
            print(f"  ❌ 编码失败")
        
        # 测试批量编码
        print(f"\n测试批量编码:")
        print(f"  文本数量: {len(test_texts)}")
        embeddings = service.encode_batch(test_texts)
        if embeddings is not None:
            print(f"  ✅ 批量编码成功，向量形状: {embeddings.shape}")
        else:
            print(f"  ❌ 批量编码失败")
            return
        
        # 测试相似度计算
        print(f"\n测试相似度计算:")
        for i in range(len(test_texts)):
            for j in range(i + 1, len(test_texts)):
                similarity = service.compute_similarity(embeddings[i], embeddings[j])
                print(f"  文本{i+1} vs 文本{j+1}: {similarity:.3f}")
                print(f"    文本{i+1}: {test_texts[i][:30]}...")
                print(f"    文本{j+1}: {test_texts[j][:30]}...")
        
        # 测试相似度搜索
        print(f"\n测试相似度搜索:")
        query_embedding = embeddings[0]
        candidate_embeddings = embeddings[1:]
        results = service.find_similar(query_embedding, candidate_embeddings, top_k=3)
        print(f"  查询文本: {test_texts[0]}")
        print(f"  找到 {len(results)} 个相似结果:")
        for idx, score in results:
            print(f"    - 文本{idx+2}: {test_texts[idx+1][:30]}... (相似度: {score:.3f})")
        
        print(f"\n✅ 语义向量服务测试完成")
        
    except Exception as e:
        print(f"\n❌ 语义向量服务测试失败: {e}")
        import traceback
        traceback.print_exc()


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("  深度学习AI功能测试")
    print("=" * 60)
    print("\n本测试将验证以下功能:")
    print("  1. 文章分类（零样本分类）")
    print("  2. 情感分析（BERT模型）")
    print("  3. 语义向量（Sentence-BERT）")
    
    try:
        # 测试文章分类
        test_classification()
        
        # 测试情感分析
        test_sentiment()
        
        # 测试语义向量
        test_semantic_vector()
        
        print("\n" + "=" * 60)
        print("  测试完成")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
