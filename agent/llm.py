import os
from langchain_openai import AzureChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from typing import List, Any, Optional
from langchain_core.callbacks import CallbackManagerForLLMRun


AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4")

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
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Async generate - always returns the same mock response."""
        message = AIMessage(content=self.response)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])


def get_default_llm():
    """Get the default LLM - returns mock LLM if Azure credentials are not set, otherwise returns AzureChatOpenAI."""
    use_mock = os.getenv("USE_MOCK_LLM", "true").lower() == "true"
    
    if use_mock or not AZURE_OPENAI_ENDPOINT or not AZURE_OPENAI_API_KEY:
        return MockLLM()
    
    return AzureChatOpenAI(
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_key=AZURE_OPENAI_API_KEY,
        api_version=AZURE_OPENAI_API_VERSION,
        azure_deployment=AZURE_OPENAI_DEPLOYMENT_NAME,
        temperature=0.3,
    )