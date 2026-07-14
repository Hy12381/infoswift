"""
序列化器
"""
from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import Profile, Tag, QuestionAnswer, ChatHistory
from .validators import (
    validate_username, validate_password as validate_password_strength,
    validate_email, validate_string_length
)


class UserRegisterSerializer(serializers.ModelSerializer):
    """用户注册序列化器"""
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        label='确认密码'
    )
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2')
        extra_kwargs = {
            'email': {'required': True}
        }
    
    def validate_username(self, value):
        """验证用户名格式"""
        try:
            validate_username(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(str(e))
        return value
    
    def validate_email(self, value):
        """验证邮箱格式和唯一性"""
        try:
            validate_email(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(str(e))
        
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('该邮箱已被注册')
        return value
    
    def validate_password(self, value):
        """验证密码强度"""
        try:
            validate_password_strength(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(str(e))
        return value
    
    def validate(self, attrs):
        """验证密码一致性"""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({
                'password2': '两次输入的密码不一致'
            })
        return attrs
    
    def create(self, validated_data):
        """创建用户"""
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        
        # 自动创建Profile
        Profile.objects.create(user=user)
        
        return user


class UserSerializer(serializers.ModelSerializer):
    """用户信息序列化器"""
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'date_joined')
        read_only_fields = ('id', 'date_joined')


class ProfileSerializer(serializers.ModelSerializer):
    """用户配置序列化器"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Profile
        fields = ('user', 'preferred_tags', 'created_at')
        read_only_fields = ('created_at',)
    
    def validate_preferred_tags(self, value):
        """验证标签slug存在性"""
        if not isinstance(value, list):
            raise serializers.ValidationError('preferred_tags必须是列表')
        
        # 验证所有slug都存在
        existing_slugs = set(Tag.objects.filter(slug__in=value).values_list('slug', flat=True))
        invalid_slugs = set(value) - existing_slugs
        
        if invalid_slugs:
            raise serializers.ValidationError(
                f'以下标签不存在: {", ".join(invalid_slugs)}'
            )
        
        return value


class TagSerializer(serializers.ModelSerializer):
    """标签序列化器"""
    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug', 'created_at')
        read_only_fields = ('id', 'created_at')



from .models import Article, Summary, Source


class SummarySerializer(serializers.ModelSerializer):
    """摘要序列化器"""
    class Meta:
        model = Summary
        fields = (
            'id', 'method', 'model_name', 'summary_text', 
            'char_len', 'upvotes', 'downvotes', 'created_at'
        )
        read_only_fields = fields


class SourceSerializer(serializers.ModelSerializer):
    """RSS源序列化器"""
    class Meta:
        model = Source
        fields = ('id', 'name', 'homepage')


class ArticleListSerializer(serializers.ModelSerializer):
    """文章列表序列化器"""
    source = SourceSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    summary = SummarySerializer(read_only=True)
    is_favorited = serializers.SerializerMethodField()
    ai_categories_list = serializers.SerializerMethodField()
    
    class Meta:
        model = Article
        fields = (
            'id', 'title', 'url', 'author', 'published_at', 
            'language', 'source', 'tags', 'summary', 
            'ai_categories_list', 'sentiment', 'quality_score', 
            'is_favorited', 'created_at'
        )
        read_only_fields = fields
    
    def get_is_favorited(self, obj):
        """获取收藏状态"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            from .models import UserFavorite
            return UserFavorite.objects.filter(
                user=request.user, article=obj
            ).exists()
        return False
    
    def get_ai_categories_list(self, obj):
        """获取AI分类列表"""
        if obj.ai_categories:
            # 如果已经是列表，直接返回
            if isinstance(obj.ai_categories, list):
                return obj.ai_categories
            # 如果是字符串（旧数据），尝试解析
            if isinstance(obj.ai_categories, str):
                try:
                    import json
                    return json.loads(obj.ai_categories)
                except:
                    return []
            # 如果是字典（旧格式），返回键列表
            if isinstance(obj.ai_categories, dict):
                return list(obj.ai_categories.keys())
        return []


class ArticleDetailSerializer(serializers.ModelSerializer):
    """文章详情序列化器"""
    source = SourceSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    summary = SummarySerializer(read_only=True)
    is_favorited = serializers.SerializerMethodField()
    content_preview = serializers.SerializerMethodField()
    ai_categories_list = serializers.SerializerMethodField()
    
    class Meta:
        model = Article
        fields = (
            'id', 'title', 'url', 'author', 'published_at', 
            'language', 'content_preview', 'content_html', 
            'source', 'tags', 'summary', 
            'ai_categories_list', 'sentiment', 'sentiment_score',
            'quality_score', 'entities', 'keywords',
            'is_favorited', 'created_at'
        )
        read_only_fields = fields
    
    def get_is_favorited(self, obj):
        """获取收藏状态"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            from .models import UserFavorite
            return UserFavorite.objects.filter(
                user=request.user, article=obj
            ).exists()
        return False
    
    def get_content_preview(self, obj):
        """获取内容预览（前400字符）"""
        return obj.content_text[:400] if obj.content_text else ''
    
    def get_ai_categories_list(self, obj):
        """获取AI分类列表"""
        if obj.ai_categories:
            # 如果已经是列表，直接返回
            if isinstance(obj.ai_categories, list):
                return obj.ai_categories
            # 如果是字符串（旧数据），尝试解析
            if isinstance(obj.ai_categories, str):
                try:
                    import json
                    return json.loads(obj.ai_categories)
                except:
                    return []
            # 如果是字典（旧格式），返回键列表
            if isinstance(obj.ai_categories, dict):
                return list(obj.ai_categories.keys())
        return []


class VoteSerializer(serializers.Serializer):
    """投票序列化器"""
    vote = serializers.ChoiceField(choices=['up', 'down'])
    
    def validate_vote(self, value):
        """验证投票类型"""
        if value not in ['up', 'down']:
            raise serializers.ValidationError('投票类型必须是 up 或 down')
        
        # 验证字符串长度
        try:
            validate_string_length(value, max_length=10, field_name='投票类型')
        except DjangoValidationError as e:
            raise serializers.ValidationError(str(e))
        
        return value


class QuestionSerializer(serializers.Serializer):
    """问答请求序列化器"""
    question = serializers.CharField(
        max_length=500,
        required=True,
        help_text='用户问题（使用疑问句：谁、什么、何时、何地、为什么、如何）'
    )
    
    def validate_question(self, value):
        """验证问题格式"""
        value = value.strip()
        
        # 验证长度
        if len(value) < 2:
            raise serializers.ValidationError('问题太短，至少需要2个字符')
        
        if len(value) > 500:
            raise serializers.ValidationError('问题太长，最多500个字符')
        
        return value


class AnswerSerializer(serializers.Serializer):
    """问答响应序列化器"""
    question = serializers.CharField()
    answer = serializers.CharField(allow_null=True)
    confidence = serializers.FloatField()
    question_type = serializers.CharField(allow_null=True)
    error = serializers.CharField(allow_null=True)


class QuestionAnswerSerializer(serializers.ModelSerializer):
    """问答记录序列化器"""
    article_title = serializers.CharField(source='article.title', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True, allow_null=True)
    
    class Meta:
        model = QuestionAnswer
        fields = (
            'id', 'article', 'article_title', 'username',
            'question', 'answer', 'confidence',
            'answer_start', 'answer_end', 'is_helpful',
            'created_at'
        )
        read_only_fields = ('id', 'created_at')


class QAFeedbackSerializer(serializers.Serializer):
    """问答反馈序列化器"""
    is_helpful = serializers.BooleanField(required=True)


# ==================== 聊天助手序列化器 ====================

class ChatMessageSerializer(serializers.Serializer):
    """聊天消息序列化器"""
    message = serializers.CharField(
        max_length=1000,
        required=True,
        help_text='用户消息内容'
    )
    session_id = serializers.CharField(
        max_length=100,
        required=False,
        allow_null=True,
        help_text='会话ID（可选，用于多轮对话）'
    )
    
    def validate_message(self, value):
        """验证消息内容"""
        value = value.strip()
        
        if len(value) < 1:
            raise serializers.ValidationError('消息不能为空')
        
        if len(value) > 1000:
            raise serializers.ValidationError('消息太长，最多1000个字符')
        
        return value


class ChatResponseSerializer(serializers.Serializer):
    """聊天响应序列化器"""
    message = serializers.CharField(help_text='助手回复消息')
    intent = serializers.CharField(help_text='识别的意图')
    confidence = serializers.FloatField(help_text='置信度')
    session_id = serializers.CharField(help_text='会话ID')
    action = serializers.DictField(help_text='需要执行的操作', required=False)


class ChatHistorySerializer(serializers.ModelSerializer):
    """聊天历史序列化器"""
    username = serializers.CharField(source='user.username', read_only=True, allow_null=True)
    
    class Meta:
        model = ChatHistory
        fields = (
            'id', 'username', 'session_id', 'role', 'message',
            'intent', 'entities', 'created_at'
        )
        read_only_fields = ('id', 'created_at')
