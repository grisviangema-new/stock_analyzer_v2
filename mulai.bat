<<<<<<< HEAD
@echo off
rem Klik dua kali untuk langsung menjalankan aplikasi (backend + frontend + browser).
rem Tidak sinkron data makro/harga dan tidak impor file apa pun. Untuk itu pakai mulai_lengkap.bat.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mulai.ps1" -LewatiSinkron -LewatiLaporan -LewatiPasar %*
if errorlevel 1 pause
=======
@echo off
rem Klik dua kali untuk langsung menjalankan aplikasi (backend + frontend + browser).
rem Tidak sinkron data makro/harga dan tidak impor file apa pun. Untuk itu pakai mulai_lengkap.bat.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mulai.ps1" -LewatiSinkron -LewatiLaporan -LewatiPasar %*
if errorlevel 1 pause
>>>>>>> 1d7f89ac208e58f1f12107cf676135358a3cdcea
