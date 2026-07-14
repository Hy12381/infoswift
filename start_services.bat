@echo off
chcp 65001 >nul
echo ========================================
echo Info-Swift 服务启动脚本
echo ========================================
echo.

REM 检查Redis是否运行
echo [1/4] 检查Redis服务...
docker ps | findstr redis >nul 2>&1
if %errorlevel% neq 0 (
    echo Redis未运行,正在启动...
    docker start redis >nul 2>&1
    if %errorlevel% neq 0 (
        echo 首次启动Redis容器...
        docker run -d -p 6379:6379 --name redis redis:latest
    )
    echo Redis已启动
) else (
    echo Redis已在运行
)
echo.

REM 启动Django开发服务器
echo [2/4] 启动Django开发服务器...
start "Django Server" cmd /k "venv\Scripts\activate && python manage.py runserver"
timeout /t 2 >nul
echo Django服务器已启动 (http://localhost:8000)
echo.

REM 启动Celery Worker
echo [3/4] 启动Celery Worker...
start "Celery Worker" cmd /k "venv\Scripts\activate && celery -A config worker -l info --pool=solo"
timeout /t 2 >nul
echo Celery Worker已启动
echo.

REM 启动Celery Beat
echo [4/4] 启动Celery Beat...
start "Celery Beat" cmd /k "venv\Scripts\activate && celery -A config beat -l info"
timeout /t 2 >nul
echo Celery Beat已启动
echo.

echo ========================================
echo 所有服务已启动!
echo ========================================
echo.
echo 服务列表:
echo - Django:        http://localhost:8000
echo - Redis:         localhost:6379
echo - Celery Worker: 后台运行
echo - Celery Beat:   后台运行
echo.
echo 按任意键关闭此窗口...
pause >nul
