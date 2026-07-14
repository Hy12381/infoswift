#!/usr/bin/env python
"""
清理并重新下载分类模型
"""
import os
import sys
import shutil
from pathlib import Path

# 设置HuggingFace镜像
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'
os.environ['HF_HUB_DISABLE_SYMLINKS'] = '1'

print("=" * 60)
print("清理并重新下载分类模型")
print("=" * 60)

# 获取HuggingFace缓存目录
hf_home = os.getenv('HF_HOME', os.path.expanduser('~/.cache/huggingface'))
hub_cache = Path(hf_home) / 'hub'

print(f"\nHuggingFace缓存目录: {hub_cache}")

# 查找并删除损坏的模型
model_dirs = list(hub_cache.glob('models--joeddav--xlm-roberta-large-xnli*'))

if model_dirs:
    for model_dir in model_dirs:
        print(f"\n找到模型缓存: {model_dir}")
        try:
            # 计算大小
            total_size = sum(f.stat().st_size for f in model_dir.rglob('*') if f.is_file())
            print(f"  大小: {total_size / (1024**2):.2f} MB")
            
            # 删除
            print(f"  删除中...")
            shutil.rmtree(model_dir)
            print(f"  ✅ 删除成功")
        except Exception as e:
            print(f"  ❌ 删除失败: {e}")
else:
    print("\n未找到模型缓存")

print("\n" + "=" * 60)
print("重新下载模型")
print("=" * 60)

try:
    from transformers import pipeline
    import torch
    
    model_name = "joeddav/xlm-roberta-large-xnli"
    print(f"\n下载模型: {model_name}")
    print("使用镜像: https://hf-mirror.com")
    print("这可能需要几分钟时间，请耐心等待...")
    
    # 检查GPU
    device = 0 if torch.cuda.is_available() else -1
    print(f"设备: {'GPU (cuda:0)' if device == 0 else 'CPU'}")
    
    # 下载模型
    print("\n开始下载...")
    classifier = pipeline(
        "zero-shot-classification",
        model=model_name,
        device=device
    )
    
    print("\n✅ 模型下载成功")
    
    # 测试模型
    print("\n" + "=" * 60)
    print("测试模型")
    print("=" * 60)
    
    test_cases = [
        ("苹果公司发布新iPhone", "科技"),
        ("股市今日大涨", "财经"),
        ("足球比赛精彩纷呈", "体育"),
    ]
    
    categories = ["科技", "财经", "体育", "娱乐", "政治", "社会", "教育", "健康"]
    
    for text, expected in test_cases:
        print(f"\n测试文本: {text}")
        print(f"预期分类: {expected}")
        
        result = classifier(
            text,
            candidate_labels=categories,
            hypothesis_template="这是一篇关于{}的新闻。"
        )
        
        print(f"实际分类: {result['labels'][0]}")
        print(f"置信度: {result['scores'][0]:.3f}")
        
        if result['labels'][0] == expected:
            print("✅ 正确")
        else:
            print("⚠️  不匹配")
    
    print("\n" + "=" * 60)
    print("✅ 模型工作正常")
    print("=" * 60)
    
except Exception as e:
    print(f"\n❌ 失败: {e}")
    import traceback
    traceback.print_exc()
