@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI10_Administrativo/F0603 - Colaboradores - v1.py" %*
exit /b %ERRORLEVEL%
