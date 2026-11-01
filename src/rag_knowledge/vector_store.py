"""
PostgreSQL vector store using pgvector.
"""

from __future__ import annotations

import json
from typing import Sequence

import psycopg


class PgVectorStore:
    """Persist document chunks and their embeddings in PostgreSQL."""

    def __init__(
        self,
        connection_string: str,
    ) -> None:
        self.connection_string = connection_string

    def insert_chunks(
        self,
        chunks: Sequence,
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        """
        Insert chunks and their embeddings into PostgreSQL.

        Args:
            chunks: Collection of DocumentChunk objects.
            embeddings: Corresponding embedding vectors.

        Raises:
            ValueError: If the number of chunks and embeddings differs.
            RuntimeError: If insertion fails.
        """
        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of chunks and embeddings must be equal."
            )

        query = """
            INSERT INTO rag_knowledge.document_chunks (
                document_name,
                document_path,
                document_type,
                section,
                chunk_text,
                metadata,
                embedding
            )
            VALUES (
                %(document_name)s,
                %(document_path)s,
                %(document_type)s,
                %(section)s,
                %(chunk_text)s,
                %(metadata)s::jsonb,
                %(embedding)s
            );
        """

        try:
            with psycopg.connect(self.connection_string) as conn:
                with conn.cursor() as cur:

                    for chunk, embedding in zip(chunks, embeddings):

                        cur.execute(
                            query,
                            {
                                "document_name": chunk.document_name,
                                "document_path": chunk.document_path,
                                "document_type": chunk.document_type,
                                "section": chunk.section,
                                "chunk_text": chunk.chunk_text,
                                "metadata": json.dumps(chunk.metadata),
                                "embedding": embedding,
                            },
                        )

                conn.commit()

        except Exception as exc:
            raise RuntimeError(
                f"Error inserting chunks into PostgreSQL: {exc}"
            ) from exc
  
    def delete_document_chunks(
        self,
        document_name: str,
    ) -> None:
        """
        Delete all RAG chunks belonging to a document.
        """

        query = """
            DELETE FROM rag_knowledge.document_chunks
            WHERE document_name = %s;
        """

        try:
            with psycopg.connect(
                self.connection_string
            ) as conn:

                with conn.cursor() as cursor:
                    cursor.execute(
                        query,
                        (document_name,),
                    )

                conn.commit()

        except Exception as exc:
            raise RuntimeError(
                f"Error deleting chunks for "
                f"{document_name}: {exc}"
            ) from exc