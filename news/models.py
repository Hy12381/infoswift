from django.db import models
from django.contrib.auth.models import User
from django.core.validators import URLValidator, RegexValidator


class Tag(models.Model):
    """文章标签"""
    name = models.CharField(max_length=50, unique=True, verbose_name='标签名称')
    slug = models.SlugField(
        max_length=50, 
        unique=True, 
        validators=[RegexValidator(r'^[a-z0-9-]+$', '只允许小写字母、数字和连字符')],
        verbose_name='标签别名'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '标签'
        verbose_name_plural = '标签'
        indexes = [
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.name


class Source(models.Model):
    """RSS 源"""
    name = models.CharField(max_length=100, verbose_name='源名称')
    rss_url = models.URLField(
        max_length=255, 
        unique=True, 
        validators=[URLValidator()],
        verbose_name='RSS URL'
    )
    homepage = models.URLField(
        max_length=2048, 
        null=True, 
        blank=True,
        validators=[URLValidator()],
        verbose_name='主页 URL'
    )
    default_tag = models.ForeignKey(
        Tag, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name='默认标签'
    )
    is_active = models.BooleanField(default=True, verbose_name='是否激活')
    last_fetched_at = models.DateTimeField(null=True, blank=True, verbose_name='最后抓取时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = 'RSS 源'
        verbose_name_plural = 'RSS 源'
        indexes = [
            models.Index(fields=['is_active', '-last_fetched_at']),
        ]
    
    def __str__(self):
        return self.name


class Article(models.Model):
    """文章"""
    LANGUAGE_CHOICES = [
        ('zh', '中文'),
        ('en', '英文'),
    ]
    
    SENTIMENT_CHOICES = [
        ('positive', '正面'),
        ('neutral', '中性'),
        ('negative', '负面'),
    ]
    
    source = models.ForeignKey(Source, on_delete=models.CASCADE, verbose_name='来源')
    title = models.CharField(max_length=500, verbose_name='标题')
    url = models.URLField(
        max_length=2048,  # URL可以很长
        unique=False,  # 不在URL字段上设置unique
        validators=[URLValidator()],
        verbose_name='文章 URL'
    )
    url_hash = models.CharField(
        max_length=64,  # SHA256哈希值
        unique=True,  # 在哈希值上设置unique
        db_index=True,
        default='',  # 临时默认值，稍后会通过save方法自动生成
        verbose_name='URL哈希值'
    )
    author = models.CharField(max_length=200, null=True, blank=True, verbose_name='作者')
    published_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='发布时间')
    language = models.CharField(max_length=8, default='zh', choices=LANGUAGE_CHOICES, verbose_name='语言')
    content_text = models.TextField(verbose_name='文本内容')
    content_html = models.TextField(null=True, blank=True, verbose_name='HTML 内容')
    simhash = models.BigIntegerField(null=True, blank=True, db_index=True, verbose_name='SimHash 值')
    tags = models.ManyToManyField(Tag, related_name='articles', verbose_name='标签')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')
    
    # ==================== AI 功能扩展字段 ====================
    # AI分类结果 {"科技": 0.85, "财经": 0.72}
    ai_categories = models.JSONField(
        default=dict, 
        null=True, 
        blank=True, 
        verbose_name='AI分类结果'
    )
    
    # 情感类别: positive/neutral/negative
    sentiment = models.CharField(
        max_length=20, 
        null=True, 
        blank=True,
        choices=SENTIMENT_CHOICES,
        db_index=True,
        verbose_name='情感类别'
    )
    
    # 情感分数: -1到1
    sentiment_score = models.FloatField(
        null=True, 
        blank=True, 
        verbose_name='情感分数'
    )
    
    # 内容质量分数: 0-100
    quality_score = models.FloatField(
        null=True, 
        blank=True,
        db_index=True,
        verbose_name='内容质量分数'
    )
    
    # 命名实体 {"人名": [...], "地名": [...]}
    entities = models.JSONField(
        default=dict, 
        null=True, 
        blank=True, 
        verbose_name='命名实体'
    )
    
    # 关键词列表 ["关键词1", "关键词2"]
    keywords = models.JSONField(
        default=list, 
        null=True, 
        blank=True, 
        verbose_name='关键词列表'
    )
    
    # 语义向量 768维
    semantic_vector = models.JSONField(
        default=list, 
        null=True, 
        blank=True, 
        verbose_name='语义向量'
    )
    
    class Meta:
        verbose_name = '文章'
        verbose_name_plural = '文章'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['source', '-published_at']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['simhash']),
            models.Index(fields=['sentiment']),
            models.Index(fields=['quality_score']),
        ]
    
    def save(self, *args, **kwargs):
        """保存前自动生成URL哈希值"""
        if not self.url_hash:
            import hashlib
            self.url_hash = hashlib.sha256(self.url.encode('utf-8')).hexdigest()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.title


class Summary(models.Model):
    """文章摘要"""
    METHOD_CHOICES = [
        ('textrank', 'TextRank'),
        ('generative', 'Generative'),
        ('hybrid', 'Hybrid'),
    ]
    
    article = models.OneToOneField(Article, on_delete=models.CASCADE, verbose_name='文章')
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, verbose_name='生成方法')
    model_name = models.CharField(max_length=100, null=True, blank=True, verbose_name='模型名称')
    max_tokens = models.IntegerField(default=128, verbose_name='最大令牌数')
    summary_text = models.TextField(verbose_name='摘要文本')
    char_len = models.IntegerField(default=0, verbose_name='字符长度')
    upvotes = models.IntegerField(default=0, verbose_name='赞成票')
    downvotes = models.IntegerField(default=0, verbose_name='反对票')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    # ==================== AI 质量评估字段 ====================
    # ROUGE-L 分数
    rouge_score = models.FloatField(
        null=True, 
        blank=True, 
        verbose_name='ROUGE-L分数'
    )
    
    # AI 质量评分 0-100
    quality_score = models.FloatField(
        null=True, 
        blank=True, 
        verbose_name='AI质量评分'
    )
    
    class Meta:
        verbose_name = '摘要'
        verbose_name_plural = '摘要'
    
    def __str__(self):
        return f'{self.article.title} - {self.method}'


