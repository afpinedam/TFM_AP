"""
Human-in-the-loop review management for generated analytical proposals.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4
from pathlib import Path
import re
import psycopg
from config import (
    DOCS_BRONZE_DIR,
    DOCS_SILVER_DIR,
    DOCS_GOLD_DIR,
)
from chunker import create_chunks
from embeddings import OllamaEmbeddingProvider
from vector_store import PgVectorStore
from config import DOCS_DIR
from langfuse import get_client
from dataclasses import dataclass, field



class ReviewStatus(str, Enum):
    """Possible states of a development proposal."""

    PENDING = "pending"
    MODIFIED = "modified"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class Proposal:
    """Represents one version of a generated proposal."""

    request_id: UUID
    version: int
    original_request: str
    sql_proposal: str
    documentation_proposal: str
    status: ReviewStatus = ReviewStatus.PENDING
    developer_feedback: Optional[str] = None
    selected_sources: list = field(default_factory=list)
    rag_results: list = field(default_factory=list)
    documentation_path: str | None = None

class DevelopmentReviewManager:
    """
    Manage the lifecycle of development proposals.

    A proposal can be modified indefinitely until the developer
    approves or rejects it.
    """

    def __init__(self, connection_string: str) -> None:
        self.connection_string = connection_string
        self.langfuse = get_client()

    def create_request(
        self,
        original_request: str,
        sql_proposal: str,
        documentation_proposal: str,
        selected_sources,
        rag_results,
    ) -> Proposal:
        """
        Create the first version of a development request.
        """

        if not original_request.strip():
            raise ValueError("Original request cannot be empty.")

        request_id = uuid4()

        proposal = Proposal(
            request_id=request_id,
            version=1,
            original_request=original_request,
            sql_proposal=sql_proposal,
            documentation_proposal=documentation_proposal,
            selected_sources=selected_sources,
            rag_results=rag_results,
        )

        self._persist_proposal(proposal)

        self._log_review_event(
            proposal=proposal,
            action="created",
        )

        return proposal

    def modify(
        self,
        current_proposal: Proposal,
        developer_feedback: str,
        new_sql: str,
        new_documentation: str,
    ) -> Proposal:
        """
        Create a new proposal version after developer feedback.
        """

        if not developer_feedback.strip():
            raise ValueError(
                "Developer feedback cannot be empty when modifying."
            )

        new_version = current_proposal.version + 1

        # Mark current version as modified in the database.
        self._update_status(
            request_id=current_proposal.request_id,
            version=current_proposal.version,
            status=ReviewStatus.MODIFIED,
            developer_feedback=developer_feedback,
        )

        # Keep the in-memory object synchronized with the database.
        current_proposal.status = ReviewStatus.MODIFIED
        current_proposal.developer_feedback = developer_feedback

        new_proposal = Proposal(
            request_id=current_proposal.request_id,
            version=new_version,
            original_request=current_proposal.original_request,
            sql_proposal=new_sql,
            documentation_proposal=new_documentation,
            status=ReviewStatus.PENDING,
            developer_feedback=developer_feedback,
            selected_sources=current_proposal.selected_sources,
            rag_results=current_proposal.rag_results,
        )

        self._persist_proposal(new_proposal)

        self._log_review_event(
            proposal=new_proposal,
            action="modified",
            feedback=developer_feedback,
        )

        return new_proposal

    def approve(
        self,
        proposal: Proposal,
    ) -> Proposal:
        """
        Approve the current proposal version and persist
        its documentation as a Markdown file.
        """

        self._update_status(
            request_id=proposal.request_id,
            version=proposal.version,
            status=ReviewStatus.APPROVED,
        )

        proposal.status = ReviewStatus.APPROVED

        # ---------------------------------------------------------
        # Validate documentation
        # ---------------------------------------------------------

        self._validate_documentation(
            proposal.documentation_proposal
        )

        # ---------------------------------------------------------
        # Persist approved documentation
        # ---------------------------------------------------------

        docs_directory = self._get_docs_directory(
            proposal.sql_proposal
        )

        model_name = self._extract_model_name(
            proposal.sql_proposal
        )

        docs_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        documentation_path = (
            docs_directory / f"{model_name}.md"
        )

        documentation_path.write_text(
            proposal.documentation_proposal.strip() + "\n",
            encoding="utf-8",
        )

        project_root = Path(__file__).resolve().parents[2]
        proposal.documentation_path = (
            documentation_path.relative_to(project_root).as_posix()
        )

        self._reindex_document(
            documentation_path
        )

        self._log_review_event(
            proposal=proposal,
            action="approved",
        )

        return proposal

    def _save_approved_documentation(
        self,
        proposal: Proposal,
    ) -> Path:
        """
        Save the approved documentation as a Markdown file.

        The documentation is stored according to the Medallion layer
        identified from the generated documentation.

        No SQL file is generated because the SQL is already included
        inside the Markdown documentation.

        Args:
            proposal:
                Approved development proposal.

        Returns:
            Path of the generated Markdown file.

        Raises:
            ValueError:
                If the documentation does not contain a valid table name
                or Medallion layer.

            RuntimeError:
                If the Markdown file cannot be created.
        """

        documentation = (
            proposal.documentation_proposal.strip()
        )

        if not documentation:
            raise ValueError(
                "Cannot save empty documentation."
            )

        table_name = self._extract_table_name(
            documentation
        )

        layer = self._extract_layer(
            documentation
        )

        project_root = (
            Path(__file__)
            .resolve()
            .parents[2]
        )

        docs_root = project_root / "docs"

        layer_directory = {
            "bronze": docs_root / "wh_bronze",
            "silver": docs_root / "wh_silver",
            "gold": docs_root / "wh_gold",
        }.get(layer)

        if layer_directory is None:
            raise ValueError(
                "Could not determine a valid Medallion layer "
                "from the approved documentation."
            )

        layer_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        file_path = (
            layer_directory
            / f"{table_name}.md"
        )

        try:
            file_path.write_text(
                documentation + "\n",
                encoding="utf-8",
            )

        except Exception as exc:
            raise RuntimeError(
                "Error saving approved Markdown documentation: "
                f"{exc}"
            ) from exc

        return file_path

    @staticmethod
    def _extract_table_name(
        documentation: str,
    ) -> str:
        """
        Extract the table name from the Markdown title.

        Expected format:

        # table_name
        """

        match = re.search(
            r"^#\s+([A-Za-z_][A-Za-z0-9_]*)\s*$",
            documentation,
            flags=re.MULTILINE,
        )

        if not match:
            raise ValueError(
                "Could not determine the table name from "
                "the Markdown documentation."
            )

        return match.group(1)

    @staticmethod
    def _extract_layer(
        documentation: str,
    ) -> str | None:
        """
        Determine the Medallion layer from the documentation.

        The method first looks for an explicit layer declaration.
        If none exists, it attempts to infer the layer from the
        documented source table names.
        """

        normalized = documentation.lower()

        # Explicit layer declarations.
        layer_patterns = {
            "bronze": (
                r"\b(?:capa|layer)\s*[:\-]\s*bronze\b",
                r"\bwh_bronze\b",
            ),
            "silver": (
                r"\b(?:capa|layer)\s*[:\-]\s*silver\b",
                r"\bwh_silver\b",
            ),
            "gold": (
                r"\b(?:capa|layer)\s*[:\-]\s*gold\b",
                r"\bwh_gold\b",
            ),
        }

        for layer, patterns in layer_patterns.items():
            for pattern in patterns:
                if re.search(
                    pattern,
                    normalized,
                ):
                    return layer

        # Infer the target layer from the documentation
        # when the generated Markdown follows the project
        # convention of documenting its source tables.
        if re.search(
            r"\bsilver\.",
            normalized,
        ):
            return "gold"

        if re.search(
            r"\bbronze\.",
            normalized,
        ):
            return "silver"

        return None

    def reject(
        self,
        proposal: Proposal,
        developer_feedback: str | None = None,
    ) -> Proposal:
        """Reject the current proposal version."""

        self._update_status(
            request_id=proposal.request_id,
            version=proposal.version,
            status=ReviewStatus.REJECTED,
            developer_feedback=developer_feedback,
        )

        proposal.status = ReviewStatus.REJECTED
        proposal.developer_feedback = developer_feedback

        self._log_review_event(
            proposal=proposal,
            action="rejected",
            feedback=developer_feedback,
        )

        return proposal

    def _persist_proposal(
        self,
        proposal: Proposal,
    ) -> None:
        """Persist a proposal version."""

        query = """
            INSERT INTO rag_knowledge.development_reviews (
                request_id,
                version,
                original_request,
                developer_feedback,
                sql_proposal,
                documentation_proposal,
                status
            )
            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            );
        """

        try:
            with psycopg.connect(self.connection_string) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        query,
                        (
                            proposal.request_id,
                            proposal.version,
                            proposal.original_request,
                            proposal.developer_feedback,
                            proposal.sql_proposal,
                            proposal.documentation_proposal,
                            proposal.status.value,
                        ),
                    )

                conn.commit()

        except Exception as exc:
            raise RuntimeError(
                f"Error persisting proposal: {exc}"
            ) from exc

    def _update_status(
        self,
        request_id: UUID,
        version: int,
        status: ReviewStatus,
        developer_feedback: str | None = None,
    ) -> None:
        """Update the state of an existing proposal version."""

        query = """
            UPDATE rag_knowledge.development_reviews
            SET
                status = %s,
                developer_feedback = COALESCE(%s, developer_feedback)
            WHERE request_id = %s
              AND version = %s;
        """

        try:
            with psycopg.connect(self.connection_string) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        query,
                        (
                            status.value,
                            developer_feedback,
                            request_id,
                            version,
                        ),
                    )

                    if cursor.rowcount == 0:
                        raise ValueError(
                            "Proposal version was not found."
                        )

                conn.commit()

        except Exception as exc:
            raise RuntimeError(
                f"Error updating proposal status: {exc}"
            ) from exc
        
    def _get_docs_directory(
        self,
        sql: str,
    ) -> Path:
        """
        Determine the documentation directory from the
        target SQL Medallion layer.

        Supports:
            CREATE TABLE
            CREATE OR REPLACE TABLE
            CREATE TABLE IF NOT EXISTS
            CREATE OR REPLACE TABLE IF NOT EXISTS
        """

        sql_lower = sql.lower()

        if re.search(
            r"\bcreate\s+(?:or\s+replace\s+)?table\s+"
            r"(?:if\s+not\s+exists\s+)?gold\.",
            sql_lower,
        ):
            return DOCS_GOLD_DIR

        if re.search(
            r"\bcreate\s+(?:or\s+replace\s+)?table\s+"
            r"(?:if\s+not\s+exists\s+)?silver\.",
            sql_lower,
        ):
            return DOCS_SILVER_DIR

        if re.search(
            r"\bcreate\s+(?:or\s+replace\s+)?table\s+"
            r"(?:if\s+not\s+exists\s+)?bronze\.",
            sql_lower,
        ):
            return DOCS_BRONZE_DIR

        raise ValueError(
            "Unable to determine the target Medallion layer "
            "from the SQL proposal."
        )

    def _extract_model_name(
        self,
        sql: str,
    ) -> str:
        """
        Extract the table name from a CREATE TABLE statement.

        Supports CREATE TABLE and CREATE OR REPLACE TABLE.
        """

        match = re.search(
            r"\bcreate\s+(?:or\s+replace\s+)?table\s+"
            r"(?:if\s+not\s+exists\s+)?"
            r"(?:gold|silver|bronze)\.([a-zA-Z0-9_]+)",
            sql,
            flags=re.IGNORECASE,
        )

        if not match:
            raise ValueError(
                "Unable to determine the model name from "
                "the SQL proposal."
            )

        return match.group(1)

    def _validate_documentation(
        self,
        documentation: str,
    ) -> None:
        """
        Validate that generated documentation follows
        the project's Markdown structure.
        """

        required_sections = [
            "# ",
            "### Descripción",
            "### Fuente",
            "### Transformaciones",
            "### Campos",
            "### Código SQL",
        ]

        for section in required_sections:
            if section not in documentation:
                raise ValueError(
                    f"Invalid documentation format. "
                    f"Missing section: {section}"
                )

        if not documentation.strip():
            raise ValueError(
                "Documentation cannot be empty."
            )
        
    def _reindex_document(
        self,
        documentation_path: Path,
    ) -> None:
        """
        Reindex an approved Markdown document in the RAG.
        """

        chunks = create_chunks(
            documentation_path
        )

        if not chunks:
            raise ValueError(
                "No chunks were generated from "
                f"{documentation_path.name}."
            )

        texts = [
            chunk.chunk_text
            for chunk in chunks
        ]

        embedding_provider = (
            OllamaEmbeddingProvider()
        )

        embeddings = (
            embedding_provider.embed_documents(
                texts
            )
        )

        vector_store = PgVectorStore(
            connection_string=self.connection_string
        )

        vector_store.delete_document_chunks(
            documentation_path.name
        )

        vector_store.insert_chunks(
            chunks,
            embeddings,
        )

    def _log_review_event(
        self,
        proposal: Proposal,
        action: str,
        feedback: str | None = None,
    ) -> None:
        """Register a human review action in LangFuse."""

        with self.langfuse.start_as_current_observation(
            as_type="span",
            name=f"development-proposal-{action}",
            input={
                "request_id": str(proposal.request_id),
                "version": proposal.version,
                "action": action,
            },
        ) as span:

            span.update(
                metadata={
                    "request_id": str(proposal.request_id),
                    "version": proposal.version,
                    "status": proposal.status.value,
                    "action": action,
                    "feedback": feedback or "",
                },
                output={
                    "sql": proposal.sql_proposal,
                    "documentation": proposal.documentation_proposal,
                },
            )

        self.langfuse.flush()
