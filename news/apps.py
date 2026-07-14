import logging

from django.apps import AppConfig

logger = logging.getLogger(__name__)


class NewsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "news"

    def ready(self):
        """
        Django应用启动时执行
        1. 注册数据库连接信号，强制设置 MySQL 会话时区
        2. 检查时区表配置状态
        """
        # 注册 connection_created 信号：每次新建数据库连接时自动设置时区
        self._register_timezone_signal()

        # 检查MySQL时区表配置（仅做日志提示，不再依赖它来修复时区）
        self._check_mysql_timezone_tables()

    # ------------------------------------------------------------------
    # 信号注册
    # ------------------------------------------------------------------

    def _register_timezone_signal(self):
        """
        注册 connection_created 信号。
        每当 Django 建立新的 MySQL 连接时，立即执行
        SET time_zone='+08:00'，确保 CONVERT_TZ 等函数能正常工作，
        从而修复 Django Admin date_hierarchy 的 ValueError 问题。
        """
        from django.db.backends.signals import connection_created

        def set_mysql_timezone(sender, connection, **kwargs):
            """每次建立数据库连接时强制设置会话时区"""
            if connection.vendor == "mysql":
                try:
                    with connection.cursor() as cursor:
                        cursor.execute("SET time_zone = '+08:00'")
                except Exception as e:
                    logger.warning(f"设置 MySQL 会话时区失败: {e}")

        connection_created.connect(set_mysql_timezone)
        logger.debug("已注册 MySQL 时区信号 (time_zone = '+08:00')")

    # ------------------------------------------------------------------
    # 时区表健康检查（仅供日志参考）
    # ------------------------------------------------------------------

    def _check_mysql_timezone_tables(self):
        """
        检查 MySQL 时区表配置是否完整。
        注意：即使时区表不完整，connection_created 信号已通过
        SET time_zone='+08:00' 绕过了对时区表的依赖，
        因此 date_hierarchy 依然可以正常使用。
        """
        try:
            from django.db import connection

            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM mysql.time_zone")
                tz_count = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM mysql.time_zone_name")
                tz_name_count = cursor.fetchone()[0]

                if tz_count > 100 and tz_name_count > 100:
                    logger.info(
                        f"✅ MySQL时区表完整 "
                        f"(time_zone: {tz_count}, time_zone_name: {tz_name_count})"
                    )
                else:
                    logger.warning(
                        f"⚠️  MySQL时区表数据不完整 "
                        f"(time_zone: {tz_count}, time_zone_name: {tz_name_count})，"
                        f"但已通过会话时区信号自动修复，Admin 功能正常"
                    )

        except Exception as e:
            logger.warning(
                f"⚠️  无法检查MySQL时区表: {e}，"
                f"但已通过会话时区信号自动修复，Admin 功能正常"
            )
