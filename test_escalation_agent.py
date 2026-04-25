import sys
import os
sys.path.append(os.getcwd())

from dotenv import load_dotenv
load_dotenv()

from app.agents.escalation_agent import handle_escalation
from langchain_core.messages import HumanMessage

state = {
    "messages": [HumanMessage(content="I am very angry and I want to talk to a human right now!")],
    "user_id": "test_user"
}

result = handle_escalation(state)
print("Ticket ID:", result.get("ticket_id"))
print("Final Response:", result.get("final_response"))
