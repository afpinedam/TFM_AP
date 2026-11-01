# Definición de métricas

## Total de unidades vendidas

Cantidad total de vehículos vendidos para un conjunto determinado de modelos, fabricantes o periodos.

Fuente principal: `silver.fact_sales`

Campo: `units_sold`

Cálculo:

```text
SUM(units_sold)
```

Uso: análisis del volumen de ventas y comparación entre fabricantes, modelos o años.

---

## Unidades vendidas por año

Cantidad total de vehículos vendidos durante un año determinado.

Fuente principal: `silver.fact_sales`

Campos: `sales_year`, `units_sold`

Cálculo:

```text
SUM(units_sold)
```

agrupado por `sales_year`.

Uso: análisis de tendencias históricas de ventas.

---

## Unidades vendidas por fabricante

Cantidad total de vehículos vendidos por un fabricante durante uno o varios años.

Fuentes principales: `silver.fact_sales`, `silver.dim_vehicle`

Campos: `automaker`, `sales_year`, `units_sold`

Cálculo:

```text
SUM(units_sold)
```

agrupado por fabricante y, cuando corresponda, por año.

Uso: comparación del desempeño comercial entre fabricantes.

---

## Unidades vendidas por modelo

Cantidad total de vehículos vendidos de un modelo durante uno o varios años.

Fuentes principales: `silver.fact_sales`, `silver.dim_vehicle`

Campos: `genmodel`, `sales_year`, `units_sold`

Cálculo:

```text
SUM(units_sold)
```

agrupado por modelo y, cuando corresponda, por año.

Uso: identificación de los modelos con mayor volumen de ventas.

---

## Precio promedio de entrada

Precio promedio de entrada de los modelos incluidos en un conjunto de análisis.

Fuente principal: `silver.fact_prices`

Campo: `entry_price`

Cálculo:

```text
AVG(entry_price)
```

Uso: comparación de precios entre fabricantes, modelos y años.

---

## Precio promedio de anuncio

Precio promedio de los vehículos usados publicados mediante anuncios.

Fuente principal: `silver.fact_ads`

Campo: `price`

Cálculo:

```text
AVG(price)
```

Uso: análisis del mercado de vehículos usados y comparación de precios entre fabricantes, modelos o periodos.

---

## Cantidad de anuncios

Número total de anuncios de vehículos usados disponibles para un conjunto determinado de fabricantes, modelos o periodos.

Fuente principal: `silver.fact_ads`

Campo: `adv_id`

Cálculo:

```text
COUNT(adv_id)
```

Uso: análisis del volumen de oferta disponible en el mercado de vehículos usados.

---

## Kilometraje promedio

Kilometraje promedio de los vehículos incluidos en un conjunto determinado de anuncios.

Fuente principal: `silver.fact_ads`

Campo: `runned_miles`

Cálculo:

```text
AVG(runned_miles)
```

Uso: análisis de las características de los vehículos usados disponibles en el mercado.

---

## Emisiones promedio

Nivel promedio de emisiones asociado a un conjunto determinado de vehículos.

Fuente principal: `silver.dim_vehicle`

Campo: `gas_emission`

Cálculo:

```text
AVG(gas_emission)
```

Uso: comparación de niveles de emisiones entre fabricantes, modelos o configuraciones.

---

## Ventas promedio por año

Promedio anual de unidades vendidas durante un periodo determinado.

Fuente principal: `silver.fact_sales`

Campo: `units_sold`

Cálculo:

Promedio de `units_sold` agrupado por año y aplicado al periodo analizado.

Uso: comparación del comportamiento promedio de ventas entre periodos.

---

## Precio promedio por fabricante

Precio promedio de entrada de los modelos pertenecientes a un fabricante.

Fuentes principales: `silver.fact_prices`, `silver.dim_vehicle`

Campos: `automaker`, `entry_price`

Cálculo:

```text
AVG(entry_price)
```

agrupado por fabricante.

Uso: comparación del posicionamiento de precios entre fabricantes.

---

## Precio promedio de vehículos usados por fabricante

Precio promedio de los vehículos usados anunciados para cada fabricante.

Fuentes principales: `silver.fact_ads`, `silver.dim_vehicle`

Campos: `automaker`, `price`

Cálculo:

```text
AVG(price)
```

agrupado por fabricante.

Uso: análisis comparativo del mercado de vehículos usados.

---

## Observaciones

* Las métricas se calculan a partir de las tablas Silver y no directamente sobre la capa Bronze.
* Cuando una métrica requiere información descriptiva del fabricante o modelo, se utiliza `silver.dim_vehicle`.
* Las métricas de ventas utilizan `silver.fact_sales`.
* Las métricas de precios de catálogo utilizan `silver.fact_prices`.
* Las métricas relacionadas con vehículos usados utilizan `silver.fact_ads`.
* Las métricas que impliquen conceptos como participación de mercado, crecimiento, depreciación, rentabilidad o correlaciones entre variables deberán definirse posteriormente como reglas de negocio antes de incorporarse al sistema RAG.
