# Установка TTS + зависимостей
$logFile = "install_log.txt"

# 1. Активируем виртуальное окружение
Write-Output "=== Активирую venv ===" | Out-File $logFile

# 2. Инициализация VS C++ окружения
Write-Output "=== Настраиваю MSVC ===" | Out-File $logFile -Append
$vcVars = "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
cmd /c "call `"$vcVars`" && set > %TEMP%\vcenv.txt"
Get-Content "$env:TEMP\vcenv.txt" | ForEach-Object {
    $kv = $_ -split '=', 2
    if ($kv.Count -eq 2) {
        [System.Environment]::SetEnvironmentVariable($kv[0], $kv[1], "Process")
    }
}

# 3. Активируем venv
$venvActivate = "d:\Марина\курс\уроки\voice-clone\venv\Scripts\Activate.ps1"
& $venvActivate

# 4. Устанавливаем TTS
Write-Output "=== Устанавливаю TTS... ===" | Out-File $logFile -Append
$result = pip install TTS==0.22.0 2>&1 | Out-String
$result | Out-File $logFile -Append
Write-Output $result | Select-Object -Last 20
Write-Output "===" | Out-File $logFile -Append

# 5. Проверка
python -c "import TTS; print(f'✅ TTS {TTS.__version__} установлен')" 2>&1 | Out-File $logFile -Append
Write-Output "=== ГОТОВО ===" | Out-File $logFile -Append
