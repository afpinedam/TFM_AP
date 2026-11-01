# gold.sales_by_model_year

### Descripción

Contiene el volumen total de ventas agregado por modelo y año.

### Fuente

* silver.fact_sales
* silver.dim_vehicle

### Transformaciones aplicadas

* Integración de ventas con catálogo de vehículos.
* Agregación de ventas por modelo y año.

### Campos

- **automaker**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del fabricante.

- **genmodel**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del modelo.

- **sales_year**
  - Tipo: INTEGER
  - Descripción: Año de referencia.

- **total_units_sold**
  - Tipo: BIGINT
  - Descripción: Total de unidades vendidas.


### Código SQL

CREATE TABLE gold.sales_by_model_year AS
SELECT
    dv.automaker,
    dv.genmodel,
    fs.sales_year,
    SUM(fs.units_sold) AS total_units_sold
FROM silver.fact_sales fs
INNER JOIN silver.dim_vehicle dv
    ON fs.genmodel_id = dv.genmodel_id
GROUP BY
    dv.automaker,
    dv.genmodel,
    fs.sales_year;