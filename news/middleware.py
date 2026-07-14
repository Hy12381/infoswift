# -*- coding: utf-8 -*-
"""
中间件模块
包含API请求日志记录中间件
"""
import time
import logging
import json
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger('api')


class APILoggingMiddleware(MiddlewareMixin):
    """
    API请求日志中间件
    记录所有API请求的详细信息
    """
    
    def process_request(self, request):
        """处理请求前记录开始时间"""
        request._start_time = time.time()
        return None
    
    def process_response(self, request, response):
        """处理响应后记录日志"""
        # 只记录API请求
        if not request.path.startswith('/api/'):
            return response
        
        # 计算响应时间
        duration = 0
        if hasattr(request, '_start_time'):
            duration = time.time() - request._start_time
        
        # 获取用户信息
        user = 'anonymous'
        if request.user.is_authenticated:
            user = request.user.username
        
        # 记录日志
        log_data = {
            'method': request.method,
            'path': request.path,
            'status_code': response.status_code,
            'duration_ms': round(duration * 1000, 2),
            'user': user,
            'ip': self._get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', '')[:200],
        }
        
        # 添加查询参数
        if request.GET:
            log_data['query_params'] = dict(request.GET)
        
        # 记录日志
        logger.info(
            f"API请求: {request.method} {request.path}",
            extra=log_data
        )
        
        return response
    
    def _get_client_ip(self, request):
        """获取客户端IP地址"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
