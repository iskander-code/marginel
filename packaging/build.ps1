# Собирает dist\Marginel-Setup-<версия>.exe. Нужны Python, зависимости проекта и Inno Setup 6.
# powershell -ExecutionPolicy Bypass -File packaging\build.ps1 [-Python путь\python.exe]
param([string]$Python = "python")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)

# Вне проекта: в глубокой папке пути длиннее 260 знаков, и сборка обрывается.
$work = Join-Path ([IO.Path]::GetTempPath()) "marginel-build"
& $Python -m PyInstaller packaging\marginel.spec --noconfirm --workpath "$work\work" --distpath "$work\app"
if ($LASTEXITCODE) { throw "PyInstaller failed" }

$version = (Select-String -Path core\version.py -Pattern 'APP_VERSION = "(.+?)"').Matches[0].Groups[1].Value
$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 not found: https://jrsoftware.org/isdl.php" }
& $iscc /Qp "/DAppVersion=$version" "/DAppDir=$work\app\Marginel" packaging\installer.iss
if ($LASTEXITCODE) { throw "Inno Setup failed" }
