"""
设置测试用户和配置
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from news.models import Profile, Tag

def setup_test_user():
    """设置测试用户"""
    print("=" * 60)
    print("设置测试用户和配置")
    print("=" * 60)
    
    # 1. 获取或创建用户
    user, created = User.objects.get_or_create(
        username='testuser',
        defaults={
            'email': 'test@example.com',
            'is_staff': False,
            'is_superuser': False
        }
    )
    
    if created:
        user.set_password('testpass123')
        user.save()
        print(f"✓ 创建新用户: {user.username}")
    else:
        print(f"✓ 用户已存在: {user.username}")
    
    # 2. 创建或更新用户配置
    profile, created = Profile.objects.get_or_create(user=user)
    
    if created:
        print(f"✓ 创建用户配置")
    else:
        print(f"✓ 用户配置已存在")
    
    # 3. 设置偏好标签
    try:
        tech_tag = Tag.objects.get(name='科技')
    except Tag.DoesNotExist:
        tech_tag = Tag.objects.create(slug='technology', name='科技')
    
    try:
        health_tag = Tag.objects.get(name='健康')
    except Tag.DoesNotExist:
        health_tag = Tag.objects.create(slug='health', name='健康')
    
    # 设置偏好标签 (JSONField 存储 slug 列表)
    profile.preferred_tags = [tech_tag.slug, health_tag.slug]
    profile.save()
    
    print(f"\n用户信息:")
    print(f"  用户名: {user.username}")
    print(f"  密码: testpass123")
    print(f"  邮箱: {user.email}")
    print(f"  偏好标签: {', '.join([tech_tag.name, health_tag.name])}")
    
    # 4. 检查管理员用户
    admin_users = User.objects.filter(is_superuser=True)
    if admin_users.exists():
        print(f"\n管理员用户:")
        for admin in admin_users:
            print(f"  - {admin.username}")
    else:
        print(f"\n⚠️ 没有管理员用户,创建管理员...")
        admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        print(f"✓ 创建管理员: {admin.username} (密码: admin123)")
    
    print("\n" + "=" * 60)
    print("✅ 测试用户设置完成!")
    print("=" * 60)
    
    return True

if __name__ == '__main__':
    try:
        setup_test_user()
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 设置失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
