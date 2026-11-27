# Build the Windows release: exe folder, portable zip and installer.
# Usage (from the project root):  .\tools\build.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$py = ".\.venv\Scripts\python.exe"
$version = (& $py -c "import sys; sys.path.insert(0, 'src'); import zenpaint; print(zenpaint.__version__)").Trim()
Write-Host "== Sayilarla Boyama $version =="

Write-Host "-- icon"
& $py tools\make_icon.py
Write-Host "-- pictures (prebuilt cache)"
& $py tools\prebuild_cache.py build\cache
if ($LASTEXITCODE -ne 0) { throw "cache build failed" }

Write-Host "-- PyInstaller"
& $py -m PyInstaller --noconfirm --clean --distpath dist --workpath build\pyinstaller packaging\SayilarlaBoyama.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

Write-Host "-- portable zip"
$zip = "dist\SayilarlaBoyama-$version-portable.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path dist\SayilarlaBoyama -DestinationPath $zip

Write-Host "-- installer"
$iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    & $iscc /Q "/DAppVersion=$version" packaging\installer.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }
} else {
    Write-Warning "Inno Setup not found; skipping the installer (portable zip is ready)."
}
Get-ChildItem dist -File | Select-Object Name, @{n = 'MB'; e = { [math]::Round($_.Length / 1MB, 1) } }
