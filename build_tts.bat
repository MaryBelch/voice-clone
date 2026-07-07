@echo off
chcp 1251 >nul
cd /d "%~dp0"

echo === Настройка MSVC окружения ===
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" 2>&1
if %errorlevel% neq 0 (
    echo Не удалось инициализировать MSVC окружение!
    pause
    exit /b 1
)

echo === Активация venv ===
call venv\Scripts\activate.bat

echo === Установка TTS ===
echo Лог: install_log.txt
python -m pip install TTS==0.22.0 > install_log.txt 2>&1

if %errorlevel% equ 0 (
    echo ✅ TTS установлен!
) else (
    echo ❌ Ошибка. Смотри install_log.txt
    findstr /C:"Successfully installed" install_log.txt
)

pause
