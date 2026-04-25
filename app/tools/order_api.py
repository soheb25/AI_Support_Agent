from langchain_core.tools import tool
from app.db.supabase import supabase


@tool
def get_order_details(order_id: str) -> dict:
    """
    Fetch complete order details including linked refund status (if any).
    Use this as the FIRST tool whenever a customer mentions an order ID —
    it returns order status, ETA, and any existing refund in one call.
    """
    order_id = order_id.upper().strip()
    if order_id.isdigit():
        order_id = f"ORD-{order_id}"
    elif order_id.startswith("#") and order_id[1:].isdigit():
        order_id = f"ORD-{order_id[1:]}"
    try:
        order_res = supabase.table("orders").select("*").eq("id", order_id).execute()
        if not order_res.data:
            return {"error": f"Order {order_id} not found."}

        order = order_res.data[0]

        refund_res = supabase.table("refunds").select("*").eq("order_id", order_id).execute()
        refund = refund_res.data[0] if refund_res.data else None

        return {
            "order_id": order["id"],
            "status": order["status"],
            "eta": order.get("eta"),
            "amount": order.get("amount"),
            "user_id": order.get("user_id"),
            "refund": {
                "refund_id": refund["id"],
                "status": refund["status"],
                "amount": refund["amount"],
                "created_at": refund["created_at"]
            } if refund else None
        }

    except Exception as e:
        return {"error": f"Database error: {str(e)}"}


@tool
def cancel_order(order_id: str) -> dict:
    """Cancel an order if it has not been shipped or delivered yet."""
    order_id = order_id.upper().strip()
    if order_id.isdigit():
        order_id = f"ORD-{order_id}"
    elif order_id.startswith("#") and order_id[1:].isdigit():
        order_id = f"ORD-{order_id[1:]}"
    try:
        order_res = supabase.table("orders").select("*").eq("id", order_id).execute()
        if not order_res.data:
            return {"error": f"Order {order_id} not found."}

        order = order_res.data[0]

        if order["status"] in ["shipped", "delivered"]:
            return {
                "status": "failed",
                "message": f"Order {order_id} cannot be cancelled because it is already {order['status']}."
            }

        supabase.table("orders").update({"status": "cancelled"}).eq("id", order_id).execute()
        return {"status": "success", "message": f"Order {order_id} has been cancelled successfully."}

    except Exception as e:
        return {"error": f"Database error: {str(e)}"}
