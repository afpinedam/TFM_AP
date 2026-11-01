# silver.fact_ads

### Descripción

Contiene información de anuncios de vehículos publicados en el mercado. Cada registro representa un anuncio individual y conserva los atributos comerciales más relevantes para análisis de precios y características de vehículos usados.

### Fuente

* bronze.ad_vehicles

### Transformaciones aplicadas

* Selección de atributos relevantes para análisis comerciales.
* Exclusión de características técnicas de bajo uso analítico que se encuentran disponibles en otras tablas.

### Campos

- **adv_id**
  - Tipo: VARCHAR(50)
  - Descripción: Identificador único del anuncio.

- **genmodel_id**
  - Tipo: VARCHAR(20)
  - Descripción: Identificador único del modelo del vehículo.

- **adv_year**
  - Tipo: INTEGER
  - Descripción: Año de publicación del anuncio.

- **adv_month**
  - Tipo: INTEGER
  - Descripción: Mes de publicación del anuncio.

- **price**
  - Tipo: NUMERIC
  - Descripción: Precio publicado en el anuncio.

- **runned_miles**
  - Tipo: INTEGER
  - Descripción: Kilometraje acumulado del vehículo.

- **fuel_type**
  - Tipo: VARCHAR(50)
  - Descripción: Tipo de combustible.

- **gearbox**
  - Tipo: VARCHAR(30)
  - Descripción: Tipo de transmisión.

- **bodytype**
  - Tipo: VARCHAR(30)
  - Descripción: Tipo de carrocería.

### Código SQL

CREATE OR REPLACE TABLE silver.fact_ads AS
SELECT
    adv_id,
    genmodel_id,
    adv_year,
    adv_month,
    CAST(price AS NUMERIC) as price,
    CAST(NULLIF(REGEXP_REPLACE(runned_miles,'[^0-9]','','g'),'') AS INTEGER) as runned_miles,
    fuel_type,
    gearbox,
    bodytype
FROM bronze.ad_vehicles;