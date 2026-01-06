from app.workflows.graph import build_workflow_graph

def main():
    graph = build_workflow_graph()

    result = graph.invoke({
        "document_id": "doc-123",
        "document_version_id": "ver-1",
        "workflow_run_id": "run-1",
        "status": "STARTED",
        "errors": [],
    })

    print(result)

if __name__ == "__main__":
    main()