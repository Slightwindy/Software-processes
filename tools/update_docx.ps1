# Update TOC / fields and export PDF with WPS (KWPS COM).
# Usage: powershell -NoProfile -File tools\update_docx.ps1 [-Doc path] [-Pdf path]
param(
  [string]$Doc = "",
  [string]$Pdf = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not $Doc) {
  # 取根目录下最新生成的报告（排除课程模板）
  $cand = Get-ChildItem -Path $root -Filter "*.docx" |
          Where-Object { $_.Name -notmatch '^\d' } |
          Sort-Object LastWriteTime -Descending |
          Select-Object -First 1
  if (-not $cand) { throw "report docx not found" }
  $Doc = $cand.FullName
}
if (-not $Pdf) {
  $probe = Join-Path $root "_probe"
  New-Item -ItemType Directory -Force -Path $probe | Out-Null
  $Pdf = Join-Path $probe "report.pdf"
}

$app = $null
try {
  $app = New-Object -ComObject KWPS.Application
  $app.Visible = $false
  $app.DisplayAlerts = 0
  $d = $app.Documents.Open($Doc)
  Start-Sleep -Milliseconds 800

  $d.Fields.Update() | Out-Null
  if ($d.TablesOfContents.Count -gt 0) {
    $d.TablesOfContents.Item(1).Update() | Out-Null
    # 按模版说明设置目录各级字体：一级黑体四号、二级黑体五号、三级宋体五号
    $tocPara = $d.TablesOfContents.Item(1).Range.Paragraphs
    foreach ($p in $tocPara) {
      $sn = $p.Style.NameLocal
      if ($sn -like "*1") {
        $p.Range.Font.NameFarEast = "黑体"
        $p.Range.Font.Name = "黑体"
        $p.Range.Font.Size = 14
      } elseif ($sn -like "*2") {
        $p.Range.Font.NameFarEast = "黑体"
        $p.Range.Font.Name = "黑体"
        $p.Range.Font.Size = 10.5
      } elseif ($sn -like "*3") {
        $p.Range.Font.NameFarEast = "宋体"
        $p.Range.Font.Name = "Times New Roman"
        $p.Range.Font.Size = 10.5
      }
      $p.Range.Font.Bold = $false
      $p.Format.SpaceBefore = 0
      $p.Format.SpaceAfter = 0
    }
  }
  $d.Repaginate()
  $pages = $d.ComputeStatistics(2)
  $tocPages = 0
  if ($d.TablesOfContents.Count -gt 0) {
    $tocStart = $d.TablesOfContents.Item(1).Range.Information(1)
    $tocEnd = $d.TablesOfContents.Item(1).Range.End
    $r = $d.Range($tocEnd, $tocEnd)
    $tocPages = $r.Information(1) - $tocStart + 1
  }
  Write-Output ("pages={0} tocStartPage={1} tocPages={2}" -f $pages, $(if ($d.TablesOfContents.Count -gt 0) { $d.TablesOfContents.Item(1).Range.Information(1) } else { 0 }), $tocPages)
  $d.Save()
  $d.ExportAsFixedFormat($Pdf, 17) | Out-Null
  $d.Close(0)
  Write-Output "OK"
} catch {
  Write-Output ("ERR: " + $_.Exception.Message)
} finally {
  if ($app) { try { $app.Quit() } catch {} }
}
