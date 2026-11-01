# Reglas de negocio

Las reglas de negocio son criterios y condiciones que definen cómo deben interpretarse, transformar y utilizarse los datos dentro del contexto del negocio. Estas reglas establecen criterios consistentes para realizar análisis, calcular métricas y construir modelos analíticos, sirviendo además como conocimiento contextual para el sistema RAG y la generación de SQL.

## 1. Fuentes para el análisis de ventas

Los análisis relacionados con volumen de ventas deben utilizar `silver.fact_sales` como fuente principal.

La tabla `bronze.sales` se considera una fuente de origen y no debe utilizarse directamente para los modelos analíticos de negocio.

---

## 2. Volumen de ventas

El volumen de ventas se representa mediante el campo `units_sold` de `silver.fact_sales`.

Los análisis de ventas deben utilizar la suma de `units_sold` para obtener el volumen total vendido.

---

## 3. Registros con ventas iguales a cero

Los registros con `units_sold = 0` no se incorporan a `silver.fact_sales`.

Estos registros se consideran ausencia de ventas para el periodo correspondiente y se excluyen de los modelos analíticos de ventas.

---

## 4. Periodo de las ventas

Cada registro de `silver.fact_sales` representa las ventas de un modelo durante un año determinado.

El periodo de análisis debe utilizar el campo `sales_year`.

---

## 5. Identificación del modelo

Los análisis que relacionen ventas, precios o características de vehículos deben utilizar `genmodel_id` como identificador del modelo cuando exista una relación entre tablas.

El nombre del fabricante o modelo puede utilizarse para presentación y agrupación después de realizar la relación con `silver.dim_vehicle`.

---

## 6. Precios de vehículos del catálogo

Los análisis relacionados con precios de vehículos del catálogo deben utilizar `silver.fact_prices`.

El campo `entry_price` representa el precio de entrada registrado para un modelo durante un año determinado.

---

## 7. Precios de vehículos usados

Los análisis relacionados con vehículos del mercado de segunda mano deben utilizar `silver.fact_ads`.

El campo `price` representa el precio publicado en un anuncio individual.

No debe interpretarse automáticamente como el precio de venta final del vehículo.

---

## 8. Cantidad de anuncios

La cantidad de anuncios debe calcularse a partir de `adv_id` en `silver.fact_ads`.

Cada `adv_id` representa un anuncio individual dentro de la fuente de datos.

---

## 9. Características técnicas de los vehículos

Los análisis de características técnicas y medioambientales deben utilizar la información disponible en `silver.dim_vehicle` cuando corresponda.

Entre estas características se encuentran:

* Tipo de combustible.
* Cilindrada.
* Emisiones.
* Versión del vehículo.

---

## 10. Diferenciación entre vehículo nuevo y vehículo usado

La información de `silver.fact_prices` debe utilizarse para analizar precios del catálogo de vehículos, mientras que `silver.fact_ads` debe utilizarse para analizar precios y características de vehículos anunciados en el mercado de segunda mano.

No deben mezclarse ambas fuentes para calcular una única métrica de precio sin definir previamente una regla específica.

---

## 11. Métricas agregadas

Las métricas de negocio deben calcularse sobre las tablas Silver o Gold y no directamente sobre las tablas Bronze.

Cuando exista un modelo Gold que ya represente una métrica o agregación determinada, este debe priorizarse frente a reconstruir el cálculo directamente desde Bronze.

---

## 12. Uso de modelos Gold

Los modelos disponibles en la capa Gold deben reutilizarse cuando cubran la necesidad analítica solicitada.

Antes de crear un nuevo modelo analítico, se debe comprobar si existe un modelo Gold que pueda responder total o parcialmente a la necesidad.

---

## 13. Creación de nuevos modelos analíticos

Cuando una necesidad de negocio no pueda resolverse con los modelos existentes, se podrá proponer la creación de una nueva tabla analítica en la capa Gold.

La nueva tabla debe:

* Tener una finalidad analítica claramente definida.
* Utilizar fuentes Silver.
* Tener una granularidad documentada.
* Definir sus campos y métricas.
* Contar con documentación antes de incorporarse como parte del conocimiento disponible para el sistema.

---

## 14. Participación de mercado

La métrica de participación de mercado (`Market Share`) no se considera definida todavía.

Antes de utilizarla en consultas o modelos analíticos, deberá establecerse formalmente su fórmula, nivel de agregación y periodo de cálculo.

---

## 15. Crecimiento y variación

Los conceptos de crecimiento, variación porcentual y depreciación no deben interpretarse automáticamente a partir de los datos.

Estas métricas deberán contar con una definición específica antes de ser utilizadas por el asistente para generar SQL.

---

## 16. Validación de SQL generado por IA

Las consultas SQL generadas automáticamente por el asistente deberán ser revisadas antes de ejecutar cambios estructurales sobre el Data Warehouse.

La generación automática de SQL no implica autorización automática para crear, modificar o eliminar estructuras de datos.

---

## 17. Validación de nuevas tablas analíticas

Las nuevas tablas propuestas por el asistente deberán ser revisadas y aprobadas antes de incorporarse a la arquitectura analítica.

Una vez aprobadas, deberán documentarse para que puedan incorporarse posteriormente a la base de conocimiento utilizada por el sistema RAG.
