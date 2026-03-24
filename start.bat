@echo off
cd /d %~dp0
echo ================================
echo    BCSFE Discord Bot 起動中...
echo ================================
echo.

REM Pythonの確認
python --version >nul 2>&1
if errorlevel 1 (
    echo [エラー] Pythonが見つかりません。
    echo python.org からPython 3.11をインストールしてください。
    pause
    exit /b 1
)

REM .envの確認
if not exist .env (
    echo [エラー] .envファイルが見つかりません。
    echo env.example を .env にコピーしてBOT_TOKENを設定してください。
    pause
    exit /b 1
)

REM ライブラリのインストール（初回のみ時間がかかります）
echo [1/2] ライブラリを確認中...
python -m pip install -r requirements.txt -q --disable-pip-version-check
if errorlevel 1 (
    echo [エラー] ライブラリのインストールに失敗しました。
    pause
    exit /b 1
)

echo [2/2] Bot を起動します...
echo.
echo 停止するには Ctrl+C を押してください。
echo ================================
echo.
python bot.py
pause
