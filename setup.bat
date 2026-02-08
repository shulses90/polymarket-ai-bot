@echo off
REM ================================================
REM Script de Setup - Bot Polymarket
REM ================================================
REM Ce script configure l'environnement complet

echo.
echo ================================================
echo    BOT POLYMARKET - INSTALLATION
echo ================================================
echo.

REM Vérifier Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe!
    echo Telecharger: https://python.org/downloads
    pause
    exit /b 1
)

echo [OK] Python detecte

REM Créer environnement virtuel
echo.
echo [1/4] Creation de l'environnement virtuel...
if not exist "venv" (
    python -m venv venv
    echo [OK] Environnement virtuel cree
) else (
    echo [OK] Environnement virtuel existe deja
)

REM Activer l'environnement
echo.
echo [2/4] Activation de l'environnement...
call venv\Scripts\activate.bat

REM Installer les dépendances
echo.
echo [3/4] Installation des dependances...
pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt

if errorlevel 1 (
    echo [ERREUR] Echec de l'installation des dependances
    pause
    exit /b 1
)

echo [OK] Dependances installees

REM Créer .env si nécessaire
echo.
echo [4/4] Configuration...
if not exist ".env" (
    copy .env.example .env >nul
    echo [OK] Fichier .env cree
    echo.
    echo ================================================
    echo    CONFIGURATION REQUISE
    echo ================================================
    echo.
    echo Ouvrez le fichier .env et configurez:
    echo.
    echo   - OPENROUTER_API_KEY    (obligatoire)
    echo   - POLYMARKET_API_KEY    (pour trading reel)
    echo   - POLYMARKET_API_SECRET
    echo   - POLYMARKET_PASSPHRASE
    echo   - WALLET_PRIVATE_KEY
    echo   - WALLET_ADDRESS
    echo   - TG_BOT_TOKEN          (optionnel)
    echo.
) else (
    echo [OK] Fichier .env existe deja
)

REM Créer dossiers
if not exist "data" mkdir data
if not exist "logs" mkdir logs

echo.
echo ================================================
echo    INSTALLATION TERMINEE!
echo ================================================
echo.
echo Pour lancer le bot:
echo   1. Configurez .env avec vos cles API
echo   2. Activez l'env: venv\Scripts\activate
echo   3. Lancez: python main.py --once
echo.
echo Mode DRY RUN active par defaut (simulation)
echo.
pause
