#!/bin/sh
set -eu

# Render the API key into a writable config. Do not expand other nginx variables.
escaped_key=$(printf '%s' "${NEPHROAI_API_KEY:-}" | sed -e 's/[\\/&]/\\&/g')
sed "s/__NEPHROAI_API_KEY__/${escaped_key}/g" /etc/nginx/nephroai.conf.template > /tmp/nginx.conf

exec nginx -c /tmp/nginx.conf -g "daemon off;"
