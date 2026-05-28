# ============================================
# Stage 1: Build frontend assets
# ============================================
FROM node:20-alpine AS builder

WORKDIR /build

# Copy dependency manifest first (leverage Docker cache)
COPY package.json ./
RUN npm install

# Copy source and build
COPY . .
RUN npm run build

# ============================================
# Stage 2: Serve with nginx
# ============================================
FROM nginx:alpine AS runtime

# Remove default nginx config and install curl for health checks
RUN apk add --no-cache curl && \
    rm /etc/nginx/conf.d/default.conf

# Custom nginx config (SPA history fallback + API proxy)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built assets from builder
COPY --from=builder /build/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
