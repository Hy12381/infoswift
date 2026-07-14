from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    # API Views
    RegisterView, UserMeView, UserPreferencesView,
    TagViewSet, ArticleViewSet, health_check, qa_feedback,
    chat_message, chat_history,
    # Frontend Views
    home, article_list, article_detail, favorites, preferences,
    register_view, login_view, logout_view,
    # AJAX Views
    toggle_favorite, vote_summary
)

router = DefaultRouter()
router.register(r'tags', TagViewSet, basename='tag')
router.register(r'articles', ArticleViewSet, basename='article')

urlpatterns = [
    # 前端页面
    path('', home, name='home'),
    path('articles/', article_list, name='article_list'),
    path('articles/<int:pk>/', article_detail, name='article_detail'),
    path('favorites/', favorites, name='favorites'),
    path('preferences/', preferences, name='preferences'),
    
    # 用户认证
    path('register/', register_view, name='register'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    
    # AJAX 接口
    path('ajax/favorite/<int:pk>/', toggle_favorite, name='toggle_favorite'),
    path('ajax/vote/<int:pk>/', vote_summary, name='vote_summary'),
    
    # API 接口
    path('api/health/', health_check, name='api_health'),
    path('api/auth/register/', RegisterView.as_view(), name='api_register'),
    path('api/auth/login/', TokenObtainPairView.as_view(), name='api_login'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='api_refresh'),
    path('api/user/me/', UserMeView.as_view(), name='api_user_me'),
    path('api/user/preferences/', UserPreferencesView.as_view(), name='api_user_preferences'),
    path('api/qa/<int:qa_id>/feedback/', qa_feedback, name='api_qa_feedback'),
    path('api/chat/', chat_message, name='api_chat_message'),
    path('api/chat/history/', chat_history, name='api_chat_history'),
    path('api/', include(router.urls)),
]
