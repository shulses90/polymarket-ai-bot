@echo off
REM ================================================
REM Script de Configuration des Clés API
REM ================================================
REM Assistant interactif pour configurer .env

echo.
echo ================================================
echo    CONFIGURATION DES CLES API
echo ================================================
echo.

REM Vérifier si .env existe
if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
    ) else (
        echo [ERREUR] .env.example introuvable
        pause
        exit /b 1
    )
)

echo Ce script va vous aider a configurer vos cles API.
echo Les cles seront sauvegardees dans le fichier .env
echo.
echo ================================================
echo    1. OPENROUTER (AI - Obligatoire)
echo ================================================
echo.
echo Creez une cle sur: https://openrouter.ai/keys
echo.
set /p OPENROUTER_KEY="OPENROUTER_API_KEY: "

if not "%OPENROUTER_KEY%"=="" (
    powershell -Command "(Get-Content .env) -replace 'OPENROUTER_API_KEY=.*', 'OPENROUTER_API_KEY=%OPENROUTER_KEY%' | Set-Content .env"
    echo [OK] OpenRouter configure
) else (
    echo [SKIP] OpenRouter non configure
)

echo.
echo ================================================
echo    2. POLYMARKET (Trading)
echo ================================================
echo.
echo Recuperez vos cles dans Polymarket Settings
echo.

set /p POLY_KEY="POLYMARKET_API_KEY (ou Enter pour skip): "
if not "%POLY_KEY%"=="" (
    powershell -Command "(Get-Content .env) -replace 'POLYMARKET_API_KEY=.*', 'POLYMARKET_API_KEY=%POLY_KEY%' | Set-Content .env"
    
    set /p POLY_SECRET="POLYMARKET_API_SECRET: "
    powershell -Command "(Get-Content .env) -replace 'POLYMARKET_API_SECRET=.*', 'POLYMARKET_API_SECRET=%POLY_SECRET%' | Set-Content .env"
    
    set /p POLY_PASS="POLYMARKET_PASSPHRASE: "
    powershell -Command "(Get-Content .env) -replace 'POLYMARKET_PASSPHRASE=.*', 'POLYMARKET_PASSPHRASE=%POLY_PASS%' | Set-Content .env"
    
    echo [OK] Polymarket configure
) else (
    echo [SKIP] Polymarket non configure
)

echo.
echo ================================================
echo    3. WALLET (Polygon)
echo ================================================
echo.
echo Votre wallet doit avoir du MATIC pour les gas fees
echo.

set /p WALLET_PK="WALLET_PRIVATE_KEY (ou Enter pour skip): "
if not "%WALLET_PK%"=="" (
    powershell -Command "(Get-Content .env) -replace 'WALLET_PRIVATE_KEY=.*', 'WALLET_PRIVATE_KEY=%WALLET_PK%' | Set-Content .env"
    
    set /p WALLET_ADDR="WALLET_ADDRESS: "
    powershell -Command "(Get-Content .env) -replace 'WALLET_ADDRESS=.*', 'WALLET_ADDRESS=%WALLET_ADDR%' | Set-Content .env"
    
    echo [OK] Wallet configure
) else (
    echo [SKIP] Wallet non configure
)

echo.
echo ================================================
echo    4. TELEGRAM (Notifications)
echo ================================================
echo.
echo Creez un bot avec @BotFather sur Telegram
echo.

set /p TG_TOKEN="TG_BOT_TOKEN (ou Enter pour skip): "
if not "%TG_TOKEN%"=="" (
    powershell -Command "(Get-Content .env) -replace 'TG_BOT_TOKEN=.*', 'TG_BOT_TOKEN=%TG_TOKEN%' | Set-Content .env"
    
    set /p TG_CHAT="TG_ADMIN_CHAT_ID: "
    powershell -Command "(Get-Content .env) -replace 'TG_ADMIN_CHAT_ID=.*', 'TG_ADMIN_CHAT_ID=%TG_CHAT%' | Set-Content .env"
    
    echo [OK] Telegram configure
) else (
    echo [SKIP] Telegram non configure
)

echo.
echo ================================================
echo    5. MODE DE TRADING
echo ================================================
echo.
set /p DRY_MODE="Mode DRY RUN simulation? (O/n): "
if /i "%DRY_MODE%"=="n" (
    powershell -Command "(Get-Content .env) -replace 'DRY_RUN=.*', 'DRY_RUN=false' | Set-Content .env"
    echo [!] Trading REEL active - Attention!
) else (
    powershell -Command "(Get-Content .env) -replace 'DRY_RUN=.*', 'DRY_RUN=true' | Set-Content .env"
    echo [OK] Mode simulation active
)

echo.
echo ================================================
echo    CONFIGURATION TERMINEE!
echo ================================================
echo.
echo Fichier .env mis a jour.
echo.
echo Pour lancer le bot:
echo   python main.py --once
echo.
pause
