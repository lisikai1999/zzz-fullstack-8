#!/bin/bash
# ============================================================
# 一键部署配置脚本
# 自动配置 Docker 代理并启动服务
# ============================================================

set -e

PROXY="${HTTP_PROXY:-http://192.168.220.1:7897}"

echo "╔══════════════════════════════════════════════╗"
echo "║   量化回测平台 - 一键部署配置               ║"
echo "╚══════════════════════════════════════════════╝"
echo ""
echo "代理地址: $PROXY"
echo ""

# ── Step 1: 配置 Docker daemon 代理 ─────────────────────────
echo "▶ Step 1: 配置 Docker daemon 代理..."
sudo mkdir -p /etc/systemd/system/docker.service.d

sudo tee /etc/systemd/system/docker.service.d/http-proxy.conf > /dev/null << EOF
[Service]
Environment="HTTP_PROXY=$PROXY"
Environment="HTTPS_PROXY=$PROXY"
Environment="NO_PROXY=localhost,127.0.0.1,clickhouse,redis,backend,frontend"
EOF

sudo systemctl daemon-reload
sudo systemctl restart docker
echo "  ✓ Docker daemon 代理已配置并重启"

# ── Step 2: 配置 Docker 构建代理 ────────────────────────────
echo ""
echo "▶ Step 2: 配置 Docker 构建代理..."
mkdir -p ~/.docker
cat > ~/.docker/config.json << EOF
{
  "proxies": {
    "default": {
      "httpProxy": "$PROXY",
      "httpsProxy": "$PROXY",
      "noProxy": "localhost,127.0.0.1"
    }
  }
}
EOF
echo "  ✓ Docker 构建代理已配置"

# ── Step 3: 创建 .env 文件 ──────────────────────────────────
echo ""
echo "▶ Step 3: 准备环境变量..."
if [ ! -f .env ]; then
    cp .env.example .env
    # 自动填入代理地址
    sed -i "s|^HTTP_PROXY=.*|HTTP_PROXY=$PROXY|" .env
    sed -i "s|^HTTPS_PROXY=.*|HTTPS_PROXY=$PROXY|" .env
    echo "  ✓ .env 文件已创建（含代理配置）"
else
    echo "  ✓ .env 文件已存在"
fi

# ── Step 4: 构建并启动 ──────────────────────────────────────
echo ""
echo "▶ Step 4: 构建镜像并启动服务..."
echo "  （首次构建可能需要 5-10 分钟，请耐心等待）"
echo ""

docker compose up -d --build

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║   ✓ 部署完成！                              ║"
echo "╠══════════════════════════════════════════════╣"
echo "║   前端: http://localhost:80                  ║"
echo "║   后端: http://localhost:8000                ║"
echo "║   API:  http://localhost:8000/docs           ║"
echo "╚══════════════════════════════════════════════╝"
echo ""
echo "查看服务状态: docker compose ps"
echo "查看日志:     docker compose logs -f"
