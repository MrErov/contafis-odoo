---
name: contafis-excel-parsers
description: >-
  Contrato técnico de los importadores y exportadores Excel (`openpyxl`) de
  ContaFis (`l10n.ve.import.wizard`, `l10n.ve.import.line`,
  `l10n.ve.vat.book.export.wizard` y `l10n.ve.islr.reconciliation`): detección
  dinámica de encabezados, validación en 3 niveles, upsert idempotente con
  aislamiento multi-compañía y pruebas round-trip. Usar al agregar nuevos
  `import_type` (p. ej. asientos `account.move`) o modificar parsers/exports.
---

# Contrato de Importadores y Exportadores Excel en ContaFis

Arquitectura y reglas que deben cumplir todos los flujos `.xlsx` en `l10n_ve_compliance_manager`. Usar en conjunto con el skill `xlsx` para detalles de `openpyxl`.

## 1. Modelos del motor de importación

- `l10n.ve.import.wizard` (`TransientModel`): carga archivo, mapeo, plantillas descargables, parseo y ejecución.
- `l10n.ve.import.mapping` (`TransientModel`): mapeo columna Excel → campo destino (`field_name`, `field_type`, `required`, `relation_model`).
- `l10n.ve.import.line` (`TransientModel`): unifica preview y resultado (`data` JSON, `state`, `record_id` `Reference`, `error_msg`).
- `l10n.ve.import.log` (`Model`): auditoría persistente de conteos y registros creados/actualizados.

**Regla crítica de UX:** el campo binario `file` en `l10n.ve.import.wizard` **NO lleva `required=True` en el modelo** (solo en la vista/acción), porque el cliente web bloquearía el botón «Descargar Plantilla» con `Missing required fields`.

## 2. Parseo robusto de Excel real

Los libros reales de contadores venezolanos tienen variaciones entre meses y hojas. Todo parser nuevo debe seguir estos patrones:

- **Detección dinámica de hoja y fila de headers:** usar `_detect_vat_book_sheet()`, `_detect_header_row()`, `_normalize_header()` (elimina HTML como `<br>`, tildes y espacios) o `_detect_cartelera_structure()`.
- **Sniffing por contenido cuando los headers cambian:** en cartelera fiscal los meses distintos de enero mueven la columna RIF; detectar por patrón RIF (`[VEJPG]`) sobre filas de datos y mapear columnas C01..C36 por posición para evitar colisiones de nombres duplicados.
- **Números venezolanos:** pasar siempre por `_parse_number(value)` (soporta separadores locales, vacíos y strings numéricos).
- **Multi-hoja en un upload:** patrón `vat_book_both` — inyectar metadatos internos con prefijo `_` en `line.data` (ej. `_book_type`, `_rate_type`) para distinguir el destino por fila.
- **Multi-tasa por factura:** generar una `l10n.ve.vat.book.line` por cada alícuota presente en la misma factura y dividir retenciones (`to_vendor`, `to_third`, `by_buyer`).

## 3. Pipeline de validación en 3 niveles (`l10n.ve.import.line`)

Ejecutar siempre en orden estricto antes de importar:

1. **Nivel 1 — Sintaxis (`_validate_syntax`):** obligatorios, fechas (`fields.Date.to_date`), números (`_parse_number`), enteros y RIF (`_validate_rif`).
2. **Nivel 2 — Referencial (`_validate_reference`):** delega en `wizard._resolve_many2one(relation_model, field_name, value)` usando `M2O_LOOKUPS`:
   - `company: 'shared'` → `[False, company.id]`
   - `company: 'exact'` → `company.id`
   - Fast-path: si el valor ya es `int` (ID resuelto), aceptarlo sin fallar.
   - Para `account.move`, exigir factura `posted` y con `partner_id`.
   - No muta ni resuelve IDs persistentes aquí; solo valida existencia.
3. **Nivel 3 — Negocio (`_validate_business`):** reglas fiscales/semánticas (rangos, coherencia de montos, duplicados).

## 4. Upsert idempotente y multi-compañía (`action_import`)

- Arrancar siempre con `self = self.with_company(self.company_id)`.
- Modos soportados:
  - `strict`: cualquier fila en `error` aborta con `UserError` (rollback total).
  - `lax`: procesa con savepoints por fila, registra `error_msg` en fallidas y continúa.
- `_get_import_target(line, values)` define `(model_name, unique_domain)` incluyendo siempre el filtro de `company_id` para evitar colisiones entre empresas.
- `_upsert_record(model_name, values, unique_domain)` busca con `limit=1` → `write` si existe, `create` si no.
- Registrar el resumen en `_create_import_log(...)` y poblar `record_id` (`Reference`) en las líneas procesadas.

## 5. Exportación y round-trip

- Proteger campos opcionales al exportar (ej. `company.vat or ''`, nunca escribir `False` literal en celdas).
- Todo nuevo exportador `.xlsx` debe tener test de **round-trip** (exportar → reimportar → validar totales idénticos) y prueba contra fixture real si existe en `addons/l10n_ve_compliance_manager/tests/fixtures/`.

## 6. Checklist para agregar un nuevo `import_type`

1. Añadir valor en `import_type` y plantilla en `_get_import_templates()`.
2. Añadir modelo en `ImportLine._get_reference_models()` y lookup en `M2O_LOOKUPS` si aplica.
3. Implementar parser + validaciones de 3 niveles + rama en `_get_import_target()` / `action_import()`.
4. Cubrir con tests unitarios: sintaxis, referencia multi-compañía, modo `strict` y `lax`, idempotencia del upsert y fixture real.
