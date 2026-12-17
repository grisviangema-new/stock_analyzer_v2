<#
  mulai.ps1 - menjalankan semua yang dibutuhkan aplikasi Monitor Saham dengan satu perintah.

  Pemakaian (dari folder proyek, PowerShell):
    .\mulai.ps1                    # migrate + sinkron data makro (8 minggu) + backend + frontend + buka browser
    .\mulai.ps1 -Riwayat           # sama, tapi sinkron 260 minggu (~5 tahun): dipakai setelah menambah indikator baru
    .\mulai.ps1 -LewatiSinkron     # tidak memanggil API luar (lebih cepat / sedang offline)
    .\mulai.ps1 -TanpaBrowser      # jangan buka browser otomatis
    .\mulai.ps1 -LewatiHarga      # jangan sinkron harga saham
    .\mulai.ps1 -LewatiLaporan    # jangan impor file di '..\file import\file lk excel', 'file lk pdf', 'file annual report' dan 'file hsc'
    .\mulai.ps1 -LewatiHsc        # jangan impor pengumuman HSC (pdf)
    .\mulai.ps1 -LewatiPdf        # jangan impor PDF laporan keuangan & annual report
    .\mulai.ps1 -LewatiPasar      # jangan impor ringkasan saham & kepemilikan >5% (xlsx)
    .\mulai.ps1 -TanpaServer      # hanya sinkron & impor data (harga disinkron di jendela ini), server tidak dijalankan
    .\mulai.ps1 -RiwayatHarga 10  # riwayat harga akhir-tahun 10 tahun untuk emiten yang belum punya harga (default 5)

  mulai.bat = langsung jalankan aplikasi saja (tanpa sinkron/impor). mulai_lengkap.bat = semua langkah di atas. Untuk komputer baru, jalankan dulu kelola.bat.
  Database: SQLite (db.sqlite3). Folder data berada satu tingkat di atas proyek: '..\file import' dan '..\backup database'.
