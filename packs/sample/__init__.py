from template.dag_template import DAGTemplate
from runtime.dag.dag import DAG, DAGNode, Edge

class SampleAnalysisDAG(DAGTemplate):
    """A predefined DAG for sample analysis using sample blocks."""
    
    def get_dag_id(self) -> str:
        return "sample_analysis"
    
    def create_dag(self) -> DAG:
        """Creates a sample analysis DAG with two nodes."""
        # Create nodes
        node1 = DAGNode(
            id="sample_node_1",
            name="Sample Analysis Step 1",
            description="First step in sample analysis",
            blockId="Sample 1",
            inputs={"result": "Initial sample analysis"}
        )
        
        node2 = DAGNode(
            id="sample_node_2",
            name="Sample Analysis Step 2",
            description="Second step in sample analysis",
            blockId="Sample 2",
            inputs={}
        )
        
        # Create edges
        edge1 = Edge(source="sample_node_1", target="sample_node_2")
        
        # Create and return DAG
        dag = DAG()
        dag.add_node(node1)
        dag.add_node(node2)
        dag.add_edge(edge1)
        
        return dag

class SimpleSampleDAG(DAGTemplate):
    """A simple predefined DAG for basic sample analysis."""
    
    def get_dag_id(self) -> str:
        return "simple_sample"
    
    def create_dag(self) -> DAG:
        """Creates a simple sample analysis DAG with a single node."""
        # Create node
        node1 = DAGNode(
            id="simple_sample_node",
            name="Simple Sample Analysis",
            description="Basic sample analysis using a single block",
            blockId="Sample 1",
            inputs={"result": "Simple sample check"}
        )
        
        # Create and return DAG
        dag = DAG()
        dag.add_node(node1)
        
        return dag


