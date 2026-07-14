#!/usr/bin/env python
"""
健壮的模型下载脚本
支持断点续传和自动重试
"""
import os
import sys
import time
from pathlib import Path

# 设置环境变量
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'
os.environ['HF_HUB_DISABLE_SYMLINKS'] = '1'

print("=" * 60)
print("健壮的深度学习模型下载")
print("=" * 60)

# 检查PyTorch
import torch
print(f"\nPyTorch版本: {torch.__version__}")
print(f"CUDA可用: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    device = 0
else:
    device = -1

def download_with_retry(model_name, task, max_retries=5):
    """
    下载模型，支持重试
    
    Args:
        model_name: 模型名称
        task: 任务类型
        max_retries: 最大重试次数
    """
    from transformers import pipeline
    
    for attempt in range(1, max_retries + 1):
        try:
            print(f"\n尝试 {attempt}/{max_retries}: 下载 {model_name}")
            print(f"镜像: {os.environ['HF_ENDPOINT']}")
            print("开始下载...")
            
            start_time = time.time()
            
            # 创建pipeline会自动下载模型
            pipe = pipeline(task, model=model_name, device=device)
            
            elapsed = time.time() - start_time
            print(f"✅ 下载成功！耗时: {elapsed:.1f}秒")
            
            return pipe
            
        except Exception as e:
            error_msg = str(e)
            
            # 检查是否是网络错误
            if 'peer closed connection' in error_msg or 'RemoteProtocolError' in error_msg:
                print(f"⚠️  网络中断，等待5秒后重试...")
                time.sleep(5)
            elif 'timeout' in error_msg.lower():
                print(f"⚠️  连接超时，等待5秒后重试...")
                time.sleep(5)
            else:
                print(f"❌ 错误: {error_msg}")
                if attempt == max_retries:
                    raise
                time.sleep(3)
    
    raise Exception(f"下载失败，已重试{max_retries}次")

# 1. 下载零样本分类模型
print("\n" + "=" * 60)
print("步骤 1: 下载零样本分类模型")
print("=" * 60)

model_name = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
print(f"模型: {model_name}")
print(f"大小: ~600MB")

try:
    classifier = download_with_retry(model_name, "zero-shot-classification")
    
    # 测试模型
    print("\n测试模型:")
    result = classifier(
        "苹果公司发布新iPhone",
        candidate_labels=["科技", "财经", "体育"],
        multi_label=True
    )
    
    print(f"  文本: 苹果公司发布新iPhone")
    print(f"  分类: {result['labels'][0]}")
    print(f"  置信度: {result['scores'][0]:.3f}")
    print("✅ 模型工作正常")
    
except Exception as e:
    print(f"❌ 分类模型下载失败: {e}")
    print("\n建议:")
    print("1. 检查网络连接")
    print("2. 稍后再试")
    print("3. 或者使用关键词分类方法（不需要下载模型）")
    sys.exit(1)

# 2. 下载情感分析模型
print("\n" + "=" * 60)
print("步骤 2: 下载情感分析模型")
print("=" * 60)

model_name = "uer/roberta-base-finetuned-chinanews-chinese"
print(f"模型: {model_name}")
print(f"大小: ~409MB")

try:
    sentiment_pipe = download_with_retry(model_name, "sentiment-analysis")
    
    # 测试模型
    print("\n测试模型:")
    result = sentiment_pipe("这是一个好消息")[0]
    print(f"  文本: 这是一个好消息")
    print(f"  情感: {result['label']}")
    print(f"  置信度: {result['score']:.3f}")
    print("✅ 模型工作正常")
    
except Exception as e:
    print(f"⚠️  情感分析模型下载失败: {e}")
    print("可以继续，情感分析功能将不可用")

# 3. 下载语义向量模型
print("\n" + "=" * 60)
print("步骤 3: 下载语义向量模型")
print("=" * 60)

try:
    from sentence_transformers import SentenceTransformer
    
    model_name = "paraphrase-multilingual-MiniLM-L12-v2"
    print(f"模型: {model_name}")
    print(f"大小: ~471MB")
    
    for attempt in range(1, 6):
        try:
            print(f"\n尝试 {attempt}/5: 下载模型")
            start_time = time.time()
            
            model = SentenceTransformer(model_name)
            
            elapsed = time.time() - start_time
            print(f"✅ 下载成功！耗时: {elapsed:.1f}秒")
            
            # 测试模型
            print("\n测试模型:")
            embedding = model.encode("测试文本")
            print(f"  文本: 测试文本")
            print(f"  向量维度: {len(embedding)}")
            print("✅ 模型工作正常")
            
            break
            
        except Exception as e:
            if attempt < 5:
                print(f"⚠️  下载失败，等待5秒后重试...")
                time.sleep(5)
            else:
                print(f"⚠️  语义向量模型下载失败: {e}")
                print("可以继续，语义向量功能将不可用")
    
except Exception as e:
    print(f"⚠️  语义向量模块加载失败: {e}")

print("\n" + "=" * 60)
print("下载完成")
print("=" * 60)
print("\n✅ 核心模型（分类）已准备就绪！")
print("可以开始使用AI分类功能了。")
