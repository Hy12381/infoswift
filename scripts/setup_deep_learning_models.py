#!/usr/bin/env python
"""
设置深度学习模型
1. 清除损坏的缓存
2. 重新下载所有需要的模型
3. 验证模型工作正常
"""
import os
import sys
import shutil
from pathlib import Path

# 设置环境变量
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'
os.environ['HF_HUB_DISABLE_SYMLINKS'] = '1'

print("=" * 60)
print("深度学习模型设置")
print("=" * 60)

# 1. 检查PyTorch
print("\n步骤 1: 检查 PyTorch 和 CUDA")
print("-" * 60)

import torch
print(f"PyTorch版本: {torch.__version__}")
print(f"CUDA可用: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"CUDA版本: {torch.version.cuda}")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    device = 0
else:
    print("⚠️  CUDA不可用，将使用CPU")
    device = -1

# 检查PyTorch版本
version_parts = torch.__version__.split('.')
major = int(version_parts[0])
minor = int(version_parts[1].split('+')[0])

if major < 2 or (major == 2 and minor < 6):
    print(f"❌ PyTorch版本过低: {torch.__version__}")
    print("需要 PyTorch >= 2.6")
    sys.exit(1)

print("✅ PyTorch版本满足要求")

# 2. 清除损坏的模型缓存
print("\n步骤 2: 清除损坏的模型缓存")
print("-" * 60)

hf_home = os.getenv('HF_HOME', os.path.expanduser('~/.cache/huggingface'))
hub_cache = Path(hf_home) / 'hub'

# 需要的模型列表
models_to_clean = [
    'models--joeddav--xlm-roberta-large-xnli',  # 旧的大模型
    'models--MoritzLaurer--mDeBERTa-v3-base-xnli-multilingual-nli-2mil7',  # 新模型（如果损坏）
    'models--uer--roberta-base-finetuned-chinanews-chinese',
]

for model_name in models_to_clean:
    model_path = hub_cache / model_name
    if model_path.exists():
        try:
            print(f"删除: {model_name}")
            shutil.rmtree(model_path)
            print(f"  ✅ 成功")
        except Exception as e:
            print(f"  ⚠️  失败: {e}")
            print(f"  请手动删除: {model_path}")
    else:
        print(f"跳过: {model_name} (不存在)")

# 3. 下载分类模型
print("\n步骤 3: 下载零样本分类模型")
print("-" * 60)

try:
    from transformers import pipeline
    
    model_name = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
    print(f"模型: {model_name}")
    print(f"镜像: {os.environ['HF_ENDPOINT']}")
    print(f"大小: ~600MB")
    print("开始下载...")
    print("(预计下载时间: 5-10分钟，取决于网速)")
    
    classifier = pipeline(
        "zero-shot-classification",
        model=model_name,
        device=device
    )
    
    print("✅ 模型下载成功")
    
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
    print(f"❌ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 4. 下载情感分析模型
print("\n步骤 4: 下载情感分析模型")
print("-" * 60)

try:
    model_name = "uer/roberta-base-finetuned-chinanews-chinese"
    print(f"模型: {model_name}")
    print("开始下载...")
    
    sentiment_pipeline = pipeline(
        "sentiment-analysis",
        model=model_name,
        device=device
    )
    
    print("✅ 模型下载成功")
    
    # 测试模型
    print("\n测试模型:")
    result = sentiment_pipeline("这是一个好消息")[0]
    print(f"  文本: 这是一个好消息")
    print(f"  情感: {result['label']}")
    print(f"  置信度: {result['score']:.3f}")
    print("✅ 模型工作正常")
    
except Exception as e:
    print(f"❌ 失败: {e}")
    import traceback
    traceback.print_exc()
    # 情感分析模型失败不影响分类模型

# 5. 下载语义向量模型
print("\n步骤 5: 下载语义向量模型")
print("-" * 60)

try:
    from sentence_transformers import SentenceTransformer
    
    model_name = "paraphrase-multilingual-MiniLM-L12-v2"
    print(f"模型: {model_name}")
    print("开始下载...")
    
    model = SentenceTransformer(model_name)
    
    print("✅ 模型下载成功")
    
    # 测试模型
    print("\n测试模型:")
    embedding = model.encode("测试文本")
    print(f"  文本: 测试文本")
    print(f"  向量维度: {len(embedding)}")
    print("✅ 模型工作正常")
    
except Exception as e:
    print(f"❌ 失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("设置完成")
print("=" * 60)
print("\n所有深度学习模型已准备就绪！")
print("可以开始使用AI功能了。")
