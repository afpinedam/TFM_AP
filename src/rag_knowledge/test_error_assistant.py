from embeddings import OllamaEmbeddingProvider
from error_assistant import ErrorAssistant
from llm_service import OllamaLLM
from retrieval import PgVectorRetriever
from config import DATABASE_URL






embedding_provider = OllamaEmbeddingProvider()

retriever = PgVectorRetriever(
    connection_string=DATABASE_URL,
    embedding_provider=embedding_provider,
)

llm = OllamaLLM(
    model_name="qwen3:14b",
)

assistant = ErrorAssistant(
    retriever=retriever,
    llm=llm,
)


error = """
SELECT
    automaker,
    SUM(units_sold)
FROM silver.fact_sales
GROUP BY automaker;
"""

response = assistant.analyze(error)

print("\nERROR:")
print(response.error)

print("\nANALYSIS:")
print(response.analysis)

print("\nSOURCES:")
for source in response.sources:
    print(f"- {source}")
