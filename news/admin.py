from django.contrib import admin

from .models import (
    AIModelCache,
    Article,
    ChatHistory,
    Profile,
    QuestionAnswer,
    Source,
    Summary,
    Tag,
    UserFavorite,
    UserFeedback,
)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "slug", "created_at"]
    search_fields = ["name", "slug"]
    list_per_page = 50


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "name",
        "rss_url",
        "is_active",
        "last_fetched_at",
        "created_at",
    ]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "rss_url"]
    list_editable = ["is_active"]
    list_per_page = 50
    readonly_fields = ["last_fetched_at", "created_at"]


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "title",
        "source",
        "language",
        "published_at",
        "ai_categories_display",
        "sentiment_display",
        "quality_score",
        "created_at",
    ]
    list_filter = ["language", "source", "sentiment", "created_at"]
    search_fields = ["title", "url", "author", "content_text"]
    filter_horizontal = ["tags"]
    list_per_page = 50
    readonly_fields = [
        "url_hash",
        "simhash",
        "created_at",
        "ai_categories",
        "sentiment",
        "sentiment_score",
        "quality_score",
        "entities",
        "keywords",
        "semantic_vector",
    ]
    date_hierarchy = "created_at"

    fieldsets = (
        (
            "基本信息",
            {
                "fields": (
                    "source",
                    "title",
                    "url",
                    "url_hash",
                    "author",
                    "published_at",
                    "language",
                )
            },
        ),
        ("内容", {"fields": ("content_text", "content_html", "tags")}),
        ("去重信息", {"fields": ("simhash",), "classes": ("collapse",)}),
        (
            "AI分析结果",
            {
                "fields": (
                    "ai_categories",
                    "sentiment",
                    "sentiment_score",
                    "quality_score",
                    "entities",
                    "keywords",
                ),
                "classes": ("collapse",),
            },
        ),
        ("语义向量", {"fields": ("semantic_vector",), "classes": ("collapse",)}),
        ("时间信息", {"fields": ("created_at",)}),
    )

    def changelist_view(self, request, extra_context=None):
        """添加AI分类统计和质量统计到列表页"""
        import json

        from django.db import connection
        from django.db.models import Avg, Count, Q

        # 强制设置 MySQL 会话时区，确保 date_hierarchy 的 CONVERT_TZ 正常工作
        try:
            with connection.cursor() as _cur:
                _cur.execute("SET time_zone = '+08:00'")
        except Exception:
            pass

        # 统计AI分类分布
        category_stats = {}
        articles_with_categories = Article.objects.exclude(
            ai_categories__isnull=True
        ).exclude(ai_categories="")

        for article in articles_with_categories:
            try:
                categories = json.loads(article.ai_categories)
                for category in categories:
                    category_stats[category] = category_stats.get(category, 0) + 1
            except:
                pass

        # 按数量排序
        sorted_stats = sorted(category_stats.items(), key=lambda x: x[1], reverse=True)

        # 统计质量分数分布
        total_articles = Article.objects.count()
        assessed_articles = Article.objects.exclude(quality_score__isnull=True).count()

        # 质量分数范围统计
        high_quality = Article.objects.filter(quality_score__gte=80).count()
        medium_quality = Article.objects.filter(
            quality_score__gte=60, quality_score__lt=80
        ).count()
        low_quality = Article.objects.filter(quality_score__lt=60).count()

        # 平均质量分数
        avg_quality = Article.objects.exclude(quality_score__isnull=True).aggregate(
            avg=Avg("quality_score")
        )["avg"]

        extra_context = extra_context or {}
        extra_context["ai_category_stats"] = sorted_stats
        extra_context["total_categorized"] = articles_with_categories.count()
        extra_context["total_articles"] = total_articles
        extra_context["assessed_articles"] = assessed_articles
        extra_context["high_quality_count"] = high_quality
        extra_context["medium_quality_count"] = medium_quality
        extra_context["low_quality_count"] = low_quality
        extra_context["avg_quality_score"] = round(avg_quality, 2) if avg_quality else 0

        try:
            return super().changelist_view(request, extra_context=extra_context)
        except ValueError as e:
            if "datetime" in str(e).lower() or "time zone" in str(e).lower():
                # date_hierarchy 时区问题：降级处理，禁用本次请求的 date_hierarchy
                self.date_hierarchy = None
                response = super().changelist_view(request, extra_context=extra_context)
                self.date_hierarchy = "created_at"
                return response
            raise

    def ai_categories_display(self, obj):
        """显示AI分类"""
        if obj.ai_categories:
            # 如果已经是列表，直接使用
            if isinstance(obj.ai_categories, list):
                return ", ".join(obj.ai_categories) if obj.ai_categories else "-"
            # 如果是字符串（旧数据），尝试解析
            if isinstance(obj.ai_categories, str):
                try:
                    import json

                    categories = json.loads(obj.ai_categories)
                    return ", ".join(categories) if categories else "-"
                except:
                    return "-"
            # 如果是字典（旧格式），返回键列表
            if isinstance(obj.ai_categories, dict):
                return ", ".join(obj.ai_categories.keys()) if obj.ai_categories else "-"
        return "-"

    ai_categories_display.short_description = "AI分类"

    def sentiment_display(self, obj):
        """显示情感"""
        if obj.sentiment == "positive":
            return "正面"
        elif obj.sentiment == "negative":
            return "负面"
        elif obj.sentiment == "neutral":
            return "中性"
        return "-"

    sentiment_display.short_description = "情感"


