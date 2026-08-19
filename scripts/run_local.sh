#!/usr/bin/env bash
# ==============================================================================
# Best Buy Catalog Agent - Local Production Server Runner
# Starts the FastAPI backend and web comparison UI on http://localhost:8080
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

# Color formatting
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

PORT="${PORT:-8080}"
HOST="${HOST:-0.0.0.0}"

echo -e "${GREEN}${BOLD}================================================================================${NC}"
echo -e "${GREEN}${BOLD}🛒 Starting Best Buy Catalog Comparison Agent (Local Server)${NC}"
echo -e "${GREEN}${BOLD}================================================================================${NC}"
echo ""
echo -e "${BOLD}🌐 Web Application:${NC}     ${CYAN}http://localhost:${PORT}${NC}"
echo -e "${BOLD}📑 OpenAPI / Swagger UI:${NC} ${CYAN}http://localhost:${PORT}/docs${NC}"
echo -e "${BOLD}🤖 A2A Agent Card:${NC}       ${CYAN}http://localhost:${PORT}/.well-known/agent-card.json${NC}"
echo -e "${BOLD}🩺 Health Probe:${NC}         ${CYAN}http://localhost:${PORT}/healthz${NC}"
echo ""
echo -e "${YELLOW}[INFO] Press Ctrl+C to stop the server.${NC}"
echo -e "${GREEN}${BOLD}================================================================================${NC}"
echo ""

export PYTHONPATH="${PROJECT_ROOT}"
export GOOGLE_CLOUD_PROJECT="${PROJECT_ID:-dummy-uday738}"
export USE_MOCK_DATA_FALLBACK="true"

uv run --with uvicorn --with fastapi --with pydantic --with pydantic-settings --with httpx --with tenacity --with google-cloud-bigquery \
    uvicorn backend.src.main:app --host "${HOST}" --port "${PORT}" --reload
