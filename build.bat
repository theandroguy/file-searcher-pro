@echo off
echo Installing requirements...
:: Check if pip is available
python -m pip install -r requirements.txt

echo Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist *.spec del /q *.spec

echo Building Executable...
:: Use python -m PyInstaller to ensure we use the installed module
python -m PyInstaller --noconfirm --onedir --windowed --name "DocSearcher" ^
    --version-file file_version_info.txt ^
    --collect-all customtkinter ^
    --collect-all rapidfuzz ^
    --hidden-import win32timezone ^
    --hidden-import pythoncom ^
    --hidden-import win32com.client ^
    main.py

echo.
if exist dist\DocSearcher\DocSearcher.exe (
    echo Build Complete!
    echo You can find your app in the 'dist\DocSearcher' folder.
) else (
    echo Build Failed! Please check the output above.
)
pause
