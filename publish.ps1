# 每日发布：生成脱敏镜像 -> 提交 -> 推送 GitHub -> 校验线上可读
# 用法：pwsh -File publish.ps1            # 全量重建并推送
#       pwsh -File publish.ps1 -NoBuild   # 只提交已有文件（不重跑生成器）
param([switch]$NoBuild)
$ErrorActionPreference = "Stop"

$py      = "C:\Users\sharp\AppData\Local\Programs\Python\Python314\python.exe"
$root    = "D:\豆包研究\信源工程"
$mirror  = "$root\公开镜像"
$keyPath = "C:/Users/sharp/.ssh/signals_mirror_ed25519"
$site    = "https://cogitere-crypto.github.io/signals-mirror"

# 1) 生成脱敏镜像（生成器自带宽口径残留扫描）
if (-not $NoBuild) {
  & $py "$root\mirror_public.py" | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "mirror_public.py 失败，终止发布" }
}

# 2) 推送（部署密钥写权限，明文路径，避免 GIT_SSH_COMMAND 被 shell 吞反斜杠）
$env:GIT_SSH_COMMAND = "ssh -i $keyPath -o IdentitiesOnly=yes -o BatchMode=yes"
git -C $mirror add -A
$changed = (git -C $mirror status --porcelain).Trim()
$msg = "mirror: " + (Get-Date -Format "yyyy-MM-dd HH:mm")
if ($changed.Length -gt 0) {
  git -C $mirror commit -m $msg --quiet
  if ($LASTEXITCODE -ne 0) { throw "git commit 失败" }
} else {
  Write-Output "no local change; skip commit"
}

git -C $mirror push origin main
if ($LASTEXITCODE -ne 0) { throw "git push 失败" }

# 3) 线上校验（Pages 重建通常 30-90 秒）
$deadline = (Get-Date).AddMinutes(3)
$ok = $false
while ((Get-Date) -lt $deadline) {
  try {
    $r = Invoke-WebRequest -Uri "$site/index.json" -TimeoutSec 20 -UseBasicParsing
    if ($r.StatusCode -eq 200) { $ok = $true; break }
  } catch { Start-Sleep -Seconds 10 }
}
if (-not $ok) { throw "Pages 校验失败：$site/index.json 未返回 200" }

Write-Output "published $msg"

# 4) 心跳落盘（供凌晨 04:00 兜底判断上一批是否真的上线）
$hb = [ordered]@{
  published_at = (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
  commit       = (git -C $mirror rev-parse --short HEAD)
}
try {
  $idx = Invoke-RestMethod -Uri "$site/index.json" -TimeoutSec 20
  $hb.latest_batch     = $idx.latest_batch
  $hb.index_updated_at = $idx.updated_at
  $hb.count_items      = $idx.count_items
} catch {
  $hb.index_error = $_.Exception.Message
}
$hb | ConvertTo-Json | Set-Content -LiteralPath "$root\logs\mirror_heartbeat.json" -Encoding utf8

Write-Output "index:  $site/index.json"
Write-Output "latest: $site/latest.md"
