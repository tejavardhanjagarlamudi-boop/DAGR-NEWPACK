import os
from runtime.dag.dag import DAG
from typing import List, Dict, Tuple
from template.block_template import BlockTemplate
from runtime.library import Library
from runtime.dag.dag import DAGNode, Edge, TransitionDAGNode
from langchain_openai import AzureChatOpenAI
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from agent.prompts import get_mathematical_description_prompt, get_atomic_actions_prompt
from agent.llm import get_default_llm

class AtomicActionsOutput(BaseModel):
    """Output model for atomic actions generation."""
    atomic_actions: List[str] = Field(description="List of atomic action descriptions")
    action_edges: List[List[str]] = Field(description="List of edges as [source, target] pairs")


class DAGGenerator:
    def __init__(self):
        self.library = Library()
        # Initialize Azure OpenAI LLM
        self.llm = get_default_llm()

    def generate_dag(self, prompt: str) -> DAG:
        """
        Generate a DAG based on the prompt.
        """
        import re
        import json
        from agent.prompts import get_combined_dag_generation_prompt
        import logging
        
        logger = logging.getLogger(__name__)
        
        # Step 1: Query LLM once using the combined prompt
        prompt_template = get_combined_dag_generation_prompt()
        chain = prompt_template | self.llm
        
        try:
            response = chain.invoke({"prompt": prompt})
            response_text = response.content.strip()
        except Exception as e:
            logger.error("[DAGGenerator] Single LLM call failed: %s", e)
            response_text = ""
            
        atomic_actions = []
        action_edges = []
        
        # Step 2: Extract content inside <json>...</json> tags
        json_match = re.search(r"<json>(.*?)</json>", response_text, re.DOTALL | re.IGNORECASE)
        json_content = json_match.group(1).strip() if json_match else response_text.strip()
        
        # Remove markdown code blocks if any exist inside the tags
        json_content = re.sub(r"```(?:json)?\s*", "", json_content)
        json_content = re.sub(r"\s*```", "", json_content)
        json_content = json_content.strip()
        
        # Step 3: Try standard JSON parsing
        parsed = None
        if json_content:
            try:
                parsed = json.loads(json_content)
                if isinstance(parsed, dict):
                    atomic_actions = parsed.get("atomic_actions", [])
                    action_edges = parsed.get("action_edges", [])
            except Exception as e:
                logger.warning("[DAGGenerator] Standard JSON parsing failed (%s). Attempting heuristic fallback.", e)
                
        # Step 4: Robust Regex/Heuristic fallback if JSON parsing failed
        if not atomic_actions:
            # 4a. Find atomic actions list
            actions_match = re.search(r'"atomic_actions"\s*:\s*\[(.*?)\]', json_content, re.DOTALL | re.IGNORECASE)
            if actions_match:
                atomic_actions = re.findall(r'"([^"]+)"', actions_match.group(1))
            else:
                lines = response_text.split("\n")
                for line in lines:
                    line_clean = line.strip()
                    if line_clean.startswith("- ") or line_clean.startswith("* ") or re.match(r"^\d+\.\s+", line_clean):
                        desc = re.sub(r"^[*-]\s+|^\d+\.\s+", "", line_clean).strip()
                        if desc and not desc.startswith("<") and not desc.endswith(">") and len(desc) < 80:
                            atomic_actions.append(desc)
                            
            # 4b. Find edges
            edge_pairs = re.findall(r'\[\s*"([^"]+)"\s*,\s*"([^"]+)"\s*\]', json_content)
            if edge_pairs:
                action_edges = edge_pairs
            else:
                arrow_matches = re.findall(r'"([^"]+)"\s*(?:->|→)\s*"([^"]+)"', response_text)
                if arrow_matches:
                    action_edges = arrow_matches
                    
        # Sanitize and ensure format correct
        sanitized_edges = []
        for edge in action_edges:
            if len(edge) == 2:
                sanitized_edges.append((edge[0], edge[1]))
                
        logger.info("[DAGGenerator] Single-Step Compilation completed. Actions: %d, Edges: %d", len(atomic_actions), len(sanitized_edges))
        
        # Step 5: Identify the blocks and build the DAG
        block_action_mapping = self.identify_blocks(atomic_actions)
        dag = self.generate_dag_from_blocks(block_action_mapping, sanitized_edges)
        
        return dag


    def identify_blocks(self, atomic_actions: List[str]) -> Dict[str, List[str]]:
        """
        Identify the blocks that will be able to perform these atomic actions, output will be a json dictionary of block ids and the atomic actions they can perform.
        """
        # Iterate through the atomic actions and identify the blocks that can perform them from the library.
        # Output will be a json dictionary of block ids and the atomic actions they can perform.
        # Example output:
        # {
        #     "action1": ["block1", "block2"],
        #     "action2": ["block1", "block2"]
        # }
        block_action_mapping: Dict[str, List[str]] = {}
        # Search each block in the library to see if it can perform the atomic actions, using the natural language description of the atomic actions.
        # Output will be a json dictionary of block ids and the atomic actions they can perform.
        # Example output:
        # {
        #     "action1": ["block1", "block2"],
        #     "action2": ["block1", "block2"]
        # }
        for atomic_action in atomic_actions:
            block_search_result = self.library.search_blocks(atomic_action)
            if block_search_result and len(block_search_result) > 0:
                if atomic_action not in block_action_mapping:
                    block_action_mapping[atomic_action] = []
                block_action_mapping[atomic_action].append(block_search_result[0].block_id) # TODO: Figure out how to handle multiple blocks found. Potentially generate a variant tree at this point.
        return block_action_mapping

    def convert_prompt_to_mathematical_description(self, prompt: str) -> str:
        """
        Convert the prompt into a more mathematical description of the problem.
        """
        prompt_template = get_mathematical_description_prompt()
        
        chain = prompt_template | self.llm
        response = chain.invoke({"prompt": prompt})
        return response.content.strip()

    def generate_atomic_actions(self, mathematical_description: str) -> Tuple[List[str], List[Tuple[str, str]]]:
        """
        Generate a list of atomic actions based on the mathematical description.
        Returns a tuple of (atomic_actions_list, action_edges_list).
        
        Output will be a json dictionary of atomic actions and the atomic actions they are connected to.
        Example output:
        {
            "atomic_actions": ["action1", "action2", "action3"],
            "action_edges": [("action1", "action2"), ("action2", "action3")]
        }
        """
        prompt_template = get_atomic_actions_prompt()
        
        try:
            # Bind AtomicActionsOutput directly to the LLM
            structured_llm = self.llm.with_structured_output(AtomicActionsOutput)
            chain = prompt_template | structured_llm
            
            result = chain.invoke({
                "description": mathematical_description,
                "format_instructions": ""  # No longer needed, but prompt expects format_instructions
            })
        except Exception as e:
            # Handle potential failures gracefully (e.g. empty output, safety blocks) to prevent crashes
            import logging
            logger = logging.getLogger(__name__)
            logger.error("[DAGGenerator] Structured output generation failed (%s). Using fallback schema.", e)
            result = AtomicActionsOutput(atomic_actions=[], action_edges=[])
        
        # Convert List[List[str]] edges to List[Tuple[str, str]]
        action_edges = [(edge[0], edge[1]) for edge in result.action_edges if len(edge) == 2]
        
        return result.atomic_actions, action_edges


    def _build_transformation_description(self, source_block: BlockTemplate, target_block: BlockTemplate) -> str:
        """Build a text description for mapping source block output to target block input."""
        out_desc = source_block.get_output_descriptions()
        in_desc = target_block.get_input_descriptions()
        lines = [
            "Upstream block outputs (to map from):",
            *[f"  - {k}: {v or '(no description)'}" for k, v in (out_desc or {}).items()],
            "",
            "Downstream block expects (to map to):",
            *[f"  - {k}: {v or '(no description)'}" for k, v in (in_desc or {}).items()],
            "",
            "Transformation: pass or reshape upstream output fields into the downstream input schema (future: DSL).",
        ]
        return "\n".join(lines)

    def _insert_transition_nodes(self, dag: DAG) -> None:
        """
        Insert a transition block between every pair of connected block nodes.
        Each transition node gets a data_transformation_config text built from
        upstream output descriptions and downstream input descriptions.
        """
        new_nodes = dict(dag.nodes)
        new_edges: List[Edge] = []
        for edge in dag.edges:
            source_node = dag.nodes.get(edge.source)
            target_node = dag.nodes.get(edge.target)
            if not source_node or not target_node:
                new_edges.append(edge)
                continue
            source_block = self.library.get_block_by_id(source_node.blockId)
            target_block = self.library.get_block_by_id(target_node.blockId)
            # Skip transition if either block is missing or either is already a transition
            if not source_block or not target_block or source_node.blockId == "transition" or target_node.blockId == "transition":
                new_edges.append(edge)
                continue
            transition_id = f"transition_{edge.source}_{edge.target}"
            description_text = self._build_transformation_description(source_block, target_block)
            transition_node = TransitionDAGNode(
                id=transition_id,
                source_node_id=edge.source,
                target_node_id=edge.target,
                data_transformation_config=description_text,
            )
            new_nodes[transition_id] = transition_node
            new_edges.append(Edge(source=edge.source, target=transition_id))
            new_edges.append(Edge(source=transition_id, target=edge.target))
        dag.nodes.clear()
        dag.nodes.update(new_nodes)
        dag.edges.clear()
        dag.edges.extend(new_edges)

    def generate_dag_from_blocks(self, block_action_mapping: Dict[str, List[str]], action_edges: List[Tuple[str, str]]) -> DAG:
        """
        Generate a DAG based on the blocks and action edges.
        Inserts transition nodes between block nodes with data transformation
        descriptions derived from block input/output descriptions.
        
        Args:
            block_action_mapping: Dictionary mapping atomic actions to lists of block IDs that can perform them
            action_edges: List of tuples (source_action, target_action) representing dependencies
        
        Returns:
            A DAG object with nodes and edges (including transition nodes between blocks)
        """
        dag = DAG()
        
        # Create a mapping from atomic actions to node IDs (since multiple blocks might handle the same action)
        action_to_node_id = {}
        
        # Create nodes for each atomic action
        for atomic_action, block_ids in block_action_mapping.items():
            if block_ids:
                block_id = block_ids[0]
                node_id = atomic_action
                action_to_node_id[atomic_action] = node_id
                dag.add_node(DAGNode(
                    id=node_id,
                    name=atomic_action,
                    description=atomic_action,
                    blockId=block_id
                ))
        
        # Create edges based on action dependencies
        for source_action, target_action in action_edges:
            if source_action in action_to_node_id and target_action in action_to_node_id:
                source_node_id = action_to_node_id[source_action]
                target_node_id = action_to_node_id[target_action]
                dag.add_edge(Edge(source=source_node_id, target=target_node_id))
        
        # Insert transition blocks between every connected pair of (non-transition) blocks
        self._insert_transition_nodes(dag)
        
        return dag