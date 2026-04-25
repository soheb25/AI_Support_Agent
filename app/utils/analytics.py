from app.db.supabase import supabase
import datetime

def log_analytics(user_id: str, thread_id: str, intent: str, response_time: int, node: str, summary: str, is_escalated: bool, success: bool = True):
    """
    Logs available analytics data to Supabase at the end of a session.
    """
    try:
        data = {
            "user_id": user_id,
            "intent": intent,
            "response_time": response_time,
            "node": node,
            "thread_id": thread_id,
            "summary": summary,
            "is_escalated": is_escalated,
            "success": success,
        }
        # Check if the session already exists
        existing = supabase.table("analytics").select("id").eq("thread_id", thread_id).execute()
        if existing.data:
            supabase.table("analytics").update(data).eq("thread_id", thread_id).execute()
        else:
            supabase.table("analytics").insert(data).execute()
    except Exception as e:
        print(f"Analytics logging failed for thread {thread_id}:", e)
