#!/usr/bin/env python
"""重置MySQL数据库"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection

def reset_database():
    """删除所有表并重新创建"""
    cursor = connection.cursor()
    
    # 禁用外键检查
    cursor.execute('SET FOREIGN_KEY_CHECKS = 0')
    
    # 获取所有表
    cursor.execute('SHOW TABLES')
    tables = cursor.fetchall()
    
    print('=' * 60)
    print('正在删除所有表...')
    print('=' * 60)
    
    # 删除所有表
    for table in tables:
        table_name = table[0]
        print(f'  删除表: {table_name}')
        cursor.execute(f'DROP TABLE IF EXISTS {table_name}')
    
    # 启用外键检查
    cursor.execute('SET FOREIGN_KEY_CHECKS = 1')
    
    print('\n' + '=' * 60)
    print('✓ 所有表已删除！')
    print('=' * 60)
    print('\n现在请运行: python manage.py migrate')

if __name__ == '__main__':
    reset_database()
