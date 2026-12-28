# Dependency Map

| Context | Depends on | Depended on by | Coupling |
|---------|-----------|----------------|----------|
| fiscal-calendar | compliance-clients, shared-kernel, alerts | excel-import, user-guide | medium |
| compliance-clients | shared-kernel | fiscal-calendar, alerts, cartelera-fiscal, islr-reconciliation, excel-import, ai-assistant | high |
| alerts | compliance-clients, shared-kernel | fiscal-calendar, cartelera-fiscal | medium |
| cartelera-fiscal | compliance-clients, alerts, shared-kernel | excel-import, user-guide | medium |
| vat-book | compliance-clients, shared-kernel, retentions | excel-import, ai-assistant | high |
| retentions | vat-book (account.move), shared-kernel | vat-book | medium |
| excel-import | compliance-clients, fiscal-calendar, cartelera-fiscal, vat-book, islr-reconciliation, shared-kernel | user-guide | high |
| islr-reconciliation | compliance-clients, shared-kernel | excel-import | medium |
| ai-assistant | compliance-clients, vat-book, shared-kernel, retentions | — | medium |
| shared-kernel | — | all addon contexts | high |
| e2e-testing | devops (running stack), vat-book, compliance-clients | — | low |
| devops | e2e-testing, ai-assistant (prod compose external build) | all contexts | low |
| user-guide | fiscal-calendar, cartelera-fiscal, vat-book, e2e-testing (screenshots) | — | low |
| specs-governance | all contexts (read-only rules) | — | low |

## External services
- `contafis-assistant` (FastAPI + LangGraph + RAG, repo hermano `../contafis-assistant`) — chat del bot en Discuss y `/digitize` — configurado en `ir.config_parameter` (`l10n_ve_chat.webhook_url`, `l10n_ve_chat.auth_token`) y en `docker-compose.prod.yml` (servicio `assistant`)
- ChromaDB 1.5.9 — vector store del assistant — `docker-compose.prod.yml` (servicio `chromadb`, volumen `assistant_chroma_data`)
- Nginx — reverse proxy dev/prod — `config/nginx/default.conf`, `config/nginx/prod.conf`
- wa.me — enlaces de WhatsApp para alertas — `models/alert.py` (`get_wa_url`)
- SMTP Odoo (`mail`) — envío de alertas por email — `data/mail_templates.xml`, `models/alert.py`
- GitHub Actions — CI/CD — `.github/workflows/{ci,e2e,deploy}.yml`

## Data stores
- PostgreSQL 15 — todas las tablas Odoo del módulo (`l10n_ve_*`, `l10n_retention`) — dev `docker-compose.yml`, prod `docker-compose.prod.yml`
- Odoo filestore — adjuntos (evidencias, PDFs de conciliación, comprobantes) — volumen `odoo-web-data` / `odoo_filestore`
- ChromaDB persistente — corpus normativo del assistant — volumen `assistant_chroma_data`
