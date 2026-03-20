from pathlib import Path
import re
from typing import cast

from PyPDF2 import PdfReader

from app.workflows.state import WorkflowState
from app.storage.local_fs import LocalFileStorage


def _resolve_localfs_uri(uri: str) -> Path:
    if not uri.startswith("localfs://"):
        raise RuntimeError(f"Unsupported URI scheme: {uri}")

    storage = LocalFileStorage()
    return storage.resolve_uri(uri)


def _normalize_text(text: str) -> str:
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def extract_node(state: WorkflowState) -> WorkflowState:
    content_uri = state.get("content_uri")
    if not content_uri:
        raise RuntimeError("Missing content_uri in state")

    path = _resolve_localfs_uri(content_uri)

    if not path.exists():
        raise RuntimeError(f"File not found for URI: {content_uri}")

    try:
        reader = PdfReader(str(path))
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)

        raw_text = "\n".join(pages_text)

    except Exception as exc:
        raise RuntimeError(f"PDF extraction failed: {exc}") from exc

    normalized = _normalize_text(raw_text)

    return {
        **state,
        "raw_text": normalized,
    }
