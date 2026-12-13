@echo off
chcp 65001 > nul
echo ====================================================================
echo  SMART LIBRARY - KHỞI CHẠY GIAO DIỆN DESKTOP CLIENT (PYSIDE6)
echo ====================================================================
cd /d %~dp0
python client/main_client.py
pause