#>
param(
    [switch]$Riwayat,
    [switch]$LewatiSinkron,
    [switch]$TanpaBrowser,
    [switch]$LewatiHarga,
    [switch]$LewatiLaporan,
    [switch]$LewatiHsc,
    [switch]$LewatiPdf,
    [switch]$LewatiPasar,
    [switch]$TanpaServer,
    [int]$RiwayatHarga = 5,
    [int]$Minggu = 8
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root

function Langkah($teks) { Write-Host ""; Write-Host "==> $teks" -ForegroundColor Cyan }
function Port-Aktif($port) {
    try { $c = New-Object System.Net.Sockets.TcpClient; $c.Connect('127.0.0.1', $port); $c.Close(); return $true } catch { return $false }
}
function Tunggu-Port($port, $detik) {
    $batas = (Get-Date).AddSeconds($detik)
    while ((Get-Date) -lt $batas) {
        try {
            $c = New-Object System.Net.Sockets.TcpClient
            $c.Connect('127.0.0.1', $port)
            $c.Close()
            return $true
        } catch { Start-Sleep -Milliseconds 500 }
    }
    return $false
}

# --- Python (venv proyek bila ada)
$py = Join-Path $root '.venv\Scripts\python.exe'
$venvOk = $false
if (Test-Path $py) { try { & $py -c "import sys" 2>$null | Out-Null; $venvOk = ($LASTEXITCODE -eq 0) } catch { } }
if (-not $venvOk) {
    Write-Host ".venv tidak ada atau rusak (mis. disalin dari komputer lain). Jalankan kelola.bat menu 2 untuk membuatnya ulang." -ForegroundColor Red
    exit 1
}

# --- 0. Pengaturan .env & folder data (satu tingkat di atas proyek)
function Baca-Env($nama, $bawaan) {
    $f = Join-Path $root '.env'
    if (Test-Path $f) {
        foreach ($b in Get-Content $f) {
            if ($b -match "^\s*$nama\s*=\s*(.*)$") { return $Matches[1].Trim().Trim('"').Trim("'") }
        }
    }
    return $bawaan
}
function Path-Env($nama, $bawaan) {
    $v = Baca-Env $nama ''
    if (-not $v) { return $bawaan }
    $v = [Environment]::ExpandEnvironmentVariables($v)
    if ([IO.Path]::IsPathRooted($v)) { return $v }
    return [IO.Path]::GetFullPath((Join-Path $root $v))
}
$dirImpor = Path-Env 'IMPORT_DIR' (Join-Path (Split-Path $root -Parent) 'file import')
$dirLamaImpor = Join-Path $root 'file import'
if ((Test-Path $dirLamaImpor) -and -not (Test-Path $dirImpor)) {
    Langkah "Memindahkan folder 'file import' ke luar proyek: $dirImpor"
    Move-Item -LiteralPath $dirLamaImpor -Destination $dirImpor
} elseif (Test-Path $dirLamaImpor) {
    Write-Host "Folder lama '$dirLamaImpor' masih ada; gabungkan lewat kelola.bat menu 6." -ForegroundColor Yellow
}
if ((Baca-Env 'DB_ENGINE' '') -match '^(postgresql|postgres|pg)$') {
    Write-Host "Catatan: database sekarang SQLite. Bila data terbaru masih di PostgreSQL, pindahkan dulu lewat kelola.bat menu 5." -ForegroundColor Yellow
}

# --- 0b. Cadangan database harian (disimpan di folder 'backup database', 20 terakhir)
$dirBackup = Path-Env 'BACKUP_DIR' (Join-Path (Split-Path $root -Parent) 'backup database')
$hariIni = Get-Date -Format 'yyyyMMdd'
if (-not (Get-ChildItem -Path $dirBackup -Filter "stock_analyzer_$hariIni-*.sqlite3" -ErrorAction SilentlyContinue)) {
    Langkah "Cadangan database harian"
    & $py manage.py backup_database
    if ($LASTEXITCODE -ne 0) { Write-Host "Cadangan gagal; aplikasi tetap dijalankan." -ForegroundColor Yellow }
}

# --- 1. Migrasi database (aman diulang; tidak menghapus data)
Langkah "Migrasi database"
& $py manage.py migrate --noinput
if ($LASTEXITCODE -ne 0) { Write-Host "Migrasi gagal. Periksa pesan di atas." -ForegroundColor Red; exit 1 }

# --- 2. Sinkron data makro (butuh internet; kegagalan tidak menghentikan skrip)
if (-not $LewatiSinkron) {
    $mg = if ($Riwayat) { 260 } else { $Minggu }
    Langkah "Sinkron indikator makro ($mg minggu terakhir)"
    & $py manage.py sinkron_makro --seed --minggu $mg
    if ($LASTEXITCODE -ne 0) { Write-Host "Sinkron makro ada yang gagal; aplikasi tetap dijalankan dengan data yang ada." -ForegroundColor Yellow }
} else {
    Write-Host "Sinkron makro dilewati." -ForegroundColor DarkGray
}

# --- 2b. Sinkron harga saham (mingguan tahun ini, akhir tahun untuk tahun lalu) di jendela sendiri agar tidak menunda aplikasi
# --- 2b. Impor file Excel laporan keuangan IDX yang baru diletakkan di '..\file import\file lk excel' (lokal, tanpa internet)
$dirLap = Join-Path $dirImpor 'file lk excel'
if (-not (Test-Path $dirLap)) { $dirLap = Join-Path $dirImpor 'file laporan keuangan' }   # nama folder lama (kompatibilitas)
if (-not (Test-Path $dirLap)) { $dirLap = Join-Path $dirLamaImpor 'file lk excel' }
if (-not $LewatiLaporan -and (Test-Path $dirLap)) {
    Langkah "Impor file Excel laporan keuangan baru"
    & $py manage.py import_laporan_idx
    if ($LASTEXITCODE -ne 0) { Write-Host "Impor laporan ada yang gagal; lihat pesan di atas." -ForegroundColor Yellow }
}

<# --- 2b2. Impor PDF laporan keuangan (semua catatan) dan annual report; file yang sama tidak diproses ulang
$dirLkPdf = Join-Path $dirImpor 'file lk pdf'
if (-not $LewatiPdf -and -not $LewatiLaporan -and (Test-Path $dirLkPdf) -and (Get-ChildItem $dirLkPdf -Filter *.pdf -Recurse -ErrorAction SilentlyContinue)) {
    Langkah "Impor PDF laporan keuangan + catatan"
    & $py manage.py import_laporan_pdf
    if ($LASTEXITCODE -ne 0) { Write-Host "Impor PDF laporan gagal sebagian; lihat pesan di atas (butuh pdftotext atau: pip install pdfplumber)." -ForegroundColor Yellow }
}
$dirAr = Join-Path $dirImpor 'file annual report'
if (-not $LewatiPdf -and -not $LewatiLaporan -and (Test-Path $dirAr) -and (Get-ChildItem $dirAr -Filter *.pdf -Recurse -ErrorAction SilentlyContinue)) {
    Langkah "Impor annual report"
    & $py manage.py import_annual_report
    if ($LASTEXITCODE -ne 0) { Write-Host "Impor annual report gagal sebagian; lihat pesan di atas." -ForegroundColor Yellow }
} #>

# --- 2c. Impor pengumuman HSC (High Shareholding Concentration, pdf) dari '..\file import\file hsc'
$dirHsc = Join-Path $dirImpor 'file hsc'
if (-not $LewatiHsc -and -not $LewatiLaporan -and (Test-Path $dirHsc) -and (Get-ChildItem $dirHsc -Filter *.pdf -ErrorAction SilentlyContinue)) {
    Langkah "Impor pengumuman HSC"
    & $py manage.py import_hsc
    if ($LASTEXITCODE -ne 0) { Write-Host "Impor HSC gagal; lihat pesan di atas (butuh pdftotext atau: pip install pdfplumber)." -ForegroundColor Yellow }
}

# --- 2d. Impor ringkasan saham harian & kepemilikan >5% (xlsx; lokal, tanpa internet)
$dirRingkasan = Join-Path $dirImpor 'file ringkasan saham'
if (-not $LewatiPasar -and (Test-Path $dirRingkasan) -and (Get-ChildItem $dirRingkasan -Filter *.xlsx -ErrorAction SilentlyContinue)) {
    Langkah "Impor ringkasan saham"
    & $py manage.py import_ringkasan_saham
    if ($LASTEXITCODE -ne 0) { Write-Host "Impor ringkasan saham gagal; lihat pesan di atas." -ForegroundColor Yellow }
}
$dirKepemilikan = Join-Path $dirImpor 'file data kepemilikan saham'
if (-not $LewatiPasar -and (Test-Path $dirKepemilikan) -and (Get-ChildItem $dirKepemilikan -Filter *.xlsx -ErrorAction SilentlyContinue)) {
    Langkah "Impor kepemilikan saham >5% (hanya perubahan yang dicatat)"
    & $py manage.py import_kepemilikan
    if ($LASTEXITCODE -ne 0) { Write-Host "Impor kepemilikan gagal; lihat pesan di atas." -ForegroundColor Yellow }
}

if ($TanpaServer) {
    if (-not $LewatiHarga -and -not $LewatiSinkron) {
        Langkah "Sinkron harga saham (bisa memakan beberapa menit)"
        & $py manage.py sinkron_harga --jika-usang-hari 3 --riwayat-tahun $RiwayatHarga
        if ($LASTEXITCODE -ne 0) { Write-Host "Sinkron harga ada yang gagal; lihat pesan di atas." -ForegroundColor Yellow }
    }
    Write-Host ""
    Write-Host "Sinkron data selesai. Server tidak dijalankan (pakai mulai.bat untuk menjalankan aplikasi)." -ForegroundColor Cyan
    exit 0
}

if (-not $LewatiHarga -and -not $LewatiSinkron) {
    Langkah "Sinkron harga saham (jendela terpisah, bisa memakan beberapa menit)"
    $cmdHg = "`$host.UI.RawUI.WindowTitle='Sinkron Harga'; Set-Location '$root'; & '$py' manage.py sinkron_harga --jika-usang-hari 3 --riwayat-tahun $RiwayatHarga; Write-Host ''; Write-Host 'Selesai. Jendela ini boleh ditutup.' -ForegroundColor Cyan"
    Start-Process powershell -ArgumentList '-NoExit', '-Command', $cmdHg
}

# --- 3. Pasang paket frontend bila belum ada
$fe = Join-Path $root 'frontend'
if (-not (Test-Path (Join-Path $fe 'node_modules'))) {
    Langkah "Memasang paket frontend (npm install)"
    Push-Location $fe
    npm install
    Pop-Location
}

# --- 4. Backend Django di jendela sendiri
Langkah "Menjalankan backend Django (http://127.0.0.1:8000)"
if (Port-Aktif 8000) { Write-Host "Port 8000 sudah dipakai (backend tampaknya sudah jalan); dilewati." -ForegroundColor Yellow } else {
$cmdBe = "`$host.UI.RawUI.WindowTitle='Backend Django'; Set-Location '$root'; & '$py' manage.py runserver 127.0.0.1:8000"
Start-Process powershell -ArgumentList '-NoExit', '-Command', $cmdBe
}

# --- 5. Frontend Vite di jendela sendiri
Langkah "Menjalankan frontend Vite (http://localhost:5173)"
if (Port-Aktif 5173) { Write-Host "Port 5173 sudah dipakai (frontend tampaknya sudah jalan); dilewati." -ForegroundColor Yellow } else {
$cmdFe = "`$host.UI.RawUI.WindowTitle='Frontend Vite'; Set-Location '$fe'; npm run dev"
Start-Process powershell -ArgumentList '-NoExit', '-Command', $cmdFe
}

# --- 6. Tunggu siap lalu buka browser
Langkah "Menunggu server siap"
$be = Tunggu-Port 8000 40
$fr = Tunggu-Port 5173 40
if ($be) { Write-Host "Backend siap." -ForegroundColor Green } else { Write-Host "Backend belum merespons; lihat jendela 'Backend Django'." -ForegroundColor Yellow }
if ($fr) { Write-Host "Frontend siap." -ForegroundColor Green } else { Write-Host "Frontend belum merespons; lihat jendela 'Frontend Vite'." -ForegroundColor Yellow }
if ($fr -and -not $TanpaBrowser) { Start-Process 'http://localhost:5173/#/makro' }

Write-Host ""
Write-Host "Selesai. Untuk menghentikan aplikasi, tutup jendela 'Backend Django' dan 'Frontend Vite'." -ForegroundColor Cyan
