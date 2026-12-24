@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
where py >nul 2>&1 || goto fail
py -3.14 -c "import sys,struct,platform; assert sys.version_info[:3] >= (3,14,10) and struct.calcsize('P') == 8 and platform.machine().lower() in ('amd64','x86_64'), 'Python 3.14.10 or newer 3.14 x64 required'" || goto fail
py -3.14 -m venv --clear .venv-build-314 || goto fail
".venv-build-314\Scripts\python.exe" -m pip install -r requirements-build.txt || goto fail
".venv-build-314\Scripts\python.exe" -m pip check || goto fail
".venv-build-314\Scripts\python.exe" -m unittest discover -s tests -t . -q || goto fail
".venv-build-314\Scripts\python.exe" -m scripts.build_provenance ".venv-build-314\source.json" || goto fail
".venv-build-314\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name GalacticIntelligence --icon assets\galactic_intelligence.ico --add-data "assets\galactic_intelligence.png;assets" --add-data "notices\Microsoft-Visual-Cpp-V14-Runtime-2025-10-01.txt;notices" --paths src app.py || goto fail
".venv-build-314\Scripts\python.exe" -m scripts.package_release || goto fail
".venv-build-314\Scripts\python.exe" -m scripts.verify_release "release-output\GalacticIntelligence-1.0.0-rc7-Windows-x64.zip" || goto fail
echo Build output: dist\GalacticIntelligence\GalacticIntelligence.exe
echo Candidate ZIP and SHA-256: release-output\
echo Unsigned private release candidate. Test and review before sharing.
pause
exit /b 0
:fail
echo Build or packaging failed. Check Python 3.14 x64, dependencies and output above.
echo Do not distribute a previous ZIP as the new build.
pause
exit /b 1
