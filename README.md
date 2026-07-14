# Info-Swift - 基于 AI 的个性化新闻聚合与推荐系统

Info-Swift 是一个智能新闻聚合系统，通过 RSS 源自动抓取新闻内容，使用深度学习AI技术进行文章分类、情感分析、实体识别、关键词提取和智能摘要生成，并提供基于语义向量的个性化推荐功能。

## 主要功能

### 核心功能
- 📰 **RSS 源管理**：支持多个 RSS 源的管理和定时抓取
- 🤖 **智能摘要**：基于 BART 的生成式摘要 + TextRank 抽取式摘要混合策略
- 🔍 **内容去重**：使用 SimHash 算法识别重复内容
- 🎯 **个性化推荐**：基于 Sentence-BERT 语义向量的智能推荐
- 👤 **用户系统**：支持用户注册、登录、偏好设置
- ⭐ **收藏与反馈**：用户可收藏文章并对摘要质量投票
- 🔐 **JWT 认证**：安全的 API 访问控制

### AI 功能
- 🏷️ **文章分类**：基于零样本分类的多标签文章分类（科技、财经、体育等8个类别）
- 😊 **情感分析**：基于 RoBERTa 的中文情感分析（正面/负面）
- 🔤 **命名实体识别**：识别人名、地名、机构名等实体
- 🔑 **关键词提取**：基于 KeyBERT 的智能关键词提取
- 🧠 **语义理解**：使用 Sentence-BERT 生成语义向量，实现语义级别的文章推荐

## 技术栈

### 后端框架
- **Web框架**：Django 4.2 + Django REST Framework
- **数据库**：MySQL 8.0
- **缓存/队列**：Redis 7.0
- **任务队列**：Celery + Celery Beat

### AI/ML 技术栈
- **深度学习框架**：PyTorch 2.6.0 (CUDA 11.8)
- **Transformers**：Hugging Face Transformers 5.1.0
- **NLP 库**：jieba, langdetect, scikit-learn
- **AI 模型**：
  - 文章分类：MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7
  - 情感分析：uer/roberta-base-finetuned-dianping-chinese
  - 语义向量：paraphrase-multilingual-MiniLM-L12-v2
  - 实体识别：ckiplab/bert-base-chinese-ner
  - 关键词提取：KeyBERT + Sentence-BERT
  - 生成式摘要：fnlp/bart-base-chinese

### 硬件要求
- **Python 版本**：3.11.7
- **GPU**：NVIDIA GPU (推荐，支持 CUDA 11.8)
- **内存**：建议 8GB 以上
- **存储**：模型文件约 5GB

## 快速开始

### 1. 环境准备

确保已安装：
- Python 3.11.7
- MySQL 8.0
- Redis 7.0
- NVIDIA GPU 驱动 (可选，用于 GPU 加速)
- CUDA 11.8 (可选)

### 2. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env` 并修改配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置数据库和 Redis 连接信息。

**重要配置项**：
- `SECRET_KEY`: Django 密钥（生产环境必须修改）
- `DEBUG`: 调试模式（生产环境设置为 False）
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`: 数据库配置
- `USE_GPU`: 是否使用 GPU 加速（True/False）
- `HF_ENDPOINT`: HuggingFace 镜像地址（加速模型下载）

### 4. 初始化数据库

```bash
# 创建数据库
mysql -u root -p
CREATE DATABASE infoswift CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;

# 执行迁移
python manage.py migrate

# 创建超级管理员
python scripts/create_superuser.py

# 创建测试数据（可选）
python scripts/create_test_data.py
```

### 5. 下载 AI 模型（首次运行）

```bash
# 下载所有 AI 模型
python scripts/setup_deep_learning_models.py
```

模型会自动下载到 `models/` 目录，首次下载约需 10-30 分钟（取决于网络速度）。

### 6. 启动服务

```bash
# 启动 Django 开发服务器
python manage.py runserver

# 启动 Celery Worker（新终端）
celery -A config worker -l info -P eventlet

