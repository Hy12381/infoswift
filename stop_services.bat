@echo off
chcp 65001 >nul
echo ========================================
echo Info-Swift 服务停止脚本
echo ========================================
echo.

echo [1/2] 停止Celery服务...
taskkill /FI "WINDOWTITLE eq Celery Worker*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq Celery Beat*" /F >nul 2>&1
echo Celery服务已停止
echo.

echo [2/2] 停止Django服务器...
taskkill /FI "WINDOWTITLE eq Django Server*" /F >nul 2>&1
echo Django服务器已停止
echo.

echo ========================================
echo 所有服务已停止!
echo ========================================
echo.
echo 注意: Redis容器仍在运行(设置为自动重启)
echo 如需停止Redis: docker stop redis
echo 如需删除Redis: docker rm -f redis
echo.
echo 按任意键关闭此窗口...
pause >nul
