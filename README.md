# SAP Data Pipeline: de pedido a cobro

Pipeline de datos que extrae pedidos de venta y facturas de **SAP S/4HANA Cloud** (sandbox público de SAP Business Accelerator Hub), los guarda en SQLite y los prepara para analizar ventas y cuentas por cobrar.

> Proyecto en desarrollo. Los datos son de prueba y no representan a ninguna empresa real.

## Preguntas de negocio

- ¿Qué clientes generan más ingresos?
- ¿Qué proporción de facturas sigue abierta y con cuánta antigüedad?
- ¿Cuánto tarda un pedido en facturarse? *(en desarrollo)*

## Arquitectura

```mermaid
flowchart LR
    A[APIs OData de SAP] --> B[Extracción en Python]
    B --> C[(SQLite: tablas raw)]
    C --> D[Vistas SQL de staging]
    D --> E[Modelo y dashboard - pendiente]
```

## Datos extraídos

| Tabla | Contenido | Filas |
|---|---|---|
| `raw_sales_order` | Muestra de pedidos, hasta 300 por mes | 37,106 |
| `raw_sales_order_monthly_count` | Conteo real de pedidos por mes | 132 |
| `raw_billing_document` | Muestra de facturas, hasta 300 por mes | 36,662 |
| `stg_billing_document` | Facturas limpias (vista) | 36,263 |

Cifras a diciembre de 2026. El sandbox cambia con el tiempo.

## Cómo ejecutarlo

Necesitas Python y una API Key gratuita de [api.sap.com](https://api.sap.com).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Crea un archivo `.env` en la raíz con `SAP_API_KEY=tu_clave` y ejecuta:

```powershell
python src\extract_sales_orders.py
python src\extract_monthly_counts.py
python src\extract_billing_documents.py
python src\build_staging.py
```

## Decisiones de diseño

- **Muestreo mensual:** el sandbox tiene más de 500 mil pedidos. Los primeros 20,000 cubrían solo cuatro meses de 2016, así que se toma una muestra de cada mes.
- **Conteos aparte:** el volumen real por mes se consulta sin descargar los pedidos.
- **Ingresos:** se excluyen facturas canceladas, se incluyen los tipos F2, G2 y L2, y las notas de crédito (G2) restan.
- **Vencimiento:** fecha de factura más 30 días (`NT30`) o 60 días (`NT60`).

## Limitaciones

- La muestra no es aleatoria: toma los primeros documentos de cada mes según su fecha de creación.
- Los totales de ventas por año de la muestra no son representativos, por el tope mensual.
- Hay importes en USD, EUR y AUD que todavía no se convierten a una moneda común.
- Algunas condiciones de pago (`0001`, `0004`) no tienen plazo definido en el modelo.
- Cerca del 30% de las facturas tiene el estado de cobro vacío.
- Los picos de volumen en ciertos meses parecen cargas de datos de prueba, no estacionalidad.

## Próximos pasos

- [ ] Posiciones de factura y cruce con pedidos
- [ ] Partidas contables para el análisis de cobros
- [ ] Modelo de hechos y dimensiones con dbt
- [ ] Conversión de monedas
- [ ] Automatización con GitHub Actions
- [ ] Dashboard
