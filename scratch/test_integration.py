import asyncio
import sys
import os

# Set root dir in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.parent_agent import ParentAgent

async def run_test():
    print("Initializing ParentAgent...")
    agent = ParentAgent()
    
    # 1. Test live DAG compilation & execution of Value at Risk
    print("\n" + "="*60 + "\n[TEST 1: LIVE DAG COMPILATION & EXECUTION - VaR]\n" + "="*60)
    query = "Calculate Historical Simulation VaR for my mock portfolio"
    response = await agent.chat_complete(query)
    print("Chat Response:\n", response)
    
    # 2. Test state mutation Action-Writeback
    print("\n" + "="*60 + "\n[TEST 2: STATE MUTATION - ADD HOLDING]\n" + "="*60)
    query2 = "Add 1,000,000 USD position of NVDA at a price of 200.0 to my active portfolio"
    response2 = await agent.chat_complete(query2)
    print("Chat Response:\n", response2)
    
    # 3. Test Session state mutation
    print("\n" + "="*60 + "\n[TEST 3: SESSION STATE - LOG OUT]\n" + "="*60)
    query3 = "Log me out of my user session"
    response3 = await agent.chat_complete(query3)
    print("Chat Response:\n", response3)

if __name__ == "__main__":
    asyncio.run(run_test())
