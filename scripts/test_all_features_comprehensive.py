"""
全面系统功能测试脚本

测试所有已实现的功能：
1. 用户认证系统
2. 文章管理
3. AI功能（分类、情感分析、NER、关键词提取、语义向量）
4. 推荐系统
5. 用户交互（收藏、投票）
"""

import os
import sys
import django
import time
import json
from datetime import datetime

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from news.models import Article, Tag, Profile, UserFavorite, UserFeedback
import requests


def print_section(title):
    """打印分节标题"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")


def test_user_authentication():
    """测试用户认证系统"""
    print_section("1. 用户认证系统测试")
    
    base_url = "http://127.0.0.1:8000"
    results = []
    
    try:
        # 1.1 测试用户注册
        print("1.1 测试用户注册")
        test_username = f"testuser_{int(time.time())}"
        register_data = {
            "username": test_username,
            "email": f"{test_username}@test.com",
            "password": "testpass123",
            "password2": "testpass123"
        }
        
        response = requests.post(f"{base_url}/api/auth/register/", json=register_data)
        if response.status_code == 201:
            print(f"✓ 用户注册成功: {test_username}")
            results.append(("用户注册", True))
        else:
            print(f"✗ 用户注册失败: {response.status_code}")
            results.append(("用户注册", False))
        
        # 1.2 测试用户登录
        print("\n1.2 测试用户登录")
        login_data = {
            "username": test_username,
            "password": "testpass123"
        }
        
        response = requests.post(f"{base_url}/api/auth/login/", json=login_data)
        if response.status_code == 200:
            data = response.json()
            access_token = data.get('access')
            print(f"✓ 用户登录成功")
            print(f"  Access Token: {access_token[:50]}...")
            results.append(("用户登录", True))
        else:
            print(f"✗ 用户登录失败: {response.status_code}")
            access_token = None
            results.append(("用户登录", False))
        
        # 1.3 测试获取用户信息
        if access_token:
            print("\n1.3 测试获取用户信息")
            headers = {"Authorization": f"Bearer {access_token}"}
            response = requests.get(f"{base_url}/api/user/me/", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ 获取用户信息成功")
                print(f"  用户名: {data['username']}")
                print(f"  邮箱: {data['email']}")
                results.append(("获取用户信息", True))
            else:
                print(f"✗ 获取用户信息失败: {response.status_code}")
                results.append(("获取用户信息", False))
        
        return results
        
    except Exception as e:
        print(f"✗ 用户认证测试失败: {e}")
        return results


def test_article_management():
    """测试文章管理功能"""
    print_section("2. 文章管理功能测试")
    
    base_url = "http://127.0.0.1:8000"
    results = []
    
    try:
        # 2.1 测试文章列表
        print("2.1 测试文章列表")
        response = requests.get(f"{base_url}/api/articles/")
        
        if response.status_code == 200:
            data = response.json()
            count = data.get('count', len(data.get('results', [])))
            print(f"✓ 文章列表获取成功")
            print(f"  文章总数: {count}")
            results.append(("文章列表", True))
        else:
            print(f"✗ 文章列表获取失败: {response.status_code}")
            results.append(("文章列表", False))
        
        # 2.2 测试文章详情
        print("\n2.2 测试文章详情")
        article = Article.objects.first()
        if article:
            response = requests.get(f"{base_url}/api/articles/{article.id}/")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ 文章详情获取成功")
                print(f"  标题: {data['title']}")
                print(f"  AI分类: {data.get('ai_categories_list', [])}")
                print(f"  情感: {data.get('sentiment', 'N/A')}")
                print(f"  实体数: {len(data.get('entities', {}))}")
                print(f"  关键词数: {len(data.get('keywords', []))}")
                results.append(("文章详情", True))
            else:
                print(f"✗ 文章详情获取失败: {response.status_code}")
                results.append(("文章详情", False))
        else:
            print("✗ 没有文章数据")
            results.append(("文章详情", False))
        
        # 2.3 测试标签过滤
        print("\n2.3 测试标签过滤")
        tag = Tag.objects.first()
        if tag:
            response = requests.get(f"{base_url}/api/articles/?tag={tag.slug}")
            
            if response.status_code == 200:
                data = response.json()
                count = data.get('count', len(data.get('results', [])))
                print(f"✓ 标签过滤成功")
                print(f"  标签: {tag.name}")
                print(f"  文章数: {count}")
                results.append(("标签过滤", True))
            else:
                print(f"✗ 标签过滤失败: {response.status_code}")
                results.append(("标签过滤", False))
        
        # 2.4 测试关键词搜索
        print("\n2.4 测试关键词搜索")
        response = requests.get(f"{base_url}/api/articles/?q=技术")
        
        if response.status_code == 200:
            data = response.json()
            count = data.get('count', len(data.get('results', [])))
            print(f"✓ 关键词搜索成功")
            print(f"  搜索词: 技术")
            print(f"  结果数: {count}")
            results.append(("关键词搜索", True))
        else:
            print(f"✗ 关键词搜索失败: {response.status_code}")
            results.append(("关键词搜索", False))
        
        return results
        
    except Exception as e:
        print(f"✗ 文章管理测试失败: {e}")
        return results


def test_ai_features():
    """测试AI功能"""
    print_section("3. AI功能测试")
    
    base_url = "http://127.0.0.1:8000"
    results = []
    
    try:
        # 3.1 测试情感分析API
        print("3.1 测试情感分析API")
        response = requests.get(f"{base_url}/api/articles/by-sentiment/?sentiment=positive")
        
        if response.status_code == 200:
            data = response.json()
            count = data.get('count', len(data.get('results', [])))
            print(f"✓ 情感分析API成功")
            print(f"  正面情感文章数: {count}")
            results.append(("情感分析API", True))
        else:
            print(f"✗ 情感分析API失败: {response.status_code}")
            results.append(("情感分析API", False))
        
        # 3.2 测试情感统计API
        print("\n3.2 测试情感统计API")
        response = requests.get(f"{base_url}/api/articles/sentiment-stats/")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 情感统计API成功")
            print(f"  统计周期: {data['period']['days']}天")
            print(f"  情感分布: {len(data['summary'])}种")
            results.append(("情感统计API", True))
        else:
            print(f"✗ 情感统计API失败: {response.status_code}")
            results.append(("情感统计API", False))
        
        # 3.3 测试实体提取API
        print("\n3.3 测试实体提取API")
        article = Article.objects.filter(entities__isnull=False).first()
        if article:
            response = requests.get(f"{base_url}/api/articles/{article.id}/entities/")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ 实体提取API成功")
                print(f"  文章: {data['title']}")
                print(f"  实体类型数: {len(data['entities'])}")
                results.append(("实体提取API", True))
            else:
                print(f"✗ 实体提取API失败: {response.status_code}")
                results.append(("实体提取API", False))
        else:
            print("⚠ 没有实体数据")
            results.append(("实体提取API", None))
        
        # 3.4 测试实体统计API
        print("\n3.4 测试实体统计API")
        response = requests.get(f"{base_url}/api/articles/entity-stats/")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 实体统计API成功")
            print(f"  总文章数: {data['total_articles']}")
            print(f"  实体类型数: {len(data['entity_types'])}")
            results.append(("实体统计API", True))
        else:
            print(f"✗ 实体统计API失败: {response.status_code}")
            results.append(("实体统计API", False))
        
        # 3.5 测试关键词搜索API
        print("\n3.5 测试关键词搜索API")
        article = Article.objects.filter(keywords__isnull=False).exclude(keywords=[]).first()
        if article and article.keywords:
            keyword = article.keywords[0]
            response = requests.get(f"{base_url}/api/articles/by-keyword/?keyword={keyword}")
            
            if response.status_code == 200:
                data = response.json()
                count = data.get('count', len(data.get('results', [])))
                print(f"✓ 关键词搜索API成功")
                print(f"  关键词: {keyword[:30]}...")
                print(f"  结果数: {count}")
                results.append(("关键词搜索API", True))
            else:
                print(f"✗ 关键词搜索API失败: {response.status_code}")
                results.append(("关键词搜索API", False))
        else:
            print("⚠ 没有关键词数据")
            results.append(("关键词搜索API", None))
        
        # 3.6 测试关键词云API
        print("\n3.6 测试关键词云API")
        response = requests.get(f"{base_url}/api/articles/keyword-cloud/")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ 关键词云API成功")
            print(f"  总文章数: {data['total_articles']}")
            print(f"  总关键词数: {data['total_keywords']}")
            results.append(("关键词云API", True))
        else:
            print(f"✗ 关键词云API失败: {response.status_code}")
            results.append(("关键词云API", False))
        
        return results
        
    except Exception as e:
        print(f"✗ AI功能测试失败: {e}")
        import traceback
        traceback.print_exc()
        return results


def test_recommendation_system():
    """测试推荐系统"""
    print_section("4. 推荐系统测试")
    
    base_url = "http://127.0.0.1:8000"
    results = []
    
    try:
        # 4.1 测试推荐接口
        print("4.1 测试推荐接口")
        article = Article.objects.first()
        if article:
            response = requests.get(f"{base_url}/api/articles/{article.id}/recommendations/")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ 推荐接口成功")
                print(f"  原文章: {article.title}")
                print(f"  推荐数量: {len(data)}")
                if data:
                    print(f"  推荐文章: {data[0]['title']}")
                results.append(("推荐接口", True))
            else:
                print(f"✗ 推荐接口失败: {response.status_code}")
                results.append(("推荐接口", False))
        else:
            print("✗ 没有文章数据")
            results.append(("推荐接口", False))
        
        return results
        
    except Exception as e:
        print(f"✗ 推荐系统测试失败: {e}")
        return results


def test_user_interactions():
    """测试用户交互功能"""
    print_section("5. 用户交互功能测试")
    
    base_url = "http://127.0.0.1:8000"
    results = []
    
    try:
        # 使用已存在的测试用户登录
        # 先尝试创建测试用户
        test_username = "testuser123"
        test_password = "testpass123"
        
        # 尝试注册（如果已存在会失败，但不影响）
        register_data = {
            "username": test_username,
            "email": f"{test_username}@test.com",
            "password": test_password,
            "password2": test_password
        }
        requests.post(f"{base_url}/api/auth/register/", json=register_data)
        
        # 登录获取token
        login_data = {
            "username": test_username,
            "password": test_password
        }
        
        response = requests.post(f"{base_url}/api/auth/login/", json=login_data)
        if response.status_code != 200:
            print("✗ 无法登录，跳过用户交互测试")
            return results
        
        access_token = response.json().get('access')
        headers = {"Authorization": f"Bearer {access_token}"}
        
        article = Article.objects.first()
        if not article:
            print("✗ 没有文章数据")
            return results
        
        # 5.1 测试收藏功能
        print("5.1 测试收藏功能")
        response = requests.post(
            f"{base_url}/api/articles/{article.id}/favorite/",
            headers=headers
        )
        
        if response.status_code in [200, 201]:
            print(f"✓ 收藏功能成功")
            results.append(("收藏功能", True))
        else:
            print(f"✗ 收藏功能失败: {response.status_code}")
            results.append(("收藏功能", False))
        
        # 5.2 测试取消收藏
        print("\n5.2 测试取消收藏")
        response = requests.delete(
            f"{base_url}/api/articles/{article.id}/favorite/",
            headers=headers
        )
        
        if response.status_code in [200, 404]:
            print(f"✓ 取消收藏成功")
            results.append(("取消收藏", True))
        else:
            print(f"✗ 取消收藏失败: {response.status_code}")
            results.append(("取消收藏", False))
        
        return results
        
    except Exception as e:
        print(f"✗ 用户交互测试失败: {e}")
        return results


def generate_summary_report(all_results):
    """生成测试总结报告"""
    print_section("测试总结报告")
    
    total_tests = 0
    passed_tests = 0
    failed_tests = 0
    skipped_tests = 0
    
    for category, results in all_results.items():
        print(f"\n{category}:")
        for test_name, result in results:
            if result is True:
                status = "✓ 通过"
                passed_tests += 1
            elif result is False:
                status = "✗ 失败"
                failed_tests += 1
            else:
                status = "⚠ 跳过"
                skipped_tests += 1
            total_tests += 1
            print(f"  {test_name}: {status}")
    
    print(f"\n{'='*70}")
    print(f"总计: {total_tests} 项测试")
    print(f"  通过: {passed_tests}")
    print(f"  失败: {failed_tests}")
    print(f"  跳过: {skipped_tests}")
    print(f"通过率: {passed_tests/total_tests*100:.1f}%")
    print(f"{'='*70}")
    
    if failed_tests == 0:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠ {failed_tests} 项测试失败")


def main():
    """主函数"""
    print("\n" + "="*70)
    print("  全面系统功能测试")
    print("="*70)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    all_results = {}
    
    # 1. 用户认证系统测试
    all_results["用户认证系统"] = test_user_authentication()
    
    # 2. 文章管理功能测试
    all_results["文章管理"] = test_article_management()
    
    # 3. AI功能测试
    all_results["AI功能"] = test_ai_features()
    
    # 4. 推荐系统测试
    all_results["推荐系统"] = test_recommendation_system()
    
    # 5. 用户交互功能测试
    all_results["用户交互"] = test_user_interactions()
    
    # 生成总结报告
    generate_summary_report(all_results)


if __name__ == '__main__':
    main()
