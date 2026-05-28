#!/bin/bash
# ============================================================
# Docker 代理配置脚本
# 配置 Docker daemon 和构建时的网络代理
# ============================================================

set -e

PROXY="http://192.168.220.1:7897"

echo "=== Docker 代理配置脚本 ==="
echo "代理地址: $PROXY"
echo ""

# 配置 Docker daemon 代理
echo "1. 配置 Docker daemon 代理..."
sudo mkdir -p /etc/systemd/system/docker.service.d
sudo tee /etc/systemd/system/docker.service.d/http-proxy.conf > /dev/null << EOF
[Service]
Environment="HTTP_PROXY=$PROXY"
Environment="HTTPS_PROXY=$PROXY"
Environment="NO_PROXY=localhost,127.0.0.1,clickhouse,redis,backend,frontend"
EOF

# 配置 Docker 客户端代理（用于 build 时）
echo "2. 配置 Docker 客户端代理..."
mkdir -p ~/.docker
cat > ~/.docker/config.json << EOF
{
  "proxies": {
    "default": {
      "httpProxy": "$PROXY",
      "httpsProxy": "$PROXY",
      "noProxy": "localhost,127.0.0.1,clickhouse,redis,backend,frontend"
    }
  }
}
EOF

# 重启 Docker
echo "3. 重启 Docker 服务..."
sudo systemctl daemon-reload
sudo systemctl restart docker

echo ""
echo "✓ Docker 代理已配置完成"
echo ""
echo "现在可以运行: docker compose up -d"
