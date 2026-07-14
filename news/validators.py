# -*- coding: utf-8 -*-
"""
输入验证工具
提供URL、字符串长度、标签slug等验证功能
"""
import re
from urllib.parse import urlparse
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator


def validate_url(url, max_length=2048):
    """
    验证URL格式和长度
    
    Args:
        url: URL字符串
        max_length: 最大长度限制
        
    Returns:
        bool: 验证是否通过
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    # 检查长度
    if len(url) > max_length:
        raise ValidationError(f'URL长度不能超过{max_length}个字符')
    
    # 检查URL格式
    validator = URLValidator()
    try:
        validator(url)
    except ValidationError:
        raise ValidationError('URL格式不正确')
    
    # 检查协议
    parsed = urlparse(url)
    if parsed.scheme not in ['http', 'https']:
        raise ValidationError('URL必须使用http或https协议')
    
    return True


def validate_string_length(value, min_length=None, max_length=None, field_name='字段'):
    """
    验证字符串长度
    
    Args:
        value: 字符串值
        min_length: 最小长度
        max_length: 最大长度
        field_name: 字段名称(用于错误消息)
        
    Returns:
        bool: 验证是否通过
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    if not isinstance(value, str):
        raise ValidationError(f'{field_name}必须是字符串')
    
    length = len(value)
    
    if min_length is not None and length < min_length:
        raise ValidationError(f'{field_name}长度不能少于{min_length}个字符')
    
    if max_length is not None and length > max_length:
        raise ValidationError(f'{field_name}长度不能超过{max_length}个字符')
    
    return True


def validate_tag_slug(slug):
    """
    验证标签slug格式
    
    Args:
        slug: 标签slug
        
    Returns:
        bool: 验证是否通过
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    # 检查长度
    if len(slug) > 50:
        raise ValidationError('标签slug长度不能超过50个字符')
    
    # 检查格式：只允许小写字母、数字、连字符
    if not re.match(r'^[a-z0-9-]+$', slug):
        raise ValidationError('标签slug只能包含小写字母、数字和连字符')
    
    # 不能以连字符开头或结尾
    if slug.startswith('-') or slug.endswith('-'):
        raise ValidationError('标签slug不能以连字符开头或结尾')
    
    # 不能包含连续的连字符
    if '--' in slug:
        raise ValidationError('标签slug不能包含连续的连字符')
    
    return True


def validate_username(username):
    """
    验证用户名格式
    
    Args:
        username: 用户名
        
    Returns:
        bool: 验证是否通过
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    # 检查长度
    if len(username) < 3:
        raise ValidationError('用户名长度不能少于3个字符')
    
    if len(username) > 30:
        raise ValidationError('用户名长度不能超过30个字符')
    
    # 检查格式：字母、数字、下划线
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        raise ValidationError('用户名只能包含字母、数字和下划线')
    
    # 必须以字母开头
    if not username[0].isalpha():
        raise ValidationError('用户名必须以字母开头')
    
    return True


def validate_password(password):
    """
    验证密码强度
    
    Args:
        password: 密码
        
    Returns:
        bool: 验证是否通过
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    # 检查长度
    if len(password) < 8:
        raise ValidationError('密码长度不能少于8个字符')
    
    if len(password) > 128:
        raise ValidationError('密码长度不能超过128个字符')
    
    # 检查复杂度：至少包含字母和数字
    has_letter = any(c.isalpha() for c in password)
    has_digit = any(c.isdigit() for c in password)
    
    if not (has_letter and has_digit):
        raise ValidationError('密码必须同时包含字母和数字')
    
    return True


def validate_email(email):
    """
    验证邮箱格式
    
    Args:
        email: 邮箱地址
        
    Returns:
        bool: 验证是否通过
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    # 检查长度
    if len(email) > 254:
        raise ValidationError('邮箱地址长度不能超过254个字符')
    
    # 检查格式
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, email):
        raise ValidationError('邮箱格式不正确')
    
    return True


def sanitize_html(html_content, allowed_tags=None):
    """
    清理HTML内容,移除危险标签和属性
    
    Args:
        html_content: HTML内容
        allowed_tags: 允许的标签列表
        
    Returns:
        str: 清理后的HTML
    """
    if allowed_tags is None:
        # 默认允许的安全标签
        allowed_tags = [
            'p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            'ul', 'ol', 'li', 'a', 'img', 'blockquote', 'code', 'pre'
        ]
    
    # 这里可以使用bleach库进行更严格的清理
    # 简单实现：移除script和style标签
    import re
    
    # 移除script标签
    html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    
    # 移除style标签
    html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    
    # 移除事件处理器属性
    html_content = re.sub(r'\s+on\w+\s*=\s*["\'][^"\']*["\']', '', html_content, flags=re.IGNORECASE)
    
    # 移除javascript:协议
    html_content = re.sub(r'javascript:', '', html_content, flags=re.IGNORECASE)
    
    return html_content


def validate_pagination_params(page, page_size, max_page_size=100):
    """
    验证分页参数
    
    Args:
        page: 页码
        page_size: 每页大小
        max_page_size: 最大每页大小
        
    Returns:
        tuple: (page, page_size) 验证后的参数
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    try:
        page = int(page)
        if page < 1:
            raise ValidationError('页码必须大于0')
    except (TypeError, ValueError):
        raise ValidationError('页码必须是整数')
    
    try:
        page_size = int(page_size)
        if page_size < 1:
            raise ValidationError('每页大小必须大于0')
        if page_size > max_page_size:
            raise ValidationError(f'每页大小不能超过{max_page_size}')
    except (TypeError, ValueError):
        raise ValidationError('每页大小必须是整数')
    
    return page, page_size