# 启动 Celery Beat（新终端）
celery -A config beat -l info
```

### 7. 访问系统

- **前端页面**：http://127.0.0.1:8000/
- **API 文档**：http://127.0.0.1:8000/api/docs/
- **管理后台**：http://127.0.0.1:8000/admin/

请使用 `python manage.py createsuperuser` 创建本地管理员账号。
## API 文档

### 认证接口

- `POST /api/auth/register/` - 用户注册
- `POST /api/auth/login/` - 用户登录
- `POST /api/auth/refresh/` - 刷新令牌

### 用户接口

- `GET /api/user/me/` - 获取当前用户信息
- `PUT /api/user/preferences/` - 更新用户偏好

### 文章接口

- `GET /api/articles/` - 获取文章列表
  - 查询参数：`page`, `page_size`, `tag`, `q`
- `GET /api/articles/{id}/` - 获取文章详情
- `POST /api/articles/{id}/favorite/` - 收藏文章
- `DELETE /api/articles/{id}/favorite/` - 取消收藏
- `POST /api/articles/{id}/vote/` - 对摘要投票
- `GET /api/articles/{id}/recommendations/` - 获取推荐文章

### AI 功能接口

- `GET /api/articles/by-sentiment/` - 按情感类型筛选文章
- `GET /api/articles/sentiment-stats/` - 情感统计
- `GET /api/articles/{id}/entities/` - 获取文章实体
- `GET /api/articles/entity-stats/` - 实体统计
- `GET /api/articles/by-keyword/` - 按关键词搜索
- `GET /api/articles/keyword-cloud/` - 关键词云

### 标签接口

- `GET /api/tags/` - 获取标签列表

## 管理后台

访问 `http://127.0.0.1:8000/admin/` 进入 Django Admin 后台。

功能包括：
- RSS 源管理
- 文章管理（支持按 AI 分类、情感筛选）
- 用户管理
- 标签管理
- 摘要管理
- AI 模型缓存管理

## 定时任务

系统自动执行以下定时任务：

- **每小时**：抓取所有活跃的 RSS 源
- **每日凌晨 2 点**：构建 TF-IDF 推荐索引

每篇新文章入库后会自动触发以下 AI 任务：
- 生成摘要
- 文章分类
- 情感分析
- 语义向量计算
- 实体提取
- 关键词提取

## 项目结构

```
infoswift/
├── config/              # Django 配置
│   ├── settings.py      # 设置文件
│   ├── urls.py          # 主路由
│   └── celery.py        # Celery 配置
├── news/                # 新闻应用
│   ├── models.py        # 数据模型
│   ├── views.py         # API 视图
│   ├── serializers.py   # 序列化器
│   ├── admin.py         # Admin 配置
│   ├── tasks.py         # Celery 任务
│   ├── middleware.py    # 中间件（API日志）
│   ├── validators.py    # 输入验证
│   └── urls.py          # 应用路由
├── services/            # 业务服务层
│   ├── content_fetcher.py   # 内容抓取
│   ├── deduplication.py     # 去重服务
│   ├── summary.py           # 摘要生成
│   ├── recommendation.py    # 推荐服务
│   └── ai/                  # AI 服务
│       ├── classification.py    # 文章分类
│       ├── sentiment.py         # 情感分析
│       ├── semantic_vector.py   # 语义向量
│       ├── ner.py               # 命名实体识别
│       ├── keyword_extraction.py # 关键词提取
│       └── generative_summary.py # 生成式摘要
├── scripts/             # 工具脚本
│   ├── setup_deep_learning_models.py  # 模型下载
│   ├── test_all_features_comprehensive.py  # 完整测试
│   └── ...
├── logs/                # 日志文件
│   ├── infoswift.log    # 主日志
│   ├── celery.log       # Celery 任务日志
│   └── api.log          # API 请求日志
├── models/              # AI 模型文件
├── var/                 # 索引文件
├── requirements.txt     # 依赖列表
├── .env                 # 环境变量
└── .env.example         # 环境变量示例
```

## 核心算法

### 1. SimHash 去重

使用 SimHash 算法计算文章指纹，通过汉明距离判断内容相似度。

