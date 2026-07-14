#!/usr/bin/env python
"""清除所有HuggingFace模型缓存"""
import os
import shutil
from pathlib import Path

print("=" * 60)
print("清除 HuggingFace 模型缓存")
print("=" * 60)

# 获取缓存目录
hf_home = os.getenv('HF_HOME', os.path.expanduser('~/.cache/huggingface'))
hub_cache = Path(hf_home) / 'hub'

print(f"\n缓存目录: {hub_cache}")

if not hub_cache.exists():
    print("缓存目录不存在")
    exit(0)

# 列出所有模型
model_dirs = list(hub_cache.glob('models--*'))

if not model_dirs:
    print("没有找到模型缓存")
    exit(0)

print(f"\n找到 {len(model_dirs)} 个模型缓存:")

total_size = 0
for model_dir in model_dirs:
    try:
        size = sum(f.stat().st_size for f in model_dir.rglob('*') if f.is_file())
        total_size += size
        print(f"  - {model_dir.name}: {size / (1024**2):.2f} MB")
    except Exception as e:
        print(f"  - {model_dir.name}: 无法计算大小 ({e})")

print(f"\n总大小: {total_size / (1024**3):.2f} GB")

# 询问是否删除
print("\n⚠️  警告: 这将删除所有模型缓存，需要重新下载")
response = input("是否继续? (yes/no): ")

if response.lower() != 'yes':
    print("已取消")
    exit(0)

# 删除所有模型
print("\n开始删除...")
deleted = 0
failed = 0

for model_dir in model_dirs:
    try:
        print(f"  删除: {model_dir.name}...")
        shutil.rmtree(model_dir)
        deleted += 1
        print(f"    ✅ 成功")
    except Exception as e:
        print(f"    ❌ 失败: {e}")
        failed += 1

print(f"\n完成:")
print(f"  成功删除: {deleted}")
print(f"  删除失败: {failed}")
print(f"  释放空间: {total_size / (1024**3):.2f} GB")

print("\n" + "=" * 60)
