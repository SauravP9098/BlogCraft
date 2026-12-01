from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from backend.nodes.reducer import merge_content
from backend.schemas import State

# merge_content -> END
reducer_graph = StateGraph(State)
reducer_graph.add_node("merge_content", merge_content)

reducer_graph.add_edge(START, "merge_content")
reducer_graph.add_edge("merge_content", END)

reducer_subgraph = reducer_graph.compile()
