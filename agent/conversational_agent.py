"""Conversational agent for handling chat interactions."""

from typing import List, AsyncIterator, Optional
import asyncio
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from agent.llm import get_default_llm
from agent.prompts import get_need_dag_router_prompt
from agent.dag_generator import DAGGenerator
from runtime.dag.dag import DAG, TransitionDAGNode

# Maximum number of conversation turns to keep in history (each turn = user + assistant)
MAX_HISTORY_CONVERSATIONS = 6


class ConversationalAgent:
    """Agent that handles conversational interactions using an LLM and DAG generator when needed."""

    def __init__(self):
        self.llm = get_default_llm()
        self.dag_generator = DAGGenerator()
        self.conversation_history: List[BaseMessage] = []
        self.last_dag: Optional[DAG] = None

    def _trim_history_to_last_n_conversations(self, n: int = MAX_HISTORY_CONVERSATIONS) -> None:
        """Keep only the last n conversation turns (2n messages: n user + n assistant)."""
        max_messages = 2 * n
        if len(self.conversation_history) > max_messages:
            self.conversation_history = self.conversation_history[-max_messages:]

    def add_message(self, role: str, content: str) -> None:
        """Add a message to the conversation history and trim to last N conversations."""
        if role == "user":
            self.conversation_history.append(HumanMessage(content=content))
        elif role == "assistant":
            self.conversation_history.append(AIMessage(content=content))
        self._trim_history_to_last_n_conversations()

    def clear_history(self) -> None:
        """Clear the conversation history."""
        self.conversation_history = []
        self.last_dag = None

    async def _needs_dag(self, user_message: str) -> bool:
        """Return True if the user message should be handled by the DAG generator workflow."""
        prompt_template = get_need_dag_router_prompt()
        chain = prompt_template | self.llm
        response = await chain.ainvoke({"message": user_message})
        text = (response.content or "").strip().upper()
        return text.startswith("YES")

    def _dag_graphviz(self, dag: DAG) -> str:
        """Return a structural description of the DAG in Graphviz (DOT) syntax."""
        lines = ["digraph pipeline {", "  rankdir=LR;"]
        for node_id, node in dag.nodes.items():
            label = node.name.replace('"', '\\"')[:40]
            shape = "ellipse" if node.blockId == "transition" else "box"
            lines.append(f'  "{node_id}" [label="{label}", shape={shape}];')
        for edge in dag.edges:
            lines.append(f'  "{edge.source}" -> "{edge.target}";')
        lines.append("}")
        return "\n".join(lines)

    def _dag_operation_mappings(self, dag: DAG) -> str:
        """Return mappings of node/operation to block (non-transition nodes only)."""
        lines = ["*Operation → block:*"]
        for node_id, node in dag.nodes.items():
            if node.blockId == "transition":
                continue
            lines.append(f"  • **{node_id}** (operation: {node.name}) → block `{node.blockId}`")
        return "\n".join(lines) if len(lines) > 1 else "*Operation → block:* (none)"

    def _dag_transition_descriptions(self, dag: DAG) -> str:
        """Return descriptions of transition blocks between blocks."""
        lines = ["*Transition blocks (data transformation config):*"]
        for node_id, node in dag.nodes.items():
            if not isinstance(node, TransitionDAGNode):
                continue
            config = node.data_transformation_config or ""
            lines.append(f"  • **{node_id}** ({node.name})")
            lines.append("    " + config.replace("\n", "\n    ") if config else "    (no config)")
        return "\n".join(lines) if any(isinstance(n, TransitionDAGNode) for n in dag.nodes.values()) else "*Transition blocks:* none"

    def _dag_to_text(self, dag: DAG) -> str:
        """Format the DAG with structural (graphviz), operation→block mappings, and transition descriptions."""
        sections = [
            "\n\n**Pipeline (DAG)**",
            "\n1. *Structure (Graphviz)*",
            "```",
            self._dag_graphviz(dag),
            "```",
            "\n2. " + self._dag_operation_mappings(dag),
            "\n3. " + self._dag_transition_descriptions(dag),
        ]
        return "\n".join(sections)

    def _dag_summary_text(self, dag: DAG) -> str:
        """Build a short summary message and append structural/mapping/transition DAG description."""
        n_nodes = len(dag.nodes)
        n_edges = len(dag.edges)
        summary = (
            f"I've generated a workflow for your request: {n_nodes} steps and {n_edges} dependencies. "
            "The pipeline is attached; you can run or inspect it below."
        )
        return summary + self._dag_to_text(dag)

    async def chat(self, user_message: str) -> AsyncIterator[tuple[int, str]]:
        """
        Process a user message and stream the response.
        Uses the DAG generator workflow when the request needs a pipeline; otherwise uses the LLM.
        Attach the generated DAG (if any) via self.last_dag after the iterator is done.
        """
        self.add_message("user", user_message)
        self.last_dag = None

        if await self._needs_dag(user_message):
            # Run synchronous DAG generation in a thread to avoid blocking
            dag = await asyncio.to_thread(self.dag_generator.generate_dag, user_message)
            self.last_dag = dag
            content = self._dag_summary_text(dag)
        else:
            response = await self.llm.ainvoke(self.conversation_history)
            content = (
                response.content
                if hasattr(response, "content")
                else (response if isinstance(response, str) else str(response))
            )

        chunk_size = 50
        sequence = 0
        for i in range(0, len(content), chunk_size):
            chunk = content[i : i + chunk_size]
            yield (sequence, chunk)
            sequence += 1
            await asyncio.sleep(0.03)

        self.add_message("assistant", content)

    async def chat_complete(self, user_message: str) -> str:
        """
        Process a user message and return the complete response.
        Uses the DAG generator when the request needs a pipeline; attach self.last_dag for the DAG if any.
        """
        self.add_message("user", user_message)
        self.last_dag = None

        if await self._needs_dag(user_message):
            dag = await asyncio.to_thread(self.dag_generator.generate_dag, user_message)
            self.last_dag = dag
            content = self._dag_summary_text(dag)
        else:
            response = await self.llm.ainvoke(self.conversation_history)
            content = (
                response.content
                if hasattr(response, "content")
                else (response if isinstance(response, str) else str(response))
            )

        self.add_message("assistant", content)
        return content
