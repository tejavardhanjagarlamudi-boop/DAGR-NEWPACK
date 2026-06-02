import os
import sys
import asyncio

# Ensure Unicode characters print correctly on Windows consoles
sys.stdout.reconfigure(encoding='utf-8')

# Dynamically add project root to sys.path to support importing from agent/
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    from agent.parent_agent import ParentAgent
except ImportError as e:
    print(f"Error importing ParentAgent: {e}")
    print("Please make sure your PYTHONPATH contains the dagr-packs directory.")
    sys.exit(1)

def run_trace(pa: ParentAgent, msg: str):
    msg = msg.strip()
    if not msg:
        return
        
    print("\n" + "="*60 + "\n[STAGE 1: CONVERSATION AGENT - INTENT PARSING]\n" + "="*60)
    task = pa.conversation_agent.parse(msg)
    print("Parsed structured task:\n", task.model_dump_json(indent=2))
    
    print("\n" + "="*60 + "\n[STAGE 2: PARENT AGENT ROUTING DECISION]\n" + "="*60)
    print(f"Does this request require a computational DAG? -> {task.requires_dag}")
    if task.requires_dag:
        pattern = getattr(task, "routing_pattern", "centralized")
        print(f"Selected Routing Pattern -> {pattern.upper()}")
        print(f"Analytical Domains Involved -> {task.domains_involved}")
    
    if task.requires_dag:
        print("\n" + "="*60 + "\n[STAGE 3: DAG GENERATOR - PIPELINE COMPILATION]\n" + "="*60)
        pattern = getattr(task, "routing_pattern", "centralized")
        
        if pattern == "hybrid":
            from agent.subagents import DataAgent, RiskAgent, ReportAgent
            agents = {
                "data": DataAgent(),
                "risk": RiskAgent(),
                "report": ReportAgent()
            }
            ordered_domains = [d for d in ["data", "risk", "report"] if d in task.domains_involved]
            if not ordered_domains:
                ordered_domains = ["risk"]
                
            print("\nHigh-Level Skeleton Flow Path:")
            skeleton_path = " ──> ".join([f"[{d.upper()}]" for d in ordered_domains])
            print(f"  {skeleton_path}")
            
            subgraphs = {}
            for d in ordered_domains:
                subtask_desc = f"Domain {d.upper()}: Perform actions for task: {task.task_description}"
                print(f"\n---> Querying Specialized Agent: {agents[d].__class__.__name__}")
                print(f"     Subtask Prompt: '{subtask_desc}'")
                sg = agents[d].generate_subgraph(subtask_desc)
                subgraphs[d] = sg
                print(f"     [Result] Subgraph Atomic Actions: {sg.atomic_actions}")
                print(f"     [Result] Subgraph Action Edges  : {sg.action_edges}")
                print(f"     [Result] Subgraph Ledger Outputs: {[v.variable_name for v in sg.output_variables]}")
                
            # Build the stitched pre-validation DAG
            dag = pa._build_hybrid_dag(task)
            print(f"\nMerged & Stitched Pre-Validation DAG: {len(dag.nodes)} nodes, {len(dag.edges)} edges.")
            print("\nPre-Validation Stitched Graph Nodes:")
            for nid, n in dag.nodes.items():
                print(f"  • Node: {nid} -> Block: {getattr(n, 'blockId', None)}")
                
        elif pattern == "delegated":
            from agent.subagents import DataAgent, RiskAgent, ReportAgent
            primary_domain = task.domains_involved[0] if task.domains_involved else "risk"
            agents = {
                "data": DataAgent(),
                "risk": RiskAgent(),
                "report": ReportAgent()
            }
            expert = agents.get(primary_domain, agents["risk"])
            print(f"Designated Expert Subagent: {expert.__class__.__name__} (Domain: {primary_domain.upper()})")
            
            print(f"\n---> Delegating entire task to domain expert...")
            sg = expert.generate_subgraph(task.task_description)
            print(f"     [Result] Expert Subgraph Atomic Actions: {sg.atomic_actions}")
            print(f"     [Result] Expert Subgraph Action Edges  : {sg.action_edges}")
            print(f"     [Result] Expert Subgraph Ledger Outputs: {[v.variable_name for v in sg.output_variables]}")
            
            # Build the pre-validation DAG
            dag = pa._build_delegated_dag(task)
            print(f"\nCompiled Delegated Pre-Validation DAG: {len(dag.nodes)} nodes, {len(dag.edges)} edges.")
            print("\nPre-Validation Delegated Graph Nodes:")
            for nid, n in dag.nodes.items():
                print(f"  • Node: {nid} -> Block: {getattr(n, 'blockId', None)}")
            
        else:  # centralized
            from agent.template_finder import TemplateFinder
            finder = TemplateFinder()
            find_result = finder.find(task.task_description)
            print(f"Predefined Template Match ID    -> {find_result.template_id}")
            print(f"Template Similarity Score       -> {find_result.similarity_score:.2f}")
            print(f"Centralized Routing Action      -> {find_result.routing.upper()}")
            
            dag = pa._build_centralized_dag(task.task_description)
            
            if find_result.routing == "patch" and find_result.template_id != "none":
                print(f"\n[Surgical Patch Applied] Patched Template DAG: {len(dag.nodes)} nodes, {len(dag.edges)} edges.")
            else:
                print(f"\n[Compiled from Scratch] Centralized DAG: {len(dag.nodes)} nodes, {len(dag.edges)} edges.")
                
            print("\nPre-Validation Centralized Graph Nodes:")
            for nid, n in dag.nodes.items():
                print(f"  • Node: {nid} -> Block: {getattr(n, 'blockId', None)}")
            
        print("\n" + "="*60 + "\n[STAGE 4: F1 AGENT - VALIDATION & CORRECTION]\n" + "="*60)
        final, was_valid = pa.self_correction_agent.validate_and_correct(dag)
        print(f"Final Validation Status: {'VALID' if was_valid else 'AUTO-CORRECTED'} (Nodes: {len(final.nodes)}, Edges: {len(final.edges)})")
        print("\nFinal Validated Pipeline Nodes:")
        for nid, n in final.nodes.items():
            print(f"  • Node: {nid} -> Block: {getattr(n, 'blockId', None)}")
        
        print("\n" + "="*60 + "\n[FINAL PIPELINE OUTPUT]\n" + "="*60)
        print(pa._generate_conversational_summary(final, msg))
    else:
        print("\n[STAGES 3 and 4: Skipped (Non-DAG Conversational Flow)]")
        print("\n" + "="*60 + "\n[FINAL CONVERSATIONAL OUTPUT]\n" + "="*60)
        print(asyncio.run(pa.chat_complete(msg)))

def main():
    print("\nInitializing D.A.G.R Agent Systems...")
    pa = ParentAgent()
    print("\n==============================================")
    print("=== D.A.G.R STEP-BY-STEP TRACE CONSOLE ===")
    print("==============================================")
    print("Type your request below (type 'exit' to quit).\n")
    
    while True:
        try:
            msg = input("You: ")
            if msg.lower().strip() == 'exit':
                print("Exiting console. Goodbye!")
                break
            run_trace(pa, msg)
        except (KeyboardInterrupt, EOFError):
            print("\nExiting console. Goodbye!")
            break
        except Exception as e:
            print(f"\nAn error occurred during execution: {e}\n")

if __name__ == "__main__":
    main()
