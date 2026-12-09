<#
重启后由计划任务自动执行：装 WSL2 内核 + Docker Desktop，并写日志。

日志：deploy\docker-install.log
手动重跑：powershell -ExecutionPolicy Bypass -File deploy\after-reboot.ps1
#>

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $PSScriptRoot "docker-install.log"

function Log($text) {
    $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $text
    Write-Host $line
    Add-Content -Path $log -Value $line -Encoding utf8
}

Log "==== 开始 ===="

# 0) 管理员检查
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)
Log "管理员: $isAdmin"
if (-not $isAdmin) { Log "非管理员，退出"; exit 1 }

# 1) WSL 组件状态
foreach ($feature in "Microsoft-Windows-Subsystem-Linux", "VirtualMachinePlatform") {
    $state = (Get-WindowsOptionalFeature -Online -FeatureName $feature).State
    Log "$feature = $state"
}

# 2) 安装 WSL2 内核（离线包优先）
$wslMsi = Join-Path $env:TEMP "wsl_update_x64.msi"
if (Test-Path $wslMsi) {
    Log "安装 WSL2 内核（离线包）"
    $p = Start-Process msiexec.exe -ArgumentList "/i", "`"$wslMsi`"", "/qn", "/norestart" -Wait -PassThru
    Log "wsl_update_x64.msi 退出码 $($p.ExitCode)"
} else {
    Log "未找到离线内核包，尝试 wsl --update"
    wsl --update --web-download 2>&1 | ForEach-Object { Log "  $_" }
}

wsl --set-default-version 2 2>&1 | ForEach-Object { Log "  $_" }
Log "默认 WSL 版本已设为 2"

# 3) 安装 Docker Desktop
$installer = Join-Path $env:TEMP "DockerDesktopInstaller.exe"
if (-not (Test-Path $installer)) {
    Log "安装器不存在，尝试下载"
    try {
        Invoke-WebRequest -Uri "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe" `
            -OutFile $installer -UseBasicParsing
        Log "下载完成"
    } catch {
        Log "下载失败: $($_.Exception.Message)"
        exit 1
    }
}

if (Get-Command docker -ErrorAction SilentlyContinue) {
    Log "docker 已在 PATH 中，跳过安装"
} else {
    Log "静默安装 Docker Desktop（WSL2 后端）"
    $proc = Start-Process -FilePath $installer `
        -ArgumentList "install", "--quiet", "--accept-license", "--backend=wsl-2" `
        -Wait -PassThru
    Log "安装器退出码 $($proc.ExitCode)"
}

# 4) 启动 Docker Desktop
$desktop = "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
if (Test-Path $desktop) {
    Log "启动 Docker Desktop"
    Start-Process $desktop
} else {
    Log "未找到 Docker Desktop.exe"
}

# 5) 等待守护进程
$dockerExe = "$env:ProgramFiles\Docker\Docker\resources\bin\docker.exe"
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 5
    if (Test-Path $dockerExe) {
        & $dockerExe info *> $null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    }
    if (($i % 6) -eq 0) { Log "等待 Docker 就绪… ($(($i + 1) * 5)s)" }
}

if ($ready) {
    Log "Docker 已就绪"
    (& $dockerExe version) 2>&1 | ForEach-Object { Log "  $_" }
    Log "==== 成功 ===="
} else {
    Log "Docker 未就绪，请打开 Docker Desktop 查看提示"
    Log "==== 未完成 ===="
}

# 6) 清理计划任务，避免每次登录重复执行
try {
    Unregister-ScheduledTask -TaskName "DockerInstallAfterReboot" -Confirm:$false -ErrorAction Stop
    Log "已删除计划任务"
} catch {
    Log "删除计划任务失败: $($_.Exception.Message)"
}
