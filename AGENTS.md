# AGENTS.md

## Project Overview
Módulo Odoo 19.0 para gestión de cumplimiento fiscal, parafiscal y documental en Venezuela.
Multi-cliente: un contador gestiona varias empresas desde una sola instancia.
Ver SPEC.md para especificaciones técnicas completas.

## Repo Map
- `addons/l10n_ve_compliance_manager/` → Código del módulo Odoo
- `docs/` → Documentación interna (memory.md, specs/)
- `docs/constitution.md` → 6 principios innegociables. Se leen ANTES que cualquier spec o código.
- `docker-compose.yml`, `odoo.conf.example` → Setup de desarrollo
- `tests/` → Pruebas unitarias

## Build & Test Commands
```bash
# Levantar Odoo
docker compose up -d

# Instalar módulo
docker compose run --rm web odoo -d contea -i l10n_ve_compliance_manager --stop-after-init --workers 0

# Actualizar módulo
docker compose run --rm web odoo -d contea -u l10n_ve_compliance_manager --stop-after-init --workers 0

# Correr tests
docker compose run --rm web odoo -d contea \
  -u l10n_ve_compliance_manager \
  --test-enable --stop-after-init --workers 0 \
  --test-tags /l10n_ve_compliance_manager

# Ver logs
docker compose logs -f web
```

## Odoo 19.0 Conventions (OBLIGATORIO)
- Usar `<list>` NO `<tree>`
- Usar `invisible="campo != 'valor'"` NO `states` ni `attrs`
- `view_mode="list,form"`
- Sin `expand=` en search views
- `@api.depends` explícito en computed fields
- `inverse` en computed stored editables
- No usar `attrs=` ni `states=` (deprecados en Odoo 17+)

## Modos de trabajo

### Modo Poseidon (tareas grandes)
Cuándo: features nuevas, cambios fiscales/seguridad con riesgo, requisitos ambiguos, >100 líneas o eliminación de flujos completos.
Cómo: `poseidon-agent` siguiendo `poseidon-harness-driver` (`status` → `1a` con historia `--context` → `1b` `audit` → `approve` humano → `2` TDD → `3`/`observe` humano → `4` drift).
Artefactos: `specs/<slug>.spec.md` (una spec activa a la vez).

### Modo Lightweight (tareas chicas)
Cuándo: bug fix con scope claro, refactor chico, agregar 1 campo, fix de test, update de string, cambio de selector.
Cómo: explorar (solo lectura) → editar → verificar (`contafis-verification-loop`) → commit.
Artefactos: ningún `.md` nuevo. Solo código + test + commit message.

### Cómo decidir
- ¿Se describe en 1-3 oraciones? → Lightweight
- ¿Hay que explicar comportamiento nuevo a un usuario? → Poseidon
- ¿Hay decisiones con alternativas descartadas o riesgo multi-archivo? → Poseidon
- ¿Es arreglar algo acotado que ya existe? → Lightweight

## Workflow Rules
- Leer `docs/constitution.md` antes de tocar código.
- Antes de tocar código, leer `docs/capacidades/[capacidad].md` correspondiente.
- Consultar `docs/memory.md` para decisiones ya tomadas. NO preguntar lo ya resuelto.
- **Actualizar `docs/memory.md` con decisiones, aprendizajes y pendientes nuevos. NO commitear (es local, está en .gitignore).**
- NO tocar archivos fuera de `addons/l10n_ve_compliance_manager/` sin autorización.
- NO commitear secrets (`odoo.conf`, `.env`, `filestore/`).
- Commits en inglés con Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.

## Skills Disponibles
- `odoo-code-review`: revisar código contra guías Odoo
- `odoo-grill-me`: stress-test de planes Odoo
- `calcular-retencion-venezuela`: lógica ISLR/IVA/IGTF (creado)

## Memory
Consultar `docs/memory.md` para:
- Estado actual del proyecto
- Decisiones técnicas tomadas
- Convenciones específicas
- Pendientes

## Reference Files
- `SPEC.md` → índice de capacidades
- `docs/capacidades/01-calendario-seniat.md` → vencimientos
- `docs/capacidades/02-gestion-alertas.md` → alertas
- `docs/capacidades/03-cartelera-fiscal.md` → documentos
- `docs/capacidades/04-retenciones.md` → retenciones
- `docs/capacidades/05-dashboard-reportes.md` → dashboard y reportes
- `docs/capacidades/06-importacion-excel.md` → importación desde Excel
- `docs/capacidades/07-cartelera-excel.md` → cartelera desde Excel
- `docs/capacidades/08-evidencias.md` → evidencias fotográficas
- `docs/capacidades/09-libro-compras-ventas.md` → libro compras/ventas
- `docs/capacidades/10-importacion-libro-compras-ventas.md` → importación libro
- `docs/memory.md` → decisiones y contexto

