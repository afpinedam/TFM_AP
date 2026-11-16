"""
Streamlit interface for the analytical assistant system.

The application provides:
- Development assistant.
- Business assistant.
- Error assistant.
- Source discovery and validation.
- Human-in-the-loop proposal review.
- SQL and Markdown documentation generation.
- Conversation history.
"""

from __future__ import annotations

import os

import streamlit as st

from business_assistant import BusinessAssistant
from developer_assistant import DeveloperAssistant
from error_assistant import ErrorAssistant
from embeddings import OllamaEmbeddingProvider
from llm_service import OllamaLLM
from orchestrator import Orchestrator
from retrieval import PgVectorRetriever
from config import DATABASE_URL


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

LLM_MODEL = os.getenv(
    "OLLAMA_LLM_MODEL",
    "qwen3:14b",
)


# ---------------------------------------------------------------------
# Services
# ---------------------------------------------------------------------

@st.cache_resource
def initialize_services():
    """
    Initialize and cache application services.

    Returns:
        Tuple containing the orchestrator and individual assistants.
    """

    embedding_provider = OllamaEmbeddingProvider()

    retriever = PgVectorRetriever(
        connection_string=DATABASE_URL,
        embedding_provider=embedding_provider,
    )

    llm = OllamaLLM(
        model_name=LLM_MODEL,
    )

    developer_assistant = DeveloperAssistant(
        retriever=retriever,
        llm=llm,
        connection_string=DATABASE_URL,
    )

    business_assistant = BusinessAssistant(
        retriever=retriever,
        llm=llm,
        connection_string=DATABASE_URL,
    )

    error_assistant = ErrorAssistant(
        retriever=retriever,
        llm=llm,
    )

    orchestrator = Orchestrator(
        developer_assistant=developer_assistant,
        business_assistant=business_assistant,
        error_assistant=error_assistant,
    )

    return orchestrator

orchestrator = initialize_services()

developer_assistant = (
    orchestrator.developer_assistant
)

business_assistant = (
    orchestrator.business_assistant
)

error_assistant = (
    orchestrator.error_assistant
)


# ---------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------

st.set_page_config(
    page_title="AI Business Analytics Assistant",
    page_icon="🤖",
    layout="wide",
)


# ---------------------------------------------------------------------
# Session State
# ---------------------------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "error_messages" not in st.session_state:
    st.session_state.error_messages = []

if "source_candidates" not in st.session_state:
    st.session_state.source_candidates = None

if "source_request" not in st.session_state:
    st.session_state.source_request = None

if "proposal" not in st.session_state:
    st.session_state.proposal = None

if "proposal_status" not in st.session_state:
    st.session_state.proposal_status = None

def add_assistant_message(
    content: str,
    sql: str | None = None,
    documentation: str | None = None,
    sources: list[str] | None = None,
) -> None:
    """Add an assistant message to the conversation history."""

    message = {
        "role": "assistant",
        "content": content,
    }

    if sql:
        message["sql"] = sql

    if documentation:
        message["documentation"] = documentation

    if sources:
        message["sources"] = sources

    st.session_state.messages.append(message)

# ---------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------

st.title(
    "🤖 AI Business Analytics Assistant"
)

st.markdown(
    "Asistente inteligente para analítica y desarrollo analítico."
)


# ---------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------

st.sidebar.header(
    "Selecciona un perfil"
)

user_profile = st.sidebar.radio(
    "Tipo de usuario",
    [
        "💻 Desarrollo",
        "📊 Negocio",
    ],
)


if st.sidebar.button(
    "🗑️ Limpiar conversación"
):

    st.session_state.messages = []
    st.session_state.error_messages = []
    st.session_state.source_candidates = None
    st.session_state.source_request = None
    st.session_state.proposal = None
    st.session_state.proposal_status = None

    st.rerun()


# ---------------------------------------------------------------------
# Render conversation history
# ---------------------------------------------------------------------

for message in st.session_state.messages:

    with st.chat_message(
        message["role"]
    ):

        st.markdown(
            message["content"]
        )

        if (
            "sources" in message
            and message["sources"]
        ):

            with st.expander(
                "Fuentes consultadas"
            ):

                for source in message["sources"]:

                    st.write(
                        f"- {source}"
                    )

        if (
            "sql" in message
            and message["sql"]
        ):

            with st.expander(
                "SQL generado"
            ):

                st.code(
                    message["sql"],
                    language="sql",
                )

        if (
            "documentation" in message
            and message["documentation"]
        ):

            with st.expander(
                "Documentación Markdown"
            ):

                st.code(
                    message["documentation"],
                    language="markdown",
                )

        if (
            "data" in message
            and message["data"] is not None
        ):

            st.dataframe(
                message["data"],
                use_container_width=True,
            )


