from app.schemas.state_schema import GraphState
from app.tools.crm_tool import create_support_ticket

def handle_escalation(state: GraphState) -> GraphState:
    """Generates a CRM ticket and sets the final response directly."""
    last_message = state["messages"][-1].content
    user_id = state.get("user_id") or "USR-UNKNOWN"

    ticket_res = create_support_ticket.invoke({
        "user_id": user_id,
        "issue_description": last_message,
        "priority": "high"
    })

    response = f"I've escalated your issue to our support team. {ticket_res['message']} Your ticket ID is {ticket_res['ticket_id']}."

    return {
        "ticket_id": ticket_res["ticket_id"],
        "context": response,
        "final_response": response
    }
