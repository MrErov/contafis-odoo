# CONTEXT: specs-governance

## Purpose
Gobierna el proceso de cambio del repositorio: specs Poseidon, skills de dominio, comandos y reglas de agente para planificación, TDD y control de drift.

## Responsibilities
- Carpeta `specs/` con convención `specs/<slug>.spec.md` (hoy solo `README.md` tras retirar SDD legado).
- Configuración Poseidon (`.poseidon/evidence`, `.poseidon/sessions`).
- Skills del proyecto en `.agents/skills/` y `.opencode/skills/`.
- Reglas de trabajo en `AGENTS.md` y comandos OpenCode en `.opencode/commands/`.

## Public interface
- `specs/README.md` — ciclo de fases Poseidon (`status`, `run --phase 0/1a/2/...`, `audit`, `approve`, `observe`)
- Skills: `contafis-excel-parsers`, `contafis-verification-loop`, `l10n-ve-seniat-compliance`, `calcular-retencion-venezuela`
- `AGENTS.md` — convenciones Odoo 19 y anti-patterns

## Dependencies
- Internal: todos los contextos (reglas de solo lectura)
- External: CLI `poseidon`, OpenCode Desktop, herramientas de agente

## Persistence / State
- Archivos Markdown/JSON de specs y evidencia Poseidon; sin estado de runtime.

## Commands
- Build: N/A
- Test: N/A
- Run: `poseidon status --json`, `poseidon run --phase 0 --json`

## Gotchas / Observed tech debt
- `.poseidon/` aparece como untracked en `git status`.
- El flujo SDD anterior (specs 001–011) solo permanece en el historial de Git.
- `scripts/test_digitize_real.py` (script manual de integración real) no tiene tests automatizados.

## Last updated
2026-12-28 (skill 0.1.0)
