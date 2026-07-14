#!/usr/bin/env python
"""
系统健康检查脚本
检查Info-Swift系统的各项配置和依赖是否正常
"""

import os
import sys
import django

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from django.conf import settings
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


class HealthChecker:
    """系统健康检查器"""
    
    def __init__(self):
        self.checks_passed = 0
        self.checks_failed = 0
        self.warnings = 0
    
    def check_database_connection(self):
        """检查数据库连接"""
        logger.info("检查数据库连接...")
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                if result[0] == 1:
                    logger.info("✅ 数据库连接正常")
                    self.checks_passed += 1
                    return True
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            self.checks_failed += 1
            return False
    
    def check_mysql_timezone_tables(self):
        """检查MySQL时区表配置"""
        logger.info("检查MySQL时区表...")
        try:
            with connection.cursor() as cursor:
                # 检查time_zone表
                cursor.execute("SELECT COUNT(*) FROM mysql.time_zone")
                tz_count = cursor.fetchone()[0]
                
                # 检查time_zone_name表
                cursor.execute("SELECT COUNT(*) FROM mysql.time_zone_name")
                tz_name_count = cursor.fetchone()[0]
                
                if tz_count > 0 and tz_name_count > 0:
                    logger.info(f"✅ MySQL时区表已配置 (time_zone: {tz_count}, time_zone_name: {tz_name_count})")
                    self.checks_passed += 1
                    return True
                else:
                    logger.warning(f"⚠️  MySQL时区表未配置或为空 (time_zone: {tz_count}, time_zone_name: {tz_name_count})")
                    logger.warning("   建议: 参考 docs/MYSQL_TIMEZONE_SETUP.md 配置时区表")
                    logger.warning("   影响: Django Admin的date_hierarchy功能将无法使用")
                    self.warnings += 1
                    return False
        except Exception as e:
            logger.warning(f"⚠️  无法检查MySQL时区表: {e}")
            logger.warning("   可能原因: 权限不足或非MySQL数据库")
            self.warnings += 1
            return False
    
    def check_redis_connection(self):
        """检查Redis连接"""
        logger.info("检查Redis连接...")
        try:
            import redis
            redis_url = settings.CELERY_BROKER_URL
            r = redis.from_url(redis_url)
            r.ping()
            logger.info("✅ Redis连接正常")
            self.checks_passed += 1
            return True
        except ImportError:
            logger.warning("⚠️  Redis库未安装")
            self.warnings += 1
            return False
        except Exception as e:
            logger.error(f"❌ Redis连接失败: {e}")
            logger.error("   建议: 确保Redis服务正在运行")
            self.checks_failed += 1
            return False
    
    def check_gpu_availability(self):
        """检查GPU可用性"""
        logger.info("检查GPU可用性...")
        try:
            import torch
            if torch.cuda.is_available():
                gpu_count = torch.cuda.device_count()
                gpu_name = torch.cuda.get_device_name(0)
                logger.info(f"✅ GPU可用: {gpu_name} (共{gpu_count}个GPU)")
                self.checks_passed += 1
                return True
            else:
                logger.warning("⚠️  GPU不可用,将使用CPU运行AI模型")
                logger.warning("   建议: 安装CUDA和PyTorch GPU版本以提升性能")
                self.warnings += 1
                return False
        except ImportError:
            logger.warning("⚠️  PyTorch未安装")
            self.warnings += 1
            return False
        except Exception as e:
            logger.warning(f"⚠️  GPU检查失败: {e}")
            self.warnings += 1
            return False
    
    def check_required_directories(self):
        """检查必需的目录"""
        logger.info("检查必需的目录...")
        required_dirs = [
            'logs',
            'media',
            'staticfiles',
            'models',
        ]
        
        all_exist = True
        for dir_name in required_dirs:
            dir_path = os.path.join(settings.BASE_DIR, dir_name)
            if os.path.exists(dir_path):
                logger.info(f"  ✓ {dir_name}/ 存在")
            else:
                logger.warning(f"  ⚠️  {dir_name}/ 不存在,将自动创建")
                try:
                    os.makedirs(dir_path, exist_ok=True)
                    logger.info(f"  ✓ 已创建 {dir_name}/")
                except Exception as e:
                    logger.error(f"  ❌ 创建 {dir_name}/ 失败: {e}")
                    all_exist = False
        
        if all_exist:
            logger.info("✅ 所有必需目录已就绪")
            self.checks_passed += 1
        else:
            logger.error("❌ 部分目录创建失败")
            self.checks_failed += 1
        
        return all_exist
    
    def check_environment_variables(self):
        """检查环境变量"""
        logger.info("检查环境变量...")
        required_vars = [
            'SECRET_KEY',
            'DB_NAME',
            'DB_USER',
            'DB_PASSWORD',
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if not missing_vars:
            logger.info("✅ 所有必需的环境变量已设置")
            self.checks_passed += 1
            return True
        else:
            logger.warning(f"⚠️  缺少环境变量: {', '.join(missing_vars)}")
            logger.warning("   建议: 检查.env文件或环境变量配置")
            self.warnings += 1
            return False
    
    def check_database_tables(self):
        """检查数据库表"""
        logger.info("检查数据库表...")
        try:
            from django.core.management import call_command
            from io import StringIO
            
            # 检查是否有未应用的迁移
            out = StringIO()
            call_command('showmigrations', '--plan', stdout=out)
            output = out.getvalue()
            
            if '[ ]' in output:
                logger.warning("⚠️  存在未应用的数据库迁移")
                logger.warning("   建议: 运行 python manage.py migrate")
                self.warnings += 1
                return False
            else:
                logger.info("✅ 所有数据库迁移已应用")
                self.checks_passed += 1
                return True
        except Exception as e:
            logger.error(f"❌ 检查数据库表失败: {e}")
            self.checks_failed += 1
            return False
    
    def check_ai_models(self):
        """检查AI模型文件"""
        logger.info("检查AI模型...")
        models_dir = os.path.join(settings.BASE_DIR, 'models')
        
        if not os.path.exists(models_dir):
            logger.warning("⚠️  models目录不存在")
            logger.warning("   建议: AI模型将在首次使用时自动下载")
            self.warnings += 1
            return False
        
        # 检查是否有模型文件
        model_files = []
        for root, dirs, files in os.walk(models_dir):
            model_files.extend([f for f in files if f.endswith(('.bin', '.pt', '.pth', '.safetensors'))])
        
        if model_files:
            logger.info(f"✅ 找到 {len(model_files)} 个AI模型文件")
            self.checks_passed += 1
            return True
        else:
            logger.warning("⚠️  未找到AI模型文件")
            logger.warning("   建议: 模型将在首次使用时自动下载")
            self.warnings += 1
            return False
    
    def check_celery_workers(self):
        """检查Celery工作进程"""
        logger.info("检查Celery工作进程...")
        try:
            from celery import current_app
            
            # 获取活跃的工作进程
            inspect = current_app.control.inspect()
            active_workers = inspect.active()
            
            if active_workers:
                worker_count = len(active_workers)
                logger.info(f"✅ Celery工作进程运行中 ({worker_count}个worker)")
                self.checks_passed += 1
                return True
            else:
                logger.warning("⚠️  未检测到Celery工作进程")
                logger.warning("   建议: 运行 celery -A config worker -l info")
                self.warnings += 1
                return False
        except Exception as e:
            logger.warning(f"⚠️  无法检查Celery工作进程: {e}")
            logger.warning("   建议: 确保Celery已配置并运行")
            self.warnings += 1
            return False
    
    def run_all_checks(self):
        """运行所有检查"""
        logger.info("=" * 60)
        logger.info("开始系统健康检查...")
        logger.info("=" * 60)
        logger.info("")
        
        # 执行所有检查
        self.check_database_connection()
        logger.info("")
        
        self.check_mysql_timezone_tables()
        logger.info("")
        
        self.check_redis_connection()
        logger.info("")
        
        self.check_gpu_availability()
        logger.info("")
        
        self.check_required_directories()
        logger.info("")
        
        self.check_environment_variables()
        logger.info("")
        
        self.check_database_tables()
        logger.info("")
        
        self.check_ai_models()
        logger.info("")
        
        self.check_celery_workers()
        logger.info("")
        
        # 输出总结
        logger.info("=" * 60)
        logger.info("健康检查完成")
        logger.info("=" * 60)
        logger.info(f"✅ 通过: {self.checks_passed}")
        logger.info(f"⚠️  警告: {self.warnings}")
        logger.info(f"❌ 失败: {self.checks_failed}")
        logger.info("=" * 60)
        
        # 返回状态码
        if self.checks_failed > 0:
            logger.error("系统存在严重问题,请修复后再启动")
            return 1
        elif self.warnings > 0:
            logger.warning("系统可以运行,但建议修复警告项以获得最佳性能")
            return 0
        else:
            logger.info("系统状态良好,可以正常运行")
            return 0


def main():
    """主函数"""
    checker = HealthChecker()
    exit_code = checker.run_all_checks()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
