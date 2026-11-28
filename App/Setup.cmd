@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
if not exist "..\Ilaria YT-DLP.exe" (
    if exist "%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" (
        echo Compiling Ilaria YT-DLP.exe launcher...
        "%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /optimize+ /win32icon:"assets\icon.ico" /out:"..\Ilaria YT-DLP.exe" /r:System.Windows.Forms.dll "Launcher.cs"
        if errorlevel 1 echo Warning: launcher compilation failed; use App\Start Ilaria YT-DLP.cmd instead.
    )
)
echo Setup complete.
pause
exit /b 0
:fail
echo Setup failed. See the error above.
pause
exit /b 1
