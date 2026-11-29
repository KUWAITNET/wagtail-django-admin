#!/usr/bin/env bash
# CI entry point: run one tox environment against PostgreSQL (default) or
# MySQL, or the quality gates.
# Usage: bash tests/ci.sh <tox-env> [postgres|mysql]
#        bash tests/ci.sh gates      (lint, security, dependency audit)
#   e.g. bash tests/ci.sh py314-dj61-wt74 mysql
set -euo pipefail

apt-get update -qq
# build-essential/pkg-config/libmysqlclient: mysqlclient
apt-get install -y -qq --no-install-recommends \
    git build-essential pkg-config default-libmysqlclient-dev > /dev/null

if [ "$1" = "gates" ]; then
    pip install -q uv
    make lint security audit
    exit 0
fi

pip install -q tox tox-uv
case "${2:-postgres}" in
    postgres) default_url="postgres://postgres:postgres@127.0.0.1:5432/wda" ;;
    mysql) default_url="mysql://root:root@127.0.0.1:3306/wda" ;;
    *) echo "unknown database: $2" >&2; exit 2 ;;
esac
export WAGTAIL_DJANGO_ADMIN_TEST_DATABASE_URL="${WAGTAIL_DJANGO_ADMIN_TEST_DATABASE_URL:-$default_url}"
tox -e "$1"
