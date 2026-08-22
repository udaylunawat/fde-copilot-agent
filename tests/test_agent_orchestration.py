from backend.src.agent.catalog_agent import (
    catalog_query_agent,
    comparison_synthesizer_agent,
    root_agent,
)


def test_agent_graph_hierarchy():
    assert root_agent.name in ("catalog_coordinator_agent", "bestbuy_catalog_agent")
    assert getattr(root_agent, "mode", None) == "single_turn"
    assert len(root_agent.sub_agents) == 2
    
    assert catalog_query_agent.name == "catalog_query_agent"
    assert comparison_synthesizer_agent.name == "comparison_synthesizer_agent"
    assert len(catalog_query_agent.tools) == 1
    assert getattr(comparison_synthesizer_agent, "output_schema", None) is not None
