# ============================================================
# Stage 1: Builder - install deps and compile the Vue app
# ============================================================
FROM node:20-alpine AS builder

# Build args for proxy support
ARG HTTP_PROXY
ARG HTTPS_PROXY
ARG NO_PROXY=localhost,127.0.0.1

WORKDIR /build

# Copy package files first (leverage Docker layer cache)
COPY package.json ./

# npm install 需要代理
ENV HTTP_PROXY=$HTTP_PROXY \
    HTTPS_PROXY=$HTTPS_PROXY \
    NO_PROXY=$NO_PROXY \
    http_proxy=$HTTP_PROXY \
    https_proxy=$HTTPS_PROXY \
    no_proxy=$NO_PROXY

RUN npm install --no-audit --no-fund

# Copy source and build (skip TypeScript type checking)
COPY . .
RUN npx vite build

# ============================================================
# Stage 2: Runtime - nginx serving static files + reverse proxy
# ============================================================
FROM nginx:1.27-alpine

LABEL maintainer="quant-backtest"
LABEL description="Quantitative backtesting platform - frontend (nginx)"

# Remove default nginx config
RUN rm -f /etc/nginx/conf.d/default.conf

# Copy custom nginx config (includes /api/ reverse proxy to backend)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built static files from builder stage
COPY --from=builder /build/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