class Profile(models.Model):
    """用户配置"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='用户')
    preferred_tags = models.JSONField(default=list, verbose_name='偏好标签')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '用户配置'
        verbose_name_plural = '用户配置'
    
    def __str__(self):
        return f'{self.user.username} 的配置'


class UserFavorite(models.Model):
    """用户收藏"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    article = models.ForeignKey(Article, on_delete=models.CASCADE, verbose_name='文章')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '用户收藏'
        verbose_name_plural = '用户收藏'
        unique_together = [['user', 'article']]
        indexes = [
            models.Index(fields=['user', '-created_at']),
        ]
    
    def __str__(self):
        return f'{self.user.username} 收藏 {self.article.title}'


class UserFeedback(models.Model):
    """用户反馈（投票）"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    article = models.ForeignKey(Article, on_delete=models.CASCADE, verbose_name='文章')
    is_upvote = models.BooleanField(verbose_name='是否赞成')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '用户反馈'
        verbose_name_plural = '用户反馈'
        unique_together = [['user', 'article']]
    
    def __str__(self):
        vote_type = '赞' if self.is_upvote else '踩'
        return f'{self.user.username} {vote_type} {self.article.title}'



class AIModelCache(models.Model):
    """AI 模型缓存管理"""
    MODEL_TYPE_CHOICES = [
        ('classification', '文章分类'),
        ('sentiment', '情感分析'),
        ('ner', '命名实体识别'),
        ('qa', '智能问答'),
        ('semantic', '语义向量'),
        ('summary', '生成式摘要'),
        ('keyword', '关键词提取'),
    ]
    
    model_name = models.CharField(
        max_length=200, 
        unique=True, 
        verbose_name='模型名称'
    )
    model_type = models.CharField(
        max_length=50, 
        choices=MODEL_TYPE_CHOICES,
        verbose_name='模型类型'
    )
    model_path = models.CharField(
        max_length=500, 
        verbose_name='模型路径'
    )
    is_loaded = models.BooleanField(
        default=False, 
        verbose_name='是否已加载'
    )
    last_used_at = models.DateTimeField(
        null=True, 
        blank=True, 
        verbose_name='最后使用时间'
    )
    load_count = models.IntegerField(
        default=0, 
        verbose_name='加载次数'
    )
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name='创建时间'
    )
    
    class Meta:
        verbose_name = 'AI模型缓存'
        verbose_name_plural = 'AI模型缓存'
        indexes = [
            models.Index(fields=['model_type', '-last_used_at']),
        ]
    
    def __str__(self):
        return f'{self.model_name} ({self.get_model_type_display()})'


class ChatHistory(models.Model):
    """聊天历史记录"""
    ROLE_CHOICES = [
        ('user', '用户'),
        ('assistant', '助手'),
    ]
    
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        verbose_name='用户'
    )
    session_id = models.CharField(
        max_length=100, 
        db_index=True, 
        verbose_name='会话ID'
    )
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES,
        verbose_name='角色'
    )
    message = models.TextField(verbose_name='消息内容')
    intent = models.CharField(
        max_length=50, 
        null=True, 
        blank=True, 
        verbose_name='识别的意图'
    )
    entities = models.JSONField(
        default=dict, 
        null=True, 
        blank=True, 
        verbose_name='提取的实体'
    )
    created_at = models.DateTimeField(
        auto_now_add=True, 
        db_index=True, 
        verbose_name='创建时间'
    )
    
    class Meta:
        verbose_name = '聊天历史'
        verbose_name_plural = '聊天历史'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['session_id', '-created_at']),
        ]
    
    def __str__(self):
        return f'{self.session_id} - {self.get_role_display()}: {self.message[:50]}'


class QuestionAnswer(models.Model):
    """问答记录"""
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        verbose_name='用户'
    )
    article = models.ForeignKey(
        Article, 
        on_delete=models.CASCADE, 
        verbose_name='文章'
    )
    question = models.TextField(verbose_name='用户问题')
    answer = models.TextField(
        null=True, 
        blank=True, 
        verbose_name='答案文本'
    )
    confidence = models.FloatField(
        null=True, 
        blank=True, 
        verbose_name='置信度'
    )
    answer_start = models.IntegerField(
        null=True, 
        blank=True, 
        verbose_name='答案起始位置'
    )
    answer_end = models.IntegerField(
        null=True, 
        blank=True, 
        verbose_name='答案结束位置'
    )
    is_helpful = models.BooleanField(
        null=True, 
        blank=True, 
        verbose_name='答案是否有帮助'
    )
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name='创建时间'
    )
    
    class Meta:
        verbose_name = '问答记录'
        verbose_name_plural = '问答记录'
        indexes = [
            models.Index(fields=['article', '-created_at']),
            models.Index(fields=['user', '-created_at']),
        ]
    
    def __str__(self):
        return f'{self.article.title} - {self.question[:50]}'
