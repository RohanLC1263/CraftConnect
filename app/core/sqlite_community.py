# app/core/sqlite_community.py
"""
SQLite-based implementation of Community backend (free alternative to Firestore).
"""
import sqlite3
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
import logging

import os

logger = logging.getLogger("sqlite_community")

DATA_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", "data"))
DB_PATH = DATA_DIR / "craftconnect.db"


def init_database():
    """Initialize SQLite database with schema."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Profiles table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            region TEXT,
            skills TEXT,  -- JSON array
            gallery TEXT,  -- JSON array
            badges TEXT,  -- JSON array
            points INTEGER DEFAULT 0,
            authenticity_score INTEGER,
            rating REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Posts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            post_id TEXT PRIMARY KEY,
            artisan_id TEXT NOT NULL,
            content TEXT NOT NULL,
            images TEXT,  -- JSON array
            likes INTEGER DEFAULT 0,
            flags INTEGER DEFAULT 0,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (artisan_id) REFERENCES profiles(id)
        )
    """)
    
    # Comments table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            comment_id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            text TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES posts(post_id)
        )
    """)
    
    conn.commit()
    conn.close()
    logger.info("SQLite database initialized at %s", DB_PATH)


class SQLitePostService:
    """SQLite implementation of PostService (compatible with Firestore interface)."""
    
    @staticmethod
    def create_post(post) -> Dict[str, Any]:
        # Issue 46: Handle both Pydantic models and dicts
        post_data = post.dict() if hasattr(post, 'dict') else post
        
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO posts (post_id, artisan_id, content, images, likes, flags, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            post_data.get("post_id", str(uuid.uuid4())),
            post_data["artisan_id"],
            post_data["content"],
            json.dumps(post_data.get("images", [])),
            post_data.get("likes", 0),
            post_data.get("flags", 0),
            post_data.get("timestamp", datetime.now(timezone.utc).isoformat())
        ))
        
        conn.commit()
        conn.close()
        return post_data
    
    @staticmethod
    def get_post(post_id: str) -> Optional[Dict[str, Any]]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM posts WHERE post_id = ?", (post_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return {
            "post_id": row["post_id"],
            "artisan_id": row["artisan_id"],
            "content": row["content"],
            "images": json.loads(row["images"]) if row["images"] else [],
            "likes": row["likes"],
            "flags": row["flags"],
            "timestamp": row["timestamp"],
            "comments": []  # TODO: load comments if needed
        }
    
    @staticmethod
    def flag_post_atomic(post_id: str) -> Dict[str, Any]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("UPDATE posts SET flags = flags + 1 WHERE post_id = ?", (post_id,))
        conn.commit()
        
        cursor.execute("SELECT * FROM posts WHERE post_id = ?", (post_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            raise RuntimeError("Post not found")
        
        return {
            "post_id": row["post_id"],
            "artisan_id": row["artisan_id"],
            "content": row["content"],
            "images": json.loads(row["images"]) if row["images"] else [],
            "likes": row["likes"],
            "flags": row["flags"],
            "timestamp": row["timestamp"],
        }
    
    @staticmethod
    def get_feed(limit: int = 10, start_after_timestamp: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if start_after_timestamp:
            cursor.execute(
                "SELECT * FROM posts WHERE timestamp < ? ORDER BY timestamp DESC LIMIT ?",
                (start_after_timestamp, limit)
            )
        else:
            cursor.execute("SELECT * FROM posts ORDER BY timestamp DESC LIMIT ?", (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                "post_id": row["post_id"],
                "artisan_id": row["artisan_id"],
                "content": row["content"],
                "images": json.loads(row["images"]) if row["images"] else [],
                "likes": row["likes"],
                "flags": row["flags"],
                "timestamp": row["timestamp"],
                "comments": []
            }
            for row in rows
        ]
    
    @staticmethod
    def create_profile(profile) -> Dict[str, Any]:
        # Issue 46: Handle both Pydantic models and dicts
        profile_data = profile.dict() if hasattr(profile, 'dict') else profile
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO profiles (id, name, region, skills, gallery, badges, points, authenticity_score, rating)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            profile_data.get("id", str(uuid.uuid4())),
            profile_data["name"],
            profile_data.get("region", ""),
            json.dumps(profile_data.get("skills", [])),
            json.dumps(profile_data.get("gallery", [])),
            json.dumps(profile_data.get("badges", [])),
            profile_data.get("points", 0),
            profile_data.get("authenticity_score"),
            profile_data.get("rating")
        ))
        
        conn.commit()
        conn.close()
        return profile_data
    
    @staticmethod
    def get_profile(artisan_id: str) -> Optional[Dict[str, Any]]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM profiles WHERE id = ?", (artisan_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return {
            "id": row["id"],
            "name": row["name"],
            "region": row["region"],
            "skills": json.loads(row["skills"]) if row["skills"] else [],
            "gallery": json.loads(row["gallery"]) if row["gallery"] else [],
            "badges": json.loads(row["badges"]) if row["badges"] else [],
            "points": row["points"],
            "authenticity_score": row["authenticity_score"],
            "rating": row["rating"]
        }
    
    @staticmethod
    def update_profile(artisan_id: str, partial: Dict[str, Any]) -> Dict[str, Any]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Build dynamic UPDATE query
        updates = []
        values = []
        for key, value in partial.items():
            if key in ("skills", "gallery", "badges"):
                updates.append(f"{key} = ?")
                values.append(json.dumps(value))
            else:
                updates.append(f"{key} = ?")
                values.append(value)
        
        values.append(artisan_id)
        cursor.execute(f"UPDATE profiles SET {', '.join(updates)} WHERE id = ?", values)
        conn.commit()
        
        cursor.execute("SELECT * FROM profiles WHERE id = ?", (artisan_id,))
        row = cursor.fetchone()
        conn.close()
        
        return {
            "id": row["id"],
            "name": row["name"],
            "region": row["region"],
            "skills": json.loads(row["skills"]) if row["skills"] else [],
            "gallery": json.loads(row["gallery"]) if row["gallery"] else [],
            "badges": json.loads(row["badges"]) if row["badges"] else [],
            "points": row["points"],
            "authenticity_score": row["authenticity_score"],
            "rating": row["rating"]
        }
    
    @staticmethod
    def delete_profile(artisan_id: str) -> bool:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM profiles WHERE id = ?", (artisan_id,))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def delete_post(post_id: str) -> bool:
        """Delete a post by ID."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM posts WHERE post_id = ?", (post_id,))
        conn.commit()
        conn.close()
        return True


# Initialize database on module import
try:
    init_database()
except Exception as e:
    logger.exception("Failed to initialize SQLite database: %s", e)
