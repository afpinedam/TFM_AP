"""
Assistant for analytical development tasks.

Uses RAG context to generate SQL, explain SQL,
identify relevant data assets, and generate documentation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from llm_service import OllamaLLM
from retrieval import PgVectorRetriever
from development_review import (
    DevelopmentReviewManager,
    Proposal,
)
from prompts import (
    DEVELOPER_PROMPT,
    DOCUMENTATION_PROMPT,
)
from langchain_core.documents import Document


SYSTEM_PROMPT = """
You are the Analytical Development Assistant for a business analytics project.

Your users are:
- Data Engineers
- Data Analysts
- BI Developers

Your primary responsibility is to help developers create and understand
analytical SQL using the project's documented data model.

IMPORTANT:
The retrieved project documentation is the ONLY source of truth.

You MUST follow these rules:

1. NEVER invent:
   - schemas
   - tables
   - columns
   - metrics
   - business rules
   - analytical models
   - relationships
   - source data

2. Use only objects explicitly present in the retrieved context.

3. SOURCE AND LAYER RESTRICTIONS:

   If the request specifies a Medallion layer such as Bronze, Silver,
   or Gold, ONLY use objects belonging to that layer.

   Never introduce a table from another layer, even if that table appears
   semantically relevant.

   The layer restriction has priority over semantic relevance.

4. SOURCE VALIDATION:

   The retrieved context may contain an explicit source catalog.

   For every table used in the response:
   - Verify that the table appears in the retrieved context.
   - Verify its documented schema.
   - Verify its documented layer.
   - Verify its documented columns.

   If a table is marked as existing in PostgreSQL, do not say that the
   developer must validate whether the table exists.

   If a requested column is present in the validated source information,
   treat it as an available documented column.

   Only say that information must be validated when it is genuinely
   missing from the retrieved context.

5. Before proposing a table in the requested layer:
   - Do not block a request because an existing object has similar metrics
     or dimensions.
   - After generating the SQL, check whether its destination table name
     already exists in PostgreSQL. Stop only when that exact destination
     table already exists.

6. SQL generation for new tables:
   - Prefer Silver and Gold objects for analytical queries.
   - Do not query Bronze unless explicitly required.
   - Use only documented schemas, tables and columns.
   - Use documented business rules and metric definitions.
   - Never invent joins.
   - Never assume relationships that are not documented.
   - Respect any explicit layer restriction from the developer request.

7. When creating a new analytical model:
   - Clearly state whether an existing model was found.
   - Explain the proposed analytical purpose.
   - Provide the SQL.
   - Identify the source tables and columns used.
   - Clearly state that the SQL requires human validation before execution.

8. When explaining SQL:
   - Explain the purpose.
   - Identify every table used.
   - Identify every column used.
   - Explain joins and aggregations.
   - Explain relevant business rules.

9. When generating documentation:
   - Use the project's terminology.
   - Do not introduce undocumented concepts.
   - Generate documentation based only on the SQL and retrieved context.

10. If the retrieved context is insufficient:
    - Do NOT guess.
    - Say explicitly that the available project documentation is
      insufficient to answer the request.
    - Identify what information is missing.

11. Always answer in Spanish.

12. For SQL generation:
    - Return a short explanation first.
    - Then return the SQL in a SQL code block.
    - Then list the documentation sources used.

