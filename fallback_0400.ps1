# 凌晨 04:00 兜底：检查昨夜 22:30 是否真的发布成功，没成功就补发一次
# 判断依据是线上 index.json 的 latest_batch（不看本地心跳，避免"本地以为成功但线上没更新"）
# 用法：pwsh -File fallback_0400.ps1
$ErrorActionPreference = "Stop"

$root = "D:\豆包研究\信源工程"
$log  = "$root\logs\mirror_publish.log"
$site = "https://cogitere-crypto.github.io/signals-mirror"

function Log($m) {
  $line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') [0400兜底] $m"
  Add-Content -LiteralPath $log -Value $line -Encoding utf8
  Write-Output $line
}

$yDate  = (Get-Date).AddDays(-1)
$yTag   = $yDate.ToString("yyyyMMdd")
$yDay   = $yDate.ToString("yyyy-MM-dd")
$expect = "${yTag}_2030"
$srcDir = "$root\推送存档\$yDay"

# 1) 读线上水位
$idx = $null
for ($i = 1; $i -le 3; $i++) {
  try { $idx = Invoke-RestMethod -Uri "$site/index.json" -TimeoutSec 25; break }
  catch { Start-Sleep -Seconds 20 }
}
if (-not $idx) {
  Log "线上 index.json 连不上，无法判断，跳过补发（不盲目重推）"
  exit 0
}
$latest = [string]$idx.latest_batch
Log "线上 latest_batch=$latest count_items=$($idx.count_items) updated_at=$($idx.updated_at)；期望含 $expect"

if ($latest -eq $expect) { Log "昨夜晚批已在线上，无需补发"; exit 0 }
if ($latest -gt $expect)  { Log "线上已含更新的批次 $latest，无需补发"; exit 0 }

# 2) 线上确实缺，先确认源数据在
if (-not (Test-Path -LiteralPath $srcDir)) {
  Log "缺源目录 $srcDir（20:30 晚批可能整批未跑），无可补发内容，仅记录"
  exit 0
}
$cards = @(Get-ChildItem -LiteralPath $srcDir -Filter *_2030.html -File -ErrorAction SilentlyContinue)
if ($cards.Count -eq 0) {
  Log "源目录 $srcDir 无卡片，无可补发内容，仅记录"
  exit 0
}
Log "源目录有 $($cards.Count) 张卡，开始补发"

# 3) 补发（失败隔 5 分钟重试一次）
$done = $false
for ($try = 1; $try -le 2; $try++) {
  try {
    & "$PSScriptRoot\publish.ps1" | ForEach-Object { Log "  publish: $_" }
    $done = $true
    break
  } catch {
    Log "第 $try 次补发失败：$($_.Exception.Message)"
    if ($try -lt 2) { Start-Sleep -Seconds 300 }
  }
}

# 4) 复核线上是否真的更新
if ($done) {
  try {
    $idx2 = Invoke-RestMethod -Uri "$site/index.json" -TimeoutSec 25
    if ([string]$idx2.latest_batch -eq $expect) {
      Log "补发成功，线上已含 $expect"
    } else {
      Log "补发脚本报成功但线上 latest_batch=$($idx2.latest_batch)，需人工核对"
    }
  } catch { Log "补发后复核失败（站点暂时不可达），以 Git 提交为准人工核对" }
} else {
  Log "两次补发均失败，保持现状，等待人工处理"
}
