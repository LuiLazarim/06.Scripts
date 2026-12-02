@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI07_Enturmacao/F0701 - Enturmacao - v1.py" %*
exit /b %ERRORLEVEL%
