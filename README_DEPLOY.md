# 量化回测平台 - Docker 一键部署文档

## 📋 概述

本项目已配置完整的 Docker 容器化部署方案，支持一键启动整个量化回测系统。

### 技术栈
- **后端**: FastAPI + Python 3.12
- **前端**: Vue 3 + Nginx
- **数据库**: ClickHouse 24.3 + SQLite
- **缓存**: Redis 7
- **任务队列**: Celery

### 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                     Docker Compose Network                    │
│                                                              │
│  ┌──────────┐      ┌──────────┐      ┌──────────┐          │
│  │  Redis   │◄────►│ Backend  │◄────►│ClickHouse│          │
│  │  :6379   │      │  :8000   │      │  :9000   │          │
│  └──────────┘      └────┬─────┘      └──────────┘          │
│                         │    │                               │
│                         │    │                               │
│                         │    └──────────►┌──────────┐       │
│                         │                │  Celery  │       │
│                         │                │  Worker  │       │
│                         │                └──────────┘       │
│                         │                                    │
│                         ▼                                    │
│                  ┌──────────┐                                │
│                  │ Frontend │                                │
│                  │   :80    │                                │
│                  │ (Nginx)  │                                │
│                  └──────────┘                                │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 1. 环境要求
- Docker 20.10.0+
- Docker Compose 2.0.0+
- 至少 4GB 可用内存

### 2. 验证 Docker 安装
```bash
docker --version
docker compose version
```

### 3. 创建环境配置文件
```bash
# 复制示例配置
cp .env.example .env

# 编辑配置文件（必须修改 SECRET_KEY）
vim .env
```

### 4. 配置验证
```bash
# 运行验证脚本
bash verify_config.sh
```

### 5. 一键启动
```bash
# 构建并启动所有服务
docker compose up -d

# 查看服务状态
docker compose ps

# 查看启动日志
docker compose logs -f
```

### 6. 访问服务
- **前端界面**: http://localhost
- **后端 API**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📁 项目结构

```
.
├── backend/
│   ├── Dockerfile              # 后端镜像（多阶段构建）
│   ├── .dockerignore           # Docker 构建排除规则
│   ├── pyproject.toml          # Python 依赖配置
│   ├── scripts/
│   │   └── entrypoint.sh       # 启动脚本（健康检查 + 迁移）
│   └── app/                    # 应用代码
│
├── frontend/
│   ├── Dockerfile              # 前端镜像（多阶段构建）
│   ├── .dockerignore           # Docker 构建排除规则
│   ├── nginx.conf              # Nginx 配置（反向代理 + SPA）
│   ├── package.json            # 前端依赖配置
│   └── src/                    # 前端源码
│
├── scripts/
│   ├── init_clickhouse.sql     # ClickHouse 初始化脚本
│   └── redis-entrypoint.sh     # Redis 启动脚本（支持密码）
│
├── docker-compose.yml          # 服务编排配置
├── .env.example                # 环境变量示例
├── verify_config.sh            # 配置验证脚本
└── README_DEPLOY.md            # 本文档
```

## 🔧 环境变量配置

所有敏感信息通过环境变量注入，**绝不硬编码**。

### 必须修改的配置

| 变量名 | 说明 | 默认值 | 建议 |
|--------|------|--------|------|
| `SECRET_KEY` | FastAPI 密钥 | `change-me-in-production` | **必须修改** |
| `CLICKHOUSE_PASSWORD` | ClickHouse 密码 | `quant_password_2026` | **必须修改** |
| `REDIS_PASSWORD` | Redis 密码 | `quant_redis_password_2026` | **必须修改** |

### 可选配置

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `CLICKHOUSE_HTTP_PORT` | ClickHouse HTTP 端口 | `8123` |
| `CLICKHOUSE_PORT` | ClickHouse TCP 端口 | `9000` |
| `REDIS_PORT` | Redis 端口 | `6379` |
| `BACKEND_PORT` | 后端 API 端口 | `8000` |
| `FRONTEND_PORT` | 前端访问端口 | `80` |
| `TUSHARE_TOKEN` | Tushare API Token | 空 |
| `BACKTEST_TIMEOUT_SECONDS` | 回测超时时间（秒） | `30` |
| `BACKTEST_MEMORY_LIMIT_MB` | 回测内存限制（MB） | `512` |
| `CORS_ORIGINS` | CORS 允许的域名 | `http://localhost` |

