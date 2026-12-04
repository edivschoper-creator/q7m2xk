@echo off
chcp 936 >nul
setlocal enabledelayedexpansion
set "BASE=%~dp0.."
set "PY=%BASE%\.venv\Scripts\python.exe"
set "PIPE=%BASE%\脚本\pipeline.py"
if not exist "%PY%" goto fail
if not exist "%PIPE%" goto fail
echo [节点聚合工具链] 开始真测活更新...
"%PY%" "%PIPE%" %*
if errorlevel 1 goto fail
echo 完成！电脑端去 v2ray 更新订阅
echo 请按任意键继续...
pause >nul
exit /b 0

:fail
echo 失败：未覆盖已有订阅
echo 请按任意键继续...
pause >nul
exit /b 1
