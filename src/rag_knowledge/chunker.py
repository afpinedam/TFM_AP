"""
Utilities for splitting Markdown documentation into semantic chunks.

The chunker is intentionally independent from the embedding provider.

This allows the RAG pipeline to use either local Ollama embeddings
or OpenAI embeddings without changing the chunking logic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class DocumentChunk:
    """Represents a chunk of a Markdown document."""

    document_name: str
    document_path: str
    document_type: str
    section: str
    chunk_text: str
    metadata: dict[str, Any] = field(default_factory=dict)


def infer_document_type(path: Path) -> str:
    """
    Infer the semantic type of a document from its directory.

    Args:
        path: Path to the Markdown document.

    Returns:
        A normalized document type.
    """

    parts = {part.lower() for part in path.parts}

    if "wh_bronze" in parts:
        return "table_documentation_bronze"

    if "wh_silver" in parts:
        return "table_documentation_silver"

    if "wh_gold" in parts:
        return "table_documentation_gold"

    if "business" in parts:
        return "business"

    if "analytics" in parts:
        return "analytic_model"

    return "general"


def infer_layer(path: Path) -> str | None:
    """
    Infer the data warehouse layer from the document path.

    Args:
        path: Path to the Markdown document.

    Returns:
        The layer name or None if the document does not belong
        to a warehouse layer.
    """

    parts = {part.lower() for part in path.parts}

    if "wh_bronze" in parts:
        return "bronze"

    if "wh_silver" in parts:
        return "silver"

    if "wh_gold" in parts:
        return "gold"

    return None


def infer_table_name(path: Path) -> str | None:
    """
    Infer the table name from the Markdown filename.

    Example:
        dim_vehicle.md -> dim_vehicle

    Args:
        path: Path to the Markdown document.

    Returns:
        The normalized table name or None if the document
        does not represent a warehouse table.
    """

    document_type = infer_document_type(path)

    table_document_types = {
        "table_documentation_bronze",
        "table_documentation_silver",
        "table_documentation_gold",
    }

    if document_type not in table_document_types:
        return None

    return path.stem


def build_source_metadata(path: Path) -> dict[str, Any]:
    """
    Build structured metadata describing the documented source.

    The metadata identifies the warehouse layer, schema, table,
    and complete table name when the document represents a
    warehouse table.

    Args:
        path: Path to the Markdown document.

    Returns:
        Dictionary containing source metadata.
    """

    document_type = infer_document_type(path)
    layer = infer_layer(path)
    table_name = infer_table_name(path)

    metadata: dict[str, Any] = {
        "document_name": path.name,
        "document_path": str(path),
        "document_type": document_type,
    }

    if layer:
        metadata["layer"] = layer
        metadata["schema"] = layer

    if table_name:
        metadata["table_name"] = table_name

    if layer and table_name:
        metadata["full_table_name"] = f"{layer}.{table_name}"

    return metadata


def clean_markdown(text: str) -> str:
    """
    Normalize Markdown text before chunking.

    Args:
        text: Raw Markdown text.

    Returns:
        Cleaned Markdown text.
    """

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Normalize excessive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove trailing whitespace.
    text = "\n".join(
        line.rstrip()
        for line in text.splitlines()
    )

    return text.strip()


def split_by_sections(
    text: str,
    heading_level: int = 2,
) -> list[tuple[str, str]]:
    """
    Split Markdown content using headings of the requested level.

    Args:
        text: Markdown content.
        heading_level: Heading level used as semantic chunk boundary.
                       For example, 2 means '##'.

    Returns:
        A list of tuples containing:
        (section_title, section_content)
    """

    heading_pattern = (
        rf"^({'#' * heading_level})\s+(.+?)\s*$"
    )

    matches = list(
        re.finditer(
            heading_pattern,
            text,
            flags=re.MULTILINE,
        )
    )

    if not matches:
        return [("", text.strip())]

    sections: list[tuple[str, str]] = []

    # Content before the first heading.
    first_start = matches[0].start()
    preamble = text[:first_start].strip()

    if preamble:
        sections.append(
            ("", preamble)
        )

    for index, match in enumerate(matches):

        section_title = match.group(2).strip()

        content_start = match.end()

        content_end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )

        section_content = (
            text[content_start:content_end].strip()
        )

        if section_content:

            sections.append(
                (
                    section_title,
                    section_content,
                )
            )

    return sections


def create_chunks(
    file_path: str | Path,
    metadata: dict[str, Any] | None = None,
) -> list[DocumentChunk]:
    """
    Create semantic chunks from a Markdown document.

    Each '##' section becomes a chunk.

    Source identity is preserved through structured metadata
    such as layer, schema, table name, and full table name.

    Args:
        file_path: Path to the Markdown file.
        metadata: Optional metadata to attach to every generated chunk.

    Returns:
        A list of DocumentChunk objects.

    Raises:
        FileNotFoundError:
            If the document does not exist.

        UnicodeDecodeError:
            If the file cannot be decoded as UTF-8.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Documentation file not found: {path}"
        )

    if path.suffix.lower() != ".md":
        raise ValueError(
            f"Expected a Markdown file, got: {path.suffix}"
        )

    raw_text = path.read_text(
        encoding="utf-8"
    )

    cleaned_text = clean_markdown(raw_text)

    sections = split_by_sections(
        cleaned_text
    )

    source_metadata = build_source_metadata(
        path
    )

    base_metadata = {
        **source_metadata,
        **(metadata or {}),
    }

    chunks: list[DocumentChunk] = []

    for section_title, section_content in sections:

        section_name = (
            section_title
            or "Introduction"
        )

        # Keep source identity inside the chunk itself.
        contextual_text = (
            f"Document: {path.stem}\n"
        )

        if base_metadata.get("full_table_name"):
            contextual_text += (
                f"Table: "
                f"{base_metadata['full_table_name']}\n"
            )

        contextual_text += (
            f"Section: {section_name}\n\n"
            f"{section_content}"
        )

        chunk_metadata = {
            **base_metadata,
            "section": section_name,
        }

        chunks.append(
            DocumentChunk(
                document_name=path.name,
                document_path=str(path),
                document_type=source_metadata[
                    "document_type"
                ],
                section=section_name,
                chunk_text=contextual_text,
                metadata=chunk_metadata,
            )
        )

    return chunks


