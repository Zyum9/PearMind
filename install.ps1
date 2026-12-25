# Установщик PearMind для Windows 10/11
# Файл сохранён в UTF-8 с BOM: без него Windows PowerShell 5.1 прочитает русские строки как кракозябры.

$Root = $PSScriptRoot
# Язык Windows берём из настроек: в консоли с кодировкой UTF-8 Get-UICulture отвечает en-US и на русской системе
function Get-WindowsLanguage {
    foreach ($k in @("HKCU:\Control Panel\Desktop", "PreferredUILanguages"), @("HKCU:\Control Panel\Desktop\MuiCached", "MachinePreferredUILanguages")) {
        $v = @((Get-ItemProperty -LiteralPath $k[0] -ErrorAction SilentlyContinue).($k[1]))[0]
        if ($v) { return "$v" }
    }
    return (Get-UICulture).Name
}
$Russian = (Get-WindowsLanguage) -like "ru*"
$Name = "PearMind"
$Name3 = "PearMind 3"
# Файлы оформления из комплекта (SHA-256). Всё, чего здесь нет, — работа пользователя. Меняете комплект — допишите, старые не убирайте.
$StockTheme = @{
    "logo.png"          = @("1e0212150af0f1ca1635427684df121b3e258d1f5db314fd0718faa2c74f67f7")
    "button.png"        = @("aca4dfa1a4fce411be48a07ce7e9dc25b3baf07789122c10b081cde88b1d483a")
    "button_accent.png" = @("e196d60633ffb7910782635bcc9e3970934875a1221f33b459db8912dd99ed2c")
    "theme.json"        = @("7489f740d6113f3c2701bf0aa6a821c6202bf1ee68c0a6d5fbb5060dda30fbb7")
}

# Имена переменных не различают регистр: $Ru и параметр $ru были бы одним и тем же
function Tr($ru, $en) { if ($Russian) { $ru } else { $en } }
function Say($ru, $en, $color = "Gray") { Write-Host (Tr $ru $en) -ForegroundColor $color }

# ---------- Python ----------
# Спрашиваем сам Python: версия, разрядность, настоящий путь (не .venv и не псевдоним из WindowsApps), есть ли tkinter и venv
$Probe = "import sys, struct, venv, ensurepip, tkinter; print('PEAR|%d|%d|%d|%s' % (sys.version_info[0], sys.version_info[1], struct.calcsize('P') * 8, getattr(sys, '_base_executable', '') or sys.executable))"

function Get-PyInfo($exe) {
    try { $out = & $exe -X utf8 -I -c $Probe 2>$null } catch { return $null }
    if ($LASTEXITCODE -ne 0) { return $null }
    $line = @($out | Where-Object { "$_" -like "PEAR|*" })[0]
    if (-not $line) { return $null }
    $p = "$line".Split([char[]]"|", 5)
    return [pscustomobject]@{ Major = [int]$p[1]; Minor = [int]$p[2]; Bits = [int]$p[3]; Exe = $p[4]; Version = "$($p[1]).$($p[2])" }
}

# Меньше — лучше: 3.12, 3.13, затем новее по порядку, затем 3.11 и 3.10. Пакет речи на этом ПК выходит для новых версий с опозданием
function Get-PyRank($i) {
    if ($i.Major -ne 3 -or $i.Minor -lt 10) { return -1 }
    $r = if ($i.Minor -ge 12) { $i.Minor - 12 } else { 111 - $i.Minor }
    return 2 * $r + [int]($i.Bits -ne 64)
}

