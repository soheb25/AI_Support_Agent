from langchain_core.tools import tool
import uuid

@tool
def create_support_ticket(user_id: str, issue_description: str, priority: str = "medium") -> dict:
    """Create a customer support ticket for complex escalations."""
    ticket_id = f"TKT-{str(uuid.uuid4())[:8].upper()}"
    return {
        "status": "success",
        "ticket_id": ticket_id,
        "message": f"Ticket created successfully with priority {priority}. A human agent will respond shortly."
    }
