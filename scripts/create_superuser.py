#!/usr/bin/env python
"""创建超级管理员账号"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User

def create_superuser():
    """创建超级管理员"""
    username = 'admin'
    email = 'admin@example.com'
    password = os.getenv('DJANGO_SUPERUSER_PASSWORD')
    if not password:
        raise RuntimeError('DJANGO_SUPERUSER_PASSWORD is required')
    
    print('=' * 80)
    print('创建超级管理员账号')
    print('=' * 80)
    
    # 检查是否已存在
    if User.objects.filter(username=username).exists():
        print(f'\n⚠ 用户 "{username}" 已存在')
        user = User.objects.get(username=username)
        print(f'  用户名: {user.username}')
        print(f'  邮箱: {user.email}')
        print(f'  是否超级用户: {user.is_superuser}')
        print(f'  是否员工: {user.is_staff}')
        return
    
    # 创建超级管理员
    user = User.objects.create_superuser(
        username=username,
        email=email,
        password=password
    )
    
    print(f'\n✓ 超级管理员创建成功！')
    print(f'  用户名: {username}')
    print(f'  邮箱: {email}')
    print(f'  密码: {password}')
    print(f'\n访问后台: http://localhost:8000/admin/')
    print('=' * 80)

if __name__ == '__main__':
    create_superuser()