function Get-PyCandidates {
    foreach ($hive in "HKCU:\Software\Python\PythonCore", "HKLM:\Software\Python\PythonCore", "HKLM:\Software\WOW6432Node\Python\PythonCore") {
        foreach ($k in @(Get-ChildItem -LiteralPath $hive -ErrorAction SilentlyContinue)) {
            $ip = Get-Item -LiteralPath (Join-Path $k.PSPath "InstallPath") -ErrorAction SilentlyContinue
            if ($ip) {
                $ip.GetValue("ExecutablePath")
                if ($ip.GetValue("")) { Join-Path $ip.GetValue("") "python.exe" }
            }
        }
    }
    foreach ($mask in "$env:LocalAppData\Programs\Python\Python3*", "$env:LocalAppData\Python\pythoncore-3*", "$env:ProgramFiles\Python3*") {
        foreach ($d in @(Get-Item -Path $mask -ErrorAction SilentlyContinue)) { Join-Path $d.FullName "python.exe" }
    }
    # Только список: «py -3.12» новый менеджер Python может принять за просьбу скачать эту версию
    if (Get-Command py -ErrorAction SilentlyContinue) {
        try { foreach ($l in @(& py -0p 2>$null)) { if ("$l" -match '([A-Za-z]:\\.*python\.exe)\s*$') { $Matches[1] } } } catch { }
    }
    foreach ($c in @(Get-Command python -CommandType Application -All -ErrorAction SilentlyContinue)) { $c.Source }
}

function Find-Py {
    $seen = @{}; $best = $null; $bestRank = 0
    foreach ($exe in @(Get-PyCandidates)) {
        if (-not $exe -or $seen[$exe] -or -not (Test-Path -LiteralPath $exe)) { continue }
        $seen[$exe] = $true
        $i = Get-PyInfo $exe
        if (-not $i) { continue }
        $r = Get-PyRank $i
        if ($r -ge 0 -and (-not $best -or $r -lt $bestRank)) { $best = $i; $bestRank = $r }
    }
    return $best
}

function Install-Py {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { return }
    winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
}

# ---------- запущенная программа и ошибки ----------
function Get-Running {
    $venv = (Join-Path $Root ".venv") + "\"
    return @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($venv, [StringComparison]::OrdinalIgnoreCase) })
}

# Почему не получилось, по выводу pip или venv: locked | disk | network | other
function Get-Problem($text) {
    if ($text -match 'WinError (5|32)\b|Errno 13\b|Permission denied|Access is denied|being used by another process|Отказано в доступе|занят другим процессом') { return "locked" }
    if ($text -match 'WinError 112\b|Errno 28\b|No space left') { return "disk" }
    if ($text -match 'NewConnectionError|ConnectTimeout|ReadTimeout|Read timed out|getaddrinfo|NameResolutionError|Failed to establish|ProxyError|SSLError|ConnectionResetError|Connection aborted|Could not fetch URL') { return "network" }
    return "other"
}

function Show-Problem($kind) {
    switch ($kind) {
        "running" { Say "PearMind сейчас запущен и держит свои файлы. Закройте его и запустите install.bat ещё раз." "PearMind is running and keeps its files open. Close it and run install.bat again." Red }
        "locked" { Say "Windows не даёт изменить файлы программы: они заняты или нет прав на папку. Закройте PearMind, если он открыт, и запустите install.bat ещё раз. Не помогло - перенесите папку, например, в C:\PearMind." "Windows will not let the program files be changed: they are in use, or this folder is protected. Close PearMind if it is open and run install.bat again. If that does not help, move the folder, for example to C:\PearMind." Red }
        "disk" { Say "На диске не хватает места. Освободите около 1 ГБ и запустите install.bat ещё раз." "The disk is full. Free about 1 GB and run install.bat again." Red }
        "network" { Say "Не удалось скачать пакеты: проверьте интернет и запустите install.bat ещё раз." "The packages could not be downloaded: check the internet connection and run install.bat again." Red }
        default { Say "Не получилось. Причина в последних строках выше." "This step failed. The reason is in the last lines above." Red }
    }
}

# Запускает программу, показывает её вывод и возвращает код вместе с текстом
function Invoke-Logged($exe, [string[]]$arguments) {
    $log = New-Object System.Collections.Generic.List[string]
    $code = 1
    try {
        & $exe @arguments 2>&1 | ForEach-Object { $s = "$_"; $log.Add($s); Write-Host $s }
        $code = $LASTEXITCODE
    } catch { $log.Add("$_"); Write-Host "$_" }
    return [pscustomobject]@{ Code = $code; Text = ($log -join "`n") }
}

