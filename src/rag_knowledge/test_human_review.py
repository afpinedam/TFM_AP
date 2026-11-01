"""
Functional tests for the Human-in-the-Loop review workflow.
"""

from development_review import (
    DevelopmentReviewManager,
    ReviewStatus,
    Proposal,
)
from config import DATABASE_URL





def print_proposal(proposal: Proposal) -> None:
    """Print the current proposal."""

    print("\n" + "=" * 70)
    print(f"REQUEST ID: {proposal.request_id}")
    print(f"VERSION: {proposal.version}")
    print(f"STATUS: {proposal.status.value}")
    print("=" * 70)

    print("\nSQL:")
    print(proposal.sql_proposal)

    print("\nDOCUMENTATION:")
    print(proposal.documentation_proposal)

    if proposal.developer_feedback:
        print("\nDEVELOPER FEEDBACK:")
        print(proposal.developer_feedback)


def test_create_proposal() -> Proposal:
    """Test creation of the initial proposal."""

    manager = DevelopmentReviewManager(
        connection_string=DATABASE_URL
    )

    proposal = manager.create_request(
        original_request=(
            "Crear una tabla Gold con las ventas "
            "por fabricante y año."
        ),
        sql_proposal="""
CREATE TABLE gold.sales_by_brand_year AS
SELECT
    dv.automaker,
    fs.sales_year,
    SUM(fs.units_sold) AS total_units_sold
FROM silver.fact_sales fs
JOIN silver.dim_vehicle dv
    ON fs.genmodel_id = dv.genmodel_id
GROUP BY
    dv.automaker,
    fs.sales_year;
""",
        documentation_proposal="""
# sales_by_brand_year

### Descripción

Contiene el volumen total de ventas por fabricante y año.

### Fuente

- silver.fact_sales
- silver.dim_vehicle

### Transformaciones

- Integración de ventas con información de fabricantes.
- Agregación por fabricante y año.

### Campos

- **automaker**
  - Tipo: VARCHAR(100)
  - Descripción: Nombre del fabricante.

- **sales_year**
  - Tipo: INTEGER
  - Descripción: Año de las ventas.

- **total_units_sold**
  - Tipo: BIGINT
  - Descripción: Total de unidades vendidas.
""",
    )

    assert proposal.version == 1
    assert proposal.status == ReviewStatus.PENDING
    assert proposal.sql_proposal
    assert proposal.documentation_proposal

    print("\nTEST 1 - Creation")
    print_proposal(proposal)

    return proposal


def test_modify_proposal(
    manager: DevelopmentReviewManager,
    proposal: Proposal,
) -> Proposal:
    """Test modification and version creation."""

    new_proposal = manager.modify(
        current_proposal=proposal,
        developer_feedback=(
            "Agregar automaker_id y cambiar "
            "total_units_sold por units_sold."
        ),
        new_sql="""
CREATE TABLE gold.sales_by_brand_year AS
SELECT
    dv.automaker_id,
    dv.automaker,
    fs.sales_year,
    SUM(fs.units_sold) AS units_sold
FROM silver.fact_sales fs
JOIN silver.dim_vehicle dv
    ON fs.genmodel_id = dv.genmodel_id
GROUP BY
    dv.automaker_id,
    dv.automaker,
    fs.sales_year;
""",
        new_documentation="""
# sales_by_brand_year

### Descripción

Contiene el volumen total de ventas por fabricante y año.

### Fuente

- silver.fact_sales
- silver.dim_vehicle

### Transformaciones

- Integración de ventas con información de fabricantes.
- Agregación por fabricante y año.

### Campos

- **automaker_id**
  - Tipo: INTEGER
  - Descripción: Identificador del fabricante.

- **automaker**
  - Tipo: VARCHAR(100)
  - Descripción: Nombre del fabricante.

- **sales_year**
  - Tipo: INTEGER
  - Descripción: Año de las ventas.

- **units_sold**
  - Tipo: BIGINT
  - Descripción: Total de unidades vendidas.
""",
    )

    assert proposal.status == ReviewStatus.MODIFIED

    assert new_proposal.version == 2
    assert new_proposal.status == ReviewStatus.PENDING
    assert new_proposal.developer_feedback == (
        "Agregar automaker_id y cambiar "
        "total_units_sold por units_sold."
    )

    print("\nTEST 2 - Modification")
    print_proposal(new_proposal)

    return new_proposal


