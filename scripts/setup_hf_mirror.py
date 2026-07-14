#!/usr/bin/env python
"""
配置HuggingFace镜像加速

使用国内镜像站加速模型下载
"""

import os

# 设置HuggingFace镜像
# 可选镜像：
# 1. https://hf-mirror.com (推荐)
# 2. https://huggingface.co (官方，较慢)

MIRROR_URL = "https://hf-mirror.com"

# 设置环境变量
os.environ['HF_ENDPOINT'] = MIRROR_URL

# 禁用符号链接警告
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'

print(f"✅ HuggingFace镜像已设置为: {MIRROR_URL}")
print(f"✅ 符号链接警告已禁用")
print("\n使用方法：")
print("1. 在Python脚本开头导入此模块：")
print("   import scripts.setup_hf_mirror")
print("\n2. 或在命令行设置环境变量：")
print(f"   set HF_ENDPOINT={MIRROR_URL}")
print("   set HF_HUB_DISABLE_SYMLINKS_WARNING=1")
