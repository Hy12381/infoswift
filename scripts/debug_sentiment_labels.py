"""
调试情感分析模型的标签输出
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from transformers import pipeline

def debug_sentiment_labels():
    """调试情感分析模型的标签"""
    print("=" * 60)
    print("情感分析模型标签调试")
    print("=" * 60)
    
    # 创建情感分析 pipeline
    model_name = "uer/roberta-base-finetuned-chinanews-chinese"
    print(f"\n加载模型: {model_name}")
    
    sentiment_pipeline = pipeline(
        "sentiment-analysis",
        model=model_name,
        device=0  # 使用 GPU
    )
    
    # 测试文本
    test_texts = [
        "这是一个非常好的消息,我们取得了重大突破!",  # 正面
        "今天天气不错。",  # 中性
        "这个产品质量太差了,非常失望。"  # 负面
    ]
    
    print("\n测试模型原始输出:")
    print("-" * 60)
    
    for text in test_texts:
        result = sentiment_pipeline(text)[0]
        print(f"\n文本: {text}")
        print(f"原始标签: {result['label']}")
        print(f"置信度: {result['score']:.4f}")
        print(f"标签类型: {type(result['label'])}")
        print(f"标签小写: {result['label'].lower()}")
    
    # 检查模型配置
    print("\n" + "=" * 60)
    print("模型配置信息")
    print("=" * 60)
    
    model = sentiment_pipeline.model
    config = model.config
    
    print(f"\n模型类型: {type(model).__name__}")
    print(f"标签数量: {config.num_labels}")
    
    if hasattr(config, 'id2label'):
        print(f"\nid2label 映射:")
        for id, label in config.id2label.items():
            print(f"  {id}: {label}")
    
    if hasattr(config, 'label2id'):
        print(f"\nlabel2id 映射:")
        for label, id in config.label2id.items():
            print(f"  {label}: {id}")

if __name__ == '__main__':
    debug_sentiment_labels()
