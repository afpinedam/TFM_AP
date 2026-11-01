# silver.fact_prices

### Descripción

Contiene información histórica de precios de entrada para los distintos modelos de vehículos. Cada registro representa el precio asociado a un modelo en un año específico.

### Fuente

* bronze.prices

### Transformaciones aplicadas

* Estandarización de nombres de columnas.
* Conservación de la granularidad original por modelo y año.

### Campos

- **genmodel_id**
  - Tipo: VARCHAR(20)
  - Descripción: Identificador único del modelo.

- **year**
  - Tipo: INTEGER
  - Descripción: Año de referencia del precio.

- **entry_price**
  - Tipo: NUMERIC
  - Descripción: Precio de entrada registrado para el modelo y año indicados.


### Código SQL

CREATE OR REPLACE TABLE silver.fact_prices AS
SELECT
    genmodel_id,
    year,
    CAST(entry_price AS NUMERIC) as entry_price
FROM bronze.prices;