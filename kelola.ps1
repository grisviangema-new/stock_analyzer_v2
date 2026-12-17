<#
  kelola.ps1 - menu kelola Monitor Saham: jalankan aplikasi, sinkron data, instalasi komputer baru,
  impor/backup database dan perbaikan instalasi. (Dulu bernama instal.ps1.)

  Cara pakai: klik dua kali kelola.bat, lalu pilih menu. Atau dari PowerShell di folder proyek:
    .\kelola.ps1                         # tampilkan menu
    .\kelola.ps1 -Lengkap                # instal lengkap tanpa menu (tetap ditanya file database)
    .\kelola.ps1 -Lengkap -Database "D:\cadangan\stock_analyzer_20261214.sqlite3"

  Susunan folder setelah instal (folder data berada SATU TINGKAT DI ATAS proyek):
    <induk>\stock_analyzer_v2\     <- proyek (folder ini)
    <induk>\file import\           <- file sumber: lk excel, lk pdf, annual report, hsc, ...
    <induk>\backup database\       <- cadangan database (.sqlite3)

  Pindah ke komputer baru:
    1. Di komputer lama: jalankan menu 4 (Backup database). Salin file .sqlite3 dari folder 'backup database'
       dan (bila perlu) folder 'file import'.
    2. Di komputer baru: ambil proyek (git clone / salin), letakkan file cadangan di '<induk>\backup database'
       (atau di mana saja), lalu jalankan kelola.bat -> menu 1.