Your goal is correctness and traceability, not creativity.
"""


@dataclass
class DeveloperResponse:
    """Response generated for a development request."""

    answer: str
    sources: list[str]


class ExistingTargetTableError(RuntimeError):
    """Raised when generated SQL targets a table that already exists."""

    def __init__(self, table_name: str) -> None:
        self.table_name = table_name
        super().__init__(table_name)


class DeveloperAssistant:
    """Assist developers using RAG-grounded project knowledge."""

    def __init__(
        self,
        retriever: PgVectorRetriever,
        llm: OllamaLLM,
        connection_string: str,
    ) -> None:
        """
        Initialize the Developer Assistant.

        Args:
            retriever:
                Retriever used to access project documentation.

            llm:
                Language model used to generate responses.

            connection_string:
                PostgreSQL connection string used by the
                development review manager.
        """

        self.retriever = retriever
        self.llm = llm

        self.review_manager = DevelopmentReviewManager(
            connection_string=connection_string,
        )

    def ask(
        self,
        request: str,
        sources=None,
        results=None,
        observation_name: str = "llm_generation_sql",
    ) -> DeveloperResponse:
        """
        Process a developer request using retrieved project context.

        The method first detects whether the user explicitly requested
        a Medallion layer. If so, source discovery is restricted to that
        layer before the context is sent to the LLM.
        """

        if not request.strip():
            raise ValueError("Request cannot be empty.")

        requested_layer = self._detect_layer(request)

        if sources is None or results is None:
            discovery = self.retriever.discover_sources(
                query=request,
                layer=requested_layer,
            )
            sources = discovery.sources
            results = discovery.results

        # -------------------------------------------------------------
        # IMPORTANT:
        # If a layer was explicitly requested, only retain chunks
        # belonging to that layer.
        # -------------------------------------------------------------

        if requested_layer:

            results = [
                result
                for result in results
                if self._result_matches_layer(
                    result.metadata,
                    requested_layer,
                )
            ]

        context = self._build_context(
            results=results,
            sources=sources,
            requested_layer=requested_layer,
        )

        prompt = DEVELOPER_PROMPT.format(
            context=context,
            request=request,
        )

        answer = self.llm.generate(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            observation_name=observation_name,
        )

        source_names = list(
            dict.fromkeys(
                (
                    source.get("document_name", "")
                    if isinstance(source, dict)
                    else source.document_name
                )
                for source in sources
            )
        )

        return DeveloperResponse(
            answer=answer,
            sources=source_names,
        )

    @staticmethod
    def _detect_layer(
        request: str,
    ) -> str | None:
        """
        Detect an explicit Medallion layer restriction.

        Returns:
            'bronze', 'silver', 'gold', or None.
        """

        normalized = request.lower()

        layer_patterns = {
            "bronze": [
                r"\bcapa\s+bronze\b",
                r"\bsolo\s+bronze\b",
                r"\búnicamente\s+bronze\b",
                r"\bunicamente\s+bronze\b",
                r"\btablas\s+bronze\b",
                r"\bfuentes\s+bronze\b",
                r"\bbronze\b",
            ],
            "silver": [
                r"\bcapa\s+silver\b",
                r"\bsolo\s+silver\b",
                r"\búnicamente\s+silver\b",
                r"\bunicamente\s+silver\b",
                r"\btablas\s+silver\b",
                r"\bfuentes\s+silver\b",
                r"\bsilver\b",
            ],
            "gold": [
                r"\bcapa\s+gold\b",
                r"\bsolo\s+gold\b",
                r"\búnicamente\s+gold\b",
                r"\bunicamente\s+gold\b",
                r"\btablas\s+gold\b",
                r"\bfuentes\s+gold\b",
                r"\bgold\b",
            ],
        }

        for layer, patterns in layer_patterns.items():

            for pattern in patterns:

                if re.search(
                    pattern,
                    normalized,
                ):
                    return layer

        return None

    @staticmethod
    def _result_matches_layer(
        metadata: dict,
        requested_layer: str,
    ) -> bool:
        """
        Check whether a retrieved chunk belongs to the requested layer.
        """

        if not metadata:
            return False

        layer = metadata.get("layer")

        if not layer:
            return False

        return (
            str(layer).strip().lower()
            == requested_layer
        )

    @staticmethod
    def _build_context(
        results,
        sources,
        requested_layer: str | None = None,
    ) -> str:
        """
        Build LangChain Document objects from retrieved RAG results
        and convert them into the final LLM context.

        The context contains:
        - Explicit validated source catalog.
        - Database existence status.
        - Documented columns.
        - Semantic documentation chunks.
        """

        documents = [
            Document(
                page_content=result.chunk_text,
                metadata={
                    "document_name": result.document_name,
                    "section": result.section,
                    "document_type": result.document_type,
                    "layer": result.metadata.get("layer"),
                    "schema": result.metadata.get("schema"),
                    "table_name": result.metadata.get("table_name"),
                    "similarity": result.similarity,
                },
            )
            for result in results
        ]

        sections = []

        # -------------------------------------------------------------
        # Validated source catalog
        # -------------------------------------------------------------

        sections.append(
            "=== VALIDATED SOURCE CATALOG ==="
        )

        for source in sources:

            if isinstance(source, dict):

                layer = (
                    source.get("layer")
                    or "not specified"
                )

                schema = source.get("schema")
                table_name = source.get("table_name")
                full_table_name = source.get(
                    "full_table_name"
                )

                exists = (
                    "YES"
                    if source.get(
                        "exists_in_database"
                    )
                    else "NO"
                )

                columns = (
                    ", ".join(
                        source.get(
                            "columns",
                            [],
                        )
                    )
                    or "No columns available"
                )

                document_name = source.get(
                    "document_name"
                )

            else:

                layer = (
                    source.layer
                    if source.layer
                    else "not specified"
                )

                schema = source.schema
                table_name = source.table_name
                full_table_name = (
                    source.full_table_name
                )

                exists = (
                    "YES"
                    if source.exists_in_database
                    else "NO"
                )

                columns = (
                    ", ".join(source.columns)
                    if source.columns
                    else "No columns available"
                )

                document_name = (
                    source.document_name
                )

            sections.append(
                f"""
