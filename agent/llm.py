import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI, ChatOpenAI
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

from agent.mock_llm import MockLLM



def get_default_llm():
    """Get the default LLM - returns local LLM, Azure LLM, or Mock LLM based on settings."""
    # Check if we want to use the local LLM
    use_local_raw = os.getenv("USE_LOCAL_LLM", "false").lower()
    use_local = use_local_raw in ("true", "1", "yes")

    if use_local:
        base_url = os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1")
        model = os.getenv("LOCAL_LLM_MODEL", "qwen2.5")
        api_key = os.getenv("LOCAL_LLM_API_KEY", "ollama")
        
        return ChatOpenAI(
            base_url=base_url,
            api_key=api_key,
            model=model,
            temperature=0.3,
        )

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