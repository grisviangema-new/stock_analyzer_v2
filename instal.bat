@echo off
rem Klik dua kali untuk membuka menu instalasi (komputer baru, impor database, backup, dll.).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instal.ps1" %*
if errorlevel 1 pause
