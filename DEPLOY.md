# 量化回测平台 - Docker 部署指南

## 🚀 一键部署

### 1. 准备环境

确保目标机器已安装：
- Docker (20.10+)
- Docker Compose (2.0+)

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑配置文件（必须修改 SECRET_KEY）
vim .env
```

**重要配置项：**
- `SECRET_KEY`: 修改为随机字符串（建议 32 位以上）
- `TUSHARE_TOKEN`: 如需使用 Tushare 数据源，填入你的 token
- `FRONTEND_PORT`: 前端访问端口（默认 80）
- `BACKEND_PORT`: 后端 API 端口（默认 8000）

### 3. 启动服务

```bash
# 构建并启动所有服务
docker compose up -d

# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -f
```

### 4. 访问系统

- **前端界面**: http://localhost:80（或你配置的 FRONTEND_PORT）
- **后端 API**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs

## 📦 服务说明

| 服务 | 说明 | 端口 |
|------|------|------|
| frontend | Vue 3 前端 + Nginx | 80 |
| backend | FastAPI 后端 | 8000 |
| celery_worker | Celery 异步任务处理 | - |
| clickhouse | 时序数据库 | 8123, 9000 |
| redis | 消息队列 + 缓存 | 6379 |

## 🔧 常用命令

```bash
# 停止所有服务
docker compose down

# 重启单个服务
docker compose restart backend

# 查看特定服务日志
docker compose logs -f backend
docker compose logs -f celery_worker

# 进入容器调试
docker compose exec backend sh
docker compose exec clickhouse clickhouse-client

# 重新构建镜像
docker compose build --no-cache

# 完全清除数据（谨慎！）
docker compose down -v
```

## 🏥 健康检查

所有服务都配置了健康检查，可通过以下方式查看状态：

```bash
# 查看所有服务健康状态
docker compose ps

# 手动检查后端健康
curl http://localhost:8000/api/v1/health

# 手动检查 ClickHouse
curl http://localhost:8123/ping
```

## 📊 数据持久化

数据存储在 Docker volumes 中：
- `clickhouse_data`: ClickHouse 数据库文件
- `redis_data`: Redis 持久化数据
- `backend_data`: SQLite 数据库和元数据

**备份数据：**
```bash
# 备份 SQLite 数据库
docker compose exec backend cp /data/metadata.db /data/metadata.db.bak
docker cp quant_backend:/data/metadata.db ./backup/

# 备份 ClickHouse（完整备份需要停止服务或使用 clickhouse-backup）
docker compose stop clickhouse
docker cp quant_clickhouse:/var/lib/clickhouse ./backup/
docker compose start clickhouse
```

## 🔐 安全建议

1. **生产环境必须修改 SECRET_KEY**
2. 为 Redis 设置密码（修改 .env 中的 REDIS_PASSWORD）
3. 为 ClickHouse 设置密码（修改 .env 中的 CLICKHOUSE_PASSWORD）
4. 不要将 .env 文件提交到版本控制
5. 生产环境建议使用反向代理（如 Nginx）并配置 HTTPS

## 🐛 故障排查

### 后端启动失败
```bash
# 查看启动日志
docker compose logs backend

# 检查数据库连接
docker compose exec backend python -c "from app.models.base import init_db; init_db()"
```

### Celery worker 无法连接
```bash
# 检查 Redis 连接
docker compose exec redis redis-cli ping

# 查看 worker 日志
docker compose logs celery_worker
```

### 前端无法访问 API
```bash
# 检查 nginx 配置
docker compose exec frontend cat /etc/nginx/conf.d/default.conf

# 检查后端是否运行
docker compose ps backend
```

## 🔄 更新部署

```bash
# 拉取最新代码后
git pull

# 重新构建并启动
docker compose up -d --build

# 如需重建所有镜像
docker compose build --no-cache
docker compose up -d
```

## 📝 自定义配置

### 修改前端默认端口
编辑 `.env`:
```
FRONTEND_PORT=3000
```

### 修改 CORS 允许的来源
编辑 `.env`:
```
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com
```

### 调整回测超时时间
编辑 `.env`:
```
BACKTEST_TIMEOUT_SECONDS=60
```

## 🎯 首次使用

1. 访问前端界面
2. 创建策略
3. 运行回测
4. 查看分析结果

详细使用文档请参考项目 README。
