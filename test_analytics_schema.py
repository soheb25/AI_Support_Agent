from app.db.supabase import supabase

def test_columns():
    cols = ["user_id", "thread_id", "intent", "response_time", "response_time_ms", "node", "summary", "is_escalated", "success", "created_at"]
    valid = []
    
    print("Testing columns for 'analytics' table...")
    for col in cols:
        try:
            # Try to insert a record with just this one column (using dummy data)
            # Most Supabase tables have these as nullable or have defaults
            # We use a dummy value that fits common types
            val = "test" if col != "success" and not col.endswith("_ms") and col != "is_escalated" else True
            if col.endswith("_ms") or col == "response_time": val = 0
            
            supabase.table("analytics").insert({col: val}).execute()
            valid.append(col)
            print(f" [OK] {col}")
        except Exception as e:
            msg = str(e)
            if "Could not find" in msg:
                print(f" [MISSING] {col}")
            else:
                # If it's a constraint error (like non-null), it still exists!
                if "null value in column" in msg or "violates" in msg:
                    valid.append(col)
                    print(f" [OK] {col} (exists, but has constraints)")
                else:
                    print(f" [ERROR] {col}: {msg}")
    
    print("\nValid columns found:", valid)

if __name__ == "__main__":
    test_columns()
