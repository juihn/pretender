<# : batch part - runs the PowerShell part below
@echo off
setlocal
set "PS_SCRIPT=%~f0"
set "SCRIPT_DIR=%~dp0"
set "TARGET_DIR=%~1"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-Expression ([IO.File]::ReadAllText($env:PS_SCRIPT, [Text.Encoding]::UTF8))"
echo.
pause
exit /b
#>

# copy-to-onedrive-w-src.cmd - release 폴더의 설치 스크립트 2개와 가장 최근 날짜 폴더를
# %OneDriveConsumer%\w\src\# font\Pretender (from Pretendard)\ 에 복사한다.
# 첫 번째 인수로 다른 대상 폴더를 줄 수 있다.

$ErrorActionPreference = 'Stop'
$release = Join-Path $env:SCRIPT_DIR 'release'

$target = $env:TARGET_DIR
if (-not $target) {
    if (-not $env:OneDriveConsumer) { Write-Host 'OneDriveConsumer 환경 변수가 없습니다.' -ForegroundColor Red; return }
    $target = Join-Path $env:OneDriveConsumer 'w\src\# font\Pretender (from Pretendard)'
}
if (-not (Test-Path -LiteralPath $target)) { Write-Host "대상 폴더가 없습니다: $target" -ForegroundColor Red; return }

$latest = Get-ChildItem -LiteralPath $release -Directory |
    Where-Object { $_.Name -match '^\d{6}\D$' } |
    Sort-Object { $_.Name.Substring(0, 6) } |
    Select-Object -Last 1
if (-not $latest) { Write-Host "release 폴더에 yyMMddE 형식의 날짜 폴더가 없습니다: $release" -ForegroundColor Red; return }

Write-Host "대상: $target"
foreach ($name in 'install-windows.cmd', 'install-macos.command') {
    Copy-Item -LiteralPath (Join-Path $release $name) -Destination $target -Force
    Write-Host "  복사: $name"
}
Copy-Item -LiteralPath $latest.FullName -Destination $target -Recurse -Force
$files = @(Get-ChildItem -LiteralPath (Join-Path $target $latest.Name) -File)
$mb = [math]::Round(($files | Measure-Object Length -Sum).Sum / 1MB, 1)
Write-Host "  복사: $($latest.Name)\ (파일 $($files.Count)개, $mb MB)"
Write-Host ''
Write-Host '완료' -ForegroundColor Green
