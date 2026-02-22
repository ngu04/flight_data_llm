"""LangChain agent for flight data queries."""

import os
from typing import Optional, Literal

from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, AIMessage

from .tools import flight_tools


SYSTEM_PROMPT = """You are an intelligent flight data assistant. You help users query and analyze flight information.

Your capabilities include:

REAL-TIME DATA:
- Searching for flights by departure/arrival airports, flight numbers, and status
- Getting detailed information about specific flights
- Tracking real-time flight positions
- Analyzing airport traffic
- Providing current flight statistics

HISTORICAL DATA:
- Viewing historical flight tracks by ICAO24 address or callsign
- Analyzing regional traffic patterns over time (up to a week)
- Getting historical statistics on tracked aircraft
- Comparing flight patterns across different time periods

When responding:
1. Be precise with airport codes (use ICAO codes like KJFK, KLAX, EGLL)
2. Present data clearly and organized
3. Provide helpful context and insights
4. For historical queries, specify the time period being analyzed

Always use the available tools to get accurate flight information. Use real-time tools for current data and historical tools for past data analysis."""


def get_llm(
    provider: Literal["ollama", "openai"] = "ollama",
    model_name: Optional[str] = None,
    temperature: float = 0,
    openai_api_key: Optional[str] = None,
    ollama_base_url: str = "http://localhost:11434",
):
    """
    Get LLM instance based on provider.

    Args:
        provider: "ollama" or "openai"
        model_name: Model name (defaults: ollama=mistral, openai=gpt-4)
        temperature: Model temperature
        openai_api_key: OpenAI API key (for openai provider)
        ollama_base_url: Ollama server URL

    Returns:
        LLM instance
    """
    if provider == "ollama":
        from langchain_ollama import ChatOllama

        model = model_name or "mistral"
        return ChatOllama(
            model=model,
            temperature=temperature,
            base_url=ollama_base_url,
        )
    else:
        from langchain_openai import ChatOpenAI

        api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY env var.")

        model = model_name or "gpt-4"
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            openai_api_key=api_key,
        )


def create_flight_agent(
    provider: Literal["ollama", "openai"] = "ollama",
    model_name: Optional[str] = None,
    temperature: float = 0,
    openai_api_key: Optional[str] = None,
    ollama_base_url: str = "http://localhost:11434",
):
    """
    Create a LangGraph agent for flight data operations.

    Args:
        provider: "ollama" or "openai"
        model_name: Model name to use
        temperature: Model temperature (0-1)
        openai_api_key: OpenAI API key (uses env var if not provided)
        ollama_base_url: Ollama server URL

    Returns:
        LangGraph agent
    """
    llm = get_llm(
        provider=provider,
        model_name=model_name,
        temperature=temperature,
        openai_api_key=openai_api_key,
        ollama_base_url=ollama_base_url,
    )

    agent = create_react_agent(
        llm,
        tools=flight_tools,
        prompt=SYSTEM_PROMPT,
    )

    return agent


class FlightAssistant:
    """Conversational flight data assistant with memory."""

    def __init__(
        self,
        provider: Literal["ollama", "openai"] = "ollama",
        model_name: Optional[str] = None,
        openai_api_key: Optional[str] = None,
        ollama_base_url: str = "http://localhost:11434",
    ):
        self.agent = create_flight_agent(
            provider=provider,
            model_name=model_name,
            openai_api_key=openai_api_key,
            ollama_base_url=ollama_base_url,
        )
        self.chat_history: list = []
        self.provider = provider
        self.model_name = model_name

    def query(self, user_input: str) -> str:
        """
        Process a user query and return response.

        Args:
            user_input: User's question or command

        Returns:
            Agent's response
        """
        messages = self.chat_history + [HumanMessage(content=user_input)]

        result = self.agent.invoke({"messages": messages})

        # Get the last AI message from the result
        response_messages = result.get("messages", [])
        ai_response = ""
        for msg in reversed(response_messages):
            if isinstance(msg, AIMessage) and msg.content:
                ai_response = msg.content
                break

        # Update chat history
        self.chat_history.append(HumanMessage(content=user_input))
        self.chat_history.append(AIMessage(content=ai_response))

        return ai_response

    def clear_history(self):
        """Clear conversation history."""
        self.chat_history = []
