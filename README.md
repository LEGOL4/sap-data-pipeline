# SAP Data Pipeline: de pedido a cobro

Pipeline de datos que extrae pedidos de venta y facturas de **SAP S/4HANA Cloud** (sandbox público de SAP Business Accelerator Hub), los prepara con SQL y los muestra en un dashboard de Power BI.

> Los datos son de prueba y no representan a ninguna empresa real.

## Preguntas de negocio y resultados

| Pregunta | Resultado |
|---|---|
| ¿Cuál es el volumen de pedidos? | Unos 542 mil pedidos entre 2016 y noviembre de 2026, con picos que parecen cargas de prueba. |
| ¿Cuánto tarda un pedido en facturarse? | La mediana es 0 días y el 83.8% se factura en 7 días o menos. |
| ¿Qué tan antiguas son las facturas abiertas? | De 3,977 en la muestra, el 60% lleva más de un año vencida según su plazo conocido. |

Las cifras del ciclo excluyen 1,914 casos con factura fechada antes del pedido. Las de cobranza tienen corte al 26/12/2026.

## Dashboard

### Volumen de pedidos
![Volumen de pedidos](docs/volumen.png)

### Cuentas por cobrar
![Cuentas por cobrar](docs/cobranza.png)

### Ciclo pedido a factura
![Ciclo pedido a factura](docs/ciclo.png)

## Arquitectura

```mermaid
flowchart LR
    A[APIs OData V2 y V4 de SAP] --> B[Extracción en Python]
    B --> C[(SQLite: tablas raw)]
    C --> D[Vistas SQL de staging]
    D --> E[CSV]
    E --> F[Power BI]
```

## Datos

| Tabla o vista | Contenido | Filas |
|---|---|---|
| `raw_sales_order` | Muestra de pedidos, hasta 300 por mes | 37,106 |
| `raw_sales_order_monthly_count` | Conteo real de pedidos por mes | 132 |
| `raw_billing_document` | Muestra de facturas, hasta 300 por mes | 36,662 |
| `raw_billing_document_item` | Posiciones de factura, hasta 100 facturas por mes | 13,371 |
| `stg_billing_document` | Facturas limpias | 36,263 |
| `stg_order_to_bill` | Pares pedido y factura | 12,334 |

## Cómo ejecutarlo

Necesitas Python y una API Key gratuita de [api.sap.com](https://api.sap.com).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Crea un archivo `.env` en la raíz con `SAP_API_KEY=tu_clave` y ejecuta en este orden:

```powershell
python src\extract_sales_orders.py
python src\extract_monthly_counts.py
python src\extract_billing_documents.py
python src\extract_billing_items.py
python src\extract_linked_orders.py
python src\build_staging.py
python src\export_dashboard.py
```

Luego abre `powerbi/sap-data-pipeline.pbip` en Power BI Desktop. Las rutas de los CSV apuntan a la PC original: cámbialas en **Transformar datos** y pulsa **Actualizar**.

## Decisiones de diseño

- **Muestreo mensual:** los primeros 20,000 pedidos cubrían solo cuatro meses de 2016, así que se toma una muestra de cada mes.
- **Conteos aparte:** el volumen real por mes se consulta sin descargar los pedidos.
- **Facturas válidas:** se excluyen las canceladas, se incluyen los tipos F2, G2 y L2, y las notas de crédito (G2) restan.
- **Vencimiento:** fecha de factura más 30 días (`NT30`) o 60 días (`NT60`).
- **Ciclo:** solo facturas F2 y casos de cero días o más.
- **Tolerancia a fallos:** reintentos y reanudación por mes ante errores del sandbox.

## Limitaciones

- La muestra no es aleatoria: toma los primeros documentos de cada mes.
- Los totales de ventas de la muestra no representan el total real.
- Los importes en USD, EUR y AUD todavía no se convierten a una moneda común.
- Las condiciones de pago `0001` y `0004` no tienen plazo definido (905 facturas abiertas).
- Cerca del 30% de las facturas tiene el estado de cobro vacío.
- El sandbox no devuelve facturas creadas en agosto de 2026.
- En 2020 solo el 50.9% se facturó en 7 días; los datos no permiten explicar por qué.

## Próximos pasos

- [x] Cruce de facturas con pedidos
- [x] Dashboard
- [ ] Partidas contables para analizar los cobros
- [ ] Modelo de hechos y dimensiones con dbt
- [ ] Conversión de monedas
- [ ] Automatización con GitHub Actions
