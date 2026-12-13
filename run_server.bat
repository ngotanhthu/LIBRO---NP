@echo off
chcp 65001 > nul
echo ====================================================================
echo  SMART LIBRARY - KHỞI CHẠY TCP SOCKET SERVER (PORT 9000)
echo ====================================================================
cd /d %~dp0
python server/main_server.py
pause
