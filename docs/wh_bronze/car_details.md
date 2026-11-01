# bronze.car_details

### Descripción

Contiene el detalle de las configuraciones o versiones específicas de los vehículos. Incluye información comercial, técnica y medioambiental de cada versión, permitiendo identificar variaciones de precio, motorización, combustible y emisiones para un mismo modelo a lo largo del tiempo. La tabla es una copia exacta de su versión del sistema.

### Campos

- **genmodel_id**
  - Tipo: VARCHAR(20)
  - Descripción: Identificador único del modelo.

- **maker**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del fabricante del vehículo.

- **genmodel**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre genérico o comercial del modelo.

- **trim**
  - Tipo: VARCHAR(250)
  - Descripción: Nombre de la versión o configuración específica del vehículo.

- **year**
  - Tipo: INTEGER
  - Descripción: Año correspondiente al registro de la versión del vehículo.

- **gas_emission**
  - Tipo: INTEGER
  - Descripción: Nivel de emisiones de gases del vehículo.

- **fuel_type**
  - Tipo: VARCHAR(30)
  - Descripción: Tipo de combustible utilizado por el vehículo.

- **engine_size**
  - Tipo: INTEGER
  - Descripción: Tamaño o cilindrada del motor.

