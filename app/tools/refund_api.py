from langchain_core.tools import tool
from app.db.supabase import supabase
import random


@tool
def initiate_refund(order_id: str, reason: str) -> dict:
    """
    Initiate a refund for an order using the order ID.
    Only delivered orders are eligible. Will reject if a refund already exists.
    """
    order_id = order_id.upper().strip()
    if order_id.isdigit():
        order_id = f"ORD-{order_id}"
    elif order_id.startswith("#") and order_id[1:].isdigit():
        order_id = f"ORD-{order_id[1:]}"
    try:
        order_res = supabase.table("orders").select("*").eq("id", order_id).execute()
        if not order_res.data:
            return {"status": "failed", "message": f"Order {order_id} not found."}

        order = order_res.data[0]

        if order["status"] != "delivered":
            return {
                "status": "failed",
                "message": f"Order {order_id} is not eligible for a refund. Current status is '{order['status']}'. Only delivered orders can be refunded."
            }

        existing = supabase.table("refunds").select("id", "status").eq("order_id", order_id).execute()
        if existing.data:
            r = existing.data[0]
            return {
                "status": "failed",
                "message": f"A refund already exists for order {order_id} (Refund ID: {r['id']}, Status: {r['status']})."
            }

        refund_id = f"REF-{random.randint(10000, 99999)}"
        supabase.table("refunds").insert({
            "id": refund_id,
            "order_id": order_id,
            "status": "pending",
            "amount": order.get("amount", random.randint(100, 5000)),
            "reason": reason,
        }).execute()

        return {
            "status": "success",
            "refund_id": refund_id,
            "order_id": order_id,
            "message": f"Refund initiated. Your refund ID is {refund_id}. It will be processed in 3-5 business days."
        }

    except Exception as e:
        return {"error": f"Database error: {str(e)}"}