#>
param(
    [switch]$Lengkap,
    [string]$Database = ''
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$induk = Split-Path $root -Parent
Set-Location $root

function Langkah($teks) { Write-Host ""; Write-Host "==> $teks" -ForegroundColor Cyan }
function Ok($teks) { Write-Host $teks -ForegroundColor Green }
function Peringatan($teks) { Write-Host $teks -ForegroundColor Yellow }
function Galat($teks) { Write-Host $teks -ForegroundColor Red }
function Tanya($teks, $bawaan = 'y') {
    $j = Read-Host "$teks [$(if ($bawaan -eq 'y') {'Y/n'} else {'y/N'})]"
    if ([string]::IsNullOrWhiteSpace($j)) { $j = $bawaan }
    return $j.Trim().ToLower() -in @('y', 'ya', 'yes')
}
function Ada($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Segarkan-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

# ------------------------------------------------------------------ .env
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
function Folder-Impor { return Path-Env 'IMPORT_DIR' (Join-Path $induk 'file import') }
function Folder-Backup { return Path-Env 'BACKUP_DIR' (Join-Path $induk 'backup database') }

# ------------------------------------------------------------------ Python & Node
$py = Join-Path $root '.venv\Scripts\python.exe'

function Venv-Sehat {
    # .venv yang disalin dari komputer/pengguna lain menunjuk ke python.exe yang tidak ada (lihat .venv\pyvenv.cfg)
    if (-not (Test-Path $py)) { return $false }
    try {
        & $py -c "import sys" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

function Cari-Python {
    foreach ($c in @(@('py', '-3.13'), @('py', '-3.12'), @('py', '-3'), @('python'))) {
        if (Ada $c[0]) {
            try {
                $v = & $c[0] @($c[1..9] | Where-Object { $_ }) -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
                if ($LASTEXITCODE -eq 0 -and $v -match '^3\.(1[1-9]|[2-9]\d)$') { return , $c }
            } catch { }
        }
    }
    return $null
}

function Pastikan-Python {
    $c = Cari-Python
    if ($c) { return $c }
    Peringatan "Python 3.11+ belum terpasang."
    if ((Ada 'winget') -and (Tanya "Pasang Python 3.13 sekarang lewat winget?")) {
        winget install -e --id Python.Python.3.13 --accept-package-agreements --accept-source-agreements | Out-Host
        Segarkan-Path
        $c = Cari-Python
        if ($c) { return $c }
    }
    Galat "Pasang Python 3.13 dari https://www.python.org/downloads/ (centang 'Add python.exe to PATH'), lalu jalankan kelola.bat lagi."
    exit 1
}

function Pastikan-Node {
    if (Ada 'npm') { return $true }
    Peringatan "Node.js (npm) belum terpasang; dibutuhkan untuk tampilan (frontend)."
    if ((Ada 'winget') -and (Tanya "Pasang Node.js LTS sekarang lewat winget?")) {
        winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements | Out-Host
        Segarkan-Path
        if (Ada 'npm') { return $true }
    }
    Galat "Pasang Node.js LTS dari https://nodejs.org lalu jalankan menu 2 lagi."
    return $false
}

function Pasang-Paket {
    Langkah "Lingkungan Python (.venv)"
    if ((Test-Path $py) -and -not (Venv-Sehat)) {
        Peringatan ".venv rusak (dibuat di komputer/pengguna lain; python aslinya tidak ada). Dibuat ulang."
        Remove-Item -LiteralPath (Join-Path $root '.venv') -Recurse -Force
    }
    if (-not (Test-Path $py)) {
        $c = Pastikan-Python
        & $c[0] @($c[1..9] | Where-Object { $_ }) -m venv (Join-Path $root '.venv')
        if (-not (Test-Path $py)) { Galat "Gagal membuat .venv."; exit 1 }
        Ok "Dibuat: .venv"
    } else { Ok ".venv sudah ada." }

    Langkah "Paket Python (requirements.txt, termasuk OCR)"
    & $py -m pip install --upgrade pip --disable-pip-version-check -q
    & $py -m pip install -r (Join-Path $root 'requirements.txt') --disable-pip-version-check
    if ($LASTEXITCODE -ne 0) { Galat "Pemasangan paket Python gagal; lihat pesan di atas."; exit 1 }
    Ok "Paket Python terpasang."

    Langkah "Paket frontend (npm install)"
    if (Pastikan-Node) {
        Push-Location (Join-Path $root 'frontend')
        npm install --no-audit --no-fund
        $kode = $LASTEXITCODE
        Pop-Location
        if ($kode -ne 0) { Peringatan "npm install gagal; jalankan menu 2 lagi nanti." } else { Ok "Paket frontend terpasang." }
    }
}

function Siapkan-Env {
    Langkah "Berkas pengaturan (.env)"
    $f = Join-Path $root '.env'
    if (-not (Test-Path $f)) {
        Copy-Item (Join-Path $root '.env.contoh') $f
        Ok "Dibuat .env dari .env.contoh (database SQLite, folder data di atas proyek)."
    } else {
        Ok ".env sudah ada; tidak diubah."
        if ((Baca-Env 'DB_ENGINE' '') -match '^(postgresql|postgres|pg)$') {
            Peringatan "Catatan: .env masih berisi DB_ENGINE=postgresql. Aplikasi sekarang selalu memakai SQLite;"
            Peringatan "pengaturan PostgreSQL hanya dipakai untuk menu 5 (pindahkan data lama ke SQLite)."
        }
    }
}

# ------------------------------------------------------------------ folder data di atas proyek
function Pindahkan-FolderImpor {
    $baru = Folder-Impor
    $lama = Join-Path $root 'file import'
    $sub = @('file lk excel', 'file lk pdf', 'file annual report', 'file hsc', 'file cheat sheet',
             'file ringkasan saham', 'file data kepemilikan saham')
    if ((Test-Path $lama) -and ([IO.Path]::GetFullPath($lama) -ne [IO.Path]::GetFullPath($baru))) {
        Langkah "Memindahkan folder 'file import' ke luar proyek"
        if (-not (Test-Path $baru)) {
            Move-Item -LiteralPath $lama -Destination $baru
            Ok "Dipindah: $lama  ->  $baru"
        } else {
            # gabungkan: isi yang belum ada di tujuan dipindah; yang sudah ada dibiarkan di tempat lama
            $tersisa = 0
            Get-ChildItem -LiteralPath $lama -Recurse -File | ForEach-Object {
                $rel = $_.FullName.Substring($lama.Length).TrimStart('\', '/')
                $tujuan = Join-Path $baru $rel
                if (Test-Path -LiteralPath $tujuan) { $tersisa++ } else {
                    New-Item -ItemType Directory -Force -Path (Split-Path $tujuan -Parent) | Out-Null
                    Move-Item -LiteralPath $_.FullName -Destination $tujuan
                }
            }
            if ($tersisa -eq 0) { Remove-Item -LiteralPath $lama -Recurse -Force; Ok "Isi folder lama digabung ke $baru." }
            else { Peringatan "$tersisa file sudah ada di $baru; salinan lamanya dibiarkan di $lama (periksa lalu hapus manual)." }
        }
    }
    foreach ($s in $sub) { New-Item -ItemType Directory -Force -Path (Join-Path $baru $s) | Out-Null }
    New-Item -ItemType Directory -Force -Path (Folder-Backup) | Out-Null
    Ok "Folder file import : $baru"
    Ok "Folder backup      : $(Folder-Backup)"
}

# ------------------------------------------------------------------ database
function Pastikan-Venv {
    if (-not (Venv-Sehat)) { Galat "Paket belum terpasang atau .venv rusak. Jalankan menu 2 (atau 1) dulu."; return $false }
    return $true
}

function Pilih-FileDatabase {
    $folder = Folder-Backup
    $terbaru = $null
    if (Test-Path $folder) {
        $terbaru = Get-ChildItem -Path $folder -Include *.sqlite3, *.json, *.gz -File -Recurse -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending | Select-Object -First 1
    }
    if ($terbaru) {
        Write-Host "Cadangan terbaru di folder backup: $($terbaru.Name) ($([math]::Round($terbaru.Length / 1MB, 1)) MB, $($terbaru.LastWriteTime))"
        if (Tanya "Pakai file ini?") { return $terbaru.FullName }
    }
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $dlg = New-Object System.Windows.Forms.OpenFileDialog
        $dlg.Title = 'Pilih file cadangan database'
        $dlg.Filter = 'Cadangan database (*.sqlite3;*.json;*.json.gz)|*.sqlite3;*.json;*.gz|Semua file (*.*)|*.*'
        if (Test-Path $folder) { $dlg.InitialDirectory = $folder }
        if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { return $dlg.FileName }
    } catch { }
    $p = Read-Host "Ketik path file cadangan (kosong = batal)"
    if ($p) { return $p.Trim('"') }
    return $null
}

function Impor-Database($file) {
    if (-not (Pastikan-Venv)) { return $false }
    if (-not $file) { $file = Pilih-FileDatabase }
    if (-not $file) { Peringatan "Impor database dibatalkan."; return $false }
    if (-not (Test-Path -LiteralPath $file)) { Galat "File tidak ditemukan: $file"; return $false }
    Langkah "Mengimpor database dari $file"
    & $py manage.py pulihkan_database "$file" --ya | Out-Host
    if ($LASTEXITCODE -ne 0) { Galat "Impor database gagal; lihat pesan di atas."; return $false }
    Ok "Database berhasil diimpor."
    return $true
}

function Siapkan-Database($baru) {
    Langkah "Menyiapkan struktur database (migrate)"
    & $py manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { Galat "Migrasi gagal."; exit 1 }
    & $py manage.py muat_kpi_awal
    if ($baru) { Ok "Database baru siap (masih kosong). Data makro & harga diisi otomatis saat mulai_lengkap.bat dijalankan." }
    else { Ok "Database siap." }
}

function Backup-Database {
    if (-not (Pastikan-Venv)) { return }
    Langkah "Backup database"
    & $py manage.py backup_database
}

function Pindah-DariPostgres {
    if (-not (Pastikan-Venv)) { return }
    if ((Baca-Env 'DB_ENGINE' '') -notmatch '^(postgresql|postgres|pg)$') {
        Peringatan ".env tidak berisi DB_ENGINE=postgresql (dan DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT). Isi dulu, lalu ulangi."
        return
    }
    Langkah "Memasang driver PostgreSQL (sekali saja)"
    & $py -m pip install "psycopg[binary]" --disable-pip-version-check -q
    Langkah "Simulasi (hitung baris)"
    & $py manage.py pindahkan_ke_sqlite --uji
    if ($LASTEXITCODE -ne 0) { return }
    if (-not (Tanya "Salin semua data PostgreSQL ke SQLite sekarang? Isi SQLite yang ada akan ditimpa (dicadangkan dulu otomatis)")) { return }
    & $py manage.py pindahkan_ke_sqlite --kosongkan
    if ($LASTEXITCODE -eq 0) {
        Ok "Selesai. Setelah memeriksa aplikasi, baris DB_ENGINE/DB_* di .env boleh dihapus."
    }
}

function Cek-Ocr {
    if (-not (Pastikan-Venv)) { return }
    Langkah "Cek OCR"
    & $py manage.py ocr_pdf --cek
}

function Buat-Pintasan {
    try {
        $ws = New-Object -ComObject WScript.Shell
        $lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Monitor Saham.lnk'))
        $lnk.TargetPath = Join-Path $root 'mulai.bat'
        $lnk.WorkingDirectory = $root
        $lnk.Save()
        Ok "Pintasan 'Monitor Saham' dibuat di Desktop."
    } catch { Peringatan "Pintasan desktop tidak dapat dibuat: $_" }
}

function Instal-Lengkap {
    Pasang-Paket
    Siapkan-Env
    Pindahkan-FolderImpor
    Langkah "Database"
    $dbAda = Test-Path (Path-Env 'DB_PATH' (Join-Path $root 'db.sqlite3'))
    $diimpor = $false
    if ($Database) {
        $diimpor = Impor-Database $Database
    } elseif (Tanya "Impor database dari file cadangan (.sqlite3) dari komputer lama?" $(if ($dbAda) { 'n' } else { 'y' })) {
        $diimpor = Impor-Database $null
    }
    if (-not $diimpor) {
        if ($dbAda) { Ok "Memakai database yang sudah ada." }
        Siapkan-Database (-not $dbAda)
    }
    Cek-Ocr
    if (Tanya "Buat pintasan 'Monitor Saham' di Desktop?") { Buat-Pintasan }
    Write-Host ""
    Ok "Instalasi selesai. Jalankan aplikasi dengan klik dua kali mulai.bat (atau mulai_lengkap.bat untuk sinkron data dulu)."
}

# ------------------------------------------------------------------ menu
if ($Lengkap) { Instal-Lengkap; exit 0 }

while ($true) {
    Write-Host ""
    Write-Host "============ Kelola Monitor Saham ============" -ForegroundColor Cyan
    Write-Host " Proyek      : $root"
    Write-Host " File import : $(Folder-Impor)"
    Write-Host " Backup      : $(Folder-Backup)"
    Write-Host "----------------------------------------------"
    Write-Host " 1. Instal lengkap (komputer baru): paket, .env, folder, impor database"
    Write-Host " 2. Pasang / perbarui paket saja (Python + frontend)"
    Write-Host " 3. Impor database dari file cadangan"
    Write-Host " 4. Backup database sekarang"
    Write-Host " 5. Pindahkan data dari PostgreSQL lama ke SQLite"
    Write-Host " 6. Pindahkan folder 'file import' lama ke luar proyek"
    Write-Host " 7. Cek OCR"
    Write-Host " 8. Buat pintasan di Desktop"
    Write-Host "------------- Jalankan aplikasi --------------"
    Write-Host " 9. Mulai server saja (tanpa sinkron/impor, = mulai.bat)"
    Write-Host "10. Sinkron data saja (makro, harga, impor file; server tidak dijalankan)"
    Write-Host "11. Mulai lengkap (sinkron + impor + server, = mulai_lengkap.bat)"
    Write-Host " 0. Keluar"
    $p = Read-Host "Pilih"
    try {
        switch ($p.Trim()) {
            '1' { Instal-Lengkap }
            '2' { Pasang-Paket }
            '3' { [void](Impor-Database $null) }
            '4' { Backup-Database }
            '5' { Pindah-DariPostgres }
            '6' { Pindahkan-FolderImpor }
            '7' { Cek-Ocr }
            '8' { Buat-Pintasan }
            '9' { & (Join-Path $root 'mulai.ps1') -LewatiSinkron -LewatiLaporan -LewatiPasar; exit 0 }
            '10' { & (Join-Path $root 'mulai.ps1') -TanpaServer }
            '11' { & (Join-Path $root 'mulai.ps1'); exit 0 }
            '0' { exit 0 }
            default { Peringatan "Pilihan tidak dikenal." }
        }
    } catch { Galat "Galat: $_" }
}
