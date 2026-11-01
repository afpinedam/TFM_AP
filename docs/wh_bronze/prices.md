# bronze.prices

### Descripción

Contiene información histórica de precios de entrada para los diferentes modelos de vehículos. Los registros permiten analizar la evolución de precios por fabricante, modelo y año. La tabla es una copia exacta de su versión del sistema.

### Campos

- **maker**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre del fabricante del vehículo.

- **genmodel**
  - Tipo: VARCHAR(50)
  - Descripción: Nombre genérico o comercial del modelo.

- **genmodel_id**
  - Tipo: VARCHAR(20)
  - Descripción: Identificador único del modelo.

- **year**
  - Tipo: INTEGER
  - Descripción: Año correspondiente al registro del precio.

- **entry_price**
  - Tipo: INTEGER
  - Descripción: Precio de entrada o precio base del vehículo para el año indicado.