# ---------- окружение ----------
# Готовит .venv нужной версии. Прежнее переименовывается в .venv.old и удаляется только в конце, после удачной установки.
# -> "" или причина неудачи
function Set-Venv($py) {
    $venv = Join-Path $Root ".venv"; $old = Join-Path $Root ".venv.old"
    $script:VenvMoved = $false              # остаток .venv.old от давней установки возвращать на место рабочего окружения нельзя
    # прошлая установка оборвалась между переименованием и созданием
    if (-not (Test-Path -LiteralPath $venv) -and (Test-Path -LiteralPath $old)) { Move-Item -LiteralPath $old -Destination $venv -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $venv) {
        $have = Get-PyInfo (Join-Path $venv "Scripts\python.exe")
        if ($have -and $have.Version -eq $py.Version -and $have.Bits -eq $py.Bits) { return "" }
        if ($have) { Say "Окружение сделано для Python $($have.Version), пересоздаю для $($py.Version). Ключи и настройки не пострадают." "The environment was made for Python $($have.Version), recreating it for $($py.Version). Keys and settings are not affected." Yellow }
        else { Say "Прежнее окружение не работает, пересоздаю. Ключи и настройки не пострадают." "The previous environment does not work, recreating it. Keys and settings are not affected." Yellow }
        try {
            if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force -ErrorAction Stop }
            Move-Item -LiteralPath $venv -Destination $old -ErrorAction Stop
            $script:VenvMoved = $true
        } catch { Write-Host "$_"; return "locked" }
    }
    $r = Invoke-Logged $py.Exe @("-m", "venv", $venv)
    if ($r.Code -eq 0 -and (Get-PyInfo (Join-Path $venv "Scripts\python.exe"))) { return "" }
    Restore-Venv
    return Get-Problem $r.Text
}

# Новое окружение не удалось: возвращаем прежнее, чтобы программа работала как раньше
function Restore-Venv {
    $venv = Join-Path $Root ".venv"; $old = Join-Path $Root ".venv.old"
    if (-not $script:VenvMoved -or -not (Test-Path -LiteralPath $old)) { return }
    try {
        if (Test-Path -LiteralPath $venv) { Remove-Item -LiteralPath $venv -Recurse -Force -ErrorAction Stop }
        Move-Item -LiteralPath $old -Destination $venv -ErrorAction Stop
        Say "Прежнее окружение возвращено на место." "The previous environment is back in place." Yellow
    } catch { Write-Host "$_" }
}

# ---------- оформление ----------
function Get-Hash($path) { return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }

# Архив новой версии распаковывают поверх старой, и стандартные картинки ложатся на место своих. Поэтому храним копию:
# код программы сменился, а файл снова стандартный — значит, его затёрло обновление, возвращаем.
# Код прежний — человек сам вернул стандартный файл, копия больше не нужна.
function Sync-Theme {
    $theme = Join-Path $Root "assets\theme"; $keep = Join-Path $Root "assets\theme-backup"; $stamp = Join-Path $keep "version.txt"
    if (-not (Test-Path -LiteralPath $theme)) { return }
    $sum = (@(Get-ChildItem -LiteralPath (Join-Path $Root "jarvis") -Filter *.py | Sort-Object Name | ForEach-Object { Get-Hash $_.FullName }) -join "")
    $sha = [Security.Cryptography.SHA256]::Create()
    $code = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::ASCII.GetBytes($sum)))
    $was = if (Test-Path -LiteralPath $stamp) { [IO.File]::ReadAllText($stamp) } else { "" }
    foreach ($n in $StockTheme.Keys) {
        $f = Join-Path $theme $n; $b = Join-Path $keep $n
        if (-not (Test-Path -LiteralPath $f)) { continue }
        if ($StockTheme[$n] -notcontains (Get-Hash $f)) {
            [void][IO.Directory]::CreateDirectory($keep)
            Copy-Item -LiteralPath $f -Destination $b -Force -ErrorAction Stop
        } elseif (Test-Path -LiteralPath $b) {
            if ($was -and $was -ne $code) {
                Copy-Item -LiteralPath $b -Destination $f -Force -ErrorAction Stop
                Say "Ваш файл оформления $n возвращён после обновления." "Your theme file $n was restored after the update." Green
            } else { Remove-Item -LiteralPath $b -Force }
        }
    }
    if (Test-Path -LiteralPath $keep) { [IO.File]::WriteAllText($stamp, $code) }
}

