@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0pantalla\poner_sello.ps1"
if errorlevel 1 pause