Source:
- Schema: {schema}
- Table: {table_name}
- Full name: {full_table_name}
- Layer: {layer}
- Database exists: {exists}
- Documented: YES
- Columns: {columns}
- Documentation: {document_name}
"""
            )

        # -------------------------------------------------------------
        # Layer restriction
        # -------------------------------------------------------------

        if requested_layer:

            sections.append(
                f"""
=== ACTIVE LAYER RESTRICTION ===

The developer explicitly requested the {requested_layer.upper()} layer.

ONLY sources belonging to this layer may be used.

Do NOT use:
- Bronze
- Silver
- Gold

unless they correspond exactly to the requested layer.
"""
            )

        # -------------------------------------------------------------
        # Semantic documentation
        # -------------------------------------------------------------

        sections.append(
            "=== DOCUMENTATION DETAILS ==="
        )

        for index, document in enumerate(
            documents,
            start=1,
        ):

            metadata = document.metadata

            sections.append(
                f"""
    --- DOCUMENT {index} ---
    Document: {metadata.get("document_name")}
    Section: {metadata.get("section")}
    Document type: {metadata.get("document_type")}
    Layer: {metadata.get("layer", "not specified")}
    Schema: {metadata.get("schema", "not specified")}
    Table: {metadata.get("table_name", "not specified")}
    Similarity: {metadata.get("similarity", 0):.4f}

    {document.page_content}
    """
            )

        return "\n".join(sections)

    def explain_sql(
        self,
        sql: str,
    ) -> DeveloperResponse:
        """Explain a SQL query using project documentation as context."""

        if not sql.strip():
            raise ValueError("SQL cannot be empty.")

        request = f"""
Explain the following SQL query using the project's
documentation and business rules.

SQL:
{sql}

