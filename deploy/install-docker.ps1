<#
重启后运行这个脚本，自动装好 WSL2 + Docker Desktop。

    powershell -ExecutionPolicy Bypass -File deploy\install-docker.ps1

需要管理员权限。整个流程大约 10~20 分钟（取决于下载速度）。
#>

$ErrorActionPreference = "Stop"

function Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }
function Ok($text) { Write-Host "    OK  $text" -ForegroundColor Green }

Step "检查管理员权限"
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)
if (-not $isAdmin) { throw "请用管理员权限运行" }

Step "检查 WSL 组件状态"
foreach ($feature in "Microsoft-Windows-Subsystem-Linux", "VirtualMachinePlatform") {
    $state = (Get-WindowsOptionalFeature -Online -FeatureName $feature).State
    Write-Host "    $feature = $state"
    if ($state -ne "Enabled") {
        throw "$feature 未启用。请先以管理员运行并重启：`n    Enable-WindowsOptionalFeature -Online -FeatureName $feature -All -NoRestart"
    }
}

Step "安装 / 更新 WSL2 内核"
wsl --update --web-download
if ($LASTEXITCODE -ne 0) { Write-Host "    wsl --update 返回 $LASTEXITCODE，继续尝试" -ForegroundColor Yellow }
wsl --set-default-version 2
Ok "WSL2 默认版本已设为 2"

Step "下载 Docker Desktop 安装器"
$installer = Join-Path $env:TEMP "DockerDesktopInstaller.exe"
if (Test-Path $installer) {
    Ok "已存在，跳过下载"
} else {
    $url = "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe"
    Invoke-WebRequest -Uri $url -OutFile $installer -UseBasicParsing
    Ok "已下载到 $installer"
}

Step "静默安装（WSL2 后端）"
$installArgs = @("install", "--quiet", "--accept-license", "--backend=wsl-2")
$proc = Start-Process -FilePath $installer -ArgumentList $installArgs -Wait -PassThru
if ($proc.ExitCode -ne 0) { throw "安装失败，退出码 $($proc.ExitCode)" }
Ok "安装完成"

Step "启动 Docker Desktop"
$desktop = "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
if (Test-Path $desktop) {
    Start-Process $desktop
} else {
    Write-Host "    未找到 $desktop，请手动启动 Docker Desktop" -ForegroundColor Yellow
}

Step "等待 Docker 守护进程就绪（最多 5 分钟）"
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 5
    docker info *> $null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Write-Host "    等待中… ($(($i + 1) * 5)s)"
}
if (-not $ready) { throw "Docker 守护进程没起来，请打开 Docker Desktop 看提示" }
Ok "Docker 已就绪"

Step "版本信息"
docker version
docker compose version

Write-Host "`n全部完成。接下来在项目根目录执行：" -ForegroundColor Cyan
Write-Host "    copy .env.example .env      # 填 AI_LLM_API_KEY"
Write-Host "    docker compose up -d --build"
Write-Host "    start http://localhost:8080/app/"
