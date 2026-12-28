# CONTEXT: devops

## Purpose
Orquesta el entorno de desarrollo y producción (Docker Compose, Nginx, CI/CD de GitHub Actions) y define las puertas de calidad de lint/pre-commit.

## Responsibilities
- `docker-compose.yml` (dev) y `docker-compose.prod.yml` (prod con assistant + chromadb).
- Configuración de Nginx y Odoo (`config/`).
- Workflows CI (`ci.yml`), deploy (`deploy.yml`) y E2E (`e2e.yml`).
- Lint/pre-commit (`pyproject.toml`, `ruff.toml`, `.pre-commit-config.yaml`).
- Script de setup VPS (`scripts/setup-vps.sh`).

## Public interface
- `docker compose up -d`, `docker compose -f docker-compose.prod.yml up -d --build`
- CI jobs: `quality` (ruff + pre-commit), `test` (Odoo tests con PostgreSQL 15)
- `ruff check addons/l10n_ve_compliance_manager`

## Dependencies
- Internal: `e2e-testing` (workflow E2E), `ai-assistant` (build externo en prod)
- External: GitHub Actions, Docker Hub `odoo:19.0`, `postgres:15-alpine`, `nginx`, `chromadb/chroma:1.5.9`

## Persistence / State
- Volúmenes Docker: `odoo-web-data`, `odoo-db-data` (dev); `postgres_data`, `odoo_filestore`, `assistant_chroma_data`, etc. (prod).
- Secretos fuera del repo: `.env.prod` (gitignored) y `config/odoo.conf/odoo.conf`.

## Commands
- Build: `docker compose build` (o `up -d`)
- Test: `pre-commit run --all-files` / `ruff check addons/l10n_ve_compliance_manager`
- Run: `docker compose up -d`

## Gotchas / Observed tech debt
- CI omite job `build` porque `docker-compose.prod.yml` requiere el repo hermano `../contafis-assistant`.
- `paths-ignore` de CI excluye `docs/**` y `*.md` del pipeline.

## Last updated
2026-12-28 (skill 0.1.0)
