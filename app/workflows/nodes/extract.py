from app.workflows.state import WorkflowState
from app.storage.local_fs import LocalFileStorage
from app.services.pdf_text_extraction_service import PDFTextExtractionService


def extract_node(state: WorkflowState) -> WorkflowState:
    content_uri = state.get("content_uri")
    if not content_uri:
        raise RuntimeError("Missing content_uri in state")

    storage = LocalFileStorage()
    path = storage.resolve_uri(content_uri)

    extractor = PDFTextExtractionService()
    raw_text = extractor.extract_text_from_path(path)

    return {
        **state,
        "raw_text": raw_text,
    }