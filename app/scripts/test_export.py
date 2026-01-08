from app.api.export_manager import ExportManager
import json

sample = {
    "request_id": "demo123",
    "analysis": {
        "craft_type": "Terracotta Pot",
        "materials": ["clay", "sand"],
        "region": "Rajasthan"
    },
    "content": {
        "title": "Handmade Terracotta Pot - Rustic",
        "story": "This is a demo heritage story. " * 40,
        "description": "A short market description. " * 10,
        "hashtags": ["terracotta", "handmade", "india"]
    },
    "market": {"price": "25"},
    "narration_path": None
}

em = ExportManager()
out = em.export_all(sample)
print(json.dumps(out, indent=2))
