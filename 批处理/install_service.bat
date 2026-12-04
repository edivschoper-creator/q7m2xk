@echo off
chcp 936 >nul
setlocal
set "BASE=%~dp0.."
set "PY=%BASE%\.venv\Scripts\python.exe"
set "SERVE=%BASE%\脚本\serve.py"
set "DIR=%BASE%\result"
set "PORT=18080"

if not exist "%PY%" goto fail
if not exist "%SERVE%" goto fail

echo 正在注册开机自启订阅服务...
schtasks /Create /TN "节点聚合订阅服务" /TR "\"%PY%\" \"%SERVE%\" --dir \"%DIR%\" --port %PORT%" /SC ONLOGON /RL LIMITED /F
if errorlevel 1 goto fail

echo 注册成功，正在立即启动...
start "节点聚合订阅服务" /min "%PY%" "%SERVE%" --dir "%DIR%" --port "%PORT%"
echo 订阅地址：http://127.0.0.1:18080/sub.txt
echo 请按任意键继续...
pause >nul
exit /b 0

:fail
echo 失败：注册或启动订阅服务未成功
echo 请按任意键继续...
pause >nul
exit /b 1
