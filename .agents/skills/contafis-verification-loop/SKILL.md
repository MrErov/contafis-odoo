---
name: contafis-verification-loop
description: >-
  Procedimiento oficial de verificación y puertas de calidad de ContaFis:
  selección entre flujo Poseidon (`poseidon-harness-driver`) y modo
  Lightweight, ejecución de `pre-commit`/Ruff, conteo oficial de tests Odoo,
  Playwright E2E, verificación visual y cierre limpio en git y `docs/memory.md`.
  Usar antes de declarar cualquier tarea completada o preparar un commit/PR.
---

# Ciclo de Verificación de ContaFis

Consolida las puertas obligatorias de `docs/constitution.md` y `AGENTS.md` junto con el harness determinista `poseidon-agent`.

## 1. Elegir el modo de ejecución

- **Feature nueva, cambio >100 líneas o decisiones con alternativas:** usar el harness determinista `poseidon-agent` siguiendo el skill `poseidon-harness-driver` (`poseidon status --json`, `poseidon audit --json`, fases 0→4 con aprobación humana en checkpoints; nunca auto-aprobar ni saltar el blind audit).
- **Bug fix acotado, refactor pequeño o ajuste en 1–3 oraciones:** modo Lightweight (`explorar → editar → verificar → commitear`).

## 2. Puertas obligatorias antes de declarar éxito

### Puerta A — Linting y formato (`pre-commit` + Ruff)

Ejecutar sobre archivos tocados o todo el repo (reglas en `pyproject.toml`: `E`, `W`, `F`, `I`, `UP`, `line-length = 120`, fin de línea `LF`, XML/YAML válidos, archivos `<500 KB`):

```bash
pre-commit run --all-files
```

### Puerta B — Tests backend Odoo (fuente única oficial)

```bash
docker compose run --rm web odoo -d contea \
  -u l10n_ve_compliance_manager \
  --test-enable --stop-after-init --workers 0 \
  --test-tags /l10n_ve_compliance_manager 2>&1 | grep -E "failed|tests when"
```

- **Único conteo válido:** la línea literal `odoo.tests.result: 0 failed, 0 error(s) of N tests`.
- Nunca estimar ni usar `grep -c "def test_"`.
- Confirmar `0 failed, 0 error(s)` y `N >=` último baseline conocido (sin regresiones).
- Antes de declarar un fallo como «pre-existente», aislarlo con `git diff` / `git log` (nunca ejecutar `git checkout --`, `git restore` ni `git reset --hard` sin mostrar `git diff` y confirmación explícita del usuario).

### Puerta C — E2E Playwright y verificación visual (cuando aplica)

- Si se tocaron vistas, wizards, menús, OWL/JS o reglas multi-compañía:
  1. `docker compose restart web` tras el upgrade `-u`.
  2. Correr `npm run test:e2e` (9 specs en `tests/e2e/`).
  3. Verificar visualmente en navegador (sin consola con errores OWL).
- Si un `<menuitem>` no aparece en la UI tras `-u`, verificar primero con `ir.ui.menu.load_menus(False)` en `odoo shell` inline; si está en el payload, no tocar XML — revisar puerto `:8090` (`wslrelay`), service worker y `localStorage`.

### Puerta D — Higiene y reporte final

1. `git status` → únicamente archivos esperados, **cero** scripts temporales (`fix_*.py`, `check_*.py`, `test_output*.txt`).
2. `git diff --stat` → tamaño coherente con el alcance.
3. Si se tomaron decisiones técnicas o nuevos aprendizajes, registrarlos en `docs/memory.md` (**sin commitear**, está en `.gitignore`).
4. **Regla de parada:** si el mismo error persiste tras 2 intentos de corrección sobre el mismo archivo, **detenerse** y reportar qué se intentó, el error exacto y los archivos tocados.
5. Commitear con Conventional Commits en inglés (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`) una vez todas las puertas estén en verde.