## Anti-patterns (PROHIBIDO)

Estas prácticas están terminantemente prohibidas en este repositorio.
Cualquier agente que las ejecute debe revertir su cambio inmediatamente.

### 1. Scripts temporales

- ❌ NO crear archivos `fix_*.py`, `patch_*.py`, `temp_*.py`, `test_*.py` en la raíz.
- ❌ NO crear scripts que modifiquen otros archivos vía `open().write()`.
- ❌ NO crear archivos fuera de `addons/l10n_ve_compliance_manager/` sin autorización.

Si un archivo tiene un error de sintaxis o lógica, edítalo DIRECTAMENTE
con la herramienta `edit`. No crees un script intermedio.

### 2. Loops de "arreglar → fallar → arreglar"

Si intentas arreglar algo y sigue fallando después de 2 intentos:
-  DETENTE inmediatamente.
-  Reporta al usuario: qué intentaste, qué falló, qué archivos tocaste.
-  Espera instrucciones. NO sigas intentando.

Continuar en un loop genera:
- Scripts temporales basura.
- Cambios que rompen el working tree.
- Pérdida de tiempo.

### 3. Declarar errores como "pre-existentes" sin verificar

Antes de decir "este error ya existía", verifica con:
- `git stash` + correr tests + `git stash pop` (aislar el cambio).
- `git log` para confirmar el estado del último commit.
- `git diff` para ver exactamente qué tocaste.

Si el número de tests verdes BAJA, es regresión tuya. NO lo disfraces.

### 4. Dejar cambios sin commitear

- ❌ NO terminar una tarea con `git status` mostrando cambios sin commitear.
- ❌ NO dejar fixes aplicados sin commitear "para después".
- ✅ Cada sub-tarea termina con COMMIT INMEDIATO si los tests pasan.

Razón: un `git checkout -- <path>` durante un revert borra cambios sin
commitear. Se perdió trabajo real por esta razón en Fase 2B.

### 5. Archivos de output y rutas externas

