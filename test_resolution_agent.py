import sys
import os
sys.path.append(os.getcwd())

from dotenv import load_dotenv
load_dotenv()

from app.agents.resolution_agent import execute_resolution
from langchain_core.messages import HumanMessage

state = {
    "messages": [HumanMessage(content="What is the status of my order ORD-1?")],
    "user_id": "test_user"
}

result = execute_resolution(state)
print("Context:", result.get("context"))
print("Final Response:", result.get("final_response"))
