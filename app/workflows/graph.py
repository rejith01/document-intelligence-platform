from langgraph.graph import StateGraph, END
from app.workflows.state import WorkflowState
from app.workflows.nodes.ingest import ingest_node
from app.workflows.nodes.classify import classify_node
from app.workflows.nodes.extract import extract_node
from app.workflows.nodes.finalize import finalize_node

from langgraph.graph import StateGraph, END

from app.workflows.state import WorkflowState
from app.workflows.nodes.ingest import ingest_node
from app.workflows.nodes.classify import classify_node
from app.workflows.nodes.extract import extract_node
from app.workflows.nodes.finalize import finalize_node


def build_workflow_graph():
    graph = StateGraph(WorkflowState)

    graph.add_node("ingest", ingest_node)
    graph.add_node("classify", classify_node)
    graph.add_node("extract", extract_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("ingest")

    graph.add_edge("ingest", "classify")
    graph.add_edge("classify", "extract")
    graph.add_edge("extract", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
