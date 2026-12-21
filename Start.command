#!/bin/sh
set -e
cd "$(dirname "$0")"
docker compose up --build --wait
url="http://localhost:${DASHBOARD_PORT:-8080}/"
echo "$url"
case "$(uname)" in
  Darwin) open "$url" ;;
  Linux) if command -v xdg-open >/dev/null; then xdg-open "$url"; fi ;;
esac