@admin.register(Summary)
class SummaryAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "article",
        "method",
        "model_name",
        "char_len",
        "quality_score_display",
        "rouge_score",
        "upvotes",
        "downvotes",
        "created_at",
    ]
    list_filter = ["method", "created_at"]
    search_fields = ["article__title", "summary_text"]
    readonly_fields = [
        "article",
        "method",
        "model_name",
        "max_tokens",
        "summary_text",
        "char_len",
        "rouge_score",
        "quality_score",
        "created_at",
    ]
    list_per_page = 50

    fieldsets = (
        ("基本信息", {"fields": ("article", "method", "model_name", "max_tokens")}),
        ("摘要内容", {"fields": ("summary_text", "char_len")}),
        (
            "质量评估",
            {"fields": ("rouge_score", "quality_score"), "classes": ("collapse",)},
        ),
        ("用户反馈", {"fields": ("upvotes", "downvotes")}),
        ("时间信息", {"fields": ("created_at",)}),
    )

    def changelist_view(self, request, extra_context=None):
        """添加质量统计到列表页"""
        from django.db.models import Avg, Count, Q

        # 统计质量分数分布
        total_summaries = Summary.objects.count()
        assessed_summaries = Summary.objects.exclude(quality_score__isnull=True).count()

        # 质量分数范围统计
        high_quality = Summary.objects.filter(quality_score__gte=80).count()
        medium_quality = Summary.objects.filter(
            quality_score__gte=60, quality_score__lt=80
        ).count()
        low_quality = Summary.objects.filter(quality_score__lt=60).count()

        # 平均质量分数
        avg_quality = Summary.objects.exclude(quality_score__isnull=True).aggregate(
            avg=Avg("quality_score")
        )["avg"]

        # 平均ROUGE-L分数
        avg_rouge = Summary.objects.exclude(rouge_score__isnull=True).aggregate(
            avg=Avg("rouge_score")
        )["avg"]

        # 按方法统计
        method_stats = (
            Summary.objects.values("method")
            .annotate(count=Count("id"), avg_quality=Avg("quality_score"))
            .order_by("-count")
        )

        extra_context = extra_context or {}
        extra_context["total_summaries"] = total_summaries
        extra_context["assessed_summaries"] = assessed_summaries
        extra_context["high_quality_count"] = high_quality
        extra_context["medium_quality_count"] = medium_quality
        extra_context["low_quality_count"] = low_quality
        extra_context["avg_quality_score"] = round(avg_quality, 2) if avg_quality else 0
        extra_context["avg_rouge_score"] = round(avg_rouge, 4) if avg_rouge else 0
        extra_context["method_stats"] = method_stats

        return super().changelist_view(request, extra_context=extra_context)

    def quality_score_display(self, obj):
        """显示质量分数（带颜色标识）"""
        if obj.quality_score is None:
            return "-"

        score = obj.quality_score
        if score >= 80:
            color = "green"
            label = "优秀"
        elif score >= 60:
            color = "orange"
            label = "良好"
        else:
            color = "red"
            label = "较差"

        from django.utils.html import format_html

        return format_html(
            '<span style="color: {}; font-weight: bold;">{:.2f} ({})</span>',
            color,
            score,
            label,
        )

    quality_score_display.short_description = "质量分数"

    def quality_score_range(self, obj):
        """质量分数范围（用于过滤）"""
        if obj.quality_score is None:
            return "未评估"
        elif obj.quality_score >= 80:
            return "优秀 (≥80)"
        elif obj.quality_score >= 60:
            return "良好 (60-79)"
        else:
            return "较差 (<60)"

    quality_score_range.short_description = "质量等级"


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "created_at"]
    search_fields = ["user__username", "user__email"]
    readonly_fields = ["created_at"]
    list_per_page = 50


