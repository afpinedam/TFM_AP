# Glosario de negocio
Lista de palabras o términos relacionados al concesionario. Cada palabra viene con su significado o definición corta

## Fabricante
Empresa o marca que produce y comercializa vehículos. En el dataset se representa mediante el campo `Maker` o `Automaker`.

## Modelo
Modelo comercial de un vehículo asociado a un fabricante. En el dataset se representa mediante `Genmodel`.

## Versión del vehículo
Configuración específica de un modelo que puede diferenciarse por características como motorización, combustible o equipamiento. En el dataset se representa mediante `Trim`.

## Vehículo nuevo
Vehículo asociado a información de catálogo, precio de entrada y características técnicas del modelo. Para los análisis correspondientes se utiliza principalmente la información de `prices` y `car_details`.

## Vehículo usado
Vehículo individual ofrecido en el mercado de segunda mano mediante un anuncio. Se representa principalmente mediante la información de `ad_vehicles`.

## Anuncio
Registro de una oferta individual de un vehículo usado. Cada anuncio dispone de un identificador propio y contiene información comercial y características del vehículo anunciado.

## Ventas
Volumen de unidades vendidas de un modelo durante un año determinado. La información se encuentra en `fact_sales`.

## Precio de entrada
Precio base o inicial asociado a un modelo de vehículo para un año determinado. Se representa mediante `Entry_price` en la fuente `prices`.

## Precio de anuncio
Precio publicado para un vehículo usado dentro de un anuncio concreto. Se representa mediante `price` en `fact_ads`.

## Kilometraje
Distancia acumulada recorrida por un vehículo usado. En la información de anuncios se representa mediante `runned_miles`.

## Emisiones
Nivel de emisiones de gases asociado a una configuración de vehículo. En el dataset se representa mediante `Gas_emission`.

## Tipo de combustible
Categoría que identifica el combustible utilizado por el vehículo, como gasolina u otros tipos disponibles en el dataset.

## Cilindrada
Tamaño o capacidad del motor de un vehículo. En el dataset se representa mediante `Engine_size`.

## Transmisión
Tipo de sistema de transmisión del vehículo, representado mediante el campo `Gearbox` en la información de anuncios.

## Carrocería
Tipo de estructura o configuración exterior del vehículo, representado mediante el campo `Bodytype`.

## Mercado de vehículos nuevos
Conjunto de información relacionado con modelos, características y precios de vehículos del catálogo.

## Mercado de vehículos usados
Conjunto de vehículos ofrecidos mediante anuncios y sus correspondientes características comerciales y técnicas.

## Tendencia de ventas
Evolución del volumen de unidades vendidas a lo largo de un periodo determinado.

## Tendencia de precios
Evolución del precio de los vehículos o modelos a lo largo de un periodo determinado.

## Modelo analítico
Estructura de datos preparada para responder una necesidad concreta de análisis de negocio. En la arquitectura del proyecto, los principales modelos analíticos se encuentran en la capa Gold.
