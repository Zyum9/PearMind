# Установщик PearMind для Windows 10/11
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location -Path $PSScriptRoot
Write-Host "===== PearMind: установка  (made by PearStudio) =====" -ForegroundColor Cyan

function Test-Py($exe, $pre) {
    try {
        & $exe @pre -c "import sys, tkinter, venv; assert sys.version_info >= (3, 10)" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

function Find-Py {
    if (Test-Py "py" @("-3")) { return @{ Exe = "py"; Pre = @("-3") } }
    if (Test-Py "python" @()) { return @{ Exe = "python"; Pre = @() } }
    foreach ($v in @("313", "312", "311", "310")) {
        $p = Join-Path $env:LocalAppData "Programs\Python\Python$v\python.exe"
        if ((Test-Path $p) -and (Test-Py $p @())) { return @{ Exe = $p; Pre = @() } }
    }
    return $null
}

$py = Find-Py
if (-not $py) {
    Write-Host "Python 3.10+ не найден. Устанавливаю Python 3.12 через winget..." -ForegroundColor Yellow
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
        $py = Find-Py
    }
}
if (-not $py) {
    Write-Host ""
    Write-Host "Не удалось установить Python автоматически." -ForegroundColor Red
    Write-Host "Скачайте Python 3.12 с https://www.python.org/downloads/ ,"
    Write-Host "при установке отметьте 'Add python.exe to PATH' и оставьте включённым 'tcl/tk and IDLE',"
    Write-Host "затем запустите install.bat ещё раз."
    exit 1
}
Write-Host "Python найден: $($py.Exe)" -ForegroundColor Green

Write-Host "Создаю окружение..." -ForegroundColor Cyan
$venvArgs = $py.Pre + @("-m", "venv", ".venv")
& $py.Exe @venvArgs
if (-not (Test-Path ".\.venv\Scripts\python.exe")) { Write-Host "Не удалось создать окружение." -ForegroundColor Red; exit 1 }

Write-Host "Ставлю зависимости (1-3 минуты)..." -ForegroundColor Cyan
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install --upgrade -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "Ошибка установки зависимостей (проверьте интернет)." -ForegroundColor Red; exit 1 }

Write-Host "Создаю ярлыки..." -ForegroundColor Cyan
$ws = New-Object -ComObject WScript.Shell
$dirs = @([Environment]::GetFolderPath("Desktop"), (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"))
foreach ($d in $dirs) {
    try {
        $old = Join-Path $d "Jarvis.lnk"; if (Test-Path $old) { Remove-Item $old -Force -ErrorAction SilentlyContinue }
    $lnk = $ws.CreateShortcut((Join-Path $d "PearMind.lnk"))
        $lnk.TargetPath = (Join-Path $PSScriptRoot ".venv\Scripts\pythonw.exe")
        $lnk.Arguments = "-m jarvis"
        $lnk.WorkingDirectory = $PSScriptRoot
        $lnk.IconLocation = (Join-Path $PSScriptRoot "assets\jarvis.ico")
        $lnk.Description = "PearMind"
        $lnk.Save()
    } catch { Write-Host "Ярлык не создан в $d" -ForegroundColor Yellow }
}

Write-Host "Проверка окружения..." -ForegroundColor Cyan
& .\.venv\Scripts\python.exe -m jarvis --check

Write-Host ""
Write-Host "Готово! Запуск: ярлык PearMind на рабочем столе (или run.bat)." -ForegroundColor Green
Write-Host "Ключи вставьте на вкладке 'Ключи' -> 'Импорт из текста'."
