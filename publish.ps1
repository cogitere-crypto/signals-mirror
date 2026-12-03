# 每日发布：生成脱敏镜像 -> 提交 -> 推送 GitHub
$ErrorActionPreference = "Stop"
$py = "C:\Users\sharp\AppData\Local\Programs\Python\Python314\python.exe"
$root = "D:\豆包研究\信源工程"
$mirror = "$root\公开镜像"
& $py "$root\mirror_public.py" | Out-Null
Set-Location $mirror
git add -A
$msg = "mirror: " + (Get-Date -Format "yyyy-MM-dd HH:mm")
git commit -m $msg --quiet
if ($LASTEXITCODE -eq 0) { git push origin main }
Write-Output "published: $msg"