- ❌ NO escribir archivos de output a disco (`test_output*.txt`, `result*.log`).
- ❌ NO intentar acceder a rutas fuera del proyecto (`C:\tmp\`, `/tmp/`).
- ❌ NO modificar `models/` si la tarea es solo de tests.
- 🛑 Si un comando falla, DETENERSE. NO crear variantes (`test_output2.txt`, etc.).

### 6. Diagnóstico sin archivos temporales

Cuando necesites diagnosticar un problema en Odoo:
- ✅ USA `docker compose run --rm web odoo shell -d <db> --no-http << 'EOF' ... EOF`
  (stdin, sin archivos)
- ✅ USA `docker compose exec db psql -U odoo -d <db> -c "..."`
- ❌ NO crees archivos `.py` de diagnóstico (`check_*.py`, `diag_*.py`, `deep_*.py`)
- ❌ NO crees archivos `fix_*.py` ni `install_*.py`
- Si te encuentras creando un archivo de diagnóstico, DETENTE. Usa shell inline.

Motivo: en una sesión se crearon 14 archivos temporales contaminando el repo.

## Workflow de sub-tareas

Para tareas grandes (>100 líneas), dividir en sub-tareas de máximo 1-2 horas.
Cada sub-tarea:

1. **Alcance:** UNA sola cosa a implementar.
2. **Prompt corto:** menos de 50 líneas de especificación.
3. **Verificación:** correr tests al finalizar.
4. **Commit:** SIEMPRE commitear si los tests pasan.
5. **Esperar confirmación** antes de la siguiente sub-tarea.

Ejemplos bien divididos:
- "Implementar _validate_reference() en import_line.py"
- "Añadir botón Validar al wizard"

Ejemplo mal dividido:
- "Implementar motor completo con 4 importadores, validación 3 niveles
  y tests de integración" (demasiado grande)

Si una sub-tarea genera más de 200 líneas de código nuevo, está mal dividida.

## Verificación obligatoria antes de declarar éxito

Antes de decir "tarea completada":

1. `git status` → solo los archivos esperados están modificados.
2. `git diff --stat` → cantidad de cambios coherente.
3. Correr tests:
docker compose run --rm web odoo -d contea
-u l10n_ve_compliance_manager
--test-enable --stop-after-init --workers 0
--test-tags /l10n_ve_compliance_manager 2>&1 | grep -E "failed|tests when"

4. Confirmar: `0 failed, 0 error(s) of N tests` donde N >= último valor conocido.
5. Si N < valor anterior → REGRESIÓN. Revertir con `git checkout` y avisar.

### Conteo de tests — fuente oficial
El ÚNICO conteo válido es el que reporta Odoo:
`odoo.tests.result: 0 failed, 0 error(s) of N tests`
NO usar `grep -c "def test_"`. NO inventar cifras. Si el agente reporta
un número distinto al de Odoo, es error del agente.

Reportar al usuario:
- Lista de archivos modificados
- Conteo de tests (antes / después)
- Diff stat
- Cualquier warning nuevo en los logs

## Reglas estrictas

- Añadir al FINAL del archivo, no en medio.
- Asegurar nueva línea final (`\n` al terminar).
- NO modificar la sección Anti-patterns existente.

## Anti-patterns aprendidos en Fase E2

### 7. Archivos temporales (reiterado)
En 2 sub-tareas se crearon 8 archivos `fix_*.py`, `debug.py`,
`check_*.py` en la raíz. Cualquier agente que los cree debe:
- DETENERSE
- Borrarlos con `rm`
- Reportar el incidente

### 8. OWL / kanban templates
- ❌ `kanban_image()` no existe en Odoo 19. Usar URL directa
  `/web/image/<model>/<id>/<field>`.
- ❌ `t-out` no funciona en `<t t-name="card">` de kanban. Usar
  `<field name="..."/>` directo.
- ❌ `widget="image"` sobre campos related non-stored causa OWL
  crash. Usar `<img>` con URL construida.
- ✅ El patrón correcto se ve en `addons/web/views/res_partner_views.xml`.

### 9. Verificación visual obligatoria
Cuando se tocan vistas kanban, el agente debe:
- Reiniciar contenedor (`docker compose restart web`).
- Upgrade CLI.
- Abrir el navegador con Ctrl+Shift+R.
- Reportar captura o descripción.
Sin captura, "funciona" no es válido.

## Bug conocido: menús y caché

Si tras `-u l10n_ve_compliance_manager` un menuitem no aparece en la UI:

1. NO teories. Verifica primero con:
   docker compose run --rm web odoo shell -d contea --no-http << 'EOF'
   import json
   menus = env['ir.ui.menu'].with_user(env.ref('base.user_admin')).load_menus(False)
   print("Menú en payload:", 'Importar desde Excel' in json.dumps(menus, default=str))
   EOF

2. Si el menú SÍ está en el payload → NO es bug de código:
   - docker compose restart web
   - Cerrar navegador completamente + incógnito nueva

3. NO intentes: quitar groups=, editar XML, reinstall, limpiar assets.
   Ninguna de esas teorías arregla el problema real.

## Diagnóstico real (2026-10-03): menú no visible en navegador

Regla de oro: si `load_menus`/`load_web_menus` en el ORM incluye el menuitem
con su `action_id` correcto, el backend está bien. NO tocar XML, groups ni
vistas. El fallo está en la capa navegador ↔ servidor. Orden de comprobación:

1. **¿Quién sirve el puerto?** `netstat -ano | findstr :8090`. Si el PID es
   `wslrelay`, hay un Odoo dev-server corriendo DENTRO de WSL que compite con
   el contenedor. Matarlo: `wsl.exe -e bash -lc "pkill -f 'odoo --dev'"`.
   Verificación: petición al host con User-Agent único
   (`curl -A DSH-PROBE-<id> http://localhost:8090/web/login`) y confirmar que
   esa UA aparece en `docker compose logs web`. Si NO aparece, el navegador
   está hablando con OTRO servidor, no con el contenedor.

2. **Service worker:** Odoo registra `/web/service-worker.js` (scope `/odoo`,
   caché `odoo-sw-cache`) y puede cachear `/web/webclient/load_menus`. Un SW
   de un servidor fantasma sirve menús viejos incluso con el backend correcto.
   Limpiar desde la consola del navegador:
   ```js
   (async () => {
     for (const r of await navigator.serviceWorker.getRegistrations()) await r.unregister();
     for (const k of await caches.keys()) await caches.delete(k);
     localStorage.clear(); sessionStorage.clear();
     location.href = "/web";
   })()
   ```

3. **localStorage:** `menu_service.js` cachea los menús en
   `localStorage["webclient_menus"]` validado contra
   `localStorage["webclient_menus_version"]` vs `session.registry_hash`.
   Si el hash viejo persiste (por SW o servidor fantasma), el cliente se
   valida contra sí mismo y renderiza la caché. Un
   `localStorage.getItem("webclient_menus")` con menos nodos que el servidor
   confirma este caso.

4. **Nunca** diagnosticar este bug editando el módulo: el conteo oficial del
   payload lo dan `load_web_menus` por HTTP autenticado (73 nodos con la BD
   reparada) y por ORM. Cualquier discrepancia entre el navegador y esos dos
   números es problema de entorno (WSL/service worker/localStorage).

## Rutas (crítico)

- ✅ Usar SIEMPRE rutas Unix/WSL: /mnt/c/Users/hp/Desktop/ContaFis/...
- ❌ NUNCA usar rutas Windows: C:\Users\hp\Desktop\...
- ❌ NUNCA crear archivos cuyo nombre contenga backslashes literales

Razón: al escribir a C:\... desde WSL, los backslashes se vuelven
caracteres literales del nombre → archivos basura que contaminan el
working tree (ocurrió en esta sesión con C:UsershpDesktop...odoo.js).

Reglas:
- ❌ NO reformatear
- ✅ Editar con edit

## Anti-patterns aprendidos en Fase E2 (continuación)

### 10. Loops de micro-edits

Si llevás >2 ciclos de "editar archivo → correr test → editar archivo
→ correr test" sobre el MISMO archivo, DETENTE y reportá.

Señales de loop:
- Mismo archivo editado 3+ veces seguidas
- Cambios pequeños (+5/-5 líneas aprox)
- El test sigue fallando con el mismo error

Acción correcta:
1. Ctrl+C (no dejar correr)
2. Pegar el archivo actual + el error del test
3. Esperar instrucciones

### 11. Correr comandos en Windows

NUNCA usar `cmd /c "cd C:\... && ..."`.
SIEMPRE usar bash/WSL: `cd /mnt/c/Users/hp/Desktop/ContaFis && ...`

Razón: los paths de Windows rompen node, npm y pre-commit.

## MCP Odoo (integración activa)

El agente IA opera Odoo 19 (DB `contea`) vía MCP `FGRibreau/mcp-odoo` v0.2.1
(binario Rust, stdio) hablando la API JSON/2. Spec: `specs/002-mcp-odoo/`.

### Setup (fuera del repo)

- Binario: `C:\Users\hp\AppData\Local\mcp-server-odoo\mcp-server-odoo.exe`
  (SHA256 `C89E17B9FD445542374023512E793A36FE28AB46820357093E0C5FA4F0A33EC5`).
- Config: `C:\Users\hp\.config\opencode\opencode.jsonc` → bloque
  `mcp.servers.odoo` (global del usuario, NO en `opencode.json` del repo).
- Env: `ODOO_URL=http://127.0.0.1:8090`, `ODOO_DB=contea`,
  `ODOO_PROTOCOL=json2`, `MODEL_INCLUDE=l10n.ve.*,account.*,res.*,product.*,uom.uom`,
  `PAGE_SIZE=50`.
- Tras editar la config global: reiniciar OpenCode Desktop para recargar las
  tools `odoo_*`.

### Reglas de uso

1. **NO exponer API keys**: la key vive en la config global del usuario y en
   la env var `ODOO_API_KEY` (`setx`). NUNCA commitearla, ni pegarla en docs,
   ni mostrarla completa en logs.
2. **Anomalía de concurrencia**: el binario dispara `search_read` +
   `search_count` en paralelo (`tokio::join!`). A través del relay de puertos
   de Docker Desktop la conexión puede corromperse de forma intermitente
   (errores `unhashable type: 'dict'` en search o `Invalid field 'Count'` en
   create). **Workaround**: reintentar una vez; si persiste, usar
   `call_method` con `search_read`/`search_count` secuenciales.
3. **Herramientas disponibles**: `list_models`, `describe_model`, `search`,
   `read`, `create`, `write`, `delete`, `call_method` (8 tools).
4. El MCP es complementario a Playwright E2E y odoo shell; no los sustituye
   ni reemplaza la regla de "no archivos temporales" (usar harness inline
   si se automatiza un smoke test).

## Operaciones destructivas de git (PROHIBIDO sin confirmación)

- **NUNCA** ejecutar `git restore`, `git checkout --`, `git reset --hard` ni
  `git stash drop` sin antes mostrar el `git diff` del archivo y pedir
  confirmación explícita al usuario.
- Si el working tree tiene cambios no commiteados, tratarlos como trabajo del
  usuario hasta demostrar lo contrario.

## Pull Requests

- El título del PR debe ser descriptivo y seguir Conventional Commits.
- Formato: `<type>(<scope>): <descripción corta>` (ej. `feat(spec-007): implement digitize wizard`).
- Si el PR contiene varias tareas (T1-T3), indicarlo en el título (ej. `feat(spec-007): T1-T3 digitize wizard complete`).
- El cuerpo del PR debe referenciar las tareas completadas y el conteo de tests.