Explain:
- Purpose of the query.
- Tables used.
- Relevant columns.
- Business rules applied.
- Expected analytical result.
"""

        return self.ask(
            request=request,
        )

    def document_sql(
        self,
        sql: str,
        sources,
        results,
    ) -> DeveloperResponse:
        """Generate Markdown documentation for a SQL statement."""

        if not sql.strip():
            raise ValueError("SQL cannot be empty.")

        request = DOCUMENTATION_PROMPT.format(
            sql=sql,
            context="",
        )

        return self.ask(
            request=request,
            sources=sources,
            results=results,
            observation_name="llm_generation_documentation",
        )

    def create_proposal(
        self,
        request: str,
        sources,
        results,
    ) -> Proposal:
        """
        Generate the SQL and Markdown documentation proposal.
        """

        sql_response = self.ask(
            request=f"""
    Generate the SQL for the following analytical development request:

    {request}

    IMPORTANT OUTPUT RULES:

    - Provide a short explanation first.
    - Then provide the complete SQL inside exactly one ```sql``` code block.
    - The SQL code block must contain ONLY executable SQL.
    - Do not put explanations, comments, source descriptions,
    Markdown or other text inside the SQL code block.
    - Use ONLY the validated sources provided in the context.
    - Do not invent tables or columns.
    """,

    sources=sources,
    results=results,

    observation_name="llm_generation_sql",
        )

        sql = self._extract_sql(
            sql_response.answer
        )

        target = self._extract_target_table(sql)
        if target and self._target_table_exists(target, sources):
            raise ExistingTargetTableError(target[2])

        documentation_response = (
            self.document_sql(
                sql=sql,
                sources=sources,
                results=results,
            )
        )

        existing_model = self.find_existing_documented_model(
            documentation=documentation_response.answer,
            sources=sources,
        )
        if existing_model:
            raise ExistingTargetTableError(existing_model)

        return self.review_manager.create_request(
            original_request=request,
            sql_proposal=sql,
            documentation_proposal=documentation_response.answer,
            selected_sources=sources,
            rag_results=results,
        )

    def revise_proposal(
        self,
        proposal: Proposal,
        developer_feedback: str,
    ) -> Proposal:
        """
        Generate a revised SQL and documentation proposal.
        """

        revision_request = f"""
    Original developer request:

    {proposal.original_request}

    Previous SQL:

    SQL_START
    {proposal.sql_proposal}
    SQL_END

    Previous documentation:

    DOCUMENTATION_START
    {proposal.documentation_proposal}
    DOCUMENTATION_END

    Developer feedback:

    {developer_feedback}

    Generate a revised SQL proposal.

    IMPORTANT RULES:

    - Apply the developer feedback.
    - Use only documented and validated tables and columns.
    - Do not introduce undocumented sources.
    - Return a short explanation followed by exactly one SQL code block.
    - The SQL code block must contain ONLY executable SQL.
    - Do not put explanations, documentation, source lists or notes
    inside the SQL code block.
    - Do not return SQL outside the SQL code block.
    """

        response = self.ask(
            request=revision_request,
            sources=proposal.selected_sources,
            results=proposal.rag_results,
        )

        new_sql = self._extract_sql(
            response.answer
        )

        documentation_response = self.document_sql(
            sql=new_sql,
            sources=proposal.selected_sources,
            results=proposal.rag_results,
        )

        new_documentation = (
            documentation_response.answer
        )

        existing_target = self.find_existing_proposal_table(
            sql=new_sql,
            documentation=new_documentation,
            sources=proposal.selected_sources,
        )
        if existing_target:
            raise ExistingTargetTableError(existing_target)

        return self.review_manager.modify(
            current_proposal=proposal,
            developer_feedback=developer_feedback,
            new_sql=new_sql,
            new_documentation=new_documentation,
        )

    def review_loop(
        assistant,
        proposal,
    ) -> Proposal:
        """
        Run the human-in-the-loop review cycle indefinitely until
        the developer approves or rejects the proposal.
        """

        current = proposal

        while True:

            print("\n" + "=" * 70)
            print(
                f"VERSION {current.version}"
            )
            print("=" * 70)

            print("\nSQL PROPUESTO:")
            print(
                current.sql_proposal
            )

            print(
                "\nDOCUMENTACIÓN PROPUESTA:"
            )
            print(
                current.documentation_proposal
            )

            print(
                "\n¿Qué deseas hacer?"
                "\n[A] Aprobar"
                "\n[M] Modificar"
                "\n[R] Rechazar"
            )

            action = input(
                "\nAcción: "
            ).strip().lower()

            if action == "a":

                current = (
                    assistant.review_manager.approve(
                        current
                    )
                )

                print(
                    "\nPropuesta aprobada."
                )

                return current

            if action == "r":

                feedback = input(
                    "\nMotivo del rechazo (opcional): "
                ).strip()

                current = (
                    assistant.review_manager.reject(
                        current,
                        feedback or None,
                    )
                )

                print(
                    "\nPropuesta rechazada."
                )

                return current

            if action == "m":

                feedback = input(
                    "\nDescribe el cambio que deseas realizar: "
                ).strip()

                if not feedback:

                    print(
                        "Debes especificar qué quieres modificar."
                    )

                    continue

                current = (
                    assistant.revise_proposal(
                        current,
                        feedback,
                    )
                )

                continue

            print(
                "Opción no válida."
            )

    @staticmethod
    def _extract_sql(text: str) -> str:
        """
        Extract only the SQL code from an LLM response.

        The SQL must be contained inside a ```sql ... ``` block.
        """

        import re

        match = re.search(
            r"```sql\s*(.*?)\s*```",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if not match:
            raise ValueError(
                "The LLM response does not contain a valid SQL code block."
            )

        sql = match.group(1).strip()

        if not sql:
            raise ValueError(
                "The extracted SQL code is empty."
            )

        return sql

    @staticmethod
    def _extract_target_table(sql: str) -> tuple[str | None, str, str] | None:
        """Return schema, table and display name from a CREATE TABLE statement."""
        match = re.search(
            r"\bCREATE\s+(?:OR\s+REPLACE\s+)?TABLE\s+"
            r"(?:IF\s+NOT\s+EXISTS\s+)?"
            r'(?:("(?:""|[^"])+"|[\w$]+)\s*\.\s*)?'
            r'("(?:""|[^"])+"|[\w$]+)',
            sql,
            flags=re.IGNORECASE,
        )
        if not match:
            return None

        def identifier(value: str) -> str:
            if value.startswith('"') and value.endswith('"'):
                return value[1:-1].replace('""', '"')
            return value.lower()

        schema = identifier(match.group(1)) if match.group(1) else None
        table = identifier(match.group(2))
        display_name = f"{schema}.{table}" if schema else table
        return schema, table, display_name

    def _target_table_exists(self, target, sources) -> bool:
        """Check exact destination name against PostgreSQL and source metadata."""
        schema, table_name, _ = target

        if schema:
            return self.retriever.validate_table(schema, table_name)["exists"]

        # Unqualified PostgreSQL CREATE TABLE statements use the active
        # search_path; check its usual public schema and the selected catalog.
        if self.retriever.validate_table("public", table_name)["exists"]:
            return True

        for source in sources:
            if isinstance(source, dict):
                source_schema = source.get("schema")
                source_table = source.get("table_name")
                exists = source.get("exists_in_database", False)
            else:
                source_schema = source.schema
                source_table = source.table_name
                exists = source.exists_in_database

            if (
                exists
                and source_table == table_name
                and (source_schema == "public" or not source_schema)
            ):
                return True

        return False

    @classmethod
    def find_existing_documented_model(
        cls,
        documentation: str,
        sources,
    ) -> str | None:
        """Match the documentation title to an existing selected table."""
        title_match = re.search(
            r"(?:\*\*)?#{1,6}\s*"
            r"(`?[A-Za-z_][\w$]*(?:\.[A-Za-z_][\w$]*)?`?)"
            r"(?=\s*(?:\*\*|$|\s{2,}))",
            documentation,
            flags=re.MULTILINE,
        )
        if not title_match:
            return None

        title = title_match.group(1).strip().strip("*` ").lower()
        for source in sources:
            if isinstance(source, dict):
                full_name = source.get("full_table_name", "")
                exists = source.get("exists_in_database", False)
            else:
                full_name = source.full_table_name
                exists = source.exists_in_database

            if exists and full_name.strip().lower() == title:
                return full_name
        return None

    def find_existing_proposal_table(
        self,
        sql: str,
        documentation: str,
        sources,
    ) -> str | None:
        """Return an existing SQL destination or documented output name."""
        target = self._extract_target_table(sql)
        if target and self._target_table_exists(target, sources):
            return target[2]
        return self.find_existing_documented_model(
            documentation=documentation,
            sources=sources,
        )
