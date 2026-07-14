import os
from celery import Celery
from celery.schedules import crontab
from kombu import Queue, Exchange

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('infoswift')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# ==================== 任务调度优化配置 ====================

# 配置任务优先级队列
app.conf.task_default_queue = 'default'
app.conf.task_default_exchange = 'tasks'
app.conf.task_default_routing_key = 'default'

# 定义队列和优先级
app.conf.task_queues = (
    # 高优先级队列 - 用户交互相关任务
    Queue(
        'high_priority',
        Exchange('tasks'),
        routing_key='high_priority',
        queue_arguments={'x-max-priority': 10}
    ),
    # 中优先级队列 - AI分析任务
    Queue(
        'medium_priority',
        Exchange('tasks'),
        routing_key='medium_priority',
        queue_arguments={'x-max-priority': 5}
    ),
    # 低优先级队列 - 后台任务
    Queue(
        'low_priority',
        Exchange('tasks'),
        routing_key='low_priority',
        queue_arguments={'x-max-priority': 1}
    ),
    # 默认队列
    Queue(
        'default',
        Exchange('tasks'),
        routing_key='default'
    ),
)

# 任务路由规则
app.conf.task_routes = {
    # 高优先级任务
    'news.tasks.analyze_sentiment': {'queue': 'high_priority', 'priority': 9},
    'news.tasks.classify_article': {'queue': 'high_priority', 'priority': 9},
    'news.tasks.extract_entities': {'queue': 'high_priority', 'priority': 8},
    'news.tasks.extract_keywords': {'queue': 'high_priority', 'priority': 8},
    
    # 中优先级任务
    'news.tasks.generate_summary': {'queue': 'medium_priority', 'priority': 5},
    'news.tasks.compute_semantic_vector': {'queue': 'medium_priority', 'priority': 5},
    'news.tasks.assess_summary_quality': {'queue': 'medium_priority', 'priority': 4},
    'news.tasks.assess_article_quality': {'queue': 'medium_priority', 'priority': 4},
    
    # 低优先级任务
    'news.tasks.fetch_rss_feeds': {'queue': 'low_priority', 'priority': 2},
    'news.tasks.fetch_one_source': {'queue': 'low_priority', 'priority': 2},
    'news.tasks.build_tfidf_index': {'queue': 'low_priority', 'priority': 1},
}

# 任务超时配置
app.conf.task_time_limit = 300  # 硬超时: 5分钟
app.conf.task_soft_time_limit = 240  # 软超时: 4分钟

# 任务重试配置
app.conf.task_acks_late = True  # 任务执行完成后才确认
app.conf.task_reject_on_worker_lost = True  # worker丢失时拒绝任务
app.conf.task_default_retry_delay = 60  # 默认重试延迟: 60秒
app.conf.task_max_retries = 3  # 最大重试次数

# 并发配置
app.conf.worker_prefetch_multiplier = 1  # 每个worker预取1个任务(避免阻塞高优先级任务)
app.conf.worker_max_tasks_per_child = 100  # 每个worker子进程最多执行100个任务后重启

# 结果后端配置
app.conf.result_expires = 3600  # 结果保留1小时

# ==================== 原有配置 ====================

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Celery Beat schedule
app.conf.beat_schedule = {
    # 每小时抓取一次RSS源
    'fetch-rss-feeds-hourly': {
        'task': 'news.tasks.fetch_rss_feeds',
        'schedule': crontab(minute=0),  # 每小时整点执行
    },
    # 每天凌晨2点重建TF-IDF索引
    'build-tfidf-index-daily': {
        'task': 'news.tasks.build_tfidf_index',
        'schedule': crontab(hour=2, minute=0),
    },
}

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
