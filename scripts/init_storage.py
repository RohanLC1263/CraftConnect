import os
import sys
from dotenv import load_dotenv
from supabase import create_client, Client

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")

if not url or not key:
    print("Error: SUPABASE_URL or SUPABASE_KEY not set")
    sys.exit(1)

supabase: Client = create_client(url, key)

def init_storage():
    bucket_name = "missions"
    print(f"Checking bucket: {bucket_name}...")
    
    try:
        buckets = supabase.storage.list_buckets()
        exists = any(b.name == bucket_name for b in buckets)
        
        if exists:
            print(f"Bucket '{bucket_name}' already exists.")
        else:
            print(f"Creating bucket '{bucket_name}'...")
            supabase.storage.create_bucket(bucket_name, options={"public": True})
            print(f"Bucket '{bucket_name}' created successfully.")
            
    except Exception as e:
        print(f"Error managing storage: {e}")

if __name__ == "__main__":
    init_storage()
