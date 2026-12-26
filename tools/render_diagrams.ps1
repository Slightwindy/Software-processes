# Render diagram HTML pages into PNGs with headless Chrome, then crop.
param([string]$Only = "")

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$src = Join-Path $root "docs\figs_src"
$out = Join-Path $root "docs\figs"
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$python = Join-Path $env:USERPROFILE ".dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$crop = Join-Path $root "tools\crop_png.py"
$DX = 22
$DY = 98

New-Item -ItemType Directory -Force -Path $out | Out-Null
$manifest = Get-Content (Join-Path $src "manifest.json") -Raw | ConvertFrom-Json
if ($Only) {
  $wanted = $Only.Split(",")
  $manifest = $manifest | Where-Object { $wanted -contains $_[0] }
}

foreach ($item in $manifest) {
  $name = $item[0]; $w = [int]$item[1]; $h = [int]$item[2]
  $png = Join-Path $out ($name + ".png")
  $prof = Join-Path $root ("_probe\dchrome\" + $name)
  New-Item -ItemType Directory -Force -Path $prof | Out-Null
  if (Test-Path $png) { Remove-Item $png -Force }
  $args = @(
    "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-breakpad",
    "--disable-crash-reporter", "--hide-scrollbars", "--no-first-run",
    "--user-data-dir=$prof", "--virtual-time-budget=2500",
    "--window-size=$($w + $DX),$($h + $DY)", "--screenshot=$png",
    ("file:///" + (Join-Path $src ($name + ".html")).Replace("\", "/"))
  )
  $p = Start-Process -FilePath $chrome -ArgumentList $args -PassThru -WindowStyle Hidden -Wait
  if (Test-Path $png) {
    & $python $crop $png $w $h | Out-Null
    Write-Output ("{0,-22} {1,8} bytes" -f $name, (Get-Item $png).Length)
  } else {
    Write-Output ("{0,-22} FAILED exit={1}" -f $name, $p.ExitCode)
  }
}
