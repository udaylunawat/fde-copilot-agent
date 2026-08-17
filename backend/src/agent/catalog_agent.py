"""
ADK Catalog Agent Definition for Best Buy Comparison Assistant.
Uses Google ADK SDK with Gemini 2.5 Pro and BigQuery tool integration.
"""
import logging
from typing import Optional, Any

from backend.src.config import settings
from backend.src.agent.prompts import SYSTEM_INSTRUCTION
from backend.src.tools.catalog_tool import query_catalog

logger = logging.getLogger(__name__)

def create_catalog_agent() -> Any:
    """Instantiate and return the ADK Root Agent for Catalog Comparison."""
    try:
        from google.adk.agents import Agent
        from google.genai import types as genai_types

        agent = Agent(
            name="bestbuy_catalog_agent",
            model=settings.gemini_model,
            instruction=SYSTEM_INSTRUCTION,
            description="Agent that performs structured product comparison over BigQuery catalog.",
            tools=[query_catalog],
            generate_content_config=genai_types.GenerateContentConfig(
                temperature=settings.temperature,
                max_output_tokens=settings.max_output_tokens,
            )
        )
        logger.info(f"Initialized Google ADK Catalog Agent with model '{settings.gemini_model}'")
        return agent
    except ImportError:
        logger.warning("google.adk package not found in current python env; returning agent definition wrapper.")
        
        class MockADKAgent:
            def __init__(self, name: str, model: str, instruction: str, tools: list):
                self.name = name
                self.model = model
                self.instruction = instruction
                self.tools = tools

        return MockADKAgent(
            name="bestbuy_catalog_agent",
            model=settings.gemini_model,
            instruction=SYSTEM_INSTRUCTION,
            tools=[query_catalog]
        )

# Global singleton agent instance
root_agent = create_catalog_agent()
