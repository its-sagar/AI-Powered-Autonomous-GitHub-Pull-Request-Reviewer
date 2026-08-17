"""
app/rag/chunker.py — File chunking strategy for vector indexing.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CodeChunk:
    """A chunk of code ready for embedding."""
    content: str
    file_path: str
    chunk_index: int
    start_line: int
    end_line: int
    content_hash: str
    language: str


def chunk_file(
    file_path: str,
    content: str,
    chunk_size: int = 100,
    overlap: int = 20,
) -> list[CodeChunk]:
    """
    Split a file into overlapping line-based chunks.

    Args:
        file_path: Relative path to the file.
        content: Full file content.
        chunk_size: Number of lines per chunk.
        overlap: Number of overlapping lines between chunks.

    Returns:
        List of CodeChunk objects.
    """
    lines = content.splitlines()
    if not lines:
        return []

    language = _detect_language(file_path)
    chunks: list[CodeChunk] = []
    step = max(1, chunk_size - overlap)

    for i, start in enumerate(range(0, len(lines), step)):
        end = min(start + chunk_size, len(lines))
        chunk_lines = lines[start:end]
        chunk_content = "\n".join(chunk_lines)

        if not chunk_content.strip():
            continue

        content_hash = hashlib.sha256(chunk_content.encode()).hexdigest()[:16]
        chunks.append(
            CodeChunk(
                content=chunk_content,
                file_path=file_path,
                chunk_index=i,
                start_line=start + 1,
                end_line=end,
                content_hash=content_hash,
                language=language,
            )
        )

        if end >= len(lines):
            break

    return chunks


def _detect_language(file_path: str) -> str:
    """Detect programming language from file extension."""
    ext = Path(file_path).suffix.lower()
    language_map = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".jsx": "javascript",
        ".tsx": "typescript",
        ".java": "java",
        ".go": "go",
        ".rs": "rust",
        ".cs": "csharp",
        ".cpp": "cpp",
        ".c": "c",
        ".rb": "ruby",
        ".php": "php",
        ".swift": "swift",
        ".kt": "kotlin",
        ".md": "markdown",
        ".yml": "yaml",
        ".yaml": "yaml",
        ".json": "json",
        ".sql": "sql",
        ".sh": "bash",
        ".dockerfile": "dockerfile",
    }
    return language_map.get(ext, "text")
