#!/bin/bash
# ============================================
# Docker 部署配置验证脚本
# ============================================

set -e

echo "🔍 正在验证 Docker 配置..."
echo ""

# 检查必需文件
echo "✓ 检查配置文件..."
files=(
    "docker-compose.yml"
    ".env.example"
    "backend/Dockerfile"
    "backend/scripts/entrypoint.sh"
    "backend/.dockerignore"
    "frontend/Dockerfile"
    "frontend/nginx.conf"
    "frontend/.dockerignore"
    "scripts/redis-entrypoint.sh"
)

for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file (缺失)"
        exit 1
    fi
done

echo ""
echo "✓ 验证 Docker Compose 语法..."
if docker compose config --quiet 2>&1; then
    echo "  ✓ docker-compose.yml 语法正确"
else
    echo "  ✗ docker-compose.yml 语法错误"
    exit 1
fi

echo ""
echo "✓ 检查服务定义..."
services=("clickhouse" "redis" "backend" "celery_worker" "frontend")
for service in "${services[@]}"; do
    if docker compose config | grep -q "^  $service:"; then
        echo "  ✓ $service 服务已定义"
    else
        echo "  ✗ $service 服务未找到"
        exit 1
    fi
done

echo ""
echo "✓ 检查健康检查配置..."
for service in "${services[@]}"; do
    if docker compose config | grep -A 5 "^\s*$service:" | grep -q "healthcheck:"; then
        echo "  ✓ $service 配置了健康检查"
    else
        echo "  ⚠ $service 未配置健康检查"
    fi
done

echo ""
echo "✓ 检查卷定义..."
volumes=("clickhouse_data" "redis_data" "backend_data")
for volume in "${volumes[@]}"; do
    if docker compose config | grep -q "^  $volume:"; then
        echo "  ✓ $volume 卷已定义"
    else
        echo "  ✗ $volume 卷未找到"
        exit 1
    fi
done

echo ""
echo "✓ 检查网络定义..."
if docker compose config | grep -q "quant_network:"; then
    echo "  ✓ quant_network 网络已定义"
else
    echo "  ✗ 网络未配置"
    exit 1
fi

echo ""
echo "✓ 检查环境变量..."
env_vars=("CLICKHOUSE_DB" "REDIS_PORT" "BACKEND_PORT" "FRONTEND_PORT" "SECRET_KEY")
for var in "${env_vars[@]}"; do
    if grep -q "$var" .env.example; then
        echo "  ✓ $var 在 .env.example 中定义"
    else
        echo "  ⚠ $var 未在 .env.example 中定义"
    fi
done

echo ""
echo "✓ 检查 Dockerfile 多阶段构建..."
if grep -q "FROM.*AS builder" backend/Dockerfile && grep -q "FROM.*AS runtime" backend/Dockerfile; then
    echo "  ✓ 后端使用多阶段构建"
else
    echo "  ⚠ 后端未使用多阶段构建"
fi

if grep -q "FROM.*AS builder" frontend/Dockerfile && grep -q "FROM.*AS runtime" frontend/Dockerfile; then
    echo "  ✓ 前端使用多阶段构建"
else
    echo "  ⚠ 前端未使用多阶段构建"
fi

echo ""
echo "============================================"
echo "✅ 配置验证完成！"
echo "============================================"
echo ""
echo "下一步："
echo "  1. 复制 .env.example 为 .env 并配置环境变量"
echo "  2. 运行 'docker compose up -d' 启动服务"
echo "  3. 运行 'docker compose ps' 查看服务状态"
echo ""
