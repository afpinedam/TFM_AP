# silver.fact_sales

### Descripción

Contiene el información con el histórico de ventas por modelo y año. Cada registro representa la cantidad de unidades vendidas para un modelo específico durante un año determinado.

### Fuente

* bronze.sales

### Transformaciones aplicadas

* Conversión de columnas anuales a registros individuales.
* Normalización de la estructura temporal.
* Conservación del identificador del modelo para permitir análisis históricos y futuras relaciones con dimensiones.

### Campos

- **genmodel_id**
  - Tipo: VARCHAR(50)
  - Descripción: Identificador único del modelo.

- **sales_year**
  - Tipo: INTEGER
  - Descripción: Año de referencia de las ventas.

- **units_sold**
  - Tipo: INTEGER
  - Descripción: Cantidad de unidades vendidas durante el año indicado.

### Código SQL

CREATE OR REPLACE TABLE silver.fact_sales (
    genmodel_id VARCHAR(50),
    sales_year INTEGER,
    units_sold INTEGER
);

CREATE OR REPLACE PROCEDURE silver.load_fact_sales()
LANGUAGE plpgsql
AS $$
DECLARE
    col_name TEXT;
    sales_year INTEGER;
    sql_text TEXT;
BEGIN

    TRUNCATE TABLE silver.fact_sales;

    FOR col_name IN
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'bronze'
          AND table_name = 'sales'
          AND column_name LIKE 'year_%'
        ORDER BY column_name DESC
    LOOP

        sales_year := REPLACE(col_name, 'year_', '')::INTEGER;

        sql_text := format(
		'
		INSERT INTO silver.fact_sales
		(
		    genmodel_id,
		    sales_year,
		    units_sold
		)
		SELECT
		    genmodel_id,
		    %s,
		    %I
		FROM bronze.sales
		WHERE %I IS NOT NULL
		  AND %I > 0
		',
		sales_year,
		col_name,
		col_name,
		col_name
		);

        EXECUTE sql_text;

    END LOOP;

END;
$$;