"""
backend/src/agent/catalog_agent.py
Google ADK 2.0 Multi-Agent Task Delegation Architecture with mode='single_turn'.
Defines CatalogQueryAgent, ComparisonSynthesizerAgent, and CatalogCoordinatorAgent.
"""
import os
import logging
from typing import Optional, Any, List

from backend.src.config import settings
from backend.src.agent.prompts import (
    QUERY_AGENT_INSTRUCTION,
    SYNTHESIZER_INSTRUCTION,
    COORDINATOR_INSTRUCTION,
    SYSTEM_INSTRUCTION
)
from backend.src.agent.callbacks import (
    initialize_comparison_state,
    before_model_guardrail,
    after_tool_audit,
    consolidate_memories_callback
)
from backend.src.models.schemas import ComparisonMatrixOutput
from backend.src.tools.catalog_tool import query_catalog

logger = logging.getLogger("catalog_agent")

FAST_MODEL = getattr(settings, "fast_model", "gemini-3.5-flash")
SYNTHESIS_MODEL = getattr(settings, "synthesis_model", "gemini-2.5-pro")

# -----------------------------------------------------------------------------
# Agent Factory / Mock Wrapper Fallback
# -----------------------------------------------------------------------------
class MockAgent:
    """Mock ADK 2.0 Agent wrapper when google-adk is running without live cloud auth."""
    def __init__(
        self,
        name: str,
        model: str,
        instruction: str,
        tools: Optional[List[Any]] = None,
        sub_agents: Optional[List[Any]] = None,
        mode: Optional[str] = None,
        output_schema: Optional[Any] = None,
        before_agent_callback: Optional[Any] = None,
        after_agent_callback: Optional[Any] = None,
        before_model_callback: Optional[Any] = None,
        after_tool_callback: Optional[Any] = None,
        generate_content_config: Optional[Any] = None
    ):
        self.name = name
        self.model = model
        self.instruction = instruction
        self.tools = tools or []
        self.sub_agents = sub_agents or []
        self.mode = mode
        self.output_schema = output_schema
        self.before_agent_callback = before_agent_callback
        self.after_agent_callback = after_agent_callback
        self.before_model_callback = before_model_callback
        self.after_tool_callback = after_tool_callback
        self.generate_content_config = generate_content_config

def _build_agents():
    try:
        from google.adk.agents import Agent
        from google.genai import types as genai_types

        # 1. Catalog Query Leaf Subagent (Gemini 3.5 Flash)
        query_agent = Agent(
            name="catalog_query_agent",
            model=FAST_MODEL,
            instruction=QUERY_AGENT_INSTRUCTION,
            tools=[query_catalog],
            after_tool_callback=after_tool_audit,
            generate_content_config=genai_types.GenerateContentConfig(
                temperature=0.0
            )
        )

        # 2. Comparison Synthesizer Leaf Subagent (Gemini 2.5 Pro)
        synth_agent = Agent(
            name="comparison_synthesizer_agent",
            model=SYNTHESIS_MODEL,
            instruction=SYNTHESIZER_INSTRUCTION,
            output_schema=ComparisonMatrixOutput,
            output_key="comparison_synthesis",
            before_model_callback=before_model_guardrail,
            generate_content_config=genai_types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=2048
            )
        )

        # 3. Root Coordinator Agent (ADK 2.0 Single-Turn Delegation)
        coord_agent = Agent(
            name="catalog_coordinator_agent",
            model=FAST_MODEL,
            instruction=COORDINATOR_INSTRUCTION,
            sub_agents=[query_agent, synth_agent],
            mode="single_turn",
            before_agent_callback=initialize_comparison_state,
            after_agent_callback=consolidate_memories_callback,
            generate_content_config=genai_types.GenerateContentConfig(
                temperature=0.0
            )
        )

        return query_agent, synth_agent, coord_agent

    except Exception as e:
        logger.warning(f"ADK Agent live initialization fallback ({e}); creating structured MockAgent graph.")
        query_agent = MockAgent(
            name="catalog_query_agent",
            model=FAST_MODEL,
            instruction=QUERY_AGENT_INSTRUCTION,
            tools=[query_catalog],
            after_tool_callback=after_tool_audit
        )
        synth_agent = MockAgent(
            name="comparison_synthesizer_agent",
            model=SYNTHESIS_MODEL,
            instruction=SYNTHESIZER_INSTRUCTION,
            output_schema=ComparisonMatrixOutput,
            before_model_callback=before_model_guardrail
        )
        coord_agent = MockAgent(
            name="catalog_coordinator_agent",
            model=FAST_MODEL,
            instruction=COORDINATOR_INSTRUCTION,
            sub_agents=[query_agent, synth_agent],
            mode="single_turn",
            before_agent_callback=initialize_comparison_state,
            after_agent_callback=consolidate_memories_callback
        )
        return query_agent, synth_agent, coord_agent

catalog_query_agent, comparison_synthesizer_agent, root_agent = _build_agents()

def create_catalog_agent() -> Any:
    """Return the ADK Root Coordinator Agent."""
    return root_agent