# =====================================================================
# DEVELOPMENT PROFILE
# =====================================================================

if user_profile == "💻 Desarrollo":

    st.header(
        "Herramientas para desarrollo"
    )

    assistant_mode = st.selectbox(
        "¿Qué necesitas hacer?",
        [
            "Generación y análisis SQL",
            "Análisis de errores",
        ],
    )

    # =================================================================
    # SQL / DEVELOPMENT ASSISTANT
    # =================================================================

    if assistant_mode == "Generación y análisis SQL":

        st.subheader(
            "Developer Assistant"
        )

        # -------------------------------------------------------------
        # EXISTING PROPOSAL
        # -------------------------------------------------------------

        proposal = st.session_state.proposal

        if proposal is not None:

            st.markdown(
                "### Propuesta de recurso analítico"
            )

            st.info(
                "Esta propuesta requiere revisión humana "
                "antes de ser aprobada."
            )

            # ---------------------------------------------------------
            # Version
            # ---------------------------------------------------------

            if hasattr(
                proposal,
                "version",
            ):

                st.markdown(
                    f"**Versión:** "
                    f"{proposal.version}"
                )

            # ---------------------------------------------------------
            # SQL
            # ---------------------------------------------------------

            st.markdown(
                "#### SQL propuesto"
            )

            st.code(
                proposal.sql_proposal,
                language="sql",
            )

            # ---------------------------------------------------------
            # Documentation
            # ---------------------------------------------------------

            st.markdown(
                "#### Documentación propuesta"
            )

            st.code(
                proposal.documentation_proposal,
                language="markdown",
            )

            st.markdown(
                "### Revisión humana"
            )

            col1, col2, col3 = st.columns(3)

            # =========================================================
            # APPROVE
            # =========================================================

            with col1:

                if st.button(
                    "✅ Aprobar",
                    use_container_width=True,
                ):

                    approved = (
                        orchestrator.approve_proposal(
                            proposal
                        )
                    )

                    st.session_state.proposal = approved
                    st.session_state.proposal_status = (
                        "approved"
                    )

                    add_assistant_message(
                        content=(
                            f"### Propuesta aprobada\n\n"
                            f"La versión {approved.version} ha sido "
                            f"aprobada. La documentación quedó guardada en "
                            f"`{approved.documentation_path}`.\n\n"
                            "El SQL propuesto queda documentado, pero no se "
                            "ejecuta automáticamente."
                        ),
                        sql=approved.sql_proposal,
                        documentation=approved.documentation_proposal,
)

                    st.rerun()

            # =========================================================
            # MODIFY
            # =========================================================

            with col2:

                if st.button(
                    "✏️ Modificar",
                    use_container_width=True,
                ):

                    st.session_state.proposal_status = (
                        "modifying"
                    )

                    st.rerun()

            # =========================================================
            # REJECT
            # =========================================================

            with col3:

                if st.button(
                    "❌ Rechazar",
                    use_container_width=True,
                ):

                    rejected = (
                        orchestrator.reject_proposal(
                            proposal
                        )
                    )

                    st.session_state.proposal = rejected
                    st.session_state.proposal_status = (
                        "rejected"
                    )

                    add_assistant_message(
                        content=(
                            f"### Propuesta rechazada\n\n"
                            f"La versión {rejected.version} ha sido "
                            f"rechazada."
                        ),
                        sql=rejected.sql_proposal,
                        documentation=rejected.documentation_proposal,
                    )
                    st.rerun()

            # ---------------------------------------------------------
            # Modification form
            # ---------------------------------------------------------

            if (
                st.session_state.proposal_status
                == "modifying"
            ):

                st.markdown(
                    "### Solicitar modificación"
                )

                modification = st.text_area(
                    "Describe los cambios que deseas realizar:",
                    placeholder=(
                        "Ejemplo: Cambia el nombre de la tabla "
                        "y agrega el campo model_year."
                    ),
                    key="proposal_modification",
                )

                if st.button(
                    "🔄 Generar nueva versión",
                    use_container_width=True,
                ):

                    if not modification.strip():

                        st.warning(
                            "Debes especificar qué deseas modificar."
                        )

                    else:

                        # Register the user's modification in the chat.
                        st.session_state.messages.append(
                            {
                                "role": "user",
                                "content": modification,
                            }
                        )

                        with st.spinner(
                            "Generando nueva versión..."
                        ):

                            revised_proposal = (
                                orchestrator.revise_proposal(
                                    proposal,
                                    modification,
                                )
                            )

                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": (
                                    f"### Nueva propuesta — "
                                    f"Versión {revised_proposal.version}"
                                ),
                                "sql": revised_proposal.sql_proposal,
                                "documentation": (
                                    revised_proposal.documentation_proposal
                                ),
                            }
                        )

                        st.session_state.proposal = (
                            revised_proposal
                        )

                        st.session_state.proposal_status = (
                            "reviewing"
                        )

                        st.rerun()
        # -------------------------------------------------------------
        # SOURCE CANDIDATES
        # -------------------------------------------------------------

        elif st.session_state.source_candidates:

            st.markdown(
                "### Fuentes candidatas"
            )

            st.info(
                "Se identificaron fuentes documentadas "
                "relacionadas con la solicitud. "
                "Selecciona las fuentes que deseas utilizar."
            )

            candidates = (
                st.session_state.source_candidates
            )

            selected_sources = []

            # ---------------------------------------------------------
            # Source selection
            # ---------------------------------------------------------

            for index, source in enumerate(
                candidates
            ):

                source_key = (
                    f"source_{index}"
                )

                with st.container(
                    border=True
                ):

                    selected = st.checkbox(
                        source["full_table_name"],
                        value=True,
                        key=source_key,
                    )

                    if selected:

                        selected_sources.append(
                            source
                        )

                    st.write(
                        f"**Capa:** "
                        f"{source['layer'] or 'No especificada'}"
                    )

                    st.write(
                        f"**Documento:** "
                        f"{source['document_name']}"
                    )

                    exists_text = (
                        "✅ Existe en PostgreSQL"
                        if source[
                            "exists_in_database"
                        ]
                        else "❌ No encontrada en PostgreSQL"
                    )

                    st.write(
                        f"**Estado:** {exists_text}"
                    )

                    if source["columns"]:

                        st.write(
                            "**Columnas:** "
                            + ", ".join(
                                source["columns"]
                            )
                        )

                    if source["description"]:

                        st.write(
                            f"**Descripción:** "
                            f"{source['description']}"
                        )

            st.markdown(
                "### ¿Qué deseas hacer?"
            )

            col1, col2 = st.columns(2)

            # ---------------------------------------------------------
            # Generate proposal
            # ---------------------------------------------------------

            with col1:

                if st.button(
                    "✅ Generar propuesta",
                    use_container_width=True,
                ):

                    if not selected_sources:

                        st.warning(
                            "Selecciona al menos una fuente."
                        )

                    else:

                        original_request = (
                            st.session_state.source_request
                        )

                        existing_models = (
                            developer_assistant.find_existing_models(
                                request=original_request,
                                sources=selected_sources,
                            )
                        )

                        if existing_models:
                            model_list = "\n".join(
                                f"- `{model['full_table_name']}` "
                                f"(capa {model['layer']})"
                                for model in existing_models
                            )
                            document_names = list(
                                dict.fromkeys(
                                    model["document_name"]
                                    for model in existing_models
                                    if model["document_name"]
                                )
                            )

                            add_assistant_message(
                                "Ya existe un objeto documentado que coincide "
                                "con parte del alcance solicitado:\n\n"
                                f"{model_list}\n\n"
                                "Detuve la generación y no crearé otra "
                                "propuesta, aunque la solicitud añada "
                                "dimensiones. Si necesitas ampliar el objeto, "
                                "indica que se debe modificar el existente.",
                                sources=document_names,
                            )

                            st.session_state.source_candidates = None
                            st.session_state.source_request = None
                            st.session_state.rag_results = None
                            st.session_state.proposal = None
                            st.session_state.proposal_status = None

                            st.rerun()

                        source_names = "\n".join(
                            (
                                f"- "
                                f"{source['full_table_name']}"
                            )
                            for source in selected_sources
                        )

                        generation_request = f"""
                            Original developer request:

                            {original_request}

                            The user explicitly selected the following
                            documented and validated sources:

                            {source_names}

                            IMPORTANT:

                            Generate the requested analytical resource using
                            ONLY the selected sources above.

                            Do not introduce any other table.

                            Do not introduce any other schema.

                            Do not introduce columns that are not documented
                            for the selected sources.

                            The generated SQL must contain ONLY SQL code.

                            Do not include explanations before or after the SQL.

                            Generate the corresponding Markdown documentation
                            using the required project documentation format.

                            The documentation must be returned as valid Markdown.
                            """

                        with st.spinner(
                            "Generating proposal..."
                        ):

                            proposal = (
                                orchestrator.create_development_proposal(
                                    request=generation_request,
                                    sources=selected_sources,
                                    results=st.session_state.rag_results,
                                )
                            )

                        st.session_state.proposal = proposal

                        st.session_state.proposal_status = (
                            "reviewing"
                        )

                        st.session_state.source_candidates = (
                            None
                        )

                        st.session_state.source_request = (
                            None
                        )

                        st.rerun()

            # ---------------------------------------------------------
            # Cancel
            # ---------------------------------------------------------

            with col2:

                if st.button(
                    "❌ Cancelar",
                    use_container_width=True,
                ):

                    st.session_state.source_candidates = (
                        None
                    )

                    st.session_state.source_request = (
                        None
                    )

                    st.rerun()

        # -------------------------------------------------------------
        # NORMAL DEVELOPER CHAT
        # -------------------------------------------------------------

        else:

            request = st.chat_input(
                "Describe lo que necesitas construir..."
            )

            if request:

                st.session_state.messages.append(
                    {
                        "role": "user",
                        "content": request,
                    }
                )

                # -----------------------------------------------------
                # Detect explicit Medallion layer
                # -----------------------------------------------------

                requested_layer = (
                    developer_assistant._detect_layer(
                        request
                    )
                )

                # -----------------------------------------------------
                # Explicit layer:
                # perform source discovery first.
                # -----------------------------------------------------

                if requested_layer:

                    with st.spinner(
                        "Identificando fuentes candidatas..."
                    ):

                        discovery = (
                            orchestrator.discover_developer_sources(
                                request
                            )
                        )

                    if discovery and discovery.sources:

                        st.session_state.source_candidates = [
                            {
                                "schema": source.schema,
                                "table_name": source.table_name,
                                "full_table_name": (
                                    source.full_table_name
                                ),
                                "layer": source.layer,
                                "document_name": (
                                    source.document_name
                                ),
                                "document_type": (
                                    source.document_type
                                ),
                                "description": (
                                    source.description
                                ),
                                "columns": source.columns,
                                "exists_in_database": (
                                    source.exists_in_database
                                ),
                                "documented": (
                                    source.documented
                                ),
                            }
                            for source in discovery.sources
                        ]

                        st.session_state.rag_results = (
                            discovery.results
                        )

                        st.session_state.source_request = (
                            request
                        )

                        st.rerun()

                    else:

                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": (
                                    f"No encontré fuentes "
                                    f"documentadas relevantes "
                                    f"en la capa "
                                    f"{requested_layer}."
                                ),
                                "sources": [],
                            }
                        )

                        st.rerun()

                # -----------------------------------------------------
                # No explicit layer:
                # use orchestrator.
                # -----------------------------------------------------

                else:

                    with st.spinner(
                        "Analizando solicitud..."
                    ):

                        response = orchestrator.developer(
                            request
                        ).response

                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": response.answer,
                            "sources": response.sources,
                        }
                    )

                    st.rerun()