### 生成安全的 SECRET_KEY
```bash
# 方法 1: 使用 openssl
openssl rand -hex 32

# 方法 2: 使用 Python
python -c "import secrets; print(secrets.token_hex(32))"
```

## 🐳 Docker 镜像说明

### 后端镜像（多阶段构建）

**阶段 1: Builder（构建阶段）**
- 基础镜像: `python:3.12-slim`
- 安装编译依赖
- 安装 Python 包到 `/install` 目录
- 优势: 编译工具不会进入最终镜像

**阶段 2: Runtime（运行阶段）**
- 基础镜像: `python:3.12-slim`
- 仅安装运行时依赖（curl）
- 从 Builder 复制编译好的 Python 包
- 复制应用代码
- **镜像大小**: ~200MB（优化前约 800MB）

### 前端镜像（多阶段构建）

**阶段 1: Builder（构建阶段）**
- 基础镜像: `node:20-alpine`
- 安装依赖（npm install）
- 编译 TypeScript + Vue（npm run build）

**阶段 2: Runtime（运行阶段）**
- 基础镜像: `nginx:1.25-alpine`
- 仅包含编译后的静态文件
- Nginx 提供高性能静态文件服务
- **镜像大小**: ~25MB（优化前约 300MB）

### Nginx 配置特性
- ✅ API 反向代理（`/api/*` → `backend:8000`）
- ✅ SPA 路由支持（`history mode`）
- ✅ Gzip 压缩（减少 70%+ 传输大小）
- ✅ 静态资源缓存（1 年）
- ✅ 安全头部

## 🏥 健康检查与自动恢复

所有服务都配置了健康检查，确保系统稳定运行。

### ClickHouse
```yaml
healthcheck:
  test: clickhouse-client --query SELECT 1
  interval: 10s
  timeout: 5s
  retries: 10
  start_period: 30s
```

### Redis
```yaml
healthcheck:
  test: redis-cli -a $REDIS_PASSWORD ping | grep PONG
  interval: 10s
  timeout: 5s
  retries: 5
  start_period: 10s
```

### Backend
```yaml
healthcheck:
  test: curl -f http://localhost:8000/api/v1/health
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```
- 检查点: `/api/v1/health` 端点
- 自动验证数据库连接

### Celery Worker
```yaml
healthcheck:
  test: celery -A app.tasks.celery_app inspect ping
  interval: 60s
  timeout: 20s
  retries: 3
  start_period: 60s
```

### Frontend (Nginx)
```yaml
healthcheck:
  test: wget --spider -q http://localhost/api/v1/health
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 30s
```
- 通过 Nginx 反向代理检查后端连通性

### 自动重启策略
```yaml
restart: unless-stopped
```
- 服务异常退出时自动重启
- 手动停止的服务不会自动重启

## 💾 数据持久化

所有数据通过 Docker Volume 持久化，容器删除不会丢失数据。

### 数据卷

| 卷名 | 挂载路径 | 用途 |
|------|----------|------|
| `backend_db` | `/data` | SQLite 数据库文件 |
| `clickhouse_data` | `/var/lib/clickhouse` | ClickHouse 数据文件 |
| `redis_data` | `/data` | Redis AOF 持久化文件 |

### 数据备份

#### 备份 SQLite 数据库
```bash
# 创建备份目录
mkdir -p backups

# 复制数据库文件
docker compose exec backend sqlite3 /data/metadata.db ".backup /data/metadata_backup.db"
docker cp $(docker compose ps -q backend):/data/metadata_backup.db backups/

# 压缩备份
tar -czf backups/metadata_$(date +%Y%m%d).tar.gz backups/metadata_backup.db
```

#### 备份 ClickHouse
```bash
# 方法 1: 使用 clickhouse-backup（推荐）
docker compose exec clickhouse clickhouse-backup create
docker compose exec clickhouse clickhouse-backup upload

# 方法 2: 复制数据目录
docker compose stop clickhouse
docker cp $(docker compose ps -q clickhouse):/var/lib/clickhouse backups/clickhouse_data
docker compose start clickhouse
```

#### 备份 Redis
```bash
# 触发 RDB 快照
docker compose exec redis redis-cli -a $REDIS_PASSWORD SAVE

# 复制 AOF 文件
docker cp $(docker compose ps -q redis):/data/appendonly.aof backups/
```

