@echo off
chcp 65001 >nul
title ZDM Crawler 启动器

echo ========================================
echo       ZDM Crawler 一键启动脚本
echo ========================================
echo.

:: 检测端口 9527 是否被占用
echo [1/3] 检测端口 9527...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":9527" ^| findstr "LISTENING"') do (
    set PID=%%a
)

if defined PID (
    echo [!] 端口 9527 已被进程 %PID% 占用
    echo [2/3] 正在终止进程 %PID%...
    taskkill /PID %PID% /F >nul 2>&1
    if %errorlevel%==0 (
        echo [√] 进程已终止
    ) else (
        echo [x] 无法终止进程，请手动关闭后重试
        pause
        exit /b 1
    )
    :: 等待端口释放
    timeout /t 2 /nobreak >nul
) else (
    echo [√] 端口 9527 未被占用
)

:: 切换到脚本所在目录
cd /d "%~dp0"

:: 启动服务
echo [3/3] 启动 ZDM Crawler 服务...
echo.
echo ----------------------------------------
echo 服务地址: http://localhost:9527
echo 按 Ctrl+C 停止服务
echo ----------------------------------------
echo.

python -m uvicorn app.main:app --host 0.0.0.0 --port 9527 --reload

pause
