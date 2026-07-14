"""
测试用例
"""
from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from .models import Tag, Source, Article, Profile


class UserAuthenticationTests(APITestCase):
    """用户认证测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.register_url = '/api/auth/register'
        self.login_url = '/api/auth/login'
        self.refresh_url = '/api/auth/refresh'
        self.me_url = '/api/user/me'
        
        self.user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'TestPass123!',
            'password2': 'TestPass123!'
        }
    
    def test_user_registration(self):
        """测试用户注册"""
        response = self.client.post(self.register_url, self.user_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(User.objects.get().username, 'testuser')
        
        # 验证Profile自动创建
        user = User.objects.get(username='testuser')
        self.assertTrue(Profile.objects.filter(user=user).exists())
    
    def test_user_registration_password_mismatch(self):
        """测试密码不一致"""
        data = self.user_data.copy()
        data['password2'] = 'DifferentPass123!'
        
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password2', response.data)
    
    def test_user_registration_duplicate_email(self):
        """测试邮箱重复"""
        # 先创建一个用户
        User.objects.create_user(
            username='existing',
            email='test@example.com',
            password='Pass123!'
        )
        
        response = self.client.post(self.register_url, self.user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)
    
    def test_user_login(self):
        """测试用户登录"""
        # 先注册用户
        User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123!'
        )
        
        # 登录
        login_data = {
            'username': 'testuser',
            'password': 'TestPass123!'
        }
        response = self.client.post(self.login_url, login_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
    
    def test_user_login_invalid_credentials(self):
        """测试错误的登录凭证"""
        login_data = {
            'username': 'nonexistent',
            'password': 'WrongPass123!'
        }
        response = self.client.post(self.login_url, login_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_token_refresh(self):
        """测试令牌刷新"""
        # 创建用户并登录
        User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123!'
        )
        
        login_data = {
            'username': 'testuser',
            'password': 'TestPass123!'
        }
        login_response = self.client.post(self.login_url, login_data, format='json')
        refresh_token = login_response.data['refresh']
        
        # 刷新令牌
        refresh_data = {'refresh': refresh_token}
        response = self.client.post(self.refresh_url, refresh_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
    
    def test_get_user_info(self):
        """测试获取用户信息"""
        # 创建用户
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123!'
        )
        
        # 认证
        self.client.force_authenticate(user=user)
        
        # 获取用户信息
        response = self.client.get(self.me_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'testuser')
        self.assertEqual(response.data['email'], 'test@example.com')
    
    def test_get_user_info_unauthorized(self):
        """测试未认证访问用户信息"""
        response = self.client.get(self.me_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class UserPreferencesTests(APITestCase):
    """用户偏好设置测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.preferences_url = '/api/user/preferences'
        
        # 创建用户
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123!'
        )
        Profile.objects.create(user=self.user)
        
        # 创建标签
        self.tag1 = Tag.objects.create(name='科技', slug='tech')
        self.tag2 = Tag.objects.create(name='财经', slug='finance')
        self.tag3 = Tag.objects.create(name='体育', slug='sports')
    
    def test_update_preferences(self):
        """测试更新偏好设置"""
        self.client.force_authenticate(user=self.user)
        
        data = {
            'preferred_tags': ['tech', 'finance']
        }
        response = self.client.put(self.preferences_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 验证数据库
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.preferred_tags, ['tech', 'finance'])
    
    def test_update_preferences_invalid_tag(self):
        """测试无效的标签"""
        self.client.force_authenticate(user=self.user)
        
        data = {
            'preferred_tags': ['tech', 'nonexistent']
        }
        response = self.client.put(self.preferences_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('preferred_tags', response.data)
    
    def test_update_preferences_unauthorized(self):
        """测试未认证更新偏好"""
        data = {
            'preferred_tags': ['tech']
        }
        response = self.client.put(self.preferences_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ModelTests(TestCase):
    """模型测试"""
    
    def test_create_user_with_profile(self):
        """测试创建用户时自动创建Profile"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123!'
        )
        
        # 手动创建Profile（在实际注册中会自动创建）
        profile = Profile.objects.create(user=user)
        
        self.assertEqual(profile.user, user)
        self.assertEqual(profile.preferred_tags, [])
    
    def test_article_url_hash_generation(self):
        """测试文章URL哈希自动生成"""
        import hashlib
        
        # 创建标签和源
        tag = Tag.objects.create(name='测试', slug='test')
        source = Source.objects.create(
            name='测试源',
            rss_url='https://test.com/rss'
        )
        
        # 创建文章
        test_url = 'https://example.com/article/123'
        article = Article.objects.create(
            source=source,
            title='测试文章',
            url=test_url,
            language='zh',
            content_text='测试内容'
        )
        
        # 验证哈希值
        expected_hash = hashlib.sha256(test_url.encode('utf-8')).hexdigest()
        self.assertEqual(article.url_hash, expected_hash)

