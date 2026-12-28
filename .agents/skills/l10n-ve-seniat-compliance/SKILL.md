---
name: l10n-ve-seniat-compliance
description: >-
  Reglas fiscales venezolanas e invariantes de negocio de ContaFis
  (`l10n_ve_compliance_manager`): validación RIF módulo 11, tablas del
  calendario SENIAT (`a1`, `a2`, `est_islr`, `ret_islr`), corrimiento a día
  hábil bancario, Libro de Compras/Ventas, Planilla IVA Forma 99030 y
  aislamiento multi-compañía/contador. Usar antes de modificar modelos,
  cómputos fiscales, reportes o reglas `ir.rule` del módulo.
---

# Reglas Fiscales SENIAT e Invariantes de ContaFis

Referencia operativa de las reglas de dominio propias de `l10n_ve_compliance_manager`. Complementa a `calcular-retencion-venezuela` y a las specs en `docs/capacidades/`.

## 1. Validación de RIF venezolano (Módulo 11)

Implementada en `l10n.ve.import.wizard._validate_rif(rif)`:

- Formato aceptado tras limpiar `-`, `.` y espacios: `^([JVEGP])(\d{9})$`.
- Pesos fijos sobre los primeros 8 dígitos: `[3, 2, 7, 6, 5, 4, 3, 2]` (la letra solo valida prefijo, no entra en la suma).
- Dígito verificador: `dv = 11 - (sum % 11)`; si `dv == 10` → `0`; si `dv == 11` → `1`. Debe coincidir con el 9no dígito.
- **Borde crítico en vencimientos:** `client.rif_last_digit` devuelve `0` tanto para RIF terminado en `0` como para RIF vacío; antes de consultar calendario, verificar `any(c.isdigit() for c in (client.rif or ''))` y devolver `False` si no hay dígitos.

## 2. Calendario SENIAT y cálculo de vencimientos (`l10n.ve.obligation`)

Modelos: `l10n.ve.seniat.calendar.table` (`UNIQUE(year, code)`), `l10n.ve.seniat.calendar` (`UNIQUE(table_id, month, rif_digit)`) y `l10n.ve.bank.holiday`.

- **Códigos de tabla (`seniat_table_code`):** `none`, `a1` (1ra quincena, `month_offset='0'`), `a2` (2da quincena, `month_offset='1'`), `est_islr` (Estimadas ISLR, `month_offset='0'`, meses `6,9,12`), `ret_islr` (Retenciones ISLR, `month_offset='1'`, mensual).
- **Precedencia en `_resolve_due_date(month, year, today)`:**
  1. Si `due_date_override` está activo, no sobrescribir `due_date`.
  2. Si `seniat_table_code != 'none'`:
     - `est_islr` y `ret_islr` **siempre** resuelven por tabla sin exigir `client.is_spe` (`_quincena_table_code` nunca las remapea a `a1`/`a2`).
     - Para `a1`/`a2`: si `client.is_spe` usa tabla (`q1 → a1`, `q2 → a2`); si no es SPE usa día 15 del mes objetivo (`_resolve_day_15`).
  3. Sin tabla configurada: aplica `due_day_rule` (`dia_fijo`, `1-15` vía tabla `a1` en BD, `primeros_5_dias_habiles`, `ultimo_digito_rif`).
- **Corrimiento bancario (`_shift_to_next_banking_day`):** si cae sábado, domingo o en `l10n.ve.bank.holiday`, **solo avanza** al próximo día hábil (nunca retrocede).
- **Cron idempotente (`_cron_generate_obligations`):** usa `@api.model`, genera ventana mes actual + próximo, indexado por `_client_type_period_idx`, y emite alerta `calendar_missing` si falta la tabla del año.
- **Datos XML:** las tablas 2026 y feriados van con `noupdate="1"` para preservar correcciones del contador.

## 3. Libro de Compras/Ventas y Planilla IVA 99030

- **Libro (`l10n.ve.vat.book.line`):**
  - Mapeo de tasas centralizado en `RATE_TYPE_FIELDS`: separa base nacional (`base_general`/`vat_general`) de importaciones (`base_import_16`/`vat_import_16`, `op_code='31'`).
  - El hook automático en `account.move._post()` **solo** genera líneas cuando la compañía tiene país fiscal `VE` (`account_fiscal_country_id`).
  - Conservar trazabilidad editable (`source`, `modified_by`, `is_manually_modified`): los datos del contador nunca se bloquean permanentemente.
- **Planilla IVA 99030 (`l10n.ve.vat.return`):**
  - Constraint `UNIQUE(company_id, period_month)` con `models.Constraint` (no `_sql_constraints`).
  - Los totales (`item_46`, `item_47`, `item_49`, `item_35`, `item_36`, `item_39`, `item_53`, `item_60`) **no son campos ORM computed**: llamar `action_load_from_book()` y `action_calculate()` tras crear o modificar ítems.
  - `item_35` suma solo bases; el excedente `item_60` se arrastra a `item_20` del mes siguiente.

## 4. Conciliación ISLR (`l10n.ve.islr.reconciliation`)

- Constraint único por cliente + compañía + año.
- Identidad contable: `contabilidad = fiscal + no_deducible` (tolerancia `0.01`).
- Totales y monto a pagar (`34% × utilidad neta fiscal`) se recalculan del lado del sistema y se contrastan como advertencias no bloqueantes (incluida la regla del 10% sobre sueldos directivos).
- Al validar adjunta PDF; al revertir a borrador desvincula el PDF; escritura bloqueada mientras esté validada.

## 5. Aislamiento Multi-Compañía y Seguridad (`security/ir_rule.xml`)

- Toda consulta y operación de wizard/acción debe ejecutarse en la compañía del registro (`self.with_company(self.company_id)`), nunca asumir `self.env.company`.
- Reglas globales por compañía (`company_ids`) en clientes, obligaciones, documentos, alertas, cartelera (`cartelera.status`/`cartelera.evidence`), retenciones, libro IVA, generador del libro, planilla IVA, conciliación ISLR e historial de chat.
- Reglas por cartera (`accountant_id = user.id`) para `account.group_account_user` y `l10n_ve_compliance_accountant` (clientes, obligaciones, documentos, alertas, conciliación ISLR y cartelera), con regla paralela `[(1, '=', 1)]` para `base.group_system`.
- Secuencias de `l10n.retention` aisladas por compañía; `generate_retentions(move)` debe propagar `move.company_id`.
- **Odoo 19:** en `res.users` el campo de grupos es `group_ids` (no `groups_id`), y `res.partner.mobile` fue removido (usar `phone`).
