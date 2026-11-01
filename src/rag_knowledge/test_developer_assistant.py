from developer_assistant import DeveloperAssistant
from embeddings import OllamaEmbeddingProvider
from llm_service import OllamaLLM
from retrieval import PgVectorRetriever
from config import DATABASE_URL





def create_assistant() -> DeveloperAssistant:
    """Create a fully configured DeveloperAssistant."""

    embedding_provider = OllamaEmbeddingProvider()

    retriever = PgVectorRetriever(
        connection_string=DATABASE_URL,
        embedding_provider=embedding_provider,
    )

    llm = OllamaLLM(
        model_name="qwen3:14b"
    )

    return DeveloperAssistant(
        retriever=retriever,
        llm=llm,
    )


def print_response(
    test_name: str,
    response,
) -> None:
    """Print a developer assistant response."""

    print("\n" + "=" * 80)
    print(f"TEST: {test_name}")
    print("=" * 80)

    print("\nANSWER:")
    print(response.answer)

    print("\nSOURCES:")

    if response.sources:
        for source in response.sources:
            print(f"- {source}")
    else:
        print("No sources retrieved.")


def main() -> None:
    """Run all functional tests."""

    assistant = create_assistant()


    # ------------------------------------------------------------------
    # TEST 6: SQL explanation
    # ------------------------------------------------------------------

    sql = """
    SELECT
        dv.automaker,
        fs.sales_year,
        SUM(fs.units_sold) AS total_units_sold,
        COUNT(DISTINCT dv.genmodel) AS total_models,
        AVG(dv.engine_size) AS avg_engine_size,
        COUNT(DISTINCT dv.fuel_type) AS distinct_fuel_types,
        COUNT(DISTINCT dv.model_version) AS distinct_model_versions,
        COUNT(DISTINCT dv.gas_emission) AS distinct_gas_emissions
    FROM
        silver.fact_sales fs
    JOIN
        silver.dim_vehicle dv ON fs.genmodel_id = dv.genmodel_id
    GROUP BY
        dv.automaker,
        fs.sales_year;
    """

    response = assistant.explain_sql(sql)

    print_response(
        "SQL explanation",
        response,
    )

    # ------------------------------------------------------------------
    # TEST 7: SQL documentation
    # ------------------------------------------------------------------

    response = assistant.document_sql(sql)

    print_response(
        "SQL documentation generation",
        response,
    )

    # ------------------------------------------------------------------
    # TEST 8: Unknown business concept
    # ------------------------------------------------------------------

    response = assistant.ask(
        """
       
       Ayúdame a generar un nuevo modelo gold que agrupe la siguiente información:
        - ventas por año
        - Tipo de combustible
        - Tamaño del motor

        ¿Hay tablas que contengan esa información en la capa silver?
        """
    )

    print_response(
        "Unknown business concept",
        response,
    )


if __name__ == "__main__":
    main()
