from app.db.supabase import supabase

def probe():
    try:
        # Intentionally fail to get column names from error message
        res = supabase.table("analytics").insert({"__non_existent__": 1}).execute()
        print("Success?", res.data)
    except Exception as e:
        print("Caught expected error:")
        print(str(e))

if __name__ == "__main__":
    probe()
