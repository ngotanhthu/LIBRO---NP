@echo off
chcp 65001 > nul
echo ====================================================================
echo  SMART LIBRARY - ĐỒNG BỘ VECTOR AI CHỈ MỤC SÁCH (INIT_AI_INDEX)
echo ====================================================================
cd /d %~dp0
python server/init_ai_index.py
pause
