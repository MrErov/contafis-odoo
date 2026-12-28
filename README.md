<p align="center">
  <img src="addons/l10n_ve_compliance_manager/static/description/icon.png" width="120" alt="ContaFis"/>
</p>

<h1 align="center">ContaFis</h1>

<p align="center">
  <strong>Cumplimiento fiscal venezolano en Odoo 19.</strong><br/>
  Módulo para contadores y firmas que gestionan varias empresas desde una
  sola instancia.
</p>

<p align="center">
  <a href="https://github.com/MrErov/contafis-odoo/actions/workflows/ci.yml"><img src="https://github.com/MrErov/contafis-odoo/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI Passing"/></a>
  <img src="https://img.shields.io/badge/Tests-474%20passing-brightgreen?style=flat-square" alt="474 tests passing"/>
  <img src="https://img.shields.io/badge/Odoo-19.0-875A7B?style=flat-square&logo=odoo&logoColor=white" alt="Odoo 19.0"/>
  <img src="https://img.shields.io/badge/License-Proprietary-red?style=flat-square" alt="License Proprietary"/>
  <img src="https://img.shields.io/badge/Release-v1.3.0-orange?style=flat-square" alt="Release v1.3.0"/>
</p>

## 🌐 Ecosistema ContaFis

| Componente | Descripción |
|---|---|
| **Módulo Odoo (este repo)** | Gestión fiscal completa: calendario SENIAT, conciliación ISLR, libro IVA, alertas y **Bot IA integrado en Discuss**. |
| **[Asistente IA (LangGraph)](https://github.com/MrErov/contafis-assistant)** | Backend RAG con LangChain, FastAPI y ChromaDB. Demo pública disponible. |

<p align="center">
  <a href="docs/guia-usuario/guia-usuario.pdf"><strong>Guía de Usuario · 80 págs.</strong></a>
  &nbsp;·&nbsp;
  <a href="#instalación-rápida"><strong>Instalación rápida</strong></a>
  &nbsp;·&nbsp;
  <a href="specs/"><strong>Especificaciones</strong></a>
</p>

---

ContaFis es un módulo **Odoo 19.0** para la gestión fiscal, parafiscal y
documental de empresas venezolanas. Centraliza clientes, vencimientos,
cartelera documental, alertas, libro de compras/ventas, planilla IVA 99030 y
conciliación ISLR.

<p align="center">
  <img src="docs/guia-usuario/assets/screenshots/readme-hero.png" alt="Panel multi-cliente de ContaFis" width="100%"/>
</p>

## Contexto

ContaFis está pensado para contadores que administran varios clientes.
Centraliza vencimientos, documentos, libros y alertas por empresa para reducir
la consolidación manual entre hojas de cálculo, correos y carpetas.

---

## Características principales

| | |
|---|---|
| **Calendario SENIAT e ISLR**<br/>Vencimientos SENIAT por RIF, tablas ISLR, feriados bancarios y corrimiento a día hábil. | **Conciliación ISLR**<br/>Importación desde Excel, recálculo y reporte PDF. |
| **Multiempresa**<br/>Aislamiento de clientes, obligaciones y conciliaciones por compañía y contador. | **Alertas**<br/>Email y WhatsApp vía `wa.me`. |
| **Bandeja y análisis**<br/>Vencimientos, acciones masivas, KPIs, gráfico y pivote. | **Importadores Excel**<br/>Libro de compras/ventas, cartelera y planilla IVA 99030. |
| **Factura Física Rápida**<br/>Carga de compras desde talonario o máquina fiscal. | **Reportes PDF**<br/>Cumplimiento y planilla IVA. |
| **Batch de 20 recibos**<br/>Digitalización secuencial con progreso en vivo, manejo de errores y reintento de filas fallidas. | **Digitalización IA**<br/>Extracción de datos de facturas y recibos con el asistente fiscal. |
| **Asistente Fiscal (Bot IA)**<br/>Integrado en Odoo Discuss, conecta con el backend LangChain RAG para consultas fiscales en lenguaje natural. | **Flujo E2E**<br/>9 escenarios Playwright (login, factura física, libro, planilla IVA, multi-compañía y digitalización) integrados al CI. |

---

## Multi-compañía

ContaFis está blindado para contadores que operan varias empresas desde una
sola instancia. El aislamiento se aplica en todos los flujos:

- **Wizards**: importación Excel, digitalización, factura física, libro de
  compras/ventas y planilla IVA resuelven con `with_company` y
  `allowed_company_ids`, incluso cuando la compañía activa no es la del registro.
- **Datos**: reglas `ir.rule` por compañía, dominios de `company_id` en las
  vistas y resolución de many2one con política explícita por modelo.
- **Retenciones**: secuencia `l10n.retention` aislada por compañía y
  `generate_retentions` propaga el `company_id` de la factura, no el del
  contexto de ejecución.
- **Cobertura**: 29 tests dedicados (`test_multi_company_*.py`) sobre
  importación genérica, ISLR, digitalización, factura física, retenciones,
  navegación y dominios entre compañías.

---

## Capturas

| Bandeja de vencimientos | Análisis de obligaciones |
|:---:|:---:|
| ![Bandeja de vencimientos](docs/guia-usuario/assets/screenshots/11-01-bandeja-acciones.png?v=2) | ![Análisis de obligaciones](docs/guia-usuario/assets/screenshots/11-04-analisis-pivote.png?v=2) |

| Cartelera fiscal documental |
|:---:|
| ![Cartelera fiscal](docs/guia-usuario/assets/screenshots/09-01-cartelera-status.png?v=2) |

| Calendario SENIAT | Factura Física Rápida |
|:---:|:---:|
| ![Calendario SENIAT](docs/guia-usuario/assets/screenshots/08-01-calendario-tablas.png?v=2) | ![Factura Física Rápida](docs/guia-usuario/assets/screenshots/04-06-bases-iva.png?v=2) |

> Estas son 6 capturas destacadas. La guía incluye 45 capturas del flujo
> completo: alta de clientes, facturas, libro, planilla IVA, retenciones,
> calendario, cartelera, alertas y digitalización por lote.

---

## Documentación

- **[Guía de Usuario (PDF · 80 páginas)](docs/guia-usuario/guia-usuario.pdf)** —
  recorrido paso a paso con capturas, preguntas frecuentes, glosario y
  limitaciones.
- **[Especificaciones por capacidad](docs/capacidades/)** — una spec
  autocontenida por módulo funcional.
- **[Especificaciones Poseidon](specs/)** — specs ejecutables (`*.spec.md`)
  gestionadas con `poseidon-agent` (auditoría ciega, TDD y control de drift).
- **[CHANGELOG](CHANGELOG.md)** — evolución y fixes por fase.
- **[Limitaciones conocidas](docs/guia-usuario/anexo-limitaciones.md)** —
  alcance actual y pendientes.

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| ERP | **Odoo 19.0 Community** |
| Base de datos | **PostgreSQL 15** |
| Runtime | **Python 3.10+** |
| Infraestructura | **Docker + Docker Compose** |
| Testing E2E | **Playwright** (9 escenarios de navegador) |
| CI/CD | **GitHub Actions** (lint + backend + E2E) |
| Metodología | **Poseidon (`specs/*.spec.md`) + Lightweight** |

El desarrollo se guía por especificaciones ejecutables en `specs/` (fases
deterministas de `poseidon-agent`), un contrato de agentes (`AGENTS.md`) y
pruebas como criterio de cierre. Cada cambio grande pasa auditoría ciega, TDD
y verificación de drift antes de cerrarse en verde.

---

## Instalación rápida

Requisitos: Docker Desktop y Docker Compose.

```bash
git clone https://github.com/MrErov/contafis-odoo.git
cd contafis-odoo

mkdir -p config/odoo.conf
cp odoo.conf.example config/odoo.conf/odoo.conf
# Edita config/odoo.conf/odoo.conf y cambia admin_passwd y db_password

docker compose up -d

docker compose run --rm web odoo -d contea \
  -i l10n_ve_compliance_manager --stop-after-init --workers 0
```

Abre **http://localhost:8090** en el navegador. Para actualizar el módulo tras
un `git pull`:

```bash
docker compose run --rm web odoo -d contea \
  -u l10n_ve_compliance_manager --stop-after-init --workers 0
```

---

## Verificación

**474 tests de backend pasando** (`TransactionCase` y `HttpCase`) + **9 E2E** (Playwright).

```bash
# Backend
docker compose run --rm web odoo -d contea \
  -u l10n_ve_compliance_manager \
  --test-enable --stop-after-init --workers 0 \
  --test-tags /l10n_ve_compliance_manager

# E2E (con Odoo corriendo en http://localhost:8090)
npm install
npm run test:e2e
```

La suite cubre calendario SENIAT, tablas ISLR, generación idempotente,
seguridad por contador, multiempresa (aislamiento cruzado en wizards,
retenciones y secuencias), retenciones, libro de compras/ventas, planilla IVA,
conciliación ISLR y su PDF.

---

## Roadmap

- [x] Backend, calendario SENIAT, alertas, bandeja, retenciones y cartelera.
- [x] Libro de compras/ventas, planilla IVA 99030 e importadores Excel.
- [x] Bandeja de vencimientos, KPIs y aislamiento multiempresa.
- [x] Conciliación ISLR con importador Excel y reporte PDF.
- [x] Asistente Fiscal (Bot IA) integrado en Discuss con backend LangChain RAG.
- [x] Hardening multi-compañía (Specs 008 a 008-F): wizards, retenciones, secuencias y flujo E2E.
- [ ] Portal del cliente (solo lectura).
- [ ] Integración opcional con WhatsApp Business API.

---

## Autor

**Eurick Ospino** — Desarrollador

[GitHub @MrErov](https://github.com/MrErov) ·
[LinkedIn](https://www.linkedin.com/in/eurick-ospino-18a75a134/) ·
[eurickramiro.ospinovelasquez@gmail.com](mailto:eurickramiro.ospinovelasquez@gmail.com)

Contribuciones bienvenidas: abre un issue o revisa
[CONTRIBUTING.md](CONTRIBUTING.md). Reportes de seguridad:
[SECURITY.md](SECURITY.md).

---

## Licencia

Este proyecto es propietario y confidencial. Todos los derechos están reservados.
Queda estrictamente prohibido el uso comercial, la copia o la distribución de este software sin el consentimiento explícito por escrito del autor. Para consultas sobre licencias comerciales, contactar a
[eurickramiro.ospinovelasquez@gmail.com](mailto:eurickramiro.ospinovelasquez@gmail.com)
o al [perfil de GitHub @MrErov](https://github.com/MrErov).

Consulta el archivo [LICENSE](LICENSE) para el texto completo.
