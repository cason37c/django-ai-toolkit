# 部署说明

## 方案 A：Windows 原生生产模式（当前可用，推荐）

不需要 Docker，也不需要 nginx——静态文件交给 whitenoise，动态请求交给 uvicorn。

```powershell
powershell -ExecutionPolicy Bypass -File deploy\run-prod.ps1
```

默认监听 `0.0.0.0:8012`，脚本会先 `migrate` + `collectstatic`。

| 地址 | 说明 |
|---|---|
| http://127.0.0.1:8012/app/ | 业务端 |
| http://127.0.0.1:8012/admin/ | 后台 |

已验证（`DJANGO_DEBUG=0`）：

```
/app/                  200
/static/webapp/app.js  200  161 KB
/static/webapp/app.css 200   21 KB
/admin/login/          200
POST /api/token/       200
```

> 生产模式必须设 `DJANGO_DEBUG=0`，且 `DJANGO_ALLOWED_HOSTS` 要包含实际域名/IP。
> SSE 长连接在 uvicorn 上是原生的，不需要额外配置。

## 方案 B：Docker（本机暂时装不上）

### 已经做了的

1. `Microsoft-Windows-Subsystem-Linux` 和 `VirtualMachinePlatform` **已启用**，重启后生效。
2. 安装脚本已写好：
   - `deploy/install-docker.ps1` —— 手动跑的全流程
   - `deploy/after-reboot.ps1` —— 重启后自动跑的那份（带日志）
3. `docker-compose.yml` / `Dockerfile` / `deploy/nginx.conf` 已完成，结构校验通过。
4. `collectstatic` 产物完整（198 个文件）。

### 为什么没装成

Docker Desktop 安装包 **605 MB**，从 `desktop.docker.com` 下载时反复 `ECONNRESET`，
且服务端**不支持 Range 断点续传**（`Range: bytes=0-1023` 返回 `200` 而非 `206`）。

WSL 发行版（`Ubuntu2204.AppxBundle`，1 GB）同理，虽然 HEAD 返回 200，
但按实测速度下载要几个小时，中途断掉无法续传。

所以**没有让机器重启**——重启了也装不完，只会丢掉当前会话。

### 网络恢复后怎么装

```powershell
# 1) 重启（启用 WSL 组件）
Restart-Computer

# 2) 管理员 PowerShell，项目根目录
powershell -ExecutionPolicy Bypass -File deploy\install-docker.ps1

# 3) 启动
copy .env.example .env      # 填 AI_LLM_API_KEY
docker compose up -d --build
```

如果 `desktop.docker.com` 仍被拦，可以：

- 换台能下的机器下载 `DockerDesktopInstaller.exe`，拷到 `%TEMP%`，再跑脚本；
- 或者走 WSL + 国内镜像装 docker-ce（不需要 Docker Desktop）：

  ```powershell
  wsl --install -d Ubuntu
  wsl -d Ubuntu -e bash -c "curl -fsSL https://mirrors.tuna.tsinghua.edu.cn/docker-ce/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker.gpg"
  ```

  然后在 WSL 里 `docker compose up -d`，Windows 侧访问 `http://localhost:8080`。

## nginx 的一个关键设置（方案 B 用）

```nginx
proxy_buffering off;   # SSE 必须关，否则 AI 流式输出会被缓冲成一次性返回
```

没有这一行，助手会等全部生成完才一次性显示。