def test_second_modification(
    manager: DevelopmentReviewManager,
    proposal: Proposal,
) -> Proposal:
    """Test that multiple modifications are supported."""

    new_proposal = manager.modify(
        current_proposal=proposal,
        developer_feedback=(
            "Cambiar el nombre de la tabla a "
            "sales_by_automaker_year."
        ),
        new_sql="""
CREATE TABLE gold.sales_by_automaker_year AS
SELECT
    dv.automaker_id,
    dv.automaker,
    fs.sales_year,
    SUM(fs.units_sold) AS units_sold
FROM silver.fact_sales fs
JOIN silver.dim_vehicle dv
    ON fs.genmodel_id = dv.genmodel_id
GROUP BY
    dv.automaker_id,
    dv.automaker,
    fs.sales_year;
""",
        new_documentation="""
# sales_by_automaker_year

### Descripción

Contiene el volumen total de ventas por fabricante y año.

### Fuente

- silver.fact_sales
- silver.dim_vehicle

### Transformaciones

- Integración de ventas con información de fabricantes.
- Agregación por fabricante y año.

### Campos

- **automaker_id**
  - Tipo: INTEGER
  - Descripción: Identificador del fabricante.

- **automaker**
  - Tipo: VARCHAR(100)
  - Descripción: Nombre del fabricante.

- **sales_year**
  - Tipo: INTEGER
  - Descripción: Año de las ventas.

- **units_sold**
  - Tipo: BIGINT
  - Descripción: Total de unidades vendidas.
""",
    )

    assert proposal.version == 2
    assert new_proposal.version == 3
    assert new_proposal.status == ReviewStatus.PENDING

    print("\nTEST 3 - Second modification")
    print_proposal(new_proposal)

    return new_proposal


def test_approve(
    manager: DevelopmentReviewManager,
    proposal: Proposal,
) -> None:
    """Test approval of the current proposal."""

    approved = manager.approve(proposal)

    assert approved.status == ReviewStatus.APPROVED

    print("\nTEST 4 - Approval")
    print_proposal(approved)


def test_reject() -> None:
    """Test complete rejection flow."""

    manager = DevelopmentReviewManager(
        connection_string=DATABASE_URL
    )

    proposal = manager.create_request(
        original_request=(
            "Crear una tabla para analizar precios."
        ),
        sql_proposal="""
CREATE TABLE gold.price_analysis AS
SELECT ...
""",
        documentation_proposal="""
# price_analysis

### Descripción

Análisis de precios.
""",
    )

    rejected = manager.reject(
        proposal,
        developer_feedback=(
            "La petición ya no es necesaria."
        ),
    )

    assert rejected.status == ReviewStatus.REJECTED
    assert rejected.developer_feedback == (
        "La petición ya no es necesaria."
    )

    print("\nTEST 5 - Rejection")
    print_proposal(rejected)


def main() -> None:
    """Run all Human-in-the-Loop tests."""

    manager = DevelopmentReviewManager(
        connection_string=DATABASE_URL
    )

    # 1. Initial proposal
    proposal = test_create_proposal()

    # 2. First modification
    proposal = test_modify_proposal(
        manager,
        proposal,
    )

    # 3. Second modification
    proposal = test_second_modification(
        manager,
        proposal,
    )

    # 4. Approval
    test_approve(
        manager,
        proposal,
    )

    # 5. Independent rejection scenario
    test_reject()

    print("\n" + "=" * 70)
    print("ALL HUMAN-IN-THE-LOOP TESTS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
