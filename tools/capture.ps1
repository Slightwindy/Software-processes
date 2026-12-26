# Capture "Dorm Lab" mobile UI screenshots with headless Chrome.
# The page renders at 390 CSS px wide and is scaled 2x, giving 780 px wide PNGs.
# Usage: powershell -NoProfile -File tools\capture.ps1 [-Only ui-home,ui-market]
param(
  [string]$Only = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$outDir = Join-Path $root "docs\figs"
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$python = Join-Path $env:USERPROFILE ".dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$crop = Join-Path $root "tools\crop_png.py"
$base = "http://127.0.0.1:5178/?capture=1"
$profileRoot = Join-Path $root "_probe\chrome"

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# window size = css * 2 + browser chrome offset (22 x 98 measured on this machine)
$DX = 22
$DY = 98
$CSSW = 390
$SCALE = 3

$shots = @(
  @{ name = "ui-home";      url = "$base#/home";                 h = 844 },
  @{ name = "ui-home-full"; url = "$base&h=1330#/home";          h = 1330 },
  @{ name = "ui-market";    url = "$base#/market";               h = 844 },
  @{ name = "ui-market-2";  url = "$base&scroll=520#/market";    h = 844 },
  @{ name = "ui-scene";     url = "$base#/scene/scene-home";     h = 844 },
  @{ name = "ui-scene-2";   url = "$base&scroll=430#/scene/scene-home"; h = 844 },
  @{ name = "ui-editor";    url = "$base#/edit";                 h = 844 },
  @{ name = "ui-editor-2";  url = "$base&scroll=380#/edit";      h = 844 },
  @{ name = "ui-vote";      url = "$base#/vote";                 h = 844 },
  @{ name = "ui-group";     url = "$base#/group";                h = 844 },
  @{ name = "ui-product";   url = "$base#/product/p-lamp";       h = 844 },
  @{ name = "ui-product-2"; url = "$base&scroll=400#/product/p-lamp"; h = 844 },
  @{ name = "ui-me";        url = "$base#/me";                   h = 844 },
  @{ name = "ui-devices";   url = "$base#/devices";              h = 844 }
)

if ($Only) {
  $wanted = $Only.Split(",")
  $shots = $shots | Where-Object { $wanted -contains $_.name }
}

foreach ($shot in $shots) {
  # 每张截图前重置演示数据，保证“已运行 23 分钟”等相对时间在图与图之间一致
  try {
    Invoke-RestMethod -Uri "http://127.0.0.1:5178/api/reset" -Method Post -ContentType "application/json" -Body "{}" -TimeoutSec 5 | Out-Null
  } catch { Write-Output "reset failed: $($_.Exception.Message)" }
  $out = Join-Path $outDir ($shot.name + ".png")
  if (Test-Path $out) { Remove-Item $out -Force }
  $prof = Join-Path $profileRoot $shot.name
  New-Item -ItemType Directory -Force -Path $prof | Out-Null
  $winW = $CSSW * $SCALE + $DX
  $winH = $shot.h * $SCALE + $DY
  $arguments = @(
    "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-breakpad",
    "--disable-crash-reporter", "--hide-scrollbars", "--no-first-run",
    "--user-data-dir=$prof",
    "--virtual-time-budget=4000", "--window-size=$winW,$winH",
    "--screenshot=$out", $shot.url
  )
  $p = Start-Process -FilePath $chrome -ArgumentList $arguments -PassThru -WindowStyle Hidden -Wait
  if (Test-Path $out) {
    & $python $crop $out ($CSSW * $SCALE) ($shot.h * $SCALE) | Out-Null
    $size = (Get-Item $out).Length
    Write-Output ("{0,-14} {1,8} bytes   exit={2}" -f $shot.name, $size, $p.ExitCode)
  } else {
    Write-Output ("{0,-14} FAILED    exit={1}" -f $shot.name, $p.ExitCode)
  }
}
