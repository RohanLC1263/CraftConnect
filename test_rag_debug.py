
import sys
import os

print(f"Python: {sys.executable}")

try:
    import pysqlite3
    print("pysqlite3 found")
except ImportError:
    print("pysqlite3 NOT found (normal on windows unless specifically installed)")

import sqlite3
print(f"sqlite3 version: {sqlite3.sqlite_version}")

print("--- Checking Dependencies ---")
try:
    import chromadb
    print(f"Imported chromadb: {chromadb.__version__}")
except Exception as e:
    print(f"FAILED to import chromadb: {e}")
    import traceback
    traceback.print_exc()

try:
    from chromadb import PersistentClient
    print("PersistentClient available")
except ImportError:
    print("PersistentClient NOT available")

try:
    import sentence_transformers
    print(f"Imported sentence_transformers: {sentence_transformers.__version__}")
except Exception as e:
    print(f"FAILED to import sentence_transformers: {e}")
    import traceback
    traceback.print_exc()
