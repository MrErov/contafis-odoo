# CONTEXT: user-guide

## Purpose
Documenta el producto para el usuario final y para el desarrollador: guía de usuario en Markdown/PDF, capacidades por dominio y estado del proyecto en `SPEC.md`.

## Responsibilities
- Mantener la guía de usuario (`docs/guia-usuario/` capítulos 01–14 + anexos) y su PDF.
- Generar TOC/PDF y capturas mediante scripts Node (`scripts/build-guide.js`, `scripts/capture-screenshots.js`).
- Documentar capacidades funcionales en `docs/capacidades/` y roadmap en `SPEC.md`.
- Registrar decisiones/contexto operativo en `docs/memory.md` y `docs/constitution.md`.

## Public interface
- `npm run build:guide`, `npm run capture:screenshots`
- Documentos de referencia: `SPEC.md`, `docs/constitution.md`, `docs/memory.md`, `docs/capacidades/*.md`

## Dependencies
- Internal: `fiscal-calendar`, `cartelera-fiscal`, `vat-book`, `e2e-testing` (capturas reales)
- External: `markdown-it`, `markdown-it-anchor`, Playwright/Chrome para capturas

## Persistence / State
- Archivos Markdown y PDF versionados; no hay almacenamiento en runtime.

## Commands
- Build: `npm run build:guide`
- Test: N/A (documentación)
- Run: `npm run capture:screenshots`

## Gotchas / Observed tech debt
- `docs/memory.md` tiene 1713 líneas y `SPEC.md` 351 líneas: alta densidad de estado histórico.
- La guía puede quedar desincronizada si cambian vistas sin regenerar capturas/PDF.

## Last updated
2026-12-28 (skill 0.1.0)
