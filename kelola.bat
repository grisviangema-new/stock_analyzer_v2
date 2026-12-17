@echo off
rem Klik dua kali untuk membuka menu kelola: jalankan aplikasi, sinkron data, instalasi komputer baru, impor/backup database, dll..
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kelola.ps1" %*
if errorlevel 1 pause
