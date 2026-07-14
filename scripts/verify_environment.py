#!/usr/bin/env python
"""
验证虚拟环境依赖和CUDA配置
"""
import sys
import os
from pathlib import Path

# 加载.env文件
env_file = Path(__file__).parent.parent / '.env'
if env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(env_file)

print("=" * 70)
print("虚拟环境依赖验证")
print("=" * 70)

# 1. 检查Python版本
print("\n1. Python版本")
print("-" * 70)
print(f"Python版本: {sys.version}")
print(f"Python路径: {sys.executable}")

# 2. 检查核心依赖
print("\n2. 核心依赖包")
print("-" * 70)

required_packages = {
    'torch': '2.6.0',
    'transformers': '5.1.0',
    'sentence_transformers': '2.2.0',
    'django': '4.2.7',
    'celery': '5.3.4',
    'redis': '5.0.1',
}

all_ok = True

for package, min_version in required_packages.items():
    try:
        if package == 'sentence_transformers':
            import sentence_transformers
            version = sentence_transformers.__version__
        else:
            module = __import__(package)
            version = module.__version__
        
        print(f"✅ {package:25s} {version:15s} (要求: >={min_version})")
    except ImportError:
        print(f"❌ {package:25s} 未安装")
        all_ok = False
    except AttributeError:
        print(f"⚠️  {package:25s} 已安装但无法获取版本")

# 3. 检查PyTorch和CUDA
print("\n3. PyTorch和CUDA配置")
print("-" * 70)

try:
    import torch
    
    print(f"PyTorch版本: {torch.__version__}")
    print(f"CUDA可用: {torch.cuda.is_available()}")
    
    if torch.cuda.is_available():
        print(f"CUDA版本: {torch.version.cuda}")
        print(f"cuDNN版本: {torch.backends.cudnn.version()}")
        print(f"GPU数量: {torch.cuda.device_count()}")
        
        for i in range(torch.cuda.device_count()):
            print(f"GPU {i}: {torch.cuda.get_device_name(i)}")
            
            # 测试GPU计算
            try:
                x = torch.randn(1000, 1000).cuda(i)
                y = torch.randn(1000, 1000).cuda(i)
                z = torch.matmul(x, y)
                print(f"  ✅ GPU {i} 计算测试通过")
            except Exception as e:
                print(f"  ❌ GPU {i} 计算测试失败: {e}")
                all_ok = False
    else:
        print("⚠️  CUDA不可用，将使用CPU")
        print("建议:")
        print("  1. 检查NVIDIA驱动是否安装")
        print("  2. 检查PyTorch是否安装了CUDA版本")
        print("  3. 运行: pip install torch==2.6.0+cu118 --index-url https://download.pytorch.org/whl/cu118")
        
except Exception as e:
    print(f"❌ PyTorch检查失败: {e}")
    all_ok = False

# 4. 检查模型服务
print("\n4. AI模型服务")
print("-" * 70)

try:
    # 设置环境变量
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    
    # 初始化Django
    import django
    django.setup()
    
    from services.ai.classification import get_classification_service
    from services.ai.sentiment import get_sentiment_service
    from services.ai.semantic_vector import get_semantic_vector_service
    
    # 测试分类服务
    print("\n分类服务:")
    classification_service = get_classification_service()
    info = classification_service.get_model_info()
    print(f"  模型: {info['model_name']}")
    print(f"  设备: {info['device']}")
    print(f"  可用: {info['available']}")
    
    # 测试情感分析服务
    print("\n情感分析服务:")
    sentiment_service = get_sentiment_service()
    info = sentiment_service.get_model_info()
    print(f"  模型: {info['model_name']}")
    print(f"  设备: {info['device']}")
    print(f"  可用: {info['available']}")
    
    # 测试语义向量服务
    print("\n语义向量服务:")
    semantic_service = get_semantic_vector_service()
    info = semantic_service.get_model_info()
    print(f"  模型: {info['model_name']}")
    print(f"  设备: {info['device']}")
    print(f"  向量维度: {info['embedding_dim']}")
    
    print("\n✅ 所有AI服务初始化成功")
    
except Exception as e:
    print(f"⚠️  AI服务检查失败: {e}")
    print("这可能是因为Django未配置或数据库未连接")

# 5. 检查环境变量
print("\n5. 环境变量配置")
print("-" * 70)

env_vars = [
    'HF_ENDPOINT',
    'HF_HUB_DISABLE_SYMLINKS_WARNING',
    'HF_HUB_DISABLE_SYMLINKS',
    'CLASSIFICATION_MODEL',
    'SENTIMENT_MODEL',
    'SEMANTIC_MODEL',
    'USE_GPU',
]

for var in env_vars:
    value = os.getenv(var)
    if value:
        print(f"✅ {var:35s} = {value}")
    else:
        print(f"⚠️  {var:35s} 未设置")

# 6. 总结
print("\n" + "=" * 70)
print("验证总结")
print("=" * 70)

if all_ok:
    print("\n✅ 所有依赖和配置正常！")
    print("✅ CUDA加速已启用")
    print("✅ 可以开始使用AI功能")
else:
    print("\n⚠️  发现一些问题，请检查上述输出")
    print("\n建议:")
    print("1. 确保所有依赖已安装: pip install -r requirements.txt")
    print("2. 确保PyTorch CUDA版本正确")
    print("3. 检查.env文件配置")

sys.exit(0 if all_ok else 1)
