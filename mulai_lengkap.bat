@echo off
rem Menjalankan aplikasi LENGKAP: sinkron data makro & harga, impor file di ..\file import, lalu backend + frontend.
rem Tambahan opsi diteruskan ke mulai.ps1, mis: mulai_lengkap.bat -Riwayat
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mulai.ps1" %*
if errorlevel 1 pause