### 2. 混合摘要策略

- **短文章（<500字）**：使用 TextRank 抽取式摘要
- **长文章（≥500字）**：优先使用 BART 生成式摘要，失败则回退到 TextRank

### 3. 零样本文章分类

使用 mDeBERTa 模型进行零样本分类，无需训练即可对文章进行多标签分类。

### 4. 语义向量推荐

使用 Sentence-BERT 生成文章语义向量，通过余弦相似度计算推荐相关文章。

### 5. 命名实体识别

使用 BERT-based NER 模型识别文章中的人名、地名、机构名等实体。

### 6. 关键词提取

使用 KeyBERT 结合 Sentence-BERT 提取文章关键词，支持 MMR 算法增加多样性。

## 性能指标

### AI 功能性能（基于 NVIDIA RTX 3060）

- **文章分类**：~1.08秒/篇（目标≤2秒）✅
- **情感分析**：~0.82秒/篇（目标≤1秒）✅
- **实体识别**：~0.01-0.02秒/篇（目标≤1秒）✅ 优秀
- **关键词提取**：~0.02-0.03秒/篇（目标≤3秒）✅ 优秀
- **语义向量**：~0.5秒/篇
- **生成式摘要**：~5-10秒/篇

### AI 功能准确率

- **文章分类**：100%（测试集）
- **情感分析**：80%（达标≥80%）
- **实体识别**：75%（略低于80%目标）
- **推荐系统**：90%+相关性

## 开发指南

### 运行测试

```bash
# 完整系统测试
python scripts/test_all_features_comprehensive.py

# AI 功能测试
python scripts/test_ai_comprehensive.py

# 日志系统测试
python scripts/test_logging.py

# 性能测试
python scripts/test_ai_performance.py
```

### 代码规范

- 遵循 PEP 8 代码风格
- 使用类型提示
- 添加必要的中文注释和文档字符串
- 使用结构化日志记录

### 安全最佳实践

1. **生产环境配置**：
   - 修改 `SECRET_KEY` 为随机字符串
   - 设置 `DEBUG=False`
   - 配置 `ALLOWED_HOSTS` 为实际域名
   - 启用 HTTPS（`SECURE_SSL_REDIRECT=True`）

2. **输入验证**：
   - 使用 `news/validators.py` 中的验证函数
   - 验证 URL 格式和长度
   - 验证用户输入的字符串长度
   - 清理 HTML 内容

3. **密码安全**：
   - Django 默认使用 PBKDF2 哈希算法
   - 密码必须至少8个字符，包含字母和数字

4. **API 安全**：
   - 使用 JWT 认证
   - 配置 CORS 策略
   - 记录所有 API 请求日志

## 日志系统

系统使用结构化 JSON 日志，便于解析和分析：

```bash
# 查看主日志
tail -f logs/infoswift.log

# 查看 Celery 任务日志
tail -f logs/celery.log

# 查看 API 请求日志
tail -f logs/api.log

# 使用 jq 解析 JSON 日志
cat logs/celery.log | jq '.'
```

## 故障排查

### 常见问题

1. **模型下载失败**：
   - 检查网络连接
   - 使用 HuggingFace 镜像：`HF_ENDPOINT=https://hf-mirror.com`
   - 手动下载模型到 `models/` 目录

2. **GPU 不可用**：
   - 检查 CUDA 安装：`nvidia-smi`
   - 检查 PyTorch CUDA 支持：`python scripts/check_pytorch_cuda.py`
   - 设置 `USE_GPU=False` 使用 CPU

3. **Celery 任务不执行**：
   - 检查 Redis 是否运行
   - 检查 Celery Worker 是否启动
   - 查看 Celery 日志：`logs/celery.log`

4. **数据库连接失败**：
   - 检查 MySQL 是否运行
   - 检查 `.env` 中的数据库配置
   - 确认数据库已创建

## 许可证

MIT License

## 作者

Info-Swift Team

## 致谢

- HuggingFace Transformers
- Django & Django REST Framework
- Celery
- 所有开源 AI 模型的作者
