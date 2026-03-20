from pathlib import Path
import tempfile

from reportlab.pdfgen import canvas
from typing import cast
from app.workflows.state import WorkflowState
from app.workflows.nodes.extract import extract_node
from app.storage.local_fs import LocalFileStorage
from app.workflows.state import SCHEMA_VERSION
from app.workflows.hash import compute_state_hash


def _make_test_pdf(text: str, path: Path) -> None:
    c = canvas.Canvas(str(path))
    c.drawString(100, 750, text)
    c.save()


def _base_state(uri: str, content_hash: str) -> WorkflowState:
    state = {
        "schema_version": SCHEMA_VERSION,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "INGESTED",
        "errors": [],
        "content_uri": uri,
        "content_hash": content_hash,
        "raw_text": "",
        "parent_state_hash": None,
    }
    state["state_hash"] = compute_state_hash(state)

    return cast(WorkflowState, state)


def test_extract_node_reads_pdf_and_sets_raw_text(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        monkeypatch.setenv("BLOB_STORAGE_PATH", tmp)

        pdf_path = Path(tmp) / "test.pdf"
        _make_test_pdf("Hello World", pdf_path)

        storage = LocalFileStorage()
        data = pdf_path.read_bytes()
        uri, content_hash = storage.store_bytes(data)

        state = _base_state(uri, content_hash)

        new_state = extract_node(state)

        assert "raw_text" in new_state
        assert "Hello World" in new_state["raw_text"]


def test_extract_node_missing_uri_fails():
    state = {
        "schema_version": SCHEMA_VERSION,
        "document_id": "doc1",
        "document_version_id": "ver1",
        "workflow_run_id": "run1",
        "status": "INGESTED",
        "errors": [],
        "content_hash": "abc",
        "raw_text": "",
        "parent_state_hash": None,
        "state_hash": "",
    }

    try:
        extract_node(state)  # type: ignore
        assert False, "Expected failure"
    except RuntimeError as exc:
        assert "content_uri" in str(exc)


def test_extract_node_missing_file_fails(monkeypatch):
    monkeypatch.setenv("BLOB_STORAGE_PATH", "/tmp")

    state = _base_state("localfs://doesnotexist", "doesnotexist")

    try:
        extract_node(state)
        assert False, "Expected failure"
    except RuntimeError as exc:
        assert "File not found" in str(exc)
