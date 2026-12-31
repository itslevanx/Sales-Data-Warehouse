# Sales Data Warehouse

**Ingeniería de datos y Business Intelligence | Python · SQL · PostgreSQL · Power BI**

Proyecto end-to-end para transformar transacciones minoristas en indicadores comerciales confiables. Genera fuentes sintéticas, valida y limpia transacciones, carga un modelo dimensional y publica resultados localmente en un dashboard interactivo. No necesita servicios de almacenamiento de pago, APIs ni datos de personas.

**Python 3.11+ · Modelo estrella · Datos 100 % sintéticos**

## Informe de Power BI

![Informe de ventas en Power BI Service](docs/power-bi-report.jpg)

Informe creado en Power BI Service a partir del CSV sintético. Incluye ventas netas, margen bruto, unidades, evolución mensual y distribución por categoría y región.

## Dashboard de ventas local

![Dashboard de ventas](docs/dashboard.jpg)

[Vista móvil](docs/mobile.jpg) · Datos sintéticos de 2026.

Abre [dashboard/index.html](dashboard/index.html) desde tu computadora después de descargar el repositorio. El panel funciona sin servidor, incluye filtro de región, canal, categoría y fechas, además de exportación de las líneas seleccionadas.

## Problema

Un comercio con distintas tiendas y canales necesita responder cuánto vende realmente tras los descuentos, qué productos aportan margen y cómo evoluciona el negocio. Contar líneas como pedidos o calcular margen mediante un promedio simple conduce a conclusiones incorrectas.

## Arquitectura

```mermaid
flowchart LR
  A[CSV sintéticos: ventas / productos / tiendas] --> B[Python: extracción y validación]
  B --> C[Normalización, deduplicación, importes en céntimos]
  B --> Q[Reporte de calidad y cuarentena]
  C --> D[(SQLite o PostgreSQL local)]
  D --> E[Vista SQL sales_flat]
  E --> F[Dashboard HTML local]
  E --> G[CSV para Power BI]
```

```mermaid
erDiagram
  DIM_DATE ||--o{ FACT_SALES : fecha
  DIM_PRODUCT ||--o{ FACT_SALES : producto
  DIM_STORE ||--o{ FACT_SALES : tienda
  DIM_DATE {
    int date_key PK
    date sale_date
    int year
    int month
  }
  DIM_PRODUCT {
    string product_id PK
    string product_name
    string category
  }
  DIM_STORE {
    string store_id PK
    string region
    string channel
  }
  FACT_SALES {
    string line_id PK
    string order_id
    int date_key FK
    string product_id FK
    string store_id FK
    int quantity
    long net_cents
    long margin_cents
  }
```

## Ejecutar en Mac, Windows o Linux

Requisito: Python 3.11 o superior. La ruta SQLite utiliza únicamente la biblioteca estándar de Python y no necesita conexión a Internet ni dependencias.

```bash
python3 -m warehouse demo
python3 -m unittest discover -s tests -v
```

