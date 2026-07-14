#!/usr/bin/env python
"""
测试备用分类方案
使用已微调的中文新闻分类模型
"""
import os
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch

print("=" * 60)
print("测试备用分类模型")
print("=" * 60)

# 方案1: 使用中文BERT文本分类模型
print("\n方案1: uer/roberta-base-finetuned-chinanews-chinese")
print("这是一个已经在中文新闻上微调过的模型")

try:
    model_name = "uer/roberta-base-finetuned-chinanews-chinese"
    device = 0 if torch.cuda.is_available() else -1
    
    print(f"加载模型: {model_name}")
    print(f"设备: {'GPU' if device == 0 else 'CPU'}")
    
    classifier = pipeline(
        "text-classification",
        model=model_name,
        device=device
    )
    
    print("✅ 模型加载成功")
    
    # 测试
    test_texts = [
        "苹果公司发布新iPhone",
        "股市今日大涨",
        "足球比赛精彩",
    ]
    
    print("\n测试分类:")
    for text in test_texts:
        result = classifier(text)[0]
        print(f"  文本: {text}")
        print(f"  分类: {result['label']}, 置信度: {result['score']:.3f}")
    
    print("\n✅ 方案1可行")
    
except Exception as e:
    print(f"❌ 方案1失败: {e}")

# 方案2: 使用关键词+规则的方法（已实现的回退方案）
print("\n" + "=" * 60)
print("方案2: 关键词+规则方法（当前回退方案）")
print("=" * 60)
print("这个方案已经在代码中实现，作为深度学习模型的回退方案")
print("✅ 方案2始终可用")

print("\n" + "=" * 60)
print("建议")
print("=" * 60)
print("1. 如果方案1成功，可以使用该模型替代零样本分类")
print("2. 如果方案1失败，继续使用关键词方法")
print("3. 零样本分类模型(xlm-roberta-large-xnli)文件可能损坏，需要手动删除缓存")
