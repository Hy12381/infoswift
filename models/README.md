# AI 模型目录

此目录用于存储本地下载的AI模型文件。

## 使用说明

### 在线模式（推荐）
默认情况下，系统会从HuggingFace自动下载模型。首次运行时会自动缓存到 `~/.cache/huggingface/` 目录。

配置：
```
USE_LOCAL_MODELS=False
```

### 本地模式
如果需要使用本地模型，请：

1. 下载模型文件到此目录
2. 设置环境变量：
```
USE_LOCAL_MODELS=True
AI_MODEL_PATH=./models
```

## 模型列表

系统使用以下AI模型：

1. **文章分类**: bert-base-chinese
2. **情感分析**: uer/roberta-base-finetuned-chinanews-chinese
3. **命名实体识别**: ckiplab/bert-base-chinese-ner
4. **智能问答**: uer/roberta-base-chinese-extractive-qa
5. **语义向量**: paraphrase-multilingual-MiniLM-L12-v2
6. **生成式摘要**: fnlp/bart-base-chinese

## 模型大小参考

- bert-base-chinese: ~400MB
- roberta-base: ~400MB
- MiniLM-L12: ~120MB
- bart-base-chinese: ~500MB

总计约 1.5-2GB

## GPU 支持

如果有NVIDIA GPU，系统会自动使用GPU加速推理。

检查GPU可用性：
```python
import torch
print(torch.cuda.is_available())
```