### 数据恢复

#### 恢复 SQLite
```bash
# 停止后端服务
docker compose stop backend

# 复制备份文件
docker cp backups/metadata.db $(docker compose ps -q backend):/data/metadata.db

# 启动服务
docker compose start backend
```

#### 恢复 ClickHouse
```bash
# 停止 ClickHouse
docker compose stop clickhouse

# 复制数据目录
docker cp backups/clickhouse_data $(docker compose ps -q clickhouse):/var/lib/clickhouse

# 启动服务
docker compose start clickhouse
```

## 📊 常用命令

### 服务管理
```bash
# 查看所有服务状态
docker compose ps

# 启动所有服务
docker compose up -d

# 停止所有服务
docker compose down

# 重启所有服务
docker compose restart

# 重启单个服务
docker compose restart backend

# 查看服务日志
docker compose logs -f backend
docker compose logs --tail=100 backend

# 进入容器 Shell
docker compose exec backend bash
docker compose exec clickhouse clickhouse-client
docker compose exec redis redis-cli -a $REDIS_PASSWORD
```

### 构建与更新
```bash
# 重建所有镜像
docker compose build

# 重建单个服务
docker compose build backend
docker compose build frontend

# 无缓存重建（强制拉取最新依赖）
docker compose build --no-cache

# 拉取最新代码并重建
git pull
docker compose build
docker compose up -d
```

### 清理
```bash
# 停止并删除所有容器（保留数据卷）
docker compose down

# 停止并删除所有容器和数据卷（⚠️ 会删除所有数据）
docker compose down -v

# 删除悬空镜像
docker image prune -f

# 完全清理（包括未使用的镜像）
docker compose down --rmi all
docker system prune -f
```

### 监控
```bash
# 查看资源使用
docker stats

# 查看特定服务
docker stats $(docker compose ps -q backend)

# 查看服务配置
docker compose config

# 检查服务健康状态
docker inspect --format='{{.State.Health.Status}}' $(docker compose ps -q backend)
```

## 🔐 安全建议

### 生产环境必须执行

1. **修改所有默认密码**
   ```bash
   SECRET_KEY=<生成随机字符串>
   CLICKHOUSE_PASSWORD=<强密码>
   REDIS_PASSWORD=<强密码>
   ```

2. **限制网络访问**
   - 不要将 ClickHouse 和 Redis 端口暴露到公网
   - 修改 `docker-compose.yml`，移除 `ports` 配置或绑定到 `127.0.0.1`

3. **配置 HTTPS**
   - 在 Nginx 中配置 SSL 证书
   - 使用 Let's Encrypt 免费证书
   - 或通过反向代理（如 Cloudflare）提供 HTTPS

4. **定期更新镜像**
   ```bash
   docker compose pull
   docker compose up -d
   ```

5. **启用容器资源限制**
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '2'
         memory: 2G
   ```

6. **配置防火墙规则**
   - 仅开放 80/443 端口
   - 限制管理端口的访问 IP

## 🐛 故障排查

### 服务无法启动

#### 1. 查看错误日志
```bash
# 查看特定服务日志
docker compose logs backend

# 查看所有服务日志
docker compose logs

# 查看最近 100 行
docker compose logs --tail=100 backend
```

#### 2. 检查健康状态
```bash
# 查看详细健康检查状态
docker inspect --format='{{json .State.Health}}' $(docker compose ps -q backend) | jq

# 查看服务状态
docker compose ps
```

#### 3. 常见问题

**问题: 端口被占用**
```bash
# 检查端口占用
sudo lsof -i :80
sudo lsof -i :8000

# 解决方案：修改 .env 中的端口配置
FRONTEND_PORT=8080
BACKEND_PORT=8001
```

**问题: Redis 密码错误**
```bash
# 查看 Redis 日志
docker compose logs redis

# 验证密码
docker compose exec redis redis-cli -a $REDIS_PASSWORD ping

# 解决方案：检查 .env 中的 REDIS_PASSWORD
```

**问题: ClickHouse 连接失败**
```bash
# 测试连接
docker compose exec clickhouse clickhouse-client --query SELECT 1

# 查看 ClickHouse 日志
docker compose logs clickhouse

# 解决方案：检查密码和端口配置
```

**问题: 后端健康检查失败**
```bash
# 手动测试健康检查端点
curl http://localhost:8000/api/v1/health