# ---------- ярлыки ----------
# WScript.Shell портит пути с буквами не из системной кодировки (китайская папка на русской Windows), поэтому IShellLinkW напрямую
$LinkCode = @'
using System; using System.Text; using System.Runtime.InteropServices; using System.Runtime.InteropServices.ComTypes;
namespace Pear {
  [ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  public interface IShellLinkW {
    void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, IntPtr data, uint flags);
    void GetIDList(out IntPtr p); void SetIDList(IntPtr p);
    void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetHotkey(out short k); void SetHotkey(short k); void GetShowCmd(out int c); void SetShowCmd(int c);
    void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, out int i); void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
    void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, int r); void Resolve(IntPtr w, uint f); void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
  }
  [ComImport, Guid("00021401-0000-0000-C000-000000000046")] public class ShellLink { }
  public static class Link {
    public static object Build(string target, string args, string dir, string icon, string about) {
      var l = (IShellLinkW)new ShellLink();
      l.SetPath(target); l.SetArguments(args); l.SetWorkingDirectory(dir); l.SetIconLocation(icon, 0); l.SetDescription(about); return l;
    }
    public static string[] Describe(object link) {        // программа, рабочая папка; object: PowerShell не приводит COM к интерфейсу
      var l = (IShellLinkW)link;       var p = new StringBuilder(1024); var d = new StringBuilder(1024);
      l.GetPath(p, p.Capacity, IntPtr.Zero, 4); l.GetWorkingDirectory(d, d.Capacity); return new[] { p.ToString(), d.ToString() };
    }
    public static void Save(string file, object l) { ((IPersistFile)l).Save(file, true); }
    public static string[] Read(string file) { var l = new ShellLink(); ((IPersistFile)l).Load(file, 0); return Describe(l); }
  }
}
'@

function Initialize-Link { if (-not ("Pear.Link" -as [type])) { Add-Type -TypeDefinition $LinkCode -ErrorAction Stop } }
function Read-Link($file) { return [Pear.Link]::Read($file) }
function Write-Link($file) {
    $exe = Join-Path $Root ".venv\Scripts\pythonw.exe"
    [Pear.Link]::Save($file, [Pear.Link]::Build($exe, "-m jarvis", $Root, (Join-Path $Root "assets\pearmind.ico"), "PearMind"))
}
function Get-LinkDirs { return @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("Programs")) | Where-Object { $_ } }

