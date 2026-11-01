from business_assistant import BusinessAssistant
from embeddings import OllamaEmbeddingProvider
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

assistant = BusinessAssistant(
    retriever=retriever,
    llm=llm,
    connection_string=DATABASE_URL,
)


response = assistant.ask(
    "¿Cuál fue el top 20 de fabricantes con más ventas en 2019?, si es posible incluye datos del tipo de combustible. Adicionalmente, genera los insights más importantes relacionados al market share"
)

print("\nPREGUNTA:")
print(response.question)

print("\nSQL:")
print(response.sql)

print("\nRESULTADO:")
for row in response.data:
    print(row)

print("\nINSIGHT:")
print(response.answer)

print("\nFUENTES:")
for source in response.sources:
    print(f"- {source}")