# 查看后端日志
docker compose logs backend

# 进入容器检查
docker compose exec backend curl http://localhost:8000/api/v1/health
```

**问题: 前端无法访问 API**
```bash
# 测试 Nginx 反向代理
curl http://localhost/api/v1/health

# 查看 Nginx 错误日志
docker compose exec frontend cat /var/log/nginx/error.log

# 检查后端是否可达
docker compose exec frontend wget -qO- http://backend:8000/api/v1/health
```

### 性能问题

#### 1. 查看资源使用
```bash
docker stats
```

#### 2. 优化 ClickHouse
- 增加连接池大小
- 调整查询超时
- 优化 `init_clickhouse.sql`

#### 3. 优化 Celery Worker
- 调整并发数（`--concurrency`）
- 增加 Worker 数量
- 配置任务优先级

### 数据迁移问题

#### 1. 手动运行迁移
```bash
docker compose exec backend alembic upgrade head
```

#### 2. 查看迁移状态
```bash
docker compose exec backend alembic current
```

#### 3. 回滚迁移
```bash
docker compose exec backend alembic downgrade -1
```

## 📈 扩展部署

### 多 Worker 部署

修改 `docker-compose.yml`，增加 Worker 副本数：

```yaml
celery_worker:
  build:
    context: ./backend
    dockerfile: Dockerfile
  command: celery -A app.tasks.celery_app worker --loglevel=info --concurrency=8
  deploy:
    replicas: 3  # 启动 3 个 Worker
  depends_on:
    clickhouse:
      condition: service_healthy
    redis:
      condition: service_healthy
  env_file:
    - .env
  volumes:
    - ./scripts:/app/scripts
  restart: unless-stopped
```

### 添加负载均衡

使用 Nginx 或 Traefik 作为反向代理：

```yaml
# 前端使用 Traefik labels
frontend:
  labels:
    - "traefik.enable=true"
    - "traefik.http.routers.frontend.rule=Host(`quant.example.com`)"
    - "traefik.http.routers.frontend.tls=true"
    - "traefik.http.routers.frontend.tls.certresolver=letsencrypt"
```

### 高可用部署

#### 1. ClickHouse 集群
```yaml
clickhouse:
  image: clickhouse/clickhouse-server:24.3
  environment:
    CLICKHOUSE_CLUSTER: quant_cluster
  # 配置多副本
```

#### 2. Redis 哨兵模式
```yaml
redis-sentinel:
  image: redis:7-alpine
  command: redis-sentinel /etc/redis/sentinel.conf
  volumes:
    - ./sentinel.conf:/etc/redis/sentinel.conf
```

#### 3. PostgreSQL 替代 SQLite
```yaml
backend:
  environment:
    METADATA_DB_URL: postgresql://user:pass@postgres:5432/quant
  depends_on:
    - postgres

postgres:
  image: postgres:16-alpine
  environment:
    POSTGRES_DB: quant
    POSTGRES_USER: user
    POSTGRES_PASSWORD: pass
  volumes:
    - postgres_data:/var/lib/postgresql/data
```

## 📝 开发模式

如需本地开发，可以修改 `docker-compose.yml` 启用热重载：

### 后端热重载
```yaml
backend:
  build:
    context: ./backend
    dockerfile: Dockerfile
  volumes:
    - ./backend:/app  # 挂载源码
  command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 前端热重载
```yaml
frontend:
  build:
    context: ./frontend
    dockerfile: Dockerfile
  volumes:
    - ./frontend:/app  # 挂载源码
    - /app/node_modules
  command: npm run dev -- --host 0.0.0.0
```

## 📚 参考资源

- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [ClickHouse 文档](https://clickhouse.com/docs)
- [Celery 文档](https://docs.celeryq.dev/)
- [Vue 3 文档](https://vuejs.org/)
- [Docker Compose 文档](https://docs.docker.com/compose/)
- [Nginx 文档](https://nginx.org/en/docs/)

## 🆘 获取帮助

1. 查看日志: `docker compose logs -f <service>`
2. 验证配置: `bash verify_config.sh`
3. 检查健康状态: `docker compose ps`
4. 进入容器排查: `docker compose exec <service> bash`
5. 查阅本文档的故障排查部分

---

**最后更新**: 2026-05-27  
**文档版本**: 1.0
