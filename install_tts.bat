@echo off
chcp 1251 >nul
echo ========================================
echo   Установка TTS (Coqui XTTS v2)
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] Активирую виртуальное окружение...
call venv\Scripts\activate.bat

echo [2/3] Настраиваю MSVC компилятор...
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"

echo.
echo [3/3] Устанавливаю TTS (это займёт 5-10 минут)...
echo.
pip install TTS==0.22.0 2>&1

echo.
echo ========================================
if %errorlevel% equ 0 (
    echo ✅ TTS успешно установлен!
) else (
    echo ❌ Ошибка при установке TTS
)
echo ========================================
pause
