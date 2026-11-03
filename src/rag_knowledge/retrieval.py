"""
Semantic retrieval using PostgreSQL and pgvector.

The retriever supports:
- Semantic search over RAG chunks.
- Metadata-aware source identification.
- PostgreSQL catalog validation for tables and columns.
- Metadata filtering by medallion layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from observability import langfuse
import psycopg


@dataclass
class RetrievedChunk:
    """Represents a chunk retrieved from the vector database."""

    chunk_id: int
    document_name: str
    document_type: str
    section: str
    chunk_text: str
    metadata: dict[str, Any]
    distance: float
    similarity: float

@dataclass
class SourceDiscovery:
    """
    Result of source discovery.

    Contains:
    - validated sources
    - retrieved chunks used to identify them
    """

    sources: list[SourceInfo]
    results: list[RetrievedChunk]

@dataclass
class SourceInfo:
    """Represents a documented analytical data source."""

    schema: str
    table_name: str
    full_table_name: str
    layer: str | None
    document_name: str
    document_type: str
    description: str
    columns: list[str]
    exists_in_database: bool
    documented: bool


class PgVectorRetriever:
    """Retrieve and validate project knowledge from PostgreSQL."""

    def __init__(
        self,
        connection_string: str,
        embedding_provider,
    ) -> None:
        """
        Initialize the vector retriever.

        Args:
            connection_string:
                PostgreSQL connection string.

            embedding_provider:
                Object exposing an embed_query() method.
        """

        self.connection_string = connection_string
        self.embedding_provider = embedding_provider

    @staticmethod
    def _vector_to_pg_literal(
        vector: list[float],
    ) -> str:
        """
        Convert a Python vector into pgvector literal syntax.

        Args:
            vector: Embedding vector.

        Returns:
            PostgreSQL/pgvector-compatible vector literal.

        Raises:
            ValueError:
                If the vector is empty.
        """

        if not vector:
            raise ValueError(
                "Embedding vector cannot be empty."
            )

        return (
            "["
            + ",".join(map(str, vector))
            + "]"
        )

    def search(
        self,
        query: str,
        top_k: int = 10,
        similarity_threshold: float = 0.5,
    ) -> list[RetrievedChunk]:
        """
        Retrieve the most relevant chunks for a query.

        This method performs unrestricted semantic retrieval.
        Metadata filtering is handled separately by
        discover_sources().

        Args:
            query:
                Natural-language query.

            top_k:
                Maximum number of chunks.

            similarity_threshold:
                Minimum cosine similarity.

        Returns:
            List of relevant RetrievedChunk objects.

        Raises:
            ValueError:
                If query is empty or top_k is invalid.

            RuntimeError:
                If retrieval fails.
        """

        if not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than zero."
            )

        try:
            query_embedding = (
                self.embedding_provider.embed_query(
                    query
                )
            )

            vector_literal = (
                self._vector_to_pg_literal(
                    query_embedding
                )
            )

            sql = """
                SELECT
                    chunk_id,
                    document_name,
                    document_type,
                    section,
                    chunk_text,
                    metadata,
                    embedding <=> %s::vector AS distance,
                    1 - (embedding <=> %s::vector)
                        AS similarity
                FROM rag_knowledge.document_chunks
                WHERE embedding IS NOT NULL
                  AND 1 - (
                      embedding <=> %s::vector
                  ) >= %s
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
            """

            with psycopg.connect(
                self.connection_string
            ) as conn:

                with conn.cursor() as cursor:

                    cursor.execute(
                        sql,
                        (
                            vector_literal,
                            vector_literal,
                            vector_literal,
                            similarity_threshold,
                            vector_literal,
                            top_k,
                        ),
                    )

                    rows = cursor.fetchall()

            results = [
                RetrievedChunk(
                    chunk_id=row[0],
                    document_name=row[1],
                    document_type=row[2],
                    section=row[3],
                    chunk_text=row[4],
                    metadata=row[5] or {},
                    distance=float(row[6]),
                    similarity=float(row[7]),
                )
                for row in rows
            ]

            self._log_retrieval(
                query=query,
                results=results,
                top_k=top_k,
                similarity_threshold=similarity_threshold,
            )

            return results

        except Exception as exc:

            raise RuntimeError(
                "Error retrieving relevant chunks "
                f"from PostgreSQL: {exc}"
            ) from exc

    def _log_retrieval(
        self,
        query: str,
        results: list[RetrievedChunk],
        top_k: int,
        similarity_threshold: float,
        layer: str | None = None,
    ) -> None:
        """
        Register a retrieval operation in LangFuse.

        The observation contains the query, retrieval configuration,
        returned documents and similarity scores.
        """

        with langfuse.start_as_current_observation(
            as_type="span",
            name="rag_retrieval",
            input={
                "query": query,
                "top_k": top_k,
                "similarity_threshold": similarity_threshold,
                "layer": layer,
            },
        ) as retrieval:

            retrieval.update(
                metadata={
                    "retrieved_count": len(results),
                    "layer_filter": layer or "none",
                },
                output={
                    "results": [
                        {
                            "chunk_id": result.chunk_id,
                            "document_name": result.document_name,
                            "section": result.section,
                            "similarity": result.similarity,
                            "schema": result.metadata.get(
                                "schema"
                            ),
                            "table_name": result.metadata.get(
                                "table_name"
                            ),
                            "layer": result.metadata.get(
                                "layer"
                            ),
                        }
                        for result in results
                    ]
                },
            )

        langfuse.flush()

    def evaluate_retrieval(
        results: list[RetrievedChunk],
        expected_sources: list[str],
    ) -> dict[str, Any]:
        """
        Evaluate whether expected sources were retrieved.

        Uses Hit@K:
        - Hit@K = 1 if at least one expected source
          appears in the retrieved results.
        - Hit@K = 0 otherwise.

        Also reports the number of expected sources retrieved.
        """

        if not expected_sources:
            raise ValueError(
                "expected_sources cannot be empty."
            )

        expected = {
            source.strip().lower()
            for source in expected_sources
            if source.strip()
        }

        retrieved = set()

        for result in results:
            schema = result.metadata.get("schema")
            table_name = result.metadata.get("table_name")

            if schema and table_name:
                retrieved.add(
                    f"{schema}.{table_name}".lower()
                )

        matched = expected.intersection(retrieved)

        hit_at_k = 1 if matched else 0

        recall = (
            len(matched) / len(expected)
            if expected
            else 0.0
        )

        return {
            "hit_at_k": hit_at_k,
            "expected_sources": sorted(expected),
            "retrieved_sources": sorted(retrieved),
            "matched_sources": sorted(matched),
            "retrieval_recall": recall,
        }

    def discover_sources(
        self,
        query: str,
        top_k: int = 10,
        similarity_threshold: float = 0.45,
        layer: str | None = None,
    ) -> SourceDiscovery:
        """
        Identify documented and database-validated sources.

        When a layer is provided, the filtering is performed directly
        in PostgreSQL before semantic ranking and LIMIT are applied.

        This guarantees that a request such as "only Silver" cannot
        return Bronze or Gold sources.

        Args:
            query:
                Natural-language user request.

            top_k:
                Number of candidate chunks.

            similarity_threshold:
                Minimum similarity.

            layer:
                Optional Medallion layer filter.
                Expected values include:
                bronze, silver, gold.

        Returns:
            Deduplicated list of candidate sources.
        """

        if not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than zero."
            )

        if layer:

            layer = layer.strip().lower()

            allowed_layers = {
                "bronze",
                "silver",
                "gold",
            }

            if layer not in allowed_layers:

                raise ValueError(
                    "Invalid layer. Expected one of: "
                    "bronze, silver, gold."
                )

        try:

            query_embedding = (
                self.embedding_provider.embed_query(
                    query
                )
            )

            vector_literal = (
                self._vector_to_pg_literal(
                    query_embedding
                )
            )

            # ---------------------------------------------------------
            # Build metadata filter before semantic ranking.
            # ---------------------------------------------------------

            layer_filter = ""

            parameters: list[Any] = [
                vector_literal,
                vector_literal,
            ]

            if layer:

                layer_filter = """
                    AND LOWER(
                        metadata->>'layer'
                    ) = %s
                """

                parameters.append(layer)

            parameters.extend(
                [
                    vector_literal,
                    similarity_threshold,
                    vector_literal,
                    top_k,
                ]
            )

            sql = f"""
                SELECT
                    chunk_id,
                    document_name,
                    document_type,
                    section,
                    chunk_text,
                    metadata,
                    embedding <=> %s::vector AS distance,
                    1 - (embedding <=> %s::vector)
                        AS similarity
                FROM rag_knowledge.document_chunks
                WHERE embedding IS NOT NULL
                  {layer_filter}
                  AND 1 - (
                      embedding <=> %s::vector
                  ) >= %s
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
            """

            with psycopg.connect(
                self.connection_string
            ) as conn:

                with conn.cursor() as cursor:

                    cursor.execute(
                        sql,
                        tuple(parameters),
                    )

                    rows = cursor.fetchall()

            results = [
                RetrievedChunk(
                    chunk_id=row[0],
                    document_name=row[1],
                    document_type=row[2],
                    section=row[3],
                    chunk_text=row[4],
                    metadata=row[5] or {},
                    distance=float(row[6]),
                    similarity=float(row[7]),
                )
                for row in rows
            ]

        except Exception as exc:

            raise RuntimeError(
                "Error discovering relevant sources "
                f"from PostgreSQL: {exc}"
            ) from exc

        sources: list[SourceInfo] = []
        seen: set[str] = set()

        for result in results:

            metadata = result.metadata or {}

            schema = metadata.get("schema")
            table_name = metadata.get("table_name")
            full_table_name = metadata.get(
                "full_table_name"
            )

            if not schema or not table_name:
                continue

            if not full_table_name:

                full_table_name = (
                    f"{schema}.{table_name}"
                )

            normalized_full_table_name = (
                full_table_name.lower()
            )

            if (
                normalized_full_table_name
                in seen
            ):
                continue

            seen.add(
                normalized_full_table_name
            )

            database_info = (
                self.validate_table(
                    schema=schema,
                    table_name=table_name,
                )
            )

            columns = database_info[
                "columns"
            ]

            sources.append(
                SourceInfo(
                    schema=schema,
                    table_name=table_name,
                    full_table_name=full_table_name,
                    layer=metadata.get("layer"),
                    document_name=result.document_name,
                    document_type=result.document_type,
                    description=self._extract_description(
                        result.chunk_text
                    ),
                    columns=columns,
                    exists_in_database=database_info[
                        "exists"
                    ],
                    documented=True,
                )
            )

        self._log_retrieval(
            query=query,
            results=results,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
            layer=layer,
        )

        return SourceDiscovery(
            sources=sources,
            results=results,
        )

        return sources

    def validate_table(
        self,
        schema: str,
        table_name: str,
    ) -> dict[str, Any]:
        """
        Validate a table against PostgreSQL metadata.

        Args:
            schema:
                PostgreSQL schema.

            table_name:
                PostgreSQL table name.

        Returns:
            Dictionary containing existence and columns.
        """

        sql = """
            SELECT
                column_name
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = %s
            ORDER BY ordinal_position;
        """

        try:

            with psycopg.connect(
                self.connection_string
            ) as conn:

                with conn.cursor() as cursor:

                    cursor.execute(
                        sql,
                        (
                            schema,
                            table_name,
                        ),
                    )

                    rows = cursor.fetchall()

            columns = [
                row[0]
                for row in rows
            ]

            return {
                "exists": bool(columns),
                "columns": columns,
            }

        except Exception as exc:

            raise RuntimeError(
                "Error validating PostgreSQL table "
                f"{schema}.{table_name}: {exc}"
            ) from exc

    @staticmethod
    def _extract_description(
        chunk_text: str,
    ) -> str:
        """
        Extract a compact description from retrieved text.

        This method intentionally does not attempt to interpret
        business meaning. The original RAG content remains available
        to the assistant.
        """

        lines = [
            line.strip()
            for line in chunk_text.splitlines()
            if line.strip()
        ]

        for index, line in enumerate(lines):

            normalized = line.lower()

            if (
                normalized.startswith(
                    "description:"
                )
                or normalized.startswith(
                    "descripción:"
                )
            ):
                return line

            if normalized in {
                "## description",
                "## descripción",
            } and index + 1 < len(lines):

                return lines[index + 1]

        return ""

    def get_source_catalog(
        self,
    ) -> list[dict[str, Any]]:
        """
        Return the documented source catalog stored in RAG metadata.

        This is useful for explicit source validation and for
        identifying tables independently from semantic similarity.
        """

        sql = """
            SELECT DISTINCT
                metadata->>'schema' AS schema,
                metadata->>'table_name' AS table_name,
                metadata->>'full_table_name'
                    AS full_table_name,
                metadata->>'layer' AS layer,
                document_name,
                document_type
            FROM rag_knowledge.document_chunks
            WHERE metadata->>'table_name' IS NOT NULL
            ORDER BY full_table_name;
        """

        try:

            with psycopg.connect(
                self.connection_string
            ) as conn:

                with conn.cursor() as cursor:

                    cursor.execute(sql)

                    rows = cursor.fetchall()

            return [
                {
                    "schema": row[0],
                    "table_name": row[1],
                    "full_table_name": row[2],
                    "layer": row[3],
                    "document_name": row[4],
                    "document_type": row[5],
                }
                for row in rows
            ]

        except Exception as exc:

            raise RuntimeError(
                "Error retrieving source catalog "
                f"from PostgreSQL: {exc}"
            ) from exc

class LangChainPgVectorRetriever(BaseRetriever):
    """
    LangChain adapter for the project's PostgreSQL/pgvector retriever.

    The existing PgVectorRetriever remains responsible for the actual
    semantic search and metadata filtering.
    """

    retriever: Any
    top_k: int = 6
    similarity_threshold: float = 0.30
    layer: str | None = None

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager=None,
    ) -> list[Document]:
        """
        Retrieve project documents using the existing RAG implementation.
        """

        if self.layer:
            discovery = self.retriever.discover_sources(
                query=query,
                top_k=self.top_k,
                similarity_threshold=self.similarity_threshold,
                layer=self.layer,
            )

            documents = []

            for source in discovery.sources:
                documents.append(
                    Document(
                        page_content=source.description,
                        metadata={
                            "schema": source.schema,
                            "table_name": source.table_name,
                            "full_table_name": source.full_table_name,
                            "layer": source.layer,
                            "document_name": source.document_name,
                            "document_type": source.document_type,
                            "columns": source.columns,
                        },
                    )
                )

            return documents

        results = self.retriever.search(
            query=query,
            top_k=self.top_k,
            similarity_threshold=self.similarity_threshold,
        )

        return [
            Document(
                page_content=result.chunk_text,
                metadata={
                    "chunk_id": result.chunk_id,
                    "document_name": result.document_name,
                    "document_type": result.document_type,
                    "section": result.section,
                    "similarity": result.similarity,
                    **result.metadata,
                },
            )
            for result in results
        ]
