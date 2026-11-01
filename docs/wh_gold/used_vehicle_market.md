# gold.used_vehicle_market

### Descripción

Contiene indicadores del mercado de vehículos usados obtenidos a partir de anuncios publicados.

### Fuente

* silver.fact_ads
* silver.dim_vehicle

### Transformaciones aplicadas

* Integración de anuncios con catálogo de vehículos.
* Cálculo de métricas agregadas del mercado de segunda mano.

### Campos

- **automaker**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del fabricante.

- **genmodel**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del modelo.

- **adv_year**
  - Tipo: INTEGER
  - Descripción: Año del anuncio.

- **total_ads**
  - Tipo: BIGINT
  - Descripción: Cantidad de anuncios publicados.

- **avg_ad_price**
  - Tipo: NUMERIC
  - Descripción: Precio promedio de los anuncios.

- **avg_mileage**
  - Tipo: NUMERIC
  - Descripción: Kilometraje promedio de los vehículos anunciados.


### Código SQL

CREATE TABLE gold.used_vehicle_market AS
SELECT
    dv.automaker,
    dv.genmodel,
    fa.adv_year,
    COUNT(*) AS total_ads,
    AVG(fa.price) AS avg_ad_price,
    AVG(fa.runned_miles) AS avg_mileage
FROM silver.fact_ads fa
INNER JOIN silver.dim_vehicle dv
    ON fa.genmodel_id = dv.genmodel_id
GROUP BY
    dv.automaker,
    dv.genmodel,
    fa.adv_year;