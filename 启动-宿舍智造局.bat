@echo off
chcp 65001 >nul
title DormLab
cd /d "%~dp0"

netstat -ano | findstr /r /c:":5178 .*LISTENING" >nul
if not errorlevel 1 goto already

set "NODE_EXE="
where node >nul 2>nul
if not errorlevel 1 set "NODE_EXE=node"
if not defined NODE_EXE if exist "%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe" set "NODE_EXE=%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
if not defined NODE_EXE goto nonode

if not "%NOBROWSER%"=="1" start "" /min cmd /c "timeout /t 2 >nul & start http://127.0.0.1:5178"

echo ============================================================
echo  宿舍智造局 正在启动
echo  电脑会自动打开浏览器，手机访问下面打印的地址
echo  关闭本窗口即停止服务
echo ============================================================
echo.
"%NODE_EXE%" app\server.js
echo.
echo 服务已停止，按任意键关闭。
pause >nul
exit /b

:already
echo 服务已经在运行，直接打开浏览器。
if not "%NOBROWSER%"=="1" start http://127.0.0.1:5178
timeout /t 2 >nul
exit /b

:nonode
echo.
echo 没有找到 Node.js，请先安装 Node.js 16 或以上版本：https://nodejs.org
echo 安装后重新双击本文件即可。
echo.
pause
exit /b
