import sys
import os
sys.path.append(os.getcwd())

from dotenv import load_dotenv
load_dotenv()

from app.agents.rag_agent import execute_rag
from langchain_core.messages import HumanMessage

state = {
    "messages": [HumanMessage(content="What is your return policy?")],
    "user_id": "test_user"
}

result = execute_rag(state)
print("Context:", result.get("context"))
print("Final Response:", result.get("final_response"))
