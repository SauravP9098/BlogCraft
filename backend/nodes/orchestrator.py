from __future__ import annotations

import logging
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import Send

from backend.config import ORCH_EVIDENCE_LIMIT
from backend.llm import llm
from backend.prompts.orchestrator import ORCH_SYSTEM
from backend.schemas import Plan, State, Task

logger = logging.getLogger(__name__)


def orchestrator_node(state: State) -> dict:
    planner = llm.with_structured_output(Plan)

    mode = state.get("mode", "closed_book")
    evidence = state.get("evidence", [])

    forced_kind = "news_roundup" if mode == "open_book" else None

    try:
        plan = planner.invoke(
            [
                SystemMessage(content=ORCH_SYSTEM),
                HumanMessage(
                    content=(
                        f"Topic: {state['topic']}\n"
                        f"Mode: {mode}\n"
                        f"As-of: {state['as_of']} (recency_days={state['recency_days']})\n"
                        f"{'Force blog_kind=news_roundup' if forced_kind else ''}\n\n"
                        f"Evidence:\n{[e.model_dump() for e in evidence][:ORCH_EVIDENCE_LIMIT]}"
                    )
                ),
            ]
        )
    except Exception as e:
        logger.warning(f"[Orchestrator] Structured planning failed ({e}). Using robust fallback outline.")
        title = state["topic"].strip().title()
        plan = Plan(
            blog_title=title,
            audience="Software Engineers and Technical Architects",
            tone="Technical, authoritative, and practical",
            blog_kind="news_roundup" if forced_kind else "explainer",
            tasks=[
                Task(
                    id=1,
                    title="Introduction and Key Concepts",
                    goal=f"Introduce {title} and explain foundational background.",
                    bullets=[
                        "Contextualize the core technical problem",
                        "Key definitions and operational landscape",
                        "High-level architecture and scope of coverage",
                    ],
                    target_words=300,
                ),
                Task(
                    id=2,
                    title="Core Architecture & Implementation Details",
                    goal="Deep dive into technical workings and mechanics.",
                    bullets=[
                        "Step-by-step breakdown of internal mechanics",
                        "Code snippets and architectural patterns",
                        "Best practices and performance trade-offs",
                    ],
                    target_words=450,
                    requires_code=True,
                ),
                Task(
                    id=3,
                    title="Real-World Applications & Benchmarks",
                    goal="Evaluate practical use-cases and performance.",
                    bullets=[
                        "Concrete production deployment scenarios",
                        "Empirical benchmarks and latency comparisons",
                        "Edge cases, pitfalls, and failure modes",
                    ],
                    target_words=400,
                ),
                Task(
                    id=4,
                    title="Future Outlook and Key Takeaways",
                    goal="Summarize insights and forward-looking guidance.",
                    bullets=[
                        "Summary of key technical principles",
                        "Emerging standards and roadmap considerations",
                        "Actionable recommendations for engineering teams",
                    ],
                    target_words=250,
                ),
            ],
        )

    if forced_kind:
        plan.blog_kind = "news_roundup"

    return {"plan": plan}


def fanout(state: State):
    assert state["plan"] is not None
    return [
        Send(
            "worker",
            {
                "task": task.model_dump(),
                "topic": state["topic"],
                "mode": state["mode"],
                "as_of": state["as_of"],
                "recency_days": state["recency_days"],
                "plan": state["plan"].model_dump(),
                "evidence": [e.model_dump() for e in state.get("evidence", [])],
            },
        )
        for task in state["plan"].tasks
    ]
