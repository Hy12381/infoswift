# -*- coding: utf-8 -*-
"""
日志系统测试脚本
测试结构化日志记录功能
"""
import os
import sys
import django
import logging
import time

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article


def test_celery_logging():
    """测试Celery任务日志"""
    logger = logging.getLogger('celery')
    
    print("\n=== 测试Celery任务日志 ===")
    
    # 测试RSS抓取日志
    logger.info(
        '开始抓取RSS源',
        extra={
            'task': 'fetch_one_source',
            'source_id': 1,
            'source_name': '测试源',
            'source_url': 'https://example.com/rss',
        }
    )
    
    time.sleep(0.1)
    
    logger.info(
        'RSS源抓取完成',
        extra={
            'task': 'fetch_one_source',
            'source_id': 1,
            'source_name': '测试源',
            'new_articles': 5,
            'skipped': 2,
            'errors': 0,
            'duration_seconds': 12.34,
        }
    )
    
    # 测试摘要生成日志
    logger.info(
        '摘要生成完成',
        extra={
            'task': 'generate_summary',
            'article_id': 1,
            'article_title': '测试文章',
            'method': 'textrank',
            'model_name': 'N/A',
            'summary_length': 150,
            'duration_seconds': 0.5,
        }
    )
    
    # 测试AI分类日志
    logger.info(
        '文章分类完成',
        extra={
            'task': 'classify_article',
            'article_id': 1,
            'article_title': '测试文章',
            'categories': ['科技', '教育'],
            'duration_seconds': 1.08,
        }
    )
    
    # 测试错误日志
    logger.error(
        '文章不存在',
        extra={
            'task': 'generate_summary',
            'article_id': 999,
            'error_type': 'ArticleNotFound',
        }
    )
    
    print("✓ Celery任务日志测试完成")


def test_api_logging():
    """测试API请求日志"""
    logger = logging.getLogger('api')
    
    print("\n=== 测试API请求日志 ===")
    
    # 模拟API请求日志
    logger.info(
        'API请求: GET /api/articles/',
        extra={
            'method': 'GET',
            'path': '/api/articles/',
            'status_code': 200,
            'duration_ms': 45.67,
            'user': 'testuser',
            'ip': '127.0.0.1',
            'user_agent': 'Mozilla/5.0',
            'query_params': {'page': '1', 'tag': '科技'},
        }
    )
    
    logger.info(
        'API请求: POST /api/auth/login/',
        extra={
            'method': 'POST',
            'path': '/api/auth/login/',
            'status_code': 200,
            'duration_ms': 123.45,
            'user': 'anonymous',
            'ip': '127.0.0.1',
            'user_agent': 'Mozilla/5.0',
        }
    )
    
    # 测试慢请求日志
    logger.warning(
        'API请求: GET /api/articles/1/recommendations/',
        extra={
            'method': 'GET',
            'path': '/api/articles/1/recommendations/',
            'status_code': 200,
            'duration_ms': 1234.56,
            'user': 'testuser',
            'ip': '127.0.0.1',
            'user_agent': 'Mozilla/5.0',
        }
    )
    
    print("✓ API请求日志测试完成")


def test_general_logging():
    """测试通用日志"""
    logger = logging.getLogger('news')
    
    print("\n=== 测试通用日志 ===")
    
    logger.info('系统启动')
    logger.warning('配置项缺失，使用默认值')
    logger.error('数据库连接失败', extra={'error': 'Connection timeout'})
    
    print("✓ 通用日志测试完成")


def check_log_files():
    """检查日志文件"""
    print("\n=== 检查日志文件 ===")
    
    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    
    log_files = [
        'infoswift.log',
        'celery.log',
        'api.log',
    ]
    
    for log_file in log_files:
        log_path = os.path.join(log_dir, log_file)
        if os.path.exists(log_path):
            size = os.path.getsize(log_path)
            print(f"✓ {log_file}: {size} 字节")
            
            # 读取最后几行（忽略编码错误）
            try:
                with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    if lines:
                        # 只显示最后一条完整的JSON日志
                        for line in reversed(lines[-10:]):
                            if line.strip() and line.strip().startswith('{'):
                                print(f"  最后一条日志: {line.strip()[:100]}...")
                                break
            except Exception as e:
                print(f"  读取日志失败: {e}")
        else:
            print(f"✗ {log_file}: 不存在")


def main():
    """主函数"""
    print("=" * 60)
    print("日志系统测试")
    print("=" * 60)
    
    try:
        # 测试各类日志
        test_celery_logging()
        test_api_logging()
        test_general_logging()
        
        # 等待日志写入
        time.sleep(0.5)
        
        # 检查日志文件
        check_log_files()
        
        print("\n" + "=" * 60)
        print("✓ 所有日志测试完成")
        print("=" * 60)
        
        print("\n提示:")
        print("1. 查看日志文件: logs/infoswift.log, logs/celery.log, logs/api.log")
        print("2. 日志格式为JSON，便于解析和分析")
        print("3. 日志文件会自动轮转，最大10MB，保留5个备份")
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
