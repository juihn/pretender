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

# install-windows.cmd - installs Pretender fonts from the latest dated folder (yyMMddE) next to this script.
# Installs for the current user only (no admin rights needed): %LOCALAPPDATA%\Microsoft\Windows\Fonts
# With PRETENDER_DRYRUN=1 it only shows what it would do.

$ErrorActionPreference = 'Stop'
function Get-Leaf([string]$path) { ($path -split '[\/]')[-1] }
$dryRun = [bool]$env:PRETENDER_DRYRUN

$sets = [ordered]@{
    '1' = @{ Label = 'Pretender + Pretender TF (line height 1.193)';     Stems = @('Pretender', 'PretenderTF');     Pattern = '^Pretender( TF)?( \d+)? (Regular|Bold)\.ttf$' }
    '2' = @{ Label = 'PretenderSL + PretenderSL TF (line height 1.080)'; Stems = @('PretenderSL', 'PretenderSLTF'); Pattern = '^PretenderSL( TF)?( \d+)? (Regular|Bold)\.ttf$' }
}

$root = $env:SCRIPT_DIR
$latest = Get-ChildItem -LiteralPath $root -Directory |
    Where-Object { $_.Name -match '^\d{6}\D$' } |
    Sort-Object { $_.Name.Substring(0, 6) } |
    Select-Object -Last 1
if (-not $latest) { Write-Host "No dated folder (yyMMddE) found in: $root" -ForegroundColor Red; return }

Write-Host "Pretender font installer - $($latest.Name)"
Write-Host ''
foreach ($k in $sets.Keys) { Write-Host "  $k) $($sets[$k].Label)" }
Write-Host ''
$answer = Read-Host 'Choose 1, 2 or 12 (Enter = cancel)'
$picked = @($sets.Keys | Where-Object { $answer -match $_ })
if (-not $picked) { Write-Host 'Cancelled.'; return }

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

        # Older versions installed for all users (C:\Windows\Fonts) cannot be removed without admin rights
        $machine = (Get-ItemProperty -Path $machineKey).PSObject.Properties |
            Where-Object { $_.Value -is [string] -and (Get-Leaf $_.Value) -match $set.Pattern }
        if ($machine) {
            Write-Host "  Found $(@($machine).Count) older font(s) installed for all users." -ForegroundColor Yellow
            Write-Host '  Remove them in Settings > Personalization > Fonts, then run this again to be sure the new version is used.' -ForegroundColor Yellow
        }

        # Remove this set's previously installed files (so no renamed leftovers remain)
        $userProps = if (Test-Path $regKey) { (Get-ItemProperty -Path $regKey).PSObject.Properties } else { @() }
        foreach ($p in $userProps) {
            if ($p.Value -is [string] -and (Get-Leaf $p.Value) -match $set.Pattern) {
                if ($dryRun) { Write-Host "  [dry-run] Remove old entry: $($p.Name)"; continue }
                [void][PretenderFontApi]::RemoveFontResource($p.Value)
                Remove-ItemProperty -Path $regKey -Name $p.Name
                if (Test-Path -LiteralPath $p.Value) { Remove-Item -LiteralPath $p.Value -Force -ErrorAction SilentlyContinue }
            }
        }

        foreach ($stem in $set.Stems) {
            $zip = Get-ChildItem -LiteralPath $latest.FullName -File |
                Where-Object { $_.Name -match ('^' + [regex]::Escape($stem) + '-\d{4}\.\d{2}\.\d{2}\.zip$') } |
                Select-Object -First 1
            if (-not $zip) { Write-Host "  $stem zip not found." -ForegroundColor Red; continue }
            $dest = Join-Path $work $stem
            Expand-Archive -LiteralPath $zip.FullName -DestinationPath $dest -Force
            foreach ($ttf in Get-ChildItem -LiteralPath $dest -Recurse -Filter '*.ttf') {
                $target = Join-Path $fontDir $ttf.Name
                $valueName = "$($ttf.BaseName) (TrueType)"
                if ($dryRun) { Write-Host "  [dry-run] Install: $($ttf.Name)"; $installed++; continue }
                try {
                    Copy-Item -LiteralPath $ttf.FullName -Destination $target -Force
                } catch {
                    Write-Host "  $($ttf.Name): file is in use and could not be replaced. Sign out and run this again." -ForegroundColor Red
                    continue
                }
                Set-ItemProperty -Path $regKey -Name $valueName -Value $target
                [void][PretenderFontApi]::AddFontResource($target)
                Write-Host "  Installed: $($ttf.Name)"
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
Write-Host "Done: $installed font(s) ($($latest.Name)). Restart running apps to see the new fonts." -ForegroundColor Green
