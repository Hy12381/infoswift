# -*- coding: utf-8 -*-
"""
安全配置测试脚本
测试输入验证、CORS配置、安全设置等
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from news.validators import (
    validate_url, validate_string_length, validate_tag_slug,
    validate_username, validate_password, validate_email,
    sanitize_html, validate_pagination_params
)


def test_url_validation():
    """测试URL验证"""
    print("\n=== 测试URL验证 ===")
    
    # 有效URL
    test_cases = [
        ("https://example.com", True, "有效的HTTPS URL"),
        ("http://example.com/path", True, "有效的HTTP URL"),
        ("ftp://example.com", False, "无效协议"),
        ("javascript:alert(1)", False, "危险协议"),
        ("https://" + "a" * 2048, False, "URL过长"),
        ("not-a-url", False, "无效格式"),
    ]
    
    passed = 0
    failed = 0
    
    for url, should_pass, description in test_cases:
        try:
            validate_url(url)
            if should_pass:
                print(f"✅ {description}: 通过")
                passed += 1
            else:
                print(f"❌ {description}: 应该失败但通过了")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✅ {description}: 正确拒绝 - {e}")
                passed += 1
            else:
                print(f"❌ {description}: 不应该失败 - {e}")
                failed += 1
    
    print(f"\nURL验证测试: {passed}通过, {failed}失败")
    return failed == 0


def test_string_length_validation():
    """测试字符串长度验证"""
    print("\n=== 测试字符串长度验证 ===")
    
    test_cases = [
        ("hello", 1, 10, True, "正常长度"),
        ("", 1, 10, False, "空字符串"),
        ("a" * 100, 1, 50, False, "超过最大长度"),
        ("ab", 3, 10, False, "低于最小长度"),
        ("test", None, 10, True, "只检查最大长度"),
    ]
    
    passed = 0
    failed = 0
    
    for value, min_len, max_len, should_pass, description in test_cases:
        try:
            validate_string_length(value, min_len, max_len)
            if should_pass:
                print(f"✅ {description}: 通过")
                passed += 1
            else:
                print(f"❌ {description}: 应该失败但通过了")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✅ {description}: 正确拒绝 - {e}")
                passed += 1
            else:
                print(f"❌ {description}: 不应该失败 - {e}")
                failed += 1
    
    print(f"\n字符串长度验证测试: {passed}通过, {failed}失败")
    return failed == 0


def test_tag_slug_validation():
    """测试标签slug验证"""
    print("\n=== 测试标签slug验证 ===")
    
    test_cases = [
        ("tech", True, "有效slug"),
        ("tech-news", True, "带连字符的slug"),
        ("tech123", True, "带数字的slug"),
        ("Tech", False, "包含大写字母"),
        ("-tech", False, "以连字符开头"),
        ("tech-", False, "以连字符结尾"),
        ("tech--news", False, "连续连字符"),
        ("tech_news", False, "包含下划线"),
        ("a" * 51, False, "超过最大长度"),
    ]
    
    passed = 0
    failed = 0
    
    for slug, should_pass, description in test_cases:
        try:
            validate_tag_slug(slug)
            if should_pass:
                print(f"✅ {description}: 通过")
                passed += 1
            else:
                print(f"❌ {description}: 应该失败但通过了")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✅ {description}: 正确拒绝 - {e}")
                passed += 1
            else:
                print(f"❌ {description}: 不应该失败 - {e}")
                failed += 1
    
    print(f"\n标签slug验证测试: {passed}通过, {failed}失败")
    return failed == 0


def test_username_validation():
    """测试用户名验证"""
    print("\n=== 测试用户名验证 ===")
    
    test_cases = [
        ("user123", True, "有效用户名"),
        ("User_Name", True, "带下划线的用户名"),
        ("ab", False, "太短"),
        ("a" * 31, False, "太长"),
        ("123user", False, "以数字开头"),
        ("user-name", False, "包含连字符"),
        ("user name", False, "包含空格"),
    ]
    
    passed = 0
    failed = 0
    
    for username, should_pass, description in test_cases:
        try:
            validate_username(username)
            if should_pass:
                print(f"✅ {description}: 通过")
                passed += 1
            else:
                print(f"❌ {description}: 应该失败但通过了")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✅ {description}: 正确拒绝 - {e}")
                passed += 1
            else:
                print(f"❌ {description}: 不应该失败 - {e}")
                failed += 1
    
    print(f"\n用户名验证测试: {passed}通过, {failed}失败")
    return failed == 0


def test_password_validation():
    """测试密码验证"""
    print("\n=== 测试密码验证 ===")
    
    test_cases = [
        ("Pass1234", True, "有效密码"),
        ("MyP@ssw0rd", True, "复杂密码"),
        ("pass", False, "太短"),
        ("password", False, "只有字母"),
        ("12345678", False, "只有数字"),
        ("a" * 129, False, "太长"),
    ]
    
    passed = 0
    failed = 0
    
    for password, should_pass, description in test_cases:
        try:
            validate_password(password)
            if should_pass:
                print(f"✅ {description}: 通过")
                passed += 1
            else:
                print(f"❌ {description}: 应该失败但通过了")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✅ {description}: 正确拒绝 - {e}")
                passed += 1
            else:
                print(f"❌ {description}: 不应该失败 - {e}")
                failed += 1
    
    print(f"\n密码验证测试: {passed}通过, {failed}失败")
    return failed == 0


def test_email_validation():
    """测试邮箱验证"""
    print("\n=== 测试邮箱验证 ===")
    
    test_cases = [
        ("user@example.com", True, "有效邮箱"),
        ("user.name@example.co.uk", True, "复杂邮箱"),
        ("user+tag@example.com", True, "带加号的邮箱"),
        ("invalid", False, "无效格式"),
        ("@example.com", False, "缺少用户名"),
        ("user@", False, "缺少域名"),
        ("user@.com", False, "无效域名"),
        ("a" * 250 + "@example.com", False, "太长"),
    ]
    
    passed = 0
    failed = 0
    
    for email, should_pass, description in test_cases:
        try:
            validate_email(email)
            if should_pass:
                print(f"✅ {description}: 通过")
                passed += 1
            else:
                print(f"❌ {description}: 应该失败但通过了")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✅ {description}: 正确拒绝 - {e}")
                passed += 1
            else:
                print(f"❌ {description}: 不应该失败 - {e}")
                failed += 1
    
    print(f"\n邮箱验证测试: {passed}通过, {failed}失败")
    return failed == 0


def test_html_sanitization():
    """测试HTML清理"""
    print("\n=== 测试HTML清理 ===")
    
    test_cases = [
        ("<p>Hello</p>", "<p>Hello</p>", "安全标签"),
        ("<script>alert(1)</script>", "", "移除script标签"),
        ("<style>body{}</style>", "", "移除style标签"),
        ('<a href="javascript:alert(1)">Link</a>', '<a href="alert(1)">Link</a>', "移除javascript协议"),
        ('<div onclick="alert(1)">Click</div>', '<div>Click</div>', "移除事件处理器"),
    ]
    
    passed = 0
    failed = 0
    
    for html, expected, description in test_cases:
        result = sanitize_html(html)
        if expected in result or (expected == "" and "<script" not in result and "<style" not in result):
            print(f"✅ {description}: 通过")
            passed += 1
        else:
            print(f"❌ {description}: 失败")
            print(f"   输入: {html}")
            print(f"   期望: {expected}")
            print(f"   实际: {result}")
            failed += 1
    
    print(f"\nHTML清理测试: {passed}通过, {failed}失败")
    return failed == 0


def test_pagination_validation():
    """测试分页参数验证"""
    print("\n=== 测试分页参数验证 ===")
    
    test_cases = [
        (1, 20, True, "有效参数"),
        (5, 50, True, "有效参数"),
        (0, 20, False, "页码为0"),
        (-1, 20, False, "负页码"),
        (1, 0, False, "每页大小为0"),
        (1, 101, False, "超过最大每页大小"),
        ("abc", 20, False, "非数字页码"),
        (1, "xyz", False, "非数字每页大小"),
    ]
    
    passed = 0
    failed = 0
    
    for page, page_size, should_pass, description in test_cases:
        try:
            validate_pagination_params(page, page_size)
            if should_pass:
                print(f"✅ {description}: 通过")
                passed += 1
            else:
                print(f"❌ {description}: 应该失败但通过了")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✅ {description}: 正确拒绝 - {e}")
                passed += 1
            else:
                print(f"❌ {description}: 不应该失败 - {e}")
                failed += 1
    
    print(f"\n分页参数验证测试: {passed}通过, {failed}失败")
    return failed == 0


def test_security_settings():
    """测试安全配置"""
    print("\n=== 测试安全配置 ===")
    
    from django.conf import settings
    
    checks = [
        (hasattr(settings, 'CORS_ALLOW_CREDENTIALS'), "CORS_ALLOW_CREDENTIALS已配置"),
        (hasattr(settings, 'CORS_ALLOW_METHODS'), "CORS_ALLOW_METHODS已配置"),
        (hasattr(settings, 'CORS_ALLOW_HEADERS'), "CORS_ALLOW_HEADERS已配置"),
        (hasattr(settings, 'CUSTOM_USER_AGENT'), "CUSTOM_USER_AGENT已配置"),
        ('news.middleware.APILoggingMiddleware' in settings.MIDDLEWARE, "API日志中间件已启用"),
    ]
    
    passed = 0
    failed = 0
    
    for check, description in checks:
        if check:
            print(f"✅ {description}")
            passed += 1
        else:
            print(f"❌ {description}")
            failed += 1
    
    # 检查生产环境安全设置（如果DEBUG=False）
    if not settings.DEBUG:
        prod_checks = [
            (settings.SECURE_SSL_REDIRECT, "HTTPS重定向已启用"),
            (settings.SESSION_COOKIE_SECURE, "Session Cookie安全标志已启用"),
            (settings.CSRF_COOKIE_SECURE, "CSRF Cookie安全标志已启用"),
            (settings.SECURE_HSTS_SECONDS > 0, "HSTS已配置"),
        ]
        
        for check, description in prod_checks:
            if check:
                print(f"✅ {description}")
                passed += 1
            else:
                print(f"❌ {description}")
                failed += 1
    else:
        print("\n⚠️  DEBUG模式开启，跳过生产环境安全检查")
    
    print(f"\n安全配置测试: {passed}通过, {failed}失败")
    return failed == 0


def main():
    """运行所有测试"""
    print("=" * 60)
    print("安全配置测试")
    print("=" * 60)
    
    results = []
    
    # 运行所有测试
    results.append(("URL验证", test_url_validation()))
    results.append(("字符串长度验证", test_string_length_validation()))
    results.append(("标签slug验证", test_tag_slug_validation()))
    results.append(("用户名验证", test_username_validation()))
    results.append(("密码验证", test_password_validation()))
    results.append(("邮箱验证", test_email_validation()))
    results.append(("HTML清理", test_html_sanitization()))
    results.append(("分页参数验证", test_pagination_validation()))
    results.append(("安全配置", test_security_settings()))
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    total_passed = sum(1 for _, passed in results if passed)
    total_failed = len(results) - total_passed
    
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{name}: {status}")
    
    print("\n" + "=" * 60)
    print(f"总计: {total_passed}/{len(results)} 测试通过")
    print("=" * 60)
    
    if total_failed == 0:
        print("\n🎉 所有安全配置测试通过！")
        return 0
    else:
        print(f"\n⚠️  {total_failed} 个测试失败，请检查配置")
        return 1


if __name__ == '__main__':
    sys.exit(main())
