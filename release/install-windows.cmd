<# : batch part - runs the PowerShell part below
@echo off
setlocal
set "PS_SCRIPT=%~f0"
set "SCRIPT_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-Expression ([IO.File]::ReadAllText($env:PS_SCRIPT, [Text.Encoding]::UTF8))"
echo.
pause
exit /b
#>

# install-windows.cmd - release 폴더의 가장 최근 날짜 폴더(yyMMddE)에서 Pretender 폰트를 설치한다.
# 현재 사용자용 설치(관리자 권한 필요 없음): %LOCALAPPDATA%\Microsoft\Windows\Fonts
# PRETENDER_DRYRUN=1 이면 설치하지 않고 할 일만 보여준다.

$ErrorActionPreference = 'Stop'
function Get-Leaf([string]$path) { ($path -split '[\/]')[-1] }
$dryRun = [bool]$env:PRETENDER_DRYRUN

$sets = [ordered]@{
    '1' = @{ Label = 'Pretender + Pretender TF (줄간격 1.193)';     Stems = @('Pretender', 'PretenderTF');     Pattern = '^Pretender( TF)?( \d+)? (Regular|Bold)\.ttf$' }
    '2' = @{ Label = 'PretenderSL + PretenderSL TF (줄간격 1.080)'; Stems = @('PretenderSL', 'PretenderSLTF'); Pattern = '^PretenderSL( TF)?( \d+)? (Regular|Bold)\.ttf$' }
}

$root = $env:SCRIPT_DIR
$latest = Get-ChildItem -LiteralPath $root -Directory |
    Where-Object { $_.Name -match '^\d{6}\D$' } |
    Sort-Object { $_.Name.Substring(0, 6) } |
    Select-Object -Last 1
if (-not $latest) { Write-Host "release 폴더에 yyMMddE 형식의 날짜 폴더가 없습니다: $root" -ForegroundColor Red; return }

Write-Host "Pretender 폰트 설치 - $($latest.Name)"
Write-Host ''
foreach ($k in $sets.Keys) { Write-Host "  $k) $($sets[$k].Label)" }
Write-Host ''
$answer = Read-Host '설치할 번호 (1, 2 또는 12, Enter = 취소)'
$picked = @($sets.Keys | Where-Object { $answer -match $_ })
if (-not $picked) { Write-Host '취소했습니다.'; return }

Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class PretenderFontApi {
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)] public static extern int AddFontResource(string file);
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)] public static extern bool RemoveFontResource(string file);
    [DllImport("user32.dll")] public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint msg, IntPtr wParam, IntPtr lParam, uint flags, uint timeout, out IntPtr result);
}
'@

$fontDir = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
$regKey = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
$machineKey = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'
$work = Join-Path ([IO.Path]::GetTempPath()) ("pretender-" + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
if (-not $dryRun) {
    New-Item -ItemType Directory -Force -Path $fontDir | Out-Null
    if (-not (Test-Path $regKey)) { New-Item -Path $regKey -Force | Out-Null }
}

$installed = 0
try {
    foreach ($k in $picked) {
        $set = $sets[$k]
        Write-Host ''
        Write-Host "== $($set.Label)"

        # 모든 사용자용(C:\Windows\Fonts)으로 설치된 이전 버전은 이 스크립트로 지울 수 없다
        $machine = (Get-ItemProperty -Path $machineKey).PSObject.Properties |
            Where-Object { $_.Value -is [string] -and (Get-Leaf $_.Value) -match $set.Pattern }
        if ($machine) {
            Write-Host "  모든 사용자용으로 설치된 이전 버전이 있습니다 ($(@($machine).Count)개)." -ForegroundColor Yellow
            Write-Host '  설정 > 개인 설정 > 글꼴에서 제거한 뒤 다시 실행하면 새 버전이 확실히 적용됩니다.' -ForegroundColor Yellow
        }

        # 이전에 설치한 이 패밀리 파일을 정리 (이름이 바뀐 파일이 남지 않도록)
        $userProps = if (Test-Path $regKey) { (Get-ItemProperty -Path $regKey).PSObject.Properties } else { @() }
        foreach ($p in $userProps) {
            if ($p.Value -is [string] -and (Get-Leaf $p.Value) -match $set.Pattern) {
                if ($dryRun) { Write-Host "  [dry-run] 이전 등록 제거: $($p.Name)"; continue }
                [void][PretenderFontApi]::RemoveFontResource($p.Value)
                Remove-ItemProperty -Path $regKey -Name $p.Name
                if (Test-Path -LiteralPath $p.Value) { Remove-Item -LiteralPath $p.Value -Force -ErrorAction SilentlyContinue }
            }
        }

        foreach ($stem in $set.Stems) {
            $zip = Get-ChildItem -LiteralPath $latest.FullName -File |
                Where-Object { $_.Name -match ('^' + [regex]::Escape($stem) + '-\d{4}\.\d{2}\.\d{2}\.zip$') } |
                Select-Object -First 1
            if (-not $zip) { Write-Host "  $stem zip이 없습니다." -ForegroundColor Red; continue }
            $dest = Join-Path $work $stem
            Expand-Archive -LiteralPath $zip.FullName -DestinationPath $dest -Force
            foreach ($ttf in Get-ChildItem -LiteralPath $dest -Recurse -Filter '*.ttf') {
                $target = Join-Path $fontDir $ttf.Name
                $valueName = "$($ttf.BaseName) (TrueType)"
                if ($dryRun) { Write-Host "  [dry-run] 설치: $($ttf.Name)"; $installed++; continue }
                try {
                    Copy-Item -LiteralPath $ttf.FullName -Destination $target -Force
                } catch {
                    Write-Host "  $($ttf.Name): 파일이 사용 중이라 바꾸지 못했습니다. 로그아웃 후 다시 실행하세요." -ForegroundColor Red
                    continue
                }
                Set-ItemProperty -Path $regKey -Name $valueName -Value $target
                [void][PretenderFontApi]::AddFontResource($target)
                Write-Host "  설치: $($ttf.Name)"
                $installed++
            }
        }
    }
} finally {
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}

if (-not $dryRun) {
    $r = [IntPtr]::Zero
    [void][PretenderFontApi]::SendMessageTimeout([IntPtr]0xffff, 0x001D, [IntPtr]::Zero, [IntPtr]::Zero, 2, 1000, [ref]$r)
}
Write-Host ''
Write-Host "완료: 폰트 $installed 개 ($($latest.Name)). 실행 중인 앱은 다시 시작해야 새 폰트가 보일 수 있습니다." -ForegroundColor Green
