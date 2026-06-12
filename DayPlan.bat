@echo off
chcp 65001 >nul
title DayPlan - 你的工作计划小助手
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo [错误] 启动失败
    echo 可能原因：未安装 Python 或未安装 PySide6
    echo 安装 PySide6: pip install PySide6
    pause
)
