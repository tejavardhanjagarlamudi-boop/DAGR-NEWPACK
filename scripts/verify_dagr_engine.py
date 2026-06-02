import os
import sys

# Override environment variables for fast, deterministic, offline verification
os.environ["USE_LOCAL_LLM"] = "false"
os.environ["USE_MOCK_LLM"] = "true"

import asyncio

# Ensure Unicode characters print correctly on Windows consoles
sys.stdout.reconfigure(encoding='utf-8')

# Dynamically add project root (parent of scripts/) to sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from agent.parent_agent import ParentAgent

async def run_verification():
    print("=" * 60)
    print("STARTING DAGR ENGINE VERIFICATION TRACE")
    print("=" * 60)
    
    agent = ParentAgent()
    agent.workspace_root = project_root
    
    # 1. Mutate state: Add holding
    print("\n[STEP 1: PORTFOLIO STATE MUTATION]")
    add_query = "Add a 500,000 USD position of AAPL at a price of 150.0 to my active portfolio"
    print(f" Query: '{add_query}'")
    add_response = await agent.chat_complete(add_query)
    print("\n--- AGENT RESPONSE ---")
    print(add_response)
    print("----------------------")
    
    # 2. Vision Scanning: Analyze dashboard screenshot
    print("\n[STEP 2: DAGR MULTIMODAL SCANNER (IMAGE SCAN)]")
    # Make a mock dashboard image
    mock_img_path = os.path.join(project_root, "dashboard.png")
    with open(mock_img_path, "wb") as f:
        f.write(b"mock high fidelity dashboard layout screenshot")
        
    scan_query = f"scan image {mock_img_path}"
    print(f" Query: '{scan_query}'")
    scan_response = await agent.chat_complete(scan_query)
    print("\n--- AGENT RESPONSE ---")
    print(scan_response)
    print("----------------------")
    
    # 3. Live Analytical Calculation: DAG Execution
    print("\n[STEP 3: COMPILATION & LIVE DAG CALCULATIONS]")
    calc_query = "Calculate Returns and VaR for my mock portfolio"
    print(f" Query: '{calc_query}'")
    calc_response = await agent.chat_complete(calc_query)
    print("\n--- AGENT RESPONSE ---")
    print(calc_response)
    print("----------------------")

    # Clean up mock image
    if os.path.exists(mock_img_path):
        os.remove(mock_img_path)
        
    print("\n" + "=" * 60)
    print(" VERIFICATION TRACE COMPLETED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(run_verification())
