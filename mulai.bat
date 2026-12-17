@echo off
rem Klik dua kali untuk langsung menjalankan aplikasi (backend + frontend + browser).
rem Tidak sinkron data makro/harga dan tidak impor file apa pun. Untuk itu pakai mulai_lengkap.bat.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mulai.ps1" -LewatiSinkron -LewatiLaporan -LewatiPasar %*
if errorlevel 1 pause
