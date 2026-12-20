# syntax=docker/dockerfile:1.7

FROM node:22-alpine AS build

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

# Empty base URL keeps browser calls same-origin so Nginx can proxy /api.
ARG VITE_API_BASE_URL=
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build


FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime

ENV NEPHROAI_API_KEY=""
COPY frontend/nginx.conf /etc/nginx/nephroai.conf.template
COPY frontend/docker-entrypoint.sh /docker-entrypoint-nephroai.sh
COPY --from=build /app/dist /usr/share/nginx/html

USER root
RUN chmod 755 /docker-entrypoint-nephroai.sh
USER nginx

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
    CMD wget -qO- http://127.0.0.1:8080/ >/dev/null || exit 1

ENTRYPOINT ["/docker-entrypoint-nephroai.sh"]
