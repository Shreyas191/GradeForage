# ============================================
# Frontend Dockerfile — React build + nginx serve
# ============================================
# Two-stage build:
#   1. Build stage: npm install + vite build
#   2. Serve stage: nginx serves the static files

# Stage 1: Build
FROM node:20-alpine AS build
WORKDIR /app

# Copy package files first for better Docker cache utilization
COPY package.json package-lock.json* ./
RUN npm install

# Copy source code and build
COPY . .
RUN npm run build

# Stage 2: Serve with nginx
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 3000
CMD ["nginx", "-g", "daemon off;"]
