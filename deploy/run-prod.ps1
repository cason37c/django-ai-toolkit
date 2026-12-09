# 生产模式启动（不需要 Docker / nginx）
#
#   powershell -ExecutionPolicy Bypass -File deploy\run-prod.ps1
#
# 静态文件由 whitenoise 直接发，AI 对话的 SSE 由 uvicorn 支撑。

param(
    [string]$HostName = "0.0.0.0",
    [int]$Port = 8012
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

$env:DJANGO_DEBUG = "0"
if (-not $env:DJANGO_ALLOWED_HOSTS) { $env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost" }
if (-not $env:DJANGO_DB_PATH) { $env:DJANGO_DB_PATH = (Join-Path $root "db.sqlite3") }

Write-Host "迁移数据库…" -ForegroundColor Cyan
& $python manage.py migrate --noinput

Write-Host "收集静态文件…" -ForegroundColor Cyan
& $python manage.py collectstatic --noinput

Write-Host "启动 uvicorn: http://$HostName`:$Port" -ForegroundColor Green
& $python -m uvicorn config.asgi:application --host $HostName --port $Port
