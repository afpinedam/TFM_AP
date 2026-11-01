# gold.sales_by_brand_year

### Descripción

Contiene el volumen total de ventas agregado por fabricante y año. Esta tabla permite analizar tendencias históricas de ventas y comparar el desempeño comercial entre fabricantes.

### Fuente

* silver.fact_sales
* silver.dim_vehicle

### Transformaciones aplicadas

* Integración de ventas con información de fabricantes.
* Agregación de unidades vendidas por fabricante y año.

### Campos

- **automaker**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del fabricante.

- **sales_year**
  - Tipo: INTEGER
  - Descripción: Año de referencia.

- **total_units_sold**
  - Tipo: BIGINT
  - Descripción: Total de unidades vendidas.


### Código SQL

CREATE TABLE gold.sales_by_brand_year AS
SELECT
    dv.automaker,
    fs.sales_year,
    SUM(fs.units_sold) AS total_units_sold
FROM silver.fact_sales fs
INNER JOIN silver.dim_vehicle dv
    ON fs.genmodel_id = dv.genmodel_id
GROUP BY
    dv.automaker,
    fs.sales_year;