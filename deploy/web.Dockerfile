FROM node:22-bookworm-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts
COPY nuxt.config.ts ./
COPY app ./app
COPY public ./public
RUN npm run build

FROM nginx:stable-alpine
COPY --from=build /app/dist /srv/lyaskovsky/dist
COPY deploy/nginx.conf /etc/nginx/site.conf
RUN sed -i 's|proxy_pass http://127.0.0.1:8080;|proxy_pass http://$api_upstream;|' /etc/nginx/site.conf \
    && printf 'server {\n    listen 80;\n    resolver 127.0.0.11 valid=5s ipv6=off;\n    set $api_upstream api:8080;\n    include /etc/nginx/site.conf;\n}\n' > /etc/nginx/conf.d/default.conf
