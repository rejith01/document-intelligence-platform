from langgraph.graph import StateGraph, END

from app.workflows.state import WorkflowState
from app.workflows.nodes.ingest import ingest_node
from app.workflows.nodes.classify import classify_node
from app.workflows.nodes.extract import extract_node
from app.workflows.nodes.chunk import chunk_node
from app.workflows.nodes.embed import embed_node
from app.workflows.nodes.retrieve import retrieve_node
from app.workflows.nodes.answer import answer_node
from app.workflows.nodes.finalize import finalize_node


def build_workflow_graph():
    graph = StateGraph(WorkflowState)

    graph.add_node("ingest", ingest_node)
    graph.add_node("classify", classify_node)
    graph.add_node("extract", extract_node)
    graph.add_node("chunk", chunk_node)
    graph.add_node("embed", embed_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("answer", answer_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("ingest")

    graph.add_edge("ingest", "classify")
    graph.add_edge("classify", "extract")
    graph.add_edge("extract", "chunk")
    graph.add_edge("chunk", "embed")
    graph.add_edge("embed", "retrieve")
    graph.add_edge("retrieve", "answer")
    graph.add_edge("answer", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
