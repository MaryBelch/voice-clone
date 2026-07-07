"""Script to install TTS with manual MSVC environment setup"""
import os, sys, subprocess, winreg

# ----- 1. Find MSVC -----
def find_msvc():
    candidates = []
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\VisualStudio\Setup\VS", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
        try:
            i = 0
            while True:
                name, value, _ = winreg.EnumValue(key, i)
                if "BuildTools" in name or "Community" in name or "Professional" in name or "Enterprise" in name:
                    candidates.append((value, name))
                i += 1
        except WindowsError:
            pass
        winreg.CloseKey(key)
    except WindowsError:
        pass

    if not candidates:
        paths = [
            r"C:\Program Files\Microsoft Visual Studio\2022\Community",
            r"C:\Program Files (x86)\Microsoft Visual Studio\2019\Community",
            r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools",
        ]
        for p in paths:
            if os.path.exists(os.path.join(p, "VC\\Auxiliary\\Build\\vcvars64.bat")):
                candidates.append((p, "from path"))
    return candidates

msvc = find_msvc()
print(f"Found MSVC: {len(msvc)}")
for path, name in msvc:
    print(f"  - {name}: {path}")

if not msvc:
    default_path = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools"
    vcvars = os.path.join(default_path, "VC\\Auxiliary\\Build\\vcvars64.bat")
    if os.path.exists(vcvars):
        print(f"  Found vcvars64.bat: {vcvars}")
        msvc = [(default_path, "BuildTools (manual)")]
    else:
        print("[FAIL] MSVC not found!")
        sys.exit(1)

# ----- 2. Initialize MSVC environment -----
install_path = msvc[0][0]
vcvars64 = os.path.join(install_path, "VC\\Auxiliary\\Build\\vcvars64.bat")
print(f"\nInitializing MSVC from: {vcvars64}")

result = subprocess.run(
    f'cmd.exe /c "call "{vcvars64}" >nul 2>&1 && python -c "import os,sys; [print(\\"{0}={1}\\".format(k,v)) for k,v in os.environ.items()]"',
    capture_output=True, text=True, shell=True
)

if result.returncode != 0:
    print(f"[FAIL] vcvars64.bat failed: {result.stderr}")
    sys.exit(1)

env_vars = {}
for line in result.stdout.strip().split('\n'):
    if '=' in line:
        k, v = line.split('=', 1)
        env_vars[k] = v

key_vars = ['PATH', 'INCLUDE', 'LIB', 'LIBPATH', 'UCRTVersion',
            'WindowsSDKLibVersion', 'WindowsSdkDir', 'VCINSTALLDIR',
            'VisualStudioVersion', 'VSCMD_ARG_app_plat']
for v in key_vars:
    if v in env_vars:
        os.environ[v] = env_vars[v]
        print(f"  {v}=...{env_vars[v][-60:]}")

os.environ['DISTUTILS_USE_SDK'] = '1'
os.environ['MSSdk'] = '1'

print("\n[OK] MSVC environment ready!")

# ----- 3. Install build deps first -----
print("\nInstalling build dependencies...")
venv_python = os.path.join(os.path.dirname(__file__), "venv", "Scripts", "python.exe")

# Install deps needed for building TTS
subprocess.run(
    [venv_python, "-m", "pip", "install", "numpy", "cython", "setuptools", "wheel"],
    capture_output=True, text=True, env=os.environ
)

print("Installing TTS...")
result = subprocess.run(
    [venv_python, "-m", "pip", "install", "TTS==0.22.0", "--no-build-isolation"],
    capture_output=True, text=True, env=os.environ
)

# Print last part of output
out = result.stdout
if out:
    for line in out.split('\n')[-40:]:
        if line.strip():
            print(f"  {line.strip()[:200]}")

if result.returncode != 0:
    err = result.stderr
    if err:
        for line in err.split('\n')[-20:]:
            if line.strip():
                print(f"  [ERR] {line.strip()[:200]}")
    print("[FAIL] TTS installation failed!")
    sys.exit(1)

print("[OK] TTS installed successfully!")
print("\nNow you can run: start.bat")