Abre `dashboard/index.html` en tu navegador. También puedes servir el directorio únicamente en tu máquina:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory dashboard
```

Abre http://127.0.0.1:8000 y detén el servidor con Ctrl+C. El comando `demo` crea las fuentes ficticias y ejecuta el ETL completo. Para regenerar fuentes con otro tamaño o repetir únicamente el procesamiento:

```bash
python3 -m warehouse generate --orders 3000 --seed 2027
python3 -m warehouse run
```

La base local `data/warehouse.sqlite3` se excluye de Git, pero las fuentes, salida y dashboard del ejemplo reproducible están incluidos.

### PostgreSQL local (opcional, Docker)

Requiere Docker y el adaptador Psycopg. La descarga inicial de la imagen y dependencias utiliza Internet; luego la ejecución, el almacenamiento y las consultas se hacen localmente. Nunca se publica la base por internet: puerto enlazado únicamente a `127.0.0.1`.

1. Copia `.env.example` a `.env` y pon una contraseña local propia. No compartas el archivo.
2. En una Mac sin Python moderno, puedes ejecutar el pipeline completo con Docker Desktop (Apple Silicon incluido):

```bash
docker compose up -d --wait postgres
docker compose --profile tools run --rm --build etl
docker compose --profile tools run --rm etl python -m unittest discover -s tests -v
docker compose stop
```

Como alternativa, utiliza un entorno virtual local con Python 3.11 o superior. Ejecuta los siguientes comandos:

```bash
docker compose up -d --wait
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-postgres.txt
```

3. Configura `WAREHOUSE_DSN` en tu terminal usando tu contraseña local (codifica caracteres reservados si utilizas una URL de conexión).

```bash
export WAREHOUSE_DSN="$(python -c 'from getpass import getpass; from psycopg.conninfo import make_conninfo; print(make_conninfo(host="127.0.0.1", port=5435, dbname="sales_warehouse", user="warehouse", password=getpass("Contraseña local: ")))')"
python -m warehouse demo
unset WAREHOUSE_DSN
docker compose stop
```

PowerShell: usa `python -m venv .venv`, `.venv\Scripts\Activate.ps1` y define temporalmente `$env:WAREHOUSE_DSN`. Para consultar KPI usa [sql/analytics.sql](sql/analytics.sql). El puerto y volumen son locales; `stop` conserva datos. Evita `down -v` si quieres conservarlos.

### Power BI Web en Mac

**Informe creado y verificado en Power BI Service, sin Power BI Desktop.** [Guía de Power BI web: importación, medidas DAX y diseño del reporte](docs/power-bi-web.md). Este paso es opcional porque Power BI Service aloja los datos importados en Microsoft; no se usa para la ejecución local. Puede requerir cuenta organizacional y permisos. El panel HTML no necesita cuenta ni suscripción.

## Resultado reproducible de ejemplo

Semilla 2027; 2,400 pedidos ficticios de 2026, 14 productos y 7 tiendas/canales.

| Indicador | Resultado |
| --- | ---: |
| Filas extraídas | 4,123 |
| Líneas válidas cargadas | 4,117 |
| Duplicados exactos descartados | 3 |
| Filas inválidas en cuarentena | 3 |
| Ventas netas | S/ 871,801.75 |
| Margen bruto | S/ 361,320.25 |
| Margen bruto sobre ventas | 41.45 % |
| Pedidos únicos | 2,400 |
| Unidades vendidas | 7,228 |
| Ticket promedio | S/ 363.25 |

Consulta `data/export/quality.json` para las cifras exactas y `data/export/rejected.csv` para los rechazos.

## Diseño y decisiones

- Grano de hechos: línea de pedido. Pedido como dimensión degenerada; dimensiones fecha, tienda y producto.
- Moneda: céntimos enteros, redondeo de descuentos explícito y métricas reconciliables.
- Carga de instantánea completa, transaccional, reproducible e idempotente; no duplica registros al repetir.
- Validación y cuarentena de datos inconsistentes, claves foráneas e índices SQL.
- Exportación plana para Power BI web sin conexión a un servicio de base de datos remoto.
- Visualización HTML/JavaScript local sin bibliotecas externas ni solicitudes de red.

El alcance implementa dimensiones tipo 1 y un ETL por lotes, no CDC, SCD tipo 2 ni actualización en tiempo real. Las cifras no incluyen impuestos, devoluciones o gastos operativos. No es un sistema contable.

## Pruebas

```bash
python -m unittest discover -s tests -v
```

Las seis pruebas estándar cubren calidad, integridad, conciliación financiera, consulta SQL, idempotencia, IDs conflictivos, consistencia de pedido y rollback. Las pruebas usan bases temporales SQLite. Tres pruebas adicionales de la lógica DOM (sin navegador) usan Node.js: `node --test tests/dashboard.test.cjs`. Se incluye una prueba opcional del navegador con Playwright en `tests/check_dashboard.py` (instala Playwright y Chromium en tu entorno; la interacción equivalente fue verificada en Chromium sobre Mac Apple Silicon).

PostgreSQL 17 se ejecutó y verificó en Docker Desktop de Mac Apple Silicon: 4,117 filas de hechos, S/ 871,801.75 de ventas y S/ 361,320.25 de margen conciliados directamente con SQL. Se verificaron filtros, reinicio, descarga CSV y diseño móvil sin desbordamientos. El informe de Power BI Service se creó y se exportó a PDF con los mismos datos sintéticos; la guía incluye los pasos y medidas DAX opcionales.

Para regenerar la imagen **estática** de resumen con los datos actuales, instala `requirements-preview.txt` y ejecuta `python tools/render_preview.py`.

## Estructura

- `warehouse/`: generador, ETL y CLI.
- `sql/`: esquema dimensional y consultas analíticas.
- `data/raw/`: fuentes sintéticas reproducibles.
- `data/export/`: resultados listos para explorar y control de calidad.
- `dashboard/`: panel interactivo autónomo.
- `docs/`: guía de Power BI web y [diccionario de datos](docs/data-dictionary.md).
- `tests/`: pruebas reproducibles.

Proyecto de portafolio de Leonardo Sullón (itslevanx).
