"""等待 PyTorch 安装完成后验证。最多等待约 20 分钟。"""
import sys
import time

for i in range(40):  # 40 * 30s = 20 min
    try:
        import torch
        print("PyTorch:", torch.__version__)
        print("CUDA available:", torch.cuda.is_available())
        if torch.cuda.is_available():
            print("GPU:", torch.cuda.get_device_name(0))
        sys.exit(0)
    except ImportError:
        pass
    time.sleep(30)
print("Timeout: torch not installed yet. Run the pip install command in your terminal.")
sys.exit(1)
