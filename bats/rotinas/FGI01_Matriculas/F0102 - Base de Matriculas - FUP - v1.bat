@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI01_Matriculas/F0102 - Base de Matriculas - FUP - v1.py" %*
exit /b %ERRORLEVEL%
