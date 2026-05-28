# 量化回测平台 - Docker 部署指南

## 快速开始

```bash
# 1. 复制环境变量文件
cp .env.example .env

# 2. （可选）编辑 .env 修改敏感信息
# - SECRET_KEY: 用于加密的密钥
# - TUSHARE_TOKEN: Tushare 数据接口 Token
# - 端口配置等

# 3. 一键启动
docker compose up -d
```

## 常见问题

### 问题 1：无法拉取 Docker 镜像

**错误信息：**
```
failed to do request: Head "https://hub-mirror.c.163.com/...": connection reset by peer
```

**原因：**
Docker 配置的镜像源无法访问（国内镜像源不稳定或被封锁）

**解决方案 A：使用修复脚本（推荐）**

```bash
sudo ./fix-docker-mirror.sh
```

脚本会自动：
1. 备份原有 Docker 配置
2. 更新为可用的镜像源
3. 重启 Docker 服务

然后重新运行 `docker compose up -d`

**解决方案 B：手动修改镜像源**

```bash
# 1. 备份原配置
sudo cp /etc/docker/daemon.json /etc/docker/daemon.json.bak

# 2. 编辑配置
sudo tee /etc/docker/daemon.json > /dev/null << 'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me",
    "https://docker.m.daocloud.io"
  ]
}
EOF

# 3. 重启 Docker
sudo systemctl daemon-reload
sudo systemctl restart docker
```

**解决方案 C：在有网络的机器上构建**

如果当前机器无法访问外网，可以在其他机器上构建镜像后导入：

```bash
# 在有网络的机器上
docker compose build
docker save -o images.tar $(docker compose images -q)

# 复制到目标机器后导入
docker load -i images.tar
docker compose up -d
```

### 问题 2：端口冲突

如果 80、8000、6379 等端口被占用，编辑 `.env` 文件修改端口配置：

```bash
FRONTEND_PORT=8080      # 改为 8080
BACKEND_PORT=8001       # 改为 8001
CLICKHOUSE_HTTP_PORT=8124  # 改为 8124
```

### 问题 3：数据库初始化失败

如果 ClickHouse 初始化失败，清理数据卷后重试：

```bash
docker compose down -v
docker compose up -d
```

## 服务访问

启动成功后，访问以下服务：

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端 | http://localhost:80 | Web 界面 |
| 后端 API | http://localhost:8000 | RESTful API |
| API 文档 | http://localhost:8000/docs | Swagger UI |
| ClickHouse | http://localhost:8123 | HTTP 接口 |
| Redis | localhost:6379 | 消息队列 |

**注意：** 前端通过 nginx 自动反向代理 `/api/` 到后端，生产环境只需暴露 80 端口。

## 环境变量说明

所有配置通过 `.env` 文件管理，详见 `.env.example`：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `SECRET_KEY` | `change-me-in-production` | 加密密钥，**生产环境必须修改** |
| `TUSHARE_TOKEN` | 空 | Tushare 数据接口 Token |
| `FRONTEND_PORT` | `80` | 前端访问端口 |
| `BACKEND_PORT` | `8000` | 后端 API 端口 |
| `CORS_ORIGINS` | `["http://localhost",...]` | CORS 允许的域名 |

## 运维命令

```bash
# 启动所有服务
docker compose up -d

# 停止所有服务
docker compose down

# 查看日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f backend

# 重启单个服务
docker compose restart backend

# 重新构建镜像
docker compose build

# 查看所有服务状态
docker compose ps
```

## 数据持久化

以下数据通过 Docker Volume 持久化：

- `clickhouse_data`: ClickHouse 数据
- `redis_data`: Redis 数据
- `backend_data`: 后端 SQLite 数据库和回测结果

**清理数据：**
```bash
# 停止服务并删除所有数据（谨慎使用）
docker compose down -v
```

## 架构说明

```
┌─────────────┐
│   浏览器    │
└──────┬──────┘
       │ HTTP :80
       ▼
┌─────────────┐
│   Nginx     │ (frontend)
│  静态文件   │
└──────┬──────┘
       │ /api/*
       ▼
┌─────────────┐      ┌─────────────┐
│   FastAPI   │◄────►│  Celery     │
│   后端 API  │      │   Worker    │
└──────┬──────┘      └──────┬──────┘
       │                    │
       ├────────────────────┤
       │                    │
       ▼                    ▼
┌─────────────┐      ┌─────────────┐
│ ClickHouse  │      │    Redis    │
│  时序数据库  │      │  消息队列   │
└─────────────┘      └─────────────┘
```

## 健康检查

所有服务都配置了健康检查：

- **ClickHouse**: `SELECT 1` 查询
- **Redis**: `redis-cli ping`
- **Backend**: `/api/v1/health` 端点
- **Celery**: `celery inspect ping`
- **Frontend**: `wget http://localhost:80/`

查看健康状态：
```bash
docker compose ps
```

## 故障排查

### 后端启动失败

```bash
# 查看详细日志
docker compose logs backend

# 进入容器调试
docker compose exec backend bash
```

### 数据库连接失败

```bash
# 检查 ClickHouse 是否就绪
docker compose exec clickhouse clickhouse-client --query "SELECT 1"

# 检查 Redis 是否就绪
docker compose exec redis redis-cli ping
```

### 前端无法访问

```bash
# 检查 nginx 日志
docker compose logs frontend

# 测试 nginx 配置
docker compose exec frontend nginx -t
```

## 生产部署建议

1. **修改 SECRET_KEY**：生成随机字符串
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. **配置 TUSHARE_TOKEN**：注册 [Tushare](https://tushare.pro/) 获取

3. **限制端口暴露**：生产环境只暴露 80 端口，其他服务使用内部网络

4. **启用 HTTPS**：在 nginx 前添加反向代理（如 Caddy）或使用 Let's Encrypt

5. **定期备份**：备份 `clickhouse_data` 和 `backend_data` 卷

## 技术支持

如遇问题，请检查：
1. Docker 版本 >= 20.10
2. Docker Compose 版本 >= 2.0
3. 网络连接（能否访问外网）
4. 磁盘空间（至少 5GB 可用）
