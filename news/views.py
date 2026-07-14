from rest_framework import viewsets, status, generics, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.db.models import Q, Case, When, IntegerField
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import connection
import json

from .models import Tag, Article, Summary, Profile, UserFavorite, UserFeedback, QuestionAnswer
from .serializers import (
    UserRegisterSerializer, UserSerializer, ProfileSerializer,
    TagSerializer, ArticleListSerializer, ArticleDetailSerializer,
    VoteSerializer, QuestionSerializer, AnswerSerializer,
    QuestionAnswerSerializer, QAFeedbackSerializer
)
from .forms import CustomUserCreationForm, PreferencesForm, LoginForm
from .validators import validate_pagination_params, sanitize_html


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """
    健康检查端点
    用于Docker容器健康检查和负载均衡器探测
    """
    try:
        # 检查数据库连接
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        
        return Response({
            'status': 'healthy',
            'database': 'connected',
            'service': 'infoswift'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({
            'status': 'unhealthy',
            'error': str(e)
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class RegisterView(generics.CreateAPIView):
    """用户注册"""
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    serializer_class = UserRegisterSerializer


class UserMeView(generics.RetrieveAPIView):
    """获取当前用户信息"""
    permission_classes = (IsAuthenticated,)
    serializer_class = UserSerializer
    
    def get_object(self):
        return self.request.user


class UserPreferencesView(generics.UpdateAPIView):
    """更新用户偏好设置"""
    permission_classes = (IsAuthenticated,)
    serializer_class = ProfileSerializer
    
    def get_object(self):
        profile, created = Profile.objects.get_or_create(user=self.request.user)
        return profile


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """标签视图集"""
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = (AllowAny,)


class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    """文章视图集"""
    permission_classes = (AllowAny,)
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ArticleDetailSerializer
        return ArticleListSerializer
    
    def get_queryset(self):
        queryset = Article.objects.select_related('source', 'summary').prefetch_related('tags')
        
        # 标签过滤
        tag_slug = self.request.query_params.get('tag')
        if tag_slug:
            # 验证标签slug格式
            try:
                from .validators import validate_tag_slug
                validate_tag_slug(tag_slug)
            except DjangoValidationError:
                # 如果验证失败，返回空查询集
                return queryset.none()
            queryset = queryset.filter(tags__slug=tag_slug)
        
        # AI分类过滤
        ai_category = self.request.query_params.get('ai_category')
        if ai_category:
            # 验证字符串长度
            try:
                from .validators import validate_string_length
                validate_string_length(ai_category, max_length=50, field_name='AI分类')
            except DjangoValidationError:
                return queryset.none()
            queryset = queryset.filter(ai_categories__icontains=ai_category)
        
        # 关键词搜索
        q = self.request.query_params.get('q')
        if q:
            # 验证搜索关键词长度
            try:
                from .validators import validate_string_length
                validate_string_length(q, max_length=200, field_name='搜索关键词')
                # 清理HTML内容
                q = sanitize_html(q, allowed_tags=[])
            except DjangoValidationError:
                return queryset.none()
            queryset = queryset.filter(
                Q(title__icontains=q) | Q(content_text__icontains=q)
            )
        
        # 如果用户已登录且有偏好标签，优先展示偏好标签文章
        if self.request.user.is_authenticated:
            try:
                profile = self.request.user.profile
                if profile.preferred_tags:
                    # 使用 CASE WHEN 进行排序，偏好标签的文章排在前面
                    from django.db.models import Case, When, IntegerField
                    preferred_ordering = Case(
                        *[When(tags__slug=slug, then=1) for slug in profile.preferred_tags],
                        default=0,
                        output_field=IntegerField()
                    )
                    queryset = queryset.annotate(
                        is_preferred=preferred_ordering
                    ).order_by('-is_preferred', '-created_at')
                    return queryset.distinct()
            except Profile.DoesNotExist:
                pass
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def favorite(self, request, pk=None):
        """收藏文章"""
        article = self.get_object()
        favorite, created = UserFavorite.objects.get_or_create(
            user=request.user,
            article=article
        )
        if created:
            return Response({'detail': 'favorited'}, status=status.HTTP_201_CREATED)
        return Response({'detail': 'already favorited'}, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['delete'], permission_classes=[IsAuthenticated])
    def unfavorite(self, request, pk=None):
        """取消收藏"""
        article = self.get_object()
        deleted, _ = UserFavorite.objects.filter(
            user=request.user,
            article=article
        ).delete()
        if deleted:
            return Response({'detail': 'unfavorited'}, status=status.HTTP_200_OK)
        return Response({'detail': 'not favorited'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def vote(self, request, pk=None):
        """对摘要投票"""
        article = self.get_object()
        serializer = VoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # 检查是否已投票
        if UserFeedback.objects.filter(user=request.user, article=article).exists():
            return Response(
                {'detail': '您已经对该文章投过票了'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 创建反馈记录
        is_upvote = serializer.validated_data['vote'] == 'up'
        UserFeedback.objects.create(
            user=request.user,
            article=article,
            is_upvote=is_upvote
        )
        
        # 更新摘要的投票数
        try:
            summary = article.summary
            if is_upvote:
                summary.upvotes += 1
            else:
                summary.downvotes += 1
            summary.save()
        except Summary.DoesNotExist:
            pass
        
        return Response({'detail': 'ok'}, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['get'])
    def recommendations(self, request, pk=None):
        """获取推荐文章"""
        from services.recommendation import RecommendationService
        
        article = self.get_object()
        
        # 获取推荐
        service = RecommendationService()
        recommended_ids = service.get_recommendations(article.id, top_n=5)
        
        # 查询推荐文章
        recommended_articles = Article.objects.filter(
            id__in=recommended_ids
        ).select_related('source', 'summary').prefetch_related('tags')
        
        # 按推荐顺序排序
        id_to_article = {art.id: art for art in recommended_articles}
        ordered_articles = [id_to_article[aid] for aid in recommended_ids if aid in id_to_article]
        
        # 序列化
        serializer = self.get_serializer(ordered_articles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='by-sentiment')
    def by_sentiment(self, request):
        """按情感类型筛选文章"""
        sentiment = request.query_params.get('sentiment')
        
        if not sentiment:
            return Response(
                {'detail': '请提供 sentiment 参数 (positive/neutral/negative)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if sentiment not in ['positive', 'neutral', 'negative']:
            return Response(
                {'detail': '无效的情感类型，请使用 positive/neutral/negative'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 查询指定情感的文章
        queryset = Article.objects.filter(
            sentiment=sentiment
        ).select_related('source', 'summary').prefetch_related('tags').order_by('-created_at')
        
        # 分页
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='sentiment-stats')
    def sentiment_stats(self, request):
        """获取情感统计信息"""
        from django.db.models import Count, Avg
        from datetime import datetime, timedelta
        
        # 获取时间范围参数（默认最近7天）
        days = int(request.query_params.get('days', 7))
        start_date = datetime.now() - timedelta(days=days)
        
        # 统计各情感类型的文章数量
        sentiment_counts = Article.objects.filter(
            created_at__gte=start_date,
            sentiment__isnull=False
        ).values('sentiment').annotate(
            count=Count('id'),
            avg_score=Avg('sentiment_score')
        ).order_by('sentiment')
        
        # 按日期统计情感分布
        from django.db.models.functions import TruncDate
        daily_stats = Article.objects.filter(
            created_at__gte=start_date,
            sentiment__isnull=False
        ).annotate(
            date=TruncDate('created_at')
        ).values('date', 'sentiment').annotate(
            count=Count('id')
        ).order_by('date', 'sentiment')
        
        return Response({
            'sentiment_counts': list(sentiment_counts),
            'daily_stats': list(daily_stats),
            'date_range': {
                'start': start_date.date(),
                'end': datetime.now().date(),
                'days': days
            }
        })
    
    @action(detail=False, methods=['get'], url_path='high-quality')
    def high_quality(self, request):
        """获取高质量文章（质量分数≥80）"""
        # 获取质量分数阈值参数（默认80）
        threshold = float(request.query_params.get('threshold', 80))
        
        # 验证阈值范围
        if threshold < 0 or threshold > 100:
            return Response(
                {'detail': '阈值必须在0-100之间'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 查询高质量文章
        queryset = Article.objects.filter(
            quality_score__gte=threshold
        ).select_related('source', 'summary').prefetch_related('tags').order_by('-quality_score', '-created_at')
        
        # 分页
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
        
        # 格式化结果
        stats = {
            'period': {
                'start': start_date.isoformat(),
                'end': datetime.now().isoformat(),
                'days': days
            },
            'summary': list(sentiment_counts),
            'daily': list(daily_stats)
        }
        
        return Response(stats)
    
    @action(detail=True, methods=['get'], url_path='entities')
    def get_entities(self, request, pk=None):
        """获取文章的命名实体"""
        article = self.get_object()
        
        if not article.entities:
            return Response(
                {'detail': '该文章尚未提取实体'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        return Response({
            'article_id': article.id,
            'title': article.title,
            'entities': article.entities
        })
    
    @action(detail=False, methods=['get'], url_path='entity-stats')
    def entity_stats(self, request):
        """获取实体统计信息"""
        from collections import Counter
        
        # 获取实体类型参数（可选）
        entity_type = request.query_params.get('type')
        
        # 获取所有有实体的文章
        articles = Article.objects.filter(
            entities__isnull=False
        ).exclude(entities={})
        
        # 统计实体
        all_entities = {}
        for article in articles:
            entities = article.entities
            if not entities:
                continue
            
            for ent_type, ent_list in entities.items():
                # 如果指定了类型，只统计该类型
                if entity_type and ent_type != entity_type:
                    continue
                
                if ent_type not in all_entities:
                    all_entities[ent_type] = []
                all_entities[ent_type].extend(ent_list)
        
        # 统计每个类型的Top实体
        stats = {}
        for ent_type, ent_list in all_entities.items():
            counter = Counter(ent_list)
            # 取Top 20
            stats[ent_type] = [
                {'entity': entity, 'count': count}
                for entity, count in counter.most_common(20)
            ]
        
        return Response({
            'total_articles': articles.count(),
            'entity_types': list(stats.keys()),
            'statistics': stats
        })
    
    @action(detail=False, methods=['get'], url_path='by-keyword')
    def by_keyword(self, request):
        """按关键词搜索文章"""
        keyword = request.query_params.get('keyword')
        
        if not keyword:
            return Response(
                {'detail': '请提供 keyword 参数'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 查询包含该关键词的文章
        queryset = Article.objects.filter(
            keywords__icontains=keyword
        ).select_related('source', 'summary').prefetch_related('tags').order_by('-created_at')
        
        # 分页
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='keyword-cloud')
    def keyword_cloud(self, request):
        """获取关键词云数据"""
        from collections import Counter
        
        # 获取Top N参数（默认50）
        top_n = int(request.query_params.get('top_n', 50))
        
        # 获取所有有关键词的文章
        articles = Article.objects.filter(
            keywords__isnull=False
        ).exclude(keywords=[])
        
        # 统计所有关键词
        all_keywords = []
        for article in articles:
            if article.keywords:
                all_keywords.extend(article.keywords)
        
        # 统计频率
        counter = Counter(all_keywords)
        
        # 取Top N
        top_keywords = [
            {'keyword': keyword, 'count': count}
            for keyword, count in counter.most_common(top_n)
        ]
        
        return Response({
            'total_articles': articles.count(),
            'total_keywords': len(counter),
            'keywords': top_keywords
        })
    
    @action(detail=True, methods=['post'], url_path='ask')
    def ask_question(self, request, pk=None):
        """
        智能问答接口
        POST /api/articles/{id}/ask
        请求体: {"question": "这篇文章讲了什么？"}
        """
        import time
        from services.ai.qa import get_qa_service
        
        article = self.get_object()
        
        # 验证请求数据
        serializer = QuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        question = serializer.validated_data['question']
        
        # 检查文章是否有内容
        if not article.content_text:
            return Response(
                {'detail': '该文章没有可用的内容'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 调用问答服务
        start_time = time.time()
        qa_service = get_qa_service()
        
        try:
            result = qa_service.answer_question(
                question=question,
                context=article.content_text
            )
            
            elapsed_time = time.time() - start_time
            
            # 检查响应时间（目标≤3秒）
            if elapsed_time > 3.0:
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"问答响应时间过长: {elapsed_time:.2f}秒")
            
            # 保存问答记录
            qa_record = QuestionAnswer.objects.create(
                user=request.user if request.user.is_authenticated else None,
                article=article,
                question=question,
                answer=result.get('answer'),
                confidence=result.get('confidence', 0.0),
                answer_start=result.get('start', -1),
                answer_end=result.get('end', -1)
            )
            
            # 构造响应
            response_data = {
                'qa_id': qa_record.id,
                'question': question,
                'answer': result.get('answer'),
                'confidence': result.get('confidence', 0.0),
                'question_type': result.get('question_type'),
                'response_time': round(elapsed_time, 2),
                'error': result.get('error')
            }
            
            # 如果置信度太低或没有答案，返回提示
            if not result.get('answer') or result.get('confidence', 0) < 0.5:
                response_data['message'] = '无法找到答案，请尝试换一种问法或提供更具体的问题'
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"问答处理失败: {e}")
            
            return Response(
                {
                    'detail': '问答处理失败',
                    'error': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'], url_path='qa-history')
    def qa_history(self, request, pk=None):
        """
        获取文章的问答历史记录
        GET /api/articles/{id}/qa-history
        """
        article = self.get_object()
        
        # 查询该文章的问答记录
        qa_records = QuestionAnswer.objects.filter(
            article=article
        ).order_by('-created_at')
        
        # 如果用户已登录，可以只显示自己的记录
        only_mine = request.query_params.get('only_mine', 'false').lower() == 'true'
        if only_mine and request.user.is_authenticated:
            qa_records = qa_records.filter(user=request.user)
        
        # 分页
        page = self.paginate_queryset(qa_records)
        if page is not None:
            serializer = QuestionAnswerSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = QuestionAnswerSerializer(qa_records, many=True)
        return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def qa_feedback(request, qa_id):
    """
    用户反馈问答是否有帮助
    POST /api/qa/{id}/feedback
    请求体: {"is_helpful": true}
    """
    try:
        qa_record = QuestionAnswer.objects.get(id=qa_id)
    except QuestionAnswer.DoesNotExist:
        return Response(
            {'detail': '问答记录不存在'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # 验证请求数据
    serializer = QAFeedbackSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    # 更新反馈
    qa_record.is_helpful = serializer.validated_data['is_helpful']
    qa_record.save()
    
    return Response({
        'detail': '反馈已保存',
        'qa_id': qa_record.id,
        'is_helpful': qa_record.is_helpful
    }, status=status.HTTP_200_OK)


# ==================== 前端视图 ====================

def home(request):
    """首页"""
    # 获取最新文章
    articles = Article.objects.select_related('source', 'summary').prefetch_related('tags')
    
    # 如果用户已登录且有偏好，优先展示偏好标签文章
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
            if profile.preferred_tags:
                preferred_ordering = Case(
                    *[When(tags__slug=slug, then=1) for slug in profile.preferred_tags],
                    default=0,
                    output_field=IntegerField()
                )
                articles = articles.annotate(
                    is_preferred=preferred_ordering
                ).order_by('-is_preferred', '-created_at').distinct()
            else:
                articles = articles.order_by('-created_at')
        except Profile.DoesNotExist:
            articles = articles.order_by('-created_at')
    else:
        articles = articles.order_by('-created_at')
    
    # 分页
    paginator = Paginator(articles, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # 获取标签
    tags = Tag.objects.all()
    
    context = {
        'page_obj': page_obj,
        'tags': tags,
        'current_tag': None,
        'search_query': '',
    }
    return render(request, 'news/home.html', context)


def article_list(request):
    """文章列表"""
    articles = Article.objects.select_related('source', 'summary').prefetch_related('tags')
    
    # 标签过滤
    tag_slug = request.GET.get('tag')
    current_tag = None
    if tag_slug:
        current_tag = get_object_or_404(Tag, slug=tag_slug)
        articles = articles.filter(tags=current_tag)
    
    # 搜索
    search_query = request.GET.get('q', '')
    if search_query:
        articles = articles.filter(
            Q(title__icontains=search_query) | Q(content_text__icontains=search_query)
        )
    
    # 个性化排序
    if request.user.is_authenticated and not tag_slug and not search_query:
        try:
            profile = request.user.profile
            if profile.preferred_tags:
                preferred_ordering = Case(
                    *[When(tags__slug=slug, then=1) for slug in profile.preferred_tags],
                    default=0,
                    output_field=IntegerField()
                )
                articles = articles.annotate(
                    is_preferred=preferred_ordering
                ).order_by('-is_preferred', '-created_at').distinct()
            else:
                articles = articles.order_by('-created_at')
        except Profile.DoesNotExist:
            articles = articles.order_by('-created_at')
    else:
        articles = articles.order_by('-created_at')
    
    # 分页
    paginator = Paginator(articles, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # 获取所有标签
    tags = Tag.objects.all()
    
    context = {
        'page_obj': page_obj,
        'tags': tags,
        'current_tag': current_tag,
        'search_query': search_query,
    }
    return render(request, 'news/article_list.html', context)


def article_detail(request, pk):
    """文章详情"""
    article = get_object_or_404(
        Article.objects.select_related('source', 'summary').prefetch_related('tags'),
        pk=pk
    )
    
    # 解析AI分类（如果是字符串格式的JSON，转换为列表）
    import json
    ai_categories_list = []
    if article.ai_categories:
        if isinstance(article.ai_categories, str):
            try:
                ai_categories_list = json.loads(article.ai_categories)
            except:
                ai_categories_list = []
        elif isinstance(article.ai_categories, list):
            ai_categories_list = article.ai_categories
        elif isinstance(article.ai_categories, dict):
            ai_categories_list = list(article.ai_categories.keys())
    
    # 获取推荐文章
    recommended_articles = []
    try:
        from services.recommendation import RecommendationService
        service = RecommendationService()
        recommended_ids = service.get_recommendations(article.id, top_n=5)
        if recommended_ids:
            recommended_articles = Article.objects.filter(
                id__in=recommended_ids
            ).select_related('source', 'summary').prefetch_related('tags')
            # 按推荐顺序排序
            id_to_article = {art.id: art for art in recommended_articles}
            recommended_articles = [id_to_article[aid] for aid in recommended_ids if aid in id_to_article]
    except Exception as e:
        print(f"推荐获取失败: {e}")
    
    # 检查是否收藏
    is_favorited = False
    user_vote = None
    if request.user.is_authenticated:
        is_favorited = UserFavorite.objects.filter(
            user=request.user, article=article
        ).exists()
        
        # 检查用户投票
        try:
            feedback = UserFeedback.objects.get(user=request.user, article=article)
            user_vote = 'up' if feedback.is_upvote else 'down'
        except UserFeedback.DoesNotExist:
            pass
    
    context = {
        'article': article,
        'ai_categories_list': ai_categories_list,
        'recommended_articles': recommended_articles,
        'is_favorited': is_favorited,
        'user_vote': user_vote,
    }
    return render(request, 'news/article_detail.html', context)


@login_required
def favorites(request):
    """我的收藏"""
    favorites = UserFavorite.objects.filter(
        user=request.user
    ).select_related('article__source', 'article__summary').prefetch_related('article__tags').order_by('-created_at')
    
    # 分页
    paginator = Paginator(favorites, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    return render(request, 'news/favorites.html', context)


@login_required
def preferences(request):
    """偏好设置"""
    profile, created = Profile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = PreferencesForm(request.POST, user=request.user)
        if form.is_valid():
            selected_tags = form.cleaned_data['preferred_tags']
            profile.preferred_tags = [tag.slug for tag in selected_tags]
            profile.save()
            messages.success(request, '偏好设置已更新！')
            return redirect('preferences')
    else:
        form = PreferencesForm(user=request.user)
    
    context = {
        'form': form,
        'profile': profile,
    }
    return render(request, 'news/preferences.html', context)


def register_view(request):
    """用户注册"""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # 创建用户配置
            Profile.objects.create(user=user)
            messages.success(request, '注册成功！请登录。')
            return redirect('login')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'news/register.html', {'form': form})


def login_view(request):
    """用户登录"""
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'欢迎回来，{user.username}！')
                next_url = request.GET.get('next', 'home')
                return redirect(next_url)
            else:
                messages.error(request, '用户名或密码错误！')
    else:
        form = LoginForm()
    
    return render(request, 'news/login.html', {'form': form})


def logout_view(request):
    """用户退出"""
    logout(request)
    messages.success(request, '已成功退出登录！')
    return redirect('home')


# ==================== AJAX 接口 ====================

@require_POST
@login_required
def toggle_favorite(request, pk):
    """切换收藏状态"""
    article = get_object_or_404(Article, pk=pk)
    favorite, created = UserFavorite.objects.get_or_create(
        user=request.user,
        article=article
    )
    
    if not created:
        favorite.delete()
        is_favorited = False
        message = '已取消收藏'
    else:
        is_favorited = True
        message = '已添加收藏'
    
    return JsonResponse({
        'success': True,
        'is_favorited': is_favorited,
        'message': message
    })


@require_POST
@login_required
def vote_summary(request, pk):
    """投票"""
    article = get_object_or_404(Article, pk=pk)
    
    try:
        data = json.loads(request.body)
        vote_type = data.get('vote')
        
        if vote_type not in ['up', 'down']:
            return JsonResponse({'success': False, 'message': '无效的投票类型'})
        
        # 检查是否已投票
        if UserFeedback.objects.filter(user=request.user, article=article).exists():
            return JsonResponse({'success': False, 'message': '您已经投过票了'})
        
        # 创建投票记录
        is_upvote = vote_type == 'up'
        UserFeedback.objects.create(
            user=request.user,
            article=article,
            is_upvote=is_upvote
        )
        
        # 更新摘要投票数
        try:
            summary = article.summary
            if is_upvote:
                summary.upvotes += 1
            else:
                summary.downvotes += 1
            summary.save()
            
            return JsonResponse({
                'success': True,
                'message': '投票成功',
                'upvotes': summary.upvotes,
                'downvotes': summary.downvotes,
                'user_vote': vote_type
            })
        except Summary.DoesNotExist:
            return JsonResponse({'success': False, 'message': '文章暂无摘要'})
            
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': '请求数据格式错误'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})


# ==================== AI 聊天助手 API ====================

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status as http_status
from services.ai.chatbot import get_chatbot_service
from .models import ChatHistory
from .serializers import ChatMessageSerializer, ChatResponseSerializer, ChatHistorySerializer
import uuid


@api_view(['POST'])
@permission_classes([AllowAny])
def chat_message(request):
    """
    处理聊天消息
    
    POST /api/chat
    {
        "message": "搜索关于人工智能的新闻",
        "session_id": "optional-session-id"
    }
    """
    # 验证请求数据
    serializer = ChatMessageSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {'error': '请求数据无效', 'details': serializer.errors},
            status=http_status.HTTP_400_BAD_REQUEST
        )
    
    user_message = serializer.validated_data['message']
    session_id = serializer.validated_data.get('session_id')
    
    # 如果没有提供session_id，生成一个新的
    if not session_id:
        session_id = str(uuid.uuid4())
    
    try:
        # 获取聊天助手服务
        chatbot = get_chatbot_service()
        
        # 获取对话历史（最近5轮）
        conversation_history = []
        if session_id:
            history_records = ChatHistory.objects.filter(
                session_id=session_id
            ).order_by('-created_at')[:10]  # 最多5轮（每轮2条消息）
            
            # 转换为消息格式（倒序，因为查询是降序的）
            for record in reversed(history_records):
                conversation_history.append({
                    'role': record.role,
                    'content': record.message
                })
        
        # 生成回复
        response_data = chatbot.generate_response(
            user_message=user_message,
            conversation_history=conversation_history
        )
        
        # 保存用户消息到历史
        ChatHistory.objects.create(
            user=request.user if request.user.is_authenticated else None,
            session_id=session_id,
            role='user',
            message=user_message,
            intent=response_data.get('intent'),
            entities=response_data.get('entities', {})
        )
        
        # 保存助手回复到历史
        ChatHistory.objects.create(
            user=request.user if request.user.is_authenticated else None,
            session_id=session_id,
            role='assistant',
            message=response_data['message'],
            intent=response_data.get('intent'),
            entities=response_data.get('entities', {})
        )
        
        # 构建响应
        return Response({
            'message': response_data['message'],
            'intent': response_data.get('intent'),
            'confidence': response_data.get('confidence', 0.0),
            'session_id': session_id,
            'action': response_data.get('action'),
            'model': response_data.get('model'),
        }, status=http_status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"聊天消息处理失败: {e}", exc_info=True)
        return Response(
            {'error': '处理消息时发生错误', 'details': str(e)},
            status=http_status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def chat_history(request):
    """
    获取聊天历史
    
    GET /api/chat/history?session_id=xxx&limit=20
    """
    session_id = request.query_params.get('session_id')
    
    if not session_id:
        return Response(
            {'error': 'session_id参数是必需的'},
            status=http_status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # 获取限制数量（默认20条）
        limit = int(request.query_params.get('limit', 20))
        limit = min(limit, 100)  # 最多100条
        
        # 查询聊天历史
        history_records = ChatHistory.objects.filter(
            session_id=session_id
        ).order_by('-created_at')[:limit]
        
        # 序列化
        serializer = ChatHistorySerializer(history_records, many=True)
        
        # 倒序返回（按时间正序）
        return Response({
            'session_id': session_id,
            'count': len(serializer.data),
            'history': list(reversed(serializer.data))
        }, status=http_status.HTTP_200_OK)
        
    except ValueError:
        return Response(
            {'error': 'limit参数必须是整数'},
            status=http_status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        logger.error(f"获取聊天历史失败: {e}", exc_info=True)
        return Response(
            {'error': '获取聊天历史时发生错误', 'details': str(e)},
            status=http_status.HTTP_500_INTERNAL_SERVER_ERROR
        )
