# CONTEXT: e2e-testing

## Purpose
Pruebas end-to-end con Playwright contra una instancia Odoo levantada, cubriendo login, wizards, regeneración del libro, planilla IVA, multi-compañía y factura física.

## Responsibilities
- Specs E2E en `tests/e2e/` y helpers de login/navegación (`tests/e2e/helpers/odoo.js`).
- Configuración de Playwright (timeouts, reporters, baseURL vía `ODOO_URL`).
- Captura de screenshots para la guía de usuario (`scripts/capture-screenshots.js`).

## Public interface
- `npm run test:e2e`, `test:e2e:headed`, `test:e2e:ui`, `test:e2e:report`
- Specs: `smoke.spec.js`, `wizard_physical_invoice.spec.js`, `regenerate_book.spec.js`, `vat_return.spec.js`, `multi_company.spec.js`

## Dependencies
- Internal: `devops` (stack Docker levantado y base con demo/seed), `vat-book`, `compliance-clients`
- External: `@playwright/test` (devDependency)

## Persistence / State
- Artefactos en `playwright-report/` y `test-results/` (incluidos en el working tree).

## Commands
- Build: `npm install`
- Test: `npm run test:e2e`
- Run: `npm run test:e2e:report`

## Gotchas / Observed tech debt
- Depende de `ODOO_URL` (default `http://localhost:8090`) y de datos sembrados (`demo/seed_demo_data.py`).
- Existe un resultado fallido versionado en `test-results/wizard_physical_invoice-.../`.
- Solo un navegador (`chromium`), `workers: 1`, sin paralelismo.

## Last updated
2026-12-28 (skill 0.1.0)
