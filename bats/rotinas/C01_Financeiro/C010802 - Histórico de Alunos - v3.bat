@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C01_Financeiro/C010802 - Histórico de Alunos - v3.py" %*
exit /b %ERRORLEVEL%
