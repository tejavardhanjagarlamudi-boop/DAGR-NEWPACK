import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from typing import List, Any, Optional
from langchain_core.callbacks import AsyncCallbackManagerForLLMRun, CallbackManagerForLLMRun

# Load .env from project root (parent of agent/)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "")


def _parse_azure_endpoint_url(full_url: str) -> tuple[str, str, str]:
    """Parse a full Azure OpenAI chat completions URL into base endpoint, deployment, and api_version."""
    base, deployment, version = "", "", ""
    # e.g. https://xxx.cognitiveservices.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2025-01-01-preview
    match = re.match(
        r"(https://[^/]+)/openai/deployments/([^/]+)/[^?]+\?api-version=([^&]+)",
        full_url.strip(),
    )
    if match:
        base = match.group(1)
        deployment = match.group(2)
        version = match.group(3)
    return base, deployment, version

# Mock response that will always be returned
MOCK_LLM_RESPONSE = """This is a mock LLM response. The chatbot agent is working correctly!

I can help you with:
- Creating and managing DAGs (Directed Acyclic Graphs)
- Finding and using blocks from the library
- Understanding data pipelines and workflows

The WebSocket connection is functioning properly, and the entire pipeline from the frontend chat interface through FastAPI to the chatbot agent is operational."""


class MockLLM(BaseChatModel):
    """Mock LLM that always returns the same response for testing purposes."""
    
    response: str = MOCK_LLM_RESPONSE
    
    @property
    def _llm_type(self) -> str:
        return "mock"
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Generate a response - always returns the same mock response."""
        message = AIMessage(content=self.response)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])
    
    async def _agenerate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[AsyncCallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Async generate - always returns the same mock response."""
        message = AIMessage(content=self.response)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])


def get_default_llm():
    """Get the default LLM - returns mock LLM if USE_MOCK_LLM is set or Azure credentials are missing."""
    use_mock_raw = os.getenv("USE_MOCK_LLM", "true").lower()
    use_mock = use_mock_raw in ("true", "1", "yes")

    if use_mock:
        return MockLLM()

    endpoint = AZURE_OPENAI_ENDPOINT
    deployment = AZURE_OPENAI_DEPLOYMENT_NAME
    version = AZURE_OPENAI_API_VERSION

    # If endpoint looks like a full chat completions URL, parse it
    if endpoint and "/openai/deployments/" in endpoint and "api-version=" in endpoint:
        base, deployment_parsed, version_parsed = _parse_azure_endpoint_url(endpoint)
        if base:
            endpoint = base
            if not deployment:
                deployment = deployment_parsed
            if not version or version == "2024-02-15-preview":
                version = version_parsed

    if not endpoint or not AZURE_OPENAI_API_KEY:
        return MockLLM()

    return AzureChatOpenAI(
        azure_endpoint=endpoint,
        api_key=AZURE_OPENAI_API_KEY,
        api_version=version or "2024-02-15-preview",
        azure_deployment=deployment or "gpt-4",
        temperature=0.3,
    )