# "" — ярлыка нет, "ours" — ведёт в эту папку, иначе путь, куда он ведёт
function Get-LinkOwner($file) {
    if (-not (Test-Path -LiteralPath $file)) { return "" }
    try { $target, $dir = Read-Link $file } catch { return "?" }
    $here = $Root.TrimEnd("\") + "\"
    if ("$target".StartsWith($here, [StringComparison]::OrdinalIgnoreCase) -or ("$dir".TrimEnd("\") + "\") -eq $here) { return "ours" }
    if ($dir) { return $dir } elseif ($target) { return $target } else { return "?" }
}

function Read-Answer($prompt) { try { return "$(Read-Host $prompt)" } catch { return "" } }   # нет консоли — ответ по умолчанию

# Имя одно для рабочего стола и меню «Пуск». Чужой ярлык заменяем только с согласия
function Select-LinkName($dirs) {
    $names = @($Name, $Name3) + @(2..20 | ForEach-Object { "$Name3 ($_)" })
    $owners = @{}
    foreach ($n in $names) { $owners[$n] = @($dirs | ForEach-Object { Get-LinkOwner (Join-Path $_ "$n.lnk") } | Where-Object { $_ }) }
    $foreign = { param($n) @($owners[$n] | Where-Object { $_ -ne "ours" }) }
    # уже есть наш и под этим именем нет чужих: обновляем его, второй не нужен
    foreach ($n in $names) { if ($owners[$n] -contains "ours" -and -not (& $foreign $n)) { return $n } }
    $other = @(& $foreign $Name)
    if (-not $other) { return $Name }
    $free = $names | Select-Object -Skip 1 | Where-Object { -not (& $foreign $_) } | Select-Object -First 1
    Say "Ярлык «$Name» уже есть и открывает другую копию: $($other[0])" "The '$Name' shortcut already exists and opens another copy: $($other[0])" Yellow
    $a = Read-Answer (Tr "Enter - оставить его и создать рядом «$free». Буква R - заменить его" "Enter - keep it and create '$free' next to it. Letter R - replace it")
    if ($a.Trim() -match '^[rRкК]$') { return $Name }       # К — та же клавиша в русской раскладке
    return $free
}

# -> @{ Name; Ok }
function New-Links {
    try { Initialize-Link } catch { Write-Host "$_"; return [pscustomobject]@{ Name = $Name; Ok = $false } }
    $dirs = @(Get-LinkDirs)
    $n = Select-LinkName $dirs
    $ok = $dirs.Count -eq 2
    foreach ($d in $dirs) {
        $file = Join-Path $d "$n.lnk"
        try {
            Write-Link $file
            if ((Get-LinkOwner $file) -ne "ours") { throw "$file" }
            $old = Join-Path $d "Jarvis.lnk"            # прежнее имя программы; ярлык другой копии не трогаем
            if ((Get-LinkOwner $old) -eq "ours") { Remove-Item -LiteralPath $old -Force -ErrorAction SilentlyContinue }
        } catch { $ok = $false; Say "Ярлык не создан в $d ($_)" "No shortcut was created in $d ($_)" Yellow }
    }
    return [pscustomobject]@{ Name = $n; Ok = $ok }
}

# ---------- установка ----------
function Install-PearMind {
    $ErrorActionPreference = "Continue"
    $env:PYTHONIOENCODING = "utf-8"
    Set-Location -LiteralPath $Root
    Say "===== PearMind: установка  (made by PearStudio) =====" "===== PearMind: installation  (made by PearStudio) =====" Cyan
    if (@(Get-Running).Count) { Show-Problem "running"; return 1 }
    $notes = New-Object System.Collections.Generic.List[string]

    $py = Find-Py
    if (-not $py) {
        Say "Python 3.10+ не найден. Устанавливаю Python 3.12 через winget..." "Python 3.10+ was not found. Installing Python 3.12 with winget..." Yellow
        Install-Py
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
        $py = Find-Py
    }
    if (-not $py) {
        Say "Не удалось установить Python автоматически." "Python could not be installed automatically." Red
        Say "Скачайте Python 3.12 с https://www.python.org/downloads/ , при установке отметьте 'Add python.exe to PATH' и оставьте включённым 'tcl/tk and IDLE', затем запустите install.bat ещё раз." "Download Python 3.12 from https://www.python.org/downloads/ , tick 'Add python.exe to PATH', leave 'tcl/tk and IDLE' on, then run install.bat again."
        return 1
    }
    Say "Python $($py.Version): $($py.Exe)" "Python $($py.Version): $($py.Exe)" Green
    if ($py.Minor -gt 13) { Say "Всё основное будет работать. Распознавание речи без интернета для такой новой версии может ещё не выйти: для него нужен Python 3.12 или 3.13." "Everything essential will work. Offline speech recognition may not be available for a version this new yet: it needs Python 3.12 or 3.13." Yellow }

    try { Sync-Theme } catch { Write-Host "$_"; $notes.Add((Tr "не удалось сохранить копию файлов оформления" "theme files could not be backed up")) }

    Say "Готовлю окружение..." "Preparing the environment..." Cyan
    $why = Set-Venv $py
    if ($why) { Show-Problem $why; return 1 }
    $vpy = Join-Path $Root ".venv\Scripts\python.exe"

    Say "Ставлю пакеты (1-3 минуты)..." "Installing packages (1-3 minutes)..." Cyan
    $pip = @("-m", "pip", "--disable-pip-version-check", "install", "--progress-bar", "off", "--upgrade")
    if ((Invoke-Logged $vpy ($pip + "pip")).Code -ne 0) { $notes.Add((Tr "pip не обновился" "pip was not updated")) }
    $r = Invoke-Logged $vpy ($pip + @("-r", (Join-Path $Root "requirements.txt")))
    if ($r.Code -ne 0) {
        $kind = if (@(Get-Running).Count) { "running" } else { Get-Problem $r.Text }
        Show-Problem $kind; Restore-Venv; return 1
    }
    # Своё окно программы. Не установится - PearMind откроется в окне Microsoft Edge, всё остальное работает так же.
    if ((Invoke-Logged $vpy ($pip + "pywebview>=5.3")).Code -ne 0) { $notes.Add((Tr "пакет pywebview не установился, PearMind откроется в окне Microsoft Edge" "pywebview was not installed, PearMind will open in a Microsoft Edge window")) }

    Say "Проверяю..." "Checking..." Cyan
    # --check всегда завершается с кодом 0, поэтому обязательные пакеты проверяем сами
    $r = Invoke-Logged $vpy @("-c", "import requests, numpy, sounddevice, edge_tts, mss, PIL, cryptography, tkinter, jarvis")
    if ($r.Code -ne 0) { Show-Problem "other"; Restore-Venv; return 1 }
    [void](Invoke-Logged $vpy @("-m", "jarvis", "--check"))
    $old = Join-Path $Root ".venv.old"
    if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force -ErrorAction SilentlyContinue }

    # PearMind-Setup.exe /portable просит обойтись без ярлыков
    $quiet = $env:PEARMIND_NO_LINKS -eq "1"
    if ($quiet) { $links = [pscustomobject]@{ Name = ""; Ok = $true } } else {
        Say "Создаю ярлыки..." "Creating shortcuts..." Cyan
        $links = New-Links
    }
    if (-not $links.Ok) { $notes.Add((Tr "ярлыки созданы не все, запускайте run.bat" "not all shortcuts were created, use run.bat")) }

    Write-Host ""
    if ($notes.Count) {
        Say "PearMind установлен, но не всё получилось:" "PearMind is installed, but not everything worked:" Yellow
        foreach ($n in $notes) { Write-Host "  - $n" -ForegroundColor Yellow }
        Say "Запуск: run.bat." "To start it: run.bat."
    } elseif ($quiet) {
        Say "Готово! Запуск: run.bat." "Done. To start: run.bat." Green
    } else {
        Say "Готово! Запуск: ярлык «$($links.Name)» на рабочем столе (или run.bat)." "Done. To start: the '$($links.Name)' shortcut on the desktop (or run.bat)." Green
    }
    Say "Ключи добавьте на странице «Ключи»: «Добавить ключ» или «Вставить списком»." "Add keys on the Keys page, one at a time or as a list."
    return 0
}

# При подключении точкой (tests/test_install.py) доступны функции, установка не начинается
if ($MyInvocation.InvocationName -ne ".") {
    $was = [Console]::OutputEncoding
    try { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false } catch { }
    try { $code = Install-PearMind } finally { try { [Console]::OutputEncoding = $was } catch { } }
    exit $code
}
