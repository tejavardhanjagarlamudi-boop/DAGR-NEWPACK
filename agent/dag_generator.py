import os
from runtime.dag.dag import DAG
from typing import List, Dict, Tuple
from template.block_template import BlockTemplate
from runtime.library import Library
from runtime.dag.dag import DAGNode, Edge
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

        # Steps 0.9-1 : Needs to be a chain of thought process that will help the system understand 
        # how to solve the problem.
        # Step 0.9: Convert the prompt into a more mathematical description of the problem 
        # that will help the rest of the system understand how this will need to work mathematically.
        mathematical_description = self.convert_prompt_to_mathematical_description(prompt)

        # Step 1: Split the prompt into its constituent atomic actions. 
        # Ideally and SLM would be good at this (in the future). Generate a list of atomic actions. JSON output.
        atomic_actions, action_edges = self.generate_atomic_actions(mathematical_description)

        # Step 2: Identify the blocks that will be able to perform these atomic actions, output will be a json dictionary of block ids and the atomic actions they can perform.
        # mapping the atomic actions to the blocks that can perform them.
        block_action_mapping = self.identify_blocks(atomic_actions)

        # Step 3: Generate a DAG based on the blocks
        dag = self.generate_dag_from_blocks(block_action_mapping, action_edges)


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
        output_parser = PydanticOutputParser(pydantic_object=AtomicActionsOutput)
        
        prompt_template = get_atomic_actions_prompt()
        
        chain = prompt_template | self.llm | output_parser
        result = chain.invoke({
            "description": mathematical_description,
            "format_instructions": output_parser.get_format_instructions()
        })
        
        # Convert List[List[str]] edges to List[Tuple[str, str]]
        action_edges = [(edge[0], edge[1]) for edge in result.action_edges]
        
        return result.atomic_actions, action_edges

    def generate_dag_from_blocks(self, block_action_mapping: Dict[str, List[str]], action_edges: List[Tuple[str, str]]) -> DAG:
        """
        Generate a DAG based on the blocks and action edges.
        
        Args:
            block_action_mapping: Dictionary mapping atomic actions to lists of block IDs that can perform them
            action_edges: List of tuples (source_action, target_action) representing dependencies
        
        Returns:
            A DAG object with nodes and edges
        
        Output will be a json dictionary of the DAG.
        Example output:
        {
            "nodes": [
                {"id": "node1", "name": "action1", "description": "action1", "blockId": "block1"},
                {"id": "node2", "name": "action2", "description": "action2", "blockId": "block2"},
                {"id": "node3", "name": "action3", "description": "action3", "blockId": "block3"}
            ],
            "edges": [("node1", "node2"), ("node2", "node3")]
        }
        """
        dag = DAG()
        
        # Create a mapping from atomic actions to node IDs (since multiple blocks might handle the same action)
        # For now, we'll use the first block found for each action
        action_to_node_id = {}
        
        # Create nodes for each atomic action
        for atomic_action, block_ids in block_action_mapping.items():
            if block_ids:  # Only create node if we have at least one block
                # Use the first block ID (TODO: handle multiple blocks - could create variant nodes)
                block_id = block_ids[0]
                # Create a unique node ID (use atomic_action as the node ID)
                node_id = atomic_action
                action_to_node_id[atomic_action] = node_id
                
                # Create the DAG node
                dag.add_node(DAGNode(
                    id=node_id,
                    name=atomic_action,
                    description=atomic_action,
                    blockId=block_id
                ))
        
        # Create edges based on action dependencies
        for source_action, target_action in action_edges:
            # Only add edge if both actions have corresponding nodes
            if source_action in action_to_node_id and target_action in action_to_node_id:
                source_node_id = action_to_node_id[source_action]
                target_node_id = action_to_node_id[target_action]
                dag.add_edge(Edge(source=source_node_id, target=target_node_id))
        
        return dag