@admin.register(UserFavorite)
class UserFavoriteAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "article", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["user__username", "article__title"]
    readonly_fields = ["created_at"]
    list_per_page = 50


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "article", "is_upvote", "created_at"]
    list_filter = ["is_upvote", "created_at"]
    search_fields = ["user__username", "article__title"]
    readonly_fields = ["created_at"]
    list_per_page = 50


@admin.register(AIModelCache)
class AIModelCacheAdmin(admin.ModelAdmin):
    """AI模型缓存管理"""

    list_display = [
        "id",
        "model_name",
        "model_type",
        "is_loaded",
        "load_count",
        "last_used_at",
        "created_at",
    ]
    list_filter = ["model_type", "is_loaded", "created_at"]
    search_fields = ["model_name", "model_path"]
    readonly_fields = ["last_used_at", "load_count", "created_at"]
    list_per_page = 50

    fieldsets = (
        ("模型信息", {"fields": ("model_name", "model_type", "model_path")}),
        ("状态信息", {"fields": ("is_loaded", "load_count", "last_used_at")}),
        ("时间信息", {"fields": ("created_at",)}),
    )


@admin.register(ChatHistory)
class ChatHistoryAdmin(admin.ModelAdmin):
    """聊天历史管理"""

    list_display = [
        "id",
        "user",
        "session_id",
        "role",
        "message_preview",
        "intent",
        "created_at",
    ]
    list_filter = ["role", "created_at"]
    search_fields = ["session_id", "message", "intent"]
    readonly_fields = ["created_at"]
    list_per_page = 50
    date_hierarchy = "created_at"

    def changelist_view(self, request, extra_context=None):
        """强制设置 MySQL 会话时区，确保 date_hierarchy 正常工作"""
        from django.db import connection

        try:
            with connection.cursor() as _cur:
                _cur.execute("SET time_zone = '+08:00'")
        except Exception:
            pass
        try:
            return super().changelist_view(request, extra_context=extra_context)
        except ValueError as e:
            if "datetime" in str(e).lower() or "time zone" in str(e).lower():
                self.date_hierarchy = None
                response = super().changelist_view(request, extra_context=extra_context)
                self.date_hierarchy = "created_at"
                return response
            raise

    fieldsets = (
        ("会话信息", {"fields": ("user", "session_id", "role")}),
        ("消息内容", {"fields": ("message", "intent", "entities")}),
        ("时间信息", {"fields": ("created_at",)}),
    )

    def message_preview(self, obj):
        """消息预览（前50字符）"""
        return obj.message[:50] + "..." if len(obj.message) > 50 else obj.message

    message_preview.short_description = "消息预览"


@admin.register(QuestionAnswer)
class QuestionAnswerAdmin(admin.ModelAdmin):
    """问答记录管理"""

    list_display = [
        "id",
        "user",
        "article",
        "question_preview",
        "confidence",
        "is_helpful",
        "created_at",
    ]
    list_filter = ["is_helpful", "created_at"]
    search_fields = ["question", "answer", "article__title"]
    readonly_fields = ["created_at"]
    list_per_page = 50
    date_hierarchy = "created_at"

    def changelist_view(self, request, extra_context=None):
        """强制设置 MySQL 会话时区，确保 date_hierarchy 正常工作"""
        from django.db import connection

        try:
            with connection.cursor() as _cur:
                _cur.execute("SET time_zone = '+08:00'")
        except Exception:
            pass
        try:
            return super().changelist_view(request, extra_context=extra_context)
        except ValueError as e:
            if "datetime" in str(e).lower() or "time zone" in str(e).lower():
                self.date_hierarchy = None
                response = super().changelist_view(request, extra_context=extra_context)
                self.date_hierarchy = "created_at"
                return response
            raise

    fieldsets = (
        ("基本信息", {"fields": ("user", "article")}),
        ("问答内容", {"fields": ("question", "answer", "confidence")}),
        (
            "答案位置",
            {"fields": ("answer_start", "answer_end"), "classes": ("collapse",)},
        ),
        ("用户反馈", {"fields": ("is_helpful",)}),
        ("时间信息", {"fields": ("created_at",)}),
    )

    def question_preview(self, obj):
        """问题预览（前50字符）"""
        return obj.question[:50] + "..." if len(obj.question) > 50 else obj.question

    question_preview.short_description = "问题预览"
