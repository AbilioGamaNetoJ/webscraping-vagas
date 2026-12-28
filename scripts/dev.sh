#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

BACKEND_PORT="${BACKEND_PORT:-8010}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"

echo "==> 1/4 Subindo PostgreSQL 16 e Compilador LaTeX (Docker Compose)..."
docker compose up -d

echo "==> 2/4 Aguardando PostgreSQL ficar saudável..."
for i in $(seq 1 30); do
  if docker exec vagas-postgres pg_isready -U "${POSTGRES_USER:-vagas}" -d "${POSTGRES_DB:-vagas_hub}" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

echo "==> 3/4 Aplicando migrations (Alembic)..."
(cd backend && .venv/bin/alembic upgrade head)

echo "==> 4/4 Iniciando Backend (http://127.0.0.1:${BACKEND_PORT}) e Frontend (http://localhost:${FRONTEND_PORT})..."

cleanup() {
  echo ""
  echo "Encerrando Backend e Frontend..."
  kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

(cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "$BACKEND_PORT" --reload) &
BACK_PID=$!

(cd frontend && npm run dev -- --port "$FRONTEND_PORT") &
FRONT_PID=$!

wait
