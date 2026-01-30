"""Conversational agent for handling chat interactions."""

from typing import List, AsyncIterator
import asyncio
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from agent.llm import get_default_llm


class ConversationalAgent:
    """Agent that handles conversational interactions using an LLM."""
    
    def __init__(self):
        self.llm = get_default_llm()
        self.conversation_history: List[BaseMessage] = []
    
    def add_message(self, role: str, content: str):
        """Add a message to the conversation history."""
        if role == "user":
            self.conversation_history.append(HumanMessage(content=content))
        elif role == "assistant":
            self.conversation_history.append(AIMessage(content=content))
    
    def clear_history(self):
        """Clear the conversation history."""
        self.conversation_history = []
    
    async def chat(self, user_message: str) -> AsyncIterator[tuple[int, str]]:
        """
        Process a user message and stream the response.
        
        Args:
            user_message: The user's message
            
        Yields:
            Tuples of (sequence_number, chunk) for proper ordering
        """
        # Add user message to history
        self.add_message("user", user_message)
        
        # Get response from LLM
        # For streaming, we'll simulate streaming by chunking the response
        response = await self.llm.ainvoke(self.conversation_history)
        
        # Extract content from response
        if hasattr(response, 'content'):
            content = response.content
        elif isinstance(response, str):
            content = response
        else:
            content = str(response)
        
        # Simulate streaming by yielding chunks with sequence numbers
        chunk_size = 50  # Increased chunk size to reduce number of updates
        sequence = 0
        for i in range(0, len(content), chunk_size):
            chunk = content[i:i + chunk_size]
            yield (sequence, chunk)
            sequence += 1
            # Small delay to simulate real streaming
            await asyncio.sleep(0.03)  # 30ms delay between chunks
        
        # Add assistant response to history
        self.add_message("assistant", content)
    
    async def chat_complete(self, user_message: str) -> str:
        """
        Process a user message and return the complete response.
        
        Args:
            user_message: The user's message
            
        Returns:
            The complete assistant response as a string
        """
        # Add user message to history
        self.add_message("user", user_message)
        
        # Get response from LLM
        response = await self.llm.ainvoke(self.conversation_history)
        
        # Extract content from response
        if hasattr(response, 'content'):
            content = response.content
        elif isinstance(response, str):
            content = response
        else:
            content = str(response)
        
        # Add assistant response to history
        self.add_message("assistant", content)
        
        return content
