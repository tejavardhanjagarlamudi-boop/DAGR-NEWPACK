"""
Example test client demonstrating how to use the DAG execution API.

This can be used as a standalone script or imported as a module.
"""
import httpx
import json
from typing import Dict, Any


class DAGTestClient:
    """A simple test client for the DAG execution API."""
    
    def __init__(self, base_url: str = "http://localhost:8090"):
        """
        Initialize the test client.
        
        Args:
            base_url: Base URL of the API server
        """
        self.base_url = base_url.rstrip('/')
        self.execute_endpoint = f"{self.base_url}/execute"
        self.health_endpoint = f"{self.base_url}/health"
        self.packs_endpoint = f"{self.base_url}/packs"
        self.dags_endpoint = f"{self.base_url}/dags"
    
    def health_check(self) -> Dict[str, Any]:
        """Check if the server is healthy."""
        with httpx.Client() as client:
            response = client.get(self.health_endpoint)
            response.raise_for_status()
            return response.json()
    
    def execute_dag(self, dag_definition: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a DAG and return the results.
        
        Args:
            dag_definition: DAG definition with nodes and edges
            
        Returns:
            Execution results including node-wise outputs
        """
        with httpx.Client() as client:
            response = client.post(
                self.execute_endpoint,
                json=dag_definition,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return response.json()
    
    def list_packs(self) -> Dict[str, Any]:
        """List all installed packs."""
        with httpx.Client() as client:
            response = client.get(self.packs_endpoint)
            response.raise_for_status()
            return response.json()
    
    def list_blocks_in_pack(self, pack_name: str) -> Dict[str, Any]:
        """List all blocks in a specific pack."""
        with httpx.Client() as client:
            response = client.get(f"{self.packs_endpoint}/{pack_name}/blocks")
            response.raise_for_status()
            return response.json()
    
    def list_predefined_dags(self) -> Dict[str, Any]:
        """List all predefined DAGs."""
        with httpx.Client() as client:
            response = client.get(self.dags_endpoint)
            response.raise_for_status()
            return response.json()
    
    def execute_predefined_dag(self, dag_id: str) -> Dict[str, Any]:
        """
        Execute a predefined DAG by its ID.
        
        Args:
            dag_id: The ID of the predefined DAG to execute
            
        Returns:
            Execution results including node-wise outputs
        """
        with httpx.Client() as client:
            response = client.post(
                f"{self.dags_endpoint}/{dag_id}/execute",
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return response.json()
    
    def print_execution_summary(self, results: Dict[str, Any]):
        """Print a formatted summary of execution results."""
        print("\n" + "="*60)
        print("DAG EXECUTION SUMMARY")
        print("="*60)
        print(f"Status: {results['status']}")
        print(f"Execution Order: {' -> '.join(results['execution_order'])}")
        print(f"Total Time: {results['total_execution_time_ms']:.2f} ms")
        print("\nNode Results:")
        print("-"*60)
        
        for node_id in results['execution_order']:
            if node_id in results['results']:
                node_result = results['results'][node_id]
                status_icon = "✓" if node_result['status'] == "COMPLETED" else "✗"
                print(f"{status_icon} {node_id}: {node_result['status']}")
                
                if node_result.get('outputs'):
                    print(f"   Outputs: {json.dumps(node_result['outputs'], indent=6)}")
                
                if node_result.get('error'):
                    print(f"   Error: {node_result['error']}")
        
        print("="*60 + "\n")


def example_single_node():
    """Example: Execute a DAG with a single node."""
    client = DAGTestClient()
    
    dag = {
        "nodes": [
            {
                "id": "node1",
                "name": "Test Node",
                "description": "A simple test node",
                "blockId": "Block01",
                "inputs": {}
            }
        ],
        "edges": []
    }
    
    print("Executing single node DAG...")
    results = client.execute_dag(dag)
    client.print_execution_summary(results)
    return results


def example_linear_chain():
    """Example: Execute a linear chain of nodes."""
    client = DAGTestClient()
    
    dag = {
        "nodes": [
            {
                "id": "node1",
                "name": "First Node",
                "description": "First in chain",
                "blockId": "Block01",
                "inputs": {}
            },
            {
                "id": "node2",
                "name": "Second Node",
                "description": "Second in chain",
                "blockId": "Block02",
                "inputs": {}
            },
            {
                "id": "node3",
                "name": "Third Node",
                "description": "Third in chain",
                "blockId": "Block03",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "node2"},
            {"source": "node2", "target": "node3"}
        ]
    }
    
    print("Executing linear chain DAG...")
    results = client.execute_dag(dag)
    client.print_execution_summary(results)
    return results


def example_parallel_execution():
    """Example: Execute nodes in parallel."""
    client = DAGTestClient()
    
    dag = {
        "nodes": [
            {
                "id": "node1",
                "name": "Root Node",
                "description": "Feeds into parallel nodes",
                "blockId": "Block01",
                "inputs": {}
            },
            {
                "id": "node2",
                "name": "Parallel Node 1",
                "description": "First parallel branch",
                "blockId": "Block02",
                "inputs": {}
            },
            {
                "id": "node3",
                "name": "Parallel Node 2",
                "description": "Second parallel branch",
                "blockId": "Block03",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "node2"},
            {"source": "node1", "target": "node3"}
        ]
    }
    
    print("Executing parallel DAG...")
    results = client.execute_dag(dag)
    client.print_execution_summary(results)
    return results


def example_complex_dag():
    """Example: Execute a complex DAG with multiple paths."""
    client = DAGTestClient()
    
    dag = {
        "nodes": [
            {
                "id": "node1",
                "name": "Start",
                "description": "Starting node",
                "blockId": "Block01",
                "inputs": {}
            },
            {
                "id": "node2",
                "name": "Branch A",
                "description": "First branch",
                "blockId": "Block02",
                "inputs": {}
            },
            {
                "id": "node3",
                "name": "Branch B",
                "description": "Second branch",
                "blockId": "Block03",
                "inputs": {}
            },
            {
                "id": "node4",
                "name": "Merge",
                "description": "Merges branches",
                "blockId": "Block04",
                "inputs": {}
            }
        ],
        "edges": [
            {"source": "node1", "target": "node2"},
            {"source": "node1", "target": "node3"},
            {"source": "node2", "target": "node4"},
            {"source": "node3", "target": "node4"}
        ]
    }
    
    print("Executing complex DAG...")
    results = client.execute_dag(dag)
    client.print_execution_summary(results)
    return results


def example_list_packs():
    """Example: List all installed packs."""
    client = DAGTestClient()
    
    print("Listing installed packs...")
    packs = client.list_packs()
    print(f"Found {len(packs)} pack(s):")
    for pack in packs:
        print(f"  - {pack['name']}")
    print()
    return packs


def example_list_blocks():
    """Example: List blocks in a pack."""
    client = DAGTestClient()
    
    print("Listing blocks in 'sample' pack...")
    blocks = client.list_blocks_in_pack("sample")
    print(f"Found {len(blocks)} block(s):")
    for block in blocks[:5]:  # Show first 5
        print(f"  - {block['id']}: {block['name']}")
    if len(blocks) > 5:
        print(f"  ... and {len(blocks) - 5} more")
    print()
    return blocks


def example_list_dags():
    """Example: List all predefined DAGs."""
    client = DAGTestClient()
    
    print("Listing predefined DAGs...")
    dags = client.list_predefined_dags()
    print(f"Found {len(dags)} predefined DAG(s):")
    for dag in dags:
        print(f"  - {dag['dag_id']}: {dag['node_count']} nodes, {dag['edge_count']} edges")
    print()
    return dags


def example_execute_predefined_dag():
    """Example: Execute a predefined DAG."""
    client = DAGTestClient()
    
    print("Executing predefined DAG 'simple_sample'...")
    results = client.execute_predefined_dag("simple_sample")
    client.print_execution_summary(results)
    return results


if __name__ == "__main__":
    """Run example tests if executed as a script."""
    import sys
    
    try:
        # Check server health first
        client = DAGTestClient()
        health = client.health_check()
        print(f"Server is {health['status']}")
        print()
        
        # Run new endpoint examples
        example_list_packs()
        example_list_blocks()
        example_list_dags()
        example_execute_predefined_dag()
        
        # Run original DAG execution examples
        example_single_node()
        example_linear_chain()
        example_parallel_execution()
        example_complex_dag()
        
    except httpx.ConnectError:
        print("Error: Could not connect to the server.")
        print("Make sure the server is running on http://localhost:8090")
        print("Start it with: uvicorn runtime.server:app --port 8090 --reload")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

