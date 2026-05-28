#!/bin/bash
# ============================================================
# Docker 镜像源修复脚本
# 解决无法拉取 Docker 镜像的问题
# ============================================================

set -e

echo "=== Docker 镜像源修复脚本 ==="
echo ""

# 备份原有配置
if [ -f /etc/docker/daemon.json ]; then
    echo "备份原有配置到 /etc/docker/daemon.json.bak"
    sudo cp /etc/docker/daemon.json /etc/docker/daemon.json.bak
fi

# 写入新的镜像源配置
echo "更新镜像源配置..."
sudo tee /etc/docker/daemon.json > /dev/null << 'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me",
    "https://docker.m.daocloud.io"
  ],
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  }
}
EOF

echo "重启 Docker 服务..."
sudo systemctl daemon-reload
sudo systemctl restart docker

echo ""
echo "✓ Docker 镜像源已更新并重启服务"
echo ""
echo "现在可以运行: docker compose up -d"
