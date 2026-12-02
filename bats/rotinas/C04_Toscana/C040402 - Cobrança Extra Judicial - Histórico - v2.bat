@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C04_Toscana/C040402 - Cobrança Extra Judicial - Histórico - v2.py" %*
exit /b %ERRORLEVEL%
