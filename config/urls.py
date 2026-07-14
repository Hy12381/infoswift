"""
InfoSwift 根路由配置
"""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    # Django 管理后台
    path("admin/", admin.site.urls),
    # 业务路由（前端页面 + API）
    path("", include("news.urls")),
    # ==================== API 文档 ====================
    # schema 原始文件下载（openapi.json / openapi.yaml）
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    # Swagger UI 交互式文档
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    # Redoc 文档（更适合阅读）
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
