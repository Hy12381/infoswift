#!/bin/bash
# Info-Swift Docker 启动脚本

set -e

# 等待MySQL数据库就绪
echo "等待MySQL数据库启动..."
while ! nc -z ${DB_HOST:-db} ${DB_PORT:-3306}; do
  sleep 1
done
echo "MySQL数据库已就绪"

# 等待Redis就绪
echo "等待Redis启动..."
while ! nc -z ${REDIS_HOST:-redis} ${REDIS_PORT:-6379}; do
  sleep 1
done
echo "Redis已就绪"

# 执行数据库迁移
echo "执行数据库迁移..."
python manage.py migrate --noinput

# 收集静态文件
echo "收集静态文件..."
python manage.py collectstatic --noinput

# 创建超级管理员（如果环境变量已设置）
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  echo "创建超级管理员..."
  python manage.py shell << END
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='$DJANGO_SUPERUSER_USERNAME').exists():
    User.objects.create_superuser(
        username='$DJANGO_SUPERUSER_USERNAME',
        email='$DJANGO_SUPERUSER_EMAIL',
        password='$DJANGO_SUPERUSER_PASSWORD'
    )
    print('超级管理员创建成功')
else:
    print('超级管理员已存在')
END
fi

# 根据传入的命令启动不同的服务
case "$1" in
  web)
    echo "启动Web服务..."
    exec gunicorn config.wsgi:application \
      --bind 0.0.0.0:8000 \
      --workers 4 \
      --threads 2 \
      --timeout 120 \
      --access-logfile - \
      --error-logfile - \
      --log-level info
    ;;
  celery_worker)
    echo "启动Celery Worker..."
    exec celery -A config worker \
      --loglevel=info \
      --concurrency=2 \
      --max-tasks-per-child=100
    ;;
  celery_beat)
    echo "启动Celery Beat..."
    exec celery -A config beat \
      --loglevel=info \
      --scheduler django_celery_beat.schedulers:DatabaseScheduler
    ;;
  *)
    echo "未知命令: $1"
    echo "可用命令: web, celery_worker, celery_beat"
    exit 1
    ;;
esac
