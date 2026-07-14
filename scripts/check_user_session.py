#!/usr/bin/env python
"""检查用户会话状态"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.sessions.models import Session
from django.contrib.auth.models import User
from datetime import datetime

print("=== 检查活跃会话 ===")
active_sessions = Session.objects.filter(expire_date__gte=datetime.now())
print(f"活跃会话数: {active_sessions.count()}")

for session in active_sessions:
    data = session.get_decoded()
    user_id = data.get('_auth_user_id')
    if user_id:
        try:
            user = User.objects.get(id=user_id)
            print(f"\n会话: {session.session_key[:10]}...")
            print(f"  - 用户: {user.username}")
            print(f"  - 过期时间: {session.expire_date}")
        except User.DoesNotExist:
            print(f"\n会话: {session.session_key[:10]}... (用户不存在)")
