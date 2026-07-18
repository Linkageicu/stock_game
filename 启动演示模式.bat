@echo off
chcp 65001 >nul
cls
echo ============================================================
echo   股票策略分析系统 - 演示模式
echo ============================================================
echo.
echo 模式: 演示模式 (使用模拟数据)
echo.
echo 功能:
echo   - 20只热门股票模拟数据
echo   - 策略回测
echo   - 收益分析
echo   - 自选股管理
echo.
echo 启动后打开: http://127.0.0.1:5000
echo.
echo 按 Ctrl+C 停止服务
echo ============================================================
echo.

REM 设置演示模式环境变量
set DEMO_MODE=true

REM 启动应用
cd /d "%~dp0backend"
python app.py

pause
