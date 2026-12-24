# The shop page: nginx that already runs as a normal user, listening on 8080.
FROM nginxinc/nginx-unprivileged:1.30-alpine
COPY default.conf /etc/nginx/conf.d/default.conf
COPY index.html /usr/share/nginx/html/index.html
