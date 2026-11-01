# gold.price_trends

### Descripción

Contiene la evolución histórica de precios promedio por fabricante, modelo y año.

### Fuente

* silver.fact_prices
* silver.dim_vehicle

### Transformaciones aplicadas

* Integración de precios con información de modelos.
* Cálculo de precio promedio por año.

### Campos

- **automaker**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del fabricante.

- **genmodel**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del modelo.

- **year**
  - Tipo: INTEGER
  - Descripción: Año de referencia.

- **avg_entry_price**
  - Tipo: NUMERIC
  - Descripción: Precio promedio del modelo.

### Código SQL

CREATE TABLE gold.price_trends AS
SELECT
    dv.automaker,
    dv.genmodel,
    fp.year,
    AVG(fp.entry_price) AS avg_entry_price
FROM silver.fact_prices fp
INNER JOIN silver.dim_vehicle dv
    ON fp.genmodel_id = dv.genmodel_id
GROUP BY
    dv.automaker,
    dv.genmodel,
    fp.year;