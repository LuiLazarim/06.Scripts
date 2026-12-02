@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C04_Toscana/C040702 - Registro - Cupons x Qnt Inscricoes  historico - v2.py" %*
exit /b %ERRORLEVEL%
