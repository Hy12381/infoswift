"""
下载正确的中文情感分析模型
"""
import os
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# 设置 HuggingFace 镜像
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'
os.environ['HF_HUB_DISABLE_SYMLINKS'] = '1'

def download_sentiment_model():
    """下载情感分析模型"""
    model_name = "uer/roberta-base-finetuned-dianping-chinese"
    
    print("=" * 60)
    print("下载中文情感分析模型")
    print("=" * 60)
    print(f"\n模型: {model_name}")
    print("说明: 基于大众点评数据训练的中文情感分析模型")
    print("标签: negative (负面) / positive (正面)")
    
    try:
        print("\n开始下载...")
        
        # 下载 tokenizer
        print("\n1. 下载 tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        print("   ✓ tokenizer 下载完成")
        
        # 下载模型
        print("\n2. 下载模型...")
        model = AutoModelForSequenceClassification.from_pretrained(model_name)
        print("   ✓ 模型下载完成")
        
        # 显示模型信息
        print("\n" + "=" * 60)
        print("模型信息")
        print("=" * 60)
        print(f"模型类型: {type(model).__name__}")
        print(f"标签数量: {model.config.num_labels}")
        
        if hasattr(model.config, 'id2label'):
            print(f"\nid2label 映射:")
            for id, label in model.config.id2label.items():
                print(f"  {id}: {label}")
        
        print("\n✓ 情感分析模型下载成功!")
        return True
        
    except Exception as e:
        print(f"\n✗ 下载失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    import sys
    success = download_sentiment_model()
    sys.exit(0 if success else 1)
