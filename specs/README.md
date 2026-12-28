# Specs — Flujo Poseidon (`specs/*.spec.md`)

Esta carpeta aloja las especificaciones ejecutables gestionadas por **`poseidon-agent`** (`poseidon-harness-driver`, `schema_version: 1`).

## Diferencia con `docs/capacidades/`

- `docs/capacidades/` → documentación viva por **capacidad del módulo** (calendario SENIAT, retenciones, cartelera, libro IVA). Se actualiza cuando cambia el dominio.
- `specs/` (esta carpeta) → specs acotadas por cambio grande (`specs/<slug>.spec.md`) con máquina de estados determinista en Poseidon. El historial SDD previo (`001`–`011`) vive en el historial de Git.

## Convención nativa de Poseidon

- Una spec por archivo plano: `specs/<slug>.spec.md`.
- Mantener una sola spec activa en curso para que `poseidon status --json` y `poseidon audit --json` operen de forma determinista.

## Ciclo de fases

1. `poseidon status --json` — descubrir estado actual.
2. `poseidon run --phase 0 --json` — bootstrap de contexto (cuando corresponda).
3. `poseidon run --phase 1a --json --spec specs/<slug>.spec.md --context <historia.md>` — redacción de spec desde historia del Navigator.
4. `poseidon audit --json --spec specs/<slug>.spec.md` — auditoría ciega (Phase `1b`).
5. `poseidon approve --spec specs/<slug>.spec.md` — aprobación humana obligatoria.
6. `poseidon run --phase 2 --json --spec specs/<slug>.spec.md` — implementación TDD + puertas de `contafis-verification-loop`.
7. `poseidon run --phase 3 --json --spec specs/<slug>.spec.md` / `poseidon observe` — observación ODD humana.
8. `poseidon run --phase 4 --json --spec specs/<slug>.spec.md` — control de drift hasta `certified`.

Para bug fixes chicos o refactors acotados (1–3 oraciones) usar **modo Lightweight** (`ponytail`) sin crear archivos en `specs/`.
