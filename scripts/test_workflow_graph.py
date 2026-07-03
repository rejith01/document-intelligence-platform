import os
from io import BytesIO
from reportlab.pdfgen import canvas
from app.workflows.graph import build_workflow_graph
from app.storage.local_fs import LocalFileStorage

def main():
    os.environ["BLOB_STORAGE_PATH"] = "./local_blobs"
    storage = LocalFileStorage()

    # Create dummy PDF holding an invoice
    buffer = BytesIO()
    c = canvas.Canvas(buffer)
    c.drawString(100, 750, "Invoice #INV-12345")
    c.drawString(100, 730, "Total Amount: 150.00")
    c.save()
    pdf_bytes = buffer.getvalue()

    uri, _ = storage.store_bytes(pdf_bytes)

    graph = build_workflow_graph()

    from app.workflows.nodes.embed import _hash_to_vector
    q_str = "What is the total amount?"
    result = graph.invoke({
        "document_id": "doc-123",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "STARTED",
        "content_uri": uri,
        "retrieval_query": {
            "query_text": q_str,
            "query_embedding": _hash_to_vector(q_str)
        },
        "errors": [],
    })

    import pprint
    pprint.pprint(result)

if __name__ == "__main__":
    main()