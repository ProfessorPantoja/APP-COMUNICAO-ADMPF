@echo off
setlocal
cd /d "%~dp0"

title Alerta Igreja - Servidor Local

echo ==========================================
echo   ALERTA IGREJA - SERVIDOR LOCAL
echo ==========================================
echo.

where py >nul 2>&1
if %errorlevel%==0 (
    set "PY_CMD=py -3"
) else (
    where python >nul 2>&1
    if %errorlevel%==0 (
        set "PY_CMD=python"
    ) else (
        echo Python nao encontrado neste computador.
        echo Instale Python 3 e tente novamente.
        echo.
        pause
        exit /b 1
    )
)

echo Servidor sera iniciado nesta maquina.
echo URL no PC: http://127.0.0.1:8080
echo URL no celular: http://IP_DO_PC:8080
echo.
echo Para descobrir o IP no Windows, use: ipconfig
echo.
echo Pressione CTRL+C para encerrar o servidor.
echo.

%PY_CMD% server.py

echo.
echo Servidor encerrado.
pause
