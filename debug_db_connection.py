
import os
from dotenv import load_dotenv
from supabase import create_client

def check_db():
    load_dotenv()
    
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    
    print(f"URL: {url}")
    print(f"KEY: {key[:10]}... (Service Role Check)")
    
    if "secret" not in key and "service_role" not in key:
        print("⚠️ WARNING: This key might be an ANON key. Backend needs SERVICE ROLE key.")
    
    try:
        supabase = create_client(url, key)
        print("\nAttempting to query 'missions' table...")
        
        # Try to select 1 row
        response = supabase.table("missions").select("*").limit(1).execute()
        
        print("✅ Connection Successful!")
        print(f"Table 'missions' exists. Rows found: {len(response.data)}")
        
    except Exception as e:
        print("\n❌ CONNECTION FAILED")
        print(f"Error: {e}")
        print("\nPossible Causes:")
        print("1. Did you run the 'RESET_DB.sql' script in Supabase?")
        print("2. Is the Service Role Key correct?")

if __name__ == "__main__":
    check_db()