# =================================================================
# ERROR ASSISTANT
# =================================================================

    else:

        st.subheader(
            "Error Assistant"
        )

        # -------------------------------------------------------------
        # Render error conversation
        # -------------------------------------------------------------

        for message in st.session_state.error_messages:

            with st.chat_message(
                message["role"]
            ):

                st.markdown(
                    message["content"]
                )

                if (
                    "sources" in message
                    and message["sources"]
                ):

                    with st.expander(
                        "Fuentes consultadas"
                    ):

                        for source in message["sources"]:

                            st.write(
                                f"- {source}"
                            )

        # -------------------------------------------------------------
        # User input
        # -------------------------------------------------------------

        error = st.chat_input(
            "Pega el error, traceback o SQL..."
        )

        if error:

            # ---------------------------------------------------------
            # Add current user message to session history.
            # ---------------------------------------------------------

            st.session_state.error_messages.append(
                {
                    "role": "user",
                    "content": error,
                }
            )

            # ---------------------------------------------------------
            # Analyze using conversation history.
            #
            # The current user message is already included in the
            # history, which allows the assistant to understand the
            # complete conversation.
            # ---------------------------------------------------------

            with st.spinner(
                "Analizando error..."
            ):

                response = orchestrator.error(
                    request=error,
                    history=st.session_state.error_messages,
                ).response

            # ---------------------------------------------------------
            # Add assistant response to session history.
            # ---------------------------------------------------------

            st.session_state.error_messages.append(
                {
                    "role": "assistant",
                    "content": response.analysis,
                    "sources": response.sources,
                }
            )

            st.rerun()

# =====================================================================
# BUSINESS PROFILE
# =====================================================================

else:

    st.header(
        "Asistente de negocio"
    )

    st.markdown(
        "Consulta métricas, resultados y conocimiento "
        "del negocio utilizando lenguaje natural."
    )

    question = st.chat_input(
        "¿Qué quieres analizar?"
    )

    if question:

        st.session_state.messages.append(
            {
                "role": "user",
                "content": question,
            }
        )

        with st.spinner(
            "Consultando información..."
        ):

            response = orchestrator.business(
                question
            ).response

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": response.answer,
                "sources": response.sources,
                "sql": response.sql,
                "data": response.data,
            }
        )

        st.rerun()
