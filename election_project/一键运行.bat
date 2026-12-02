@echo off
title US Election Analysis - One Click Run
cd /d "%~dp0"
echo ============================================================
echo   美国大选数据对比分析 - 一键运行（两个程序都跑）
echo   程序1 election_analysis.py         三届县级得票结果对比
echo   程序2 kaggle_president_analysis.py Kaggle数据集按州对比
echo   数据都在 data 文件夹里，无需联网
echo ============================================================
echo.
rem 【自动装依赖】先检查 pandas 能不能导入，不行就自动 pip 安装（第一次约 1~3 分钟，需联网）
py -3.14 -c "import pandas, matplotlib" >nul 2>nul
if %errorlevel% neq 0 (
    echo [准备] 缺少依赖，正在自动安装（第一次约 1~3 分钟，需要联网）...
    py -3.14 -m pip install -r requirements.txt
)
echo [1/2] 运行程序1：三届县级得票结果对比...
py -3.14 election_analysis.py %*
if %errorlevel% neq 0 (
    echo.
    echo [提示] py -3.14 没有成功，改用 python 再试一次...
    python election_analysis.py %*
)
echo.
echo [2/2] 运行程序2：Kaggle数据集按州对比...
py -3.14 kaggle_president_analysis.py %*
if %errorlevel% neq 0 (
    echo.
    echo [提示] py -3.14 没有成功，改用 python 再试一次...
    python kaggle_president_analysis.py %*
)
echo.
echo [结束] 全部图表和表格都在 output 文件夹里。
echo [重要] 如果刚才有报错：把 output\运行日志.txt 整个文件发给 AI 助手分析。
echo.
pause