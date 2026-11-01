from chunker import create_chunks_from_directory
from embeddings import OllamaEmbeddingProvider
from vector_store import PgVectorStore
from config import DATABASE_URL, DOCS_DIR




chunks = create_chunks_from_directory(DOCS_DIR)

texts = [
    chunk.chunk_text
    for chunk in chunks
]

embedding_provider = OllamaEmbeddingProvider()

embeddings = embedding_provider.embed_documents(texts)

vector_store = PgVectorStore(
    connection_string=DATABASE_URL
)

vector_store.insert_chunks(
    chunks,
    embeddings,
)

print(f"Inserted {len(chunks)} chunks.")
