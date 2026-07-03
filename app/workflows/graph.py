from langgraph.graph import StateGraph, END

from app.workflows.state import WorkflowState
from app.workflows.nodes.ingest import ingest_node
from app.workflows.nodes.classify import classify_node
from app.workflows.nodes.extract import extract_node
from app.workflows.nodes.llm_extract import llm_extract_node
from app.workflows.nodes.validate_structured import validate_structured_node
from app.workflows.nodes.chunk import chunk_node
from app.workflows.nodes.embed import embed_node
from app.workflows.nodes.retrieve import retrieve_node
from app.workflows.nodes.answer import answer_node
from app.workflows.nodes.finalize import finalize_node


def build_workflow_graph():
    graph = StateGraph(WorkflowState)

    graph.add_node("ingest", ingest_node)
    graph.add_node("extract", extract_node)
    graph.add_node("classify", classify_node)
    graph.add_node("llm_extract", llm_extract_node)
    graph.add_node("validate_structured", validate_structured_node)
    graph.add_node("chunk", chunk_node)
    graph.add_node("embed", embed_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("answer", answer_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("ingest")

    graph.add_edge("ingest", "extract")
    graph.add_edge("extract", "classify")
    graph.add_edge("classify", "llm_extract")
    graph.add_edge("llm_extract", "validate_structured")
    graph.add_edge("validate_structured", "chunk")
    graph.add_edge("chunk", "embed")
    graph.add_edge("embed", "retrieve")
    graph.add_edge("retrieve", "answer")
    graph.add_edge("answer", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
