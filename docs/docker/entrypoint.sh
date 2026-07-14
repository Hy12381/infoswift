#!/bin/bash

# 等待数据库就绪
echo "等待数据库启动..."
while ! nc -z $DB_HOST 3306; do
  sleep 1
done
echo "数据库已就绪"

# 执行数据库迁移
echo "执行数据库迁移..."
python manage.py migrate --noinput

# 收集静态文件
echo "收集静态文件..."
python manage.py collectstatic --noinput

# 创建超级管理员（如果不存在）
echo "检查超级管理员..."
python create_superuser.py

# 创建测试数据（如果不存在）
echo "检查测试数据..."
python create_test_data.py

echo "启动完成！"

# 执行传入的命令
exec "$@"