def create_chunks_from_directory(
    directory: str | Path,
) -> list[DocumentChunk]:
    """
    Create chunks from all Markdown files in a directory recursively.

    Args:
        directory: Directory containing Markdown documentation.

    Returns:
        A list containing chunks from all Markdown files.
    """

    directory_path = Path(directory)

    if not directory_path.exists():
        raise FileNotFoundError(
            f"Documentation directory not found: "
            f"{directory_path}"
        )

    all_chunks: list[DocumentChunk] = []

    for file_path in sorted(
        directory_path.rglob("*.md")
    ):

        all_chunks.extend(
            create_chunks(file_path)
        )

    return all_chunks


if __name__ == "__main__":

    project_root = (
        Path(__file__).resolve().parents[2]
    )

    docs_path = project_root / "docs"

    chunks = create_chunks_from_directory(
        docs_path
    )

    print(
        f"Documentation path: {docs_path}"
    )

    print(
        f"Generated chunks: {len(chunks)}"
    )

    for index, chunk in enumerate(
        chunks[:5],
        start=1,
    ):

        print(
            "\n" + "=" * 60
        )

        print(
            f"Chunk {index}"
        )

        print(
            f"Document: "
            f"{chunk.document_name}"
        )

        print(
            f"Section: "
            f"{chunk.section}"
        )

        print(
            f"Type: "
            f"{chunk.document_type}"
        )

        print(
            f"Metadata: "
            f"{chunk.metadata}"
        )

        print(
            "-" * 60
        )

        print(
            chunk.chunk_text
        )

    print(
        f"Script location: "
        f"{Path(__file__).resolve()}"
    )

    print(
        f"Project root: "
        f"{project_root}"
    )

    print(
        f"Docs path: "
        f"{docs_path}"
    )

    print(
        f"Docs exists: "
        f"{docs_path.exists()}"
    )