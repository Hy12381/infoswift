#!/usr/bin/env python
"""检查PyTorch和CUDA状态"""
import torch

print("=" * 60)
print("PyTorch 和 CUDA 状态检查")
print("=" * 60)

print(f"\nPyTorch版本: {torch.__version__}")
print(f"CUDA可用: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"CUDA版本: {torch.version.cuda}")
    print(f"cuDNN版本: {torch.backends.cudnn.version()}")
    print(f"GPU数量: {torch.cuda.device_count()}")
    print(f"当前GPU: {torch.cuda.current_device()}")
    print(f"GPU名称: {torch.cuda.get_device_name(0)}")
    
    # 测试GPU
    print("\n测试GPU计算:")
    x = torch.rand(5, 3).cuda()
    print(f"  创建GPU张量: {x.shape}")
    print(f"  设备: {x.device}")
    print("  ✅ GPU工作正常")
else:
    print("⚠️  CUDA不可用")

print("\n" + "=" * 60)
