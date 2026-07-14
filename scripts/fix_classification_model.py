#!/usr/bin/env python
"""
修复分类模型缓存问题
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
print("修复分类模型缓存")
print("=" * 60)

# 获取缓存目录
from huggingface_hub import scan_cache_dir
cache_info = scan_cache_dir()

print(f"\n当前缓存大小: {cache_info.size_on_disk / (1024**3):.2f} GB")

# 查找损坏的模型
model_name = "joeddav/xlm-roberta-large-xnli"
print(f"\n查找模型: {model_name}")

for repo in cache_info.repos:
    if model_name in repo.repo_id:
        print(f"\n找到模型缓存:")
        print(f"  仓库ID: {repo.repo_id}")
        print(f"  大小: {repo.size_on_disk / (1024**2):.2f} MB")
        print(f"  修订版本数: {len(repo.revisions)}")
        
        # 删除该模型缓存
        print(f"\n删除损坏的模型缓存...")
        try:
            delete_strategy = cache_info.delete_revisions(repo.repo_id)
            print(f"  将释放空间: {delete_strategy.expected_freed_size / (1024**2):.2f} MB")
            delete_strategy.execute()
            print(f"  ✅ 删除成功")
        except Exception as e:
            print(f"  ❌ 删除失败: {e}")

print("\n" + "=" * 60)
print("重新下载模型")
print("=" * 60)

try:
    from transformers import pipeline
    
    print(f"\n下载模型: {model_name}")
    print("这可能需要几分钟时间...")
    
    # 强制重新下载
    classifier = pipeline(
        "zero-shot-classification",
        model=model_name,
        device=0 if __import__('torch').cuda.is_available() else -1,
        force_download=True
    )
    
    print("\n✅ 模型下载成功")
    
    # 测试模型
    print("\n测试模型:")
    result = classifier(
        "苹果公司发布新iPhone",
        candidate_labels=["科技", "财经", "体育"],
        hypothesis_template="这是一篇关于{}的新闻。"
    )
    
    print(f"  测试文本: 苹果公司发布新iPhone")
    print(f"  分类结果: {result['labels'][0]}")
    print(f"  置信度: {result['scores'][0]:.3f}")
    print("\n✅ 模型工作正常")
    
except Exception as e:
    print(f"\n❌ 模型下载或测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("完成")
print("=" * 60)
