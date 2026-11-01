from langchain_core.prompts import PromptTemplate


DEVELOPER_PROMPT = PromptTemplate.from_template(
    """
Project documentation and validated source catalog:

{context}

Developer request:

{request}

Provide the most appropriate response based strictly on the
documented and validated project information.

If the developer explicitly requested a Medallion layer, do not
use or mention sources from any other layer.
"""
)

BUSINESS_PROMPT = PromptTemplate.from_template(
    """
Project documentation:

{context}

Business question:

{question}

Answer the business question using only the retrieved context.
"""
)

INSIGHT_PROMPT = PromptTemplate.from_template(
    """
Business documentation:

{context}

User question:

{question}

SQL used:

{sql}

Query result:

{data}

Explain the result to the business user.
"""
)


ERROR_PROMPT = PromptTemplate.from_template(
    """
Conversation history:

{conversation_history}

Current technical error or user request:

{error}

Retrieved project context:

{context}

Analyze the current problem considering the conversation history
when relevant.

Provide:
- Meaning of the error.
- Most likely cause.
- Affected component.
- Recommended solution.
- Relevant documentation.
"""
)


DOCUMENTATION_PROMPT = PromptTemplate.from_template(
    """
Generate the technical documentation for the following SQL model.

SQL:
{sql}

Context:
{context}
    You MUST return ONLY the Markdown documentation.

    Use EXACTLY this structure:

    # <table_name>

    ### Descripción

    <description>

    ### Fuente

    - <schema.table>

    ### Transformaciones

    - <transformation>

    ### Campos

    - **<field_name>**
    - Tipo: <data_type>
    - Descripción: <field_description>

    ### Código SQL

    ```sql
    <complete SQL>
    ```

    Rules:
    - Do not add other sections.
    - Do not remove any required section.
    - Every field must include its name, type and description.
    - Maintain the same type length when it applies.
    - Do not include calculations or metric formulas for transformation section.
    - Do not invent fields or data types.
    - Use only information available in the retrieved context.
    - If a field type cannot be determined, explicitly state that it
    is not specified in the available documentation.
    - Return only the Markdown documentation.
"""
)