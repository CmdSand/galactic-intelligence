@echo off
cd /d "%~dp0"
if not exist "dist\GalacticIntelligence\GalacticIntelligence.exe" (
  echo Build the Windows application first.
  pause
  exit /b 1
)
start "" "dist\GalacticIntelligence\GalacticIntelligence.exe" --test-profile
