from langgraph.graph import END, START, StateGraph

from app.agent import nodes
from app.agent.state import BPAgentState


def build_graph():
    builder = StateGraph(BPAgentState)

    builder.add_node("collect", nodes.collect)
    builder.add_node("validate_quality", nodes.validate_quality_node)
    builder.add_node("classify", nodes.classify)
    builder.add_node("escalate", nodes.escalate)
    builder.add_node("request_recheck", nodes.request_recheck)
    builder.add_node("educate", nodes.educate)

    builder.add_edge(START, "collect")
    builder.add_edge("collect", "validate_quality")
    builder.add_edge("validate_quality", "classify")
    builder.add_conditional_edges(
        "classify",
        nodes.route_after_classify,
        {
            "escalate": "escalate",
            "request_recheck": "request_recheck",
            "educate": "educate",
        },
    )
    builder.add_edge("escalate", END)
    builder.add_edge("request_recheck", END)
    builder.add_edge("educate", END)

    return builder.compile()


bp_graph = build_graph()