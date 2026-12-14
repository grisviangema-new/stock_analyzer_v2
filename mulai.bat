@echo off
rem Klik dua kali untuk menjalankan semuanya. Tambahan opsi diteruskan ke mulai.ps1, mis: mulai.bat -Riwayat
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mulai.ps1" %*
if errorlevel 1 pause
