# silver.dim_vehicle

### Descripción

Contiene la información sobre los attributes de los vehiculos como por ejemplo fabricantes, modelos y características técnicas (motor, combustible, emisiones) de los vehículos disponibles en el sistema. Esta tabla centraliza la información descriptiva utilizada por los modelos analíticos y las tablas de hechos.

### Fuente

* bronze.automakers
* bronze.car_details

### Transformaciones aplicadas

* Integración de información de fabricantes y modelos.
* Incorporación de características técnicas de los vehículos.
* Eliminación de registros duplicados mediante selección única de combinaciones relevantes.

### Campos

- **automaker_id**
  - Tipo: INTEGER
  - Descripción: Identificador único del fabricante.

- **automaker**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del fabricante.

- **genmodel_id**
  - Tipo: VARCHAR(20)
  - Descripción: Identificador único del modelo.

- **genmodel**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre genérico o comercial del modelo.

- **model_version**
  - Tipo: VARCHAR(250)
  - Descripción: Versión específica del vehículo.

- **year**
  - Tipo: INTEGER
  - Descripción: Año correspondiente al registro de la versión del vehículo.

- **fuel_type**
  - Tipo: VARCHAR(30)
  - Descripción: Tipo de combustible.

- **engine_size**
  - Tipo: INTEGER
  - Descripción: Cilindrada o tamaño del motor.

- **gas_emission**
  - Tipo: INTEGER
  - Descripción: Nivel de emisiones del vehículo.


### Código SQL

CREATE OR REPLACE TABLE silver.dim_vehicle AS
SELECT DISTINCT
    a.automaker_id,
    a.automaker,
    a.genmodel_id,
    a.genmodel,
    cd.trim as model_version,
	cd.year,
    cd.fuel_type,
    cd.engine_size,
    cd.gas_emission
FROM bronze.automakers a
LEFT JOIN bronze.car_details cd
    ON a.genmodel_id = cd.genmodel_id;