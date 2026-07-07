@echo off
chcp 65001 >nul
cd /d "d:\Марина\курс\уроки\voice-clone"

echo === 1. MSVC Environment ===
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
echo MSVC initialized: VCINSTALLDIR=%VCINSTALLDIR%

echo === 2. Check cl.exe ===
where cl.exe
cl.exe 2>&1 | findstr /V "cl\.exe"
if %errorlevel% neq 0 echo cl.exe ready

echo === 3. Activate venv ===
call venv\Scripts\activate.bat
echo Python:
python --version

echo === 4. Install build deps ===
python -m pip install pybind11 setuptools wheel numpy cython --quiet

echo === 5. Try TTS install ===
echo Starting TTS installation at %date% %time%...
python -m pip install TTS==0.22.0 --no-build-isolation 2>&1
set TTS_RESULT=%errorlevel%
echo TTS install exit code: %TTS_RESULT%

if %TTS_RESULT% equ 0 (
    echo === 6. Verify ===
    python -c "import TTS; print(f'TTS {TTS.__version__} installed')"
)

echo === DONE ===
echo Exit code: %TTS_RESULT%
pause
