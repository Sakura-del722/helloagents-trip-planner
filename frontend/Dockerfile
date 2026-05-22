# Stage 1: build
FROM node:18-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./

RUN npm ci

COPY . .

# build 时需要的环境变量可通过 ARG 传入，默认不设 Key
ARG VITE_API_BASE_URL=http://backend:8000/api
ARG VITE_AMAP_JS_KEY=
ARG VITE_AMAP_SECURITY_CODE=

ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_AMAP_JS_KEY=$VITE_AMAP_JS_KEY
ENV VITE_AMAP_SECURITY_CODE=$VITE_AMAP_SECURITY_CODE

RUN npm run build

# Stage 2: serve
FROM nginx:stable-alpine

COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
