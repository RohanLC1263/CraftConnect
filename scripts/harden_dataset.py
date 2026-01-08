import os
import shutil
import json
import hashlib
from pathlib import Path
from PIL import Image

# Config
SOURCE_DIR = Path(r"D:\Projects\CraftConnect\Painting dataset")
TARGET_ROOT = Path(r"D:\Projects\CraftConnect\paintings_v1")
ACTIVE_DIR = TARGET_ROOT / "active"
QUARANTINE_DIR = TARGET_ROOT / "quarantine"

# Class Rules
# Map raw folder name -> canonical UPPER_SNAKE_CASE
# Quarantine Mandana explicitly
LABEL_MAP = {
    "gond painting": "GOND",
    "kalighat painting": "KALIGHAT",
    "kangra painting": "KANGRA",
    "kerala mural": "KERALA_MURAL",
    "madhubani painting": "MADHUBANI",
    "mandana art drawing": "MANDANA", # -> Quarantine
    "pichwai painting": "PICHWAI",
    "warli painting": "WARLI"
}

# Metadata for labels.json
LABEL_METADATA = {
    "GOND": {"display": "Gond Painting", "region": "Madhya Pradesh", "type": "Tribal Art", "risk": "Texture confusion with Madhubani"},
    "KALIGHAT": {"display": "Kalighat Painting", "region": "West Bengal", "type": "Watercolor", "risk": "Low"},
    "KANGRA": {"display": "Kangra Painting", "region": "Himachal Pradesh", "type": "Miniature", "risk": "Confusion with Pichwai"},
    "KERALA_MURAL": {"display": "Kerala Mural", "region": "Kerala", "type": "Mural", "risk": "Low"},
    "MADHUBANI": {"display": "Madhubani Painting", "region": "Bihar", "type": "Folk Art", "risk": "Confusion with Gond"},
    "MANDANA": {"display": "Mandana Art", "region": "Rajasthan/MP", "type": "Floor/Wall Art", "risk": "High noise (Warli/Pookalam)"},
    "PICHWAI": {"display": "Pichwai Painting", "region": "Rajasthan", "type": "Cloth Painting", "risk": "Confusion with Kangra"},
    "WARLI": {"display": "Warli Painting", "region": "Maharashtra", "type": "Tribal Art", "risk": "Confusion with Mandana"}
}

# Specific files to delete (from previous analysis)
POISON_FILES = {
    "kalighat132.jpg", "madhubani19.jpg", # Cross-class
    "mandana22.jpg", # Pookalam
    "mandana137.jpg" # Warli
}

def get_md5(file_path):
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except:
        return None

def main():
    print("--- Phase 0: Structural Enforcement ---")
    if TARGET_ROOT.exists():
        print(f"Warning: {TARGET_ROOT} already exists. Cleaning up...")
        shutil.rmtree(TARGET_ROOT)
    
    ACTIVE_DIR.mkdir(parents=True)
    QUARANTINE_DIR.mkdir(parents=True)
    
    print(f"Created structure at {TARGET_ROOT}")

    # Move and Rename
    moved_count = 0
    quarantined_count = 0
    
    for raw_name, canonical in LABEL_MAP.items():
        src_path = SOURCE_DIR / raw_name
        if not src_path.exists():
            print(f"Skipping missing class: {raw_name}")
            continue
            
        # Decision: Active or Quarantine?
        if canonical == "MANDANA":
            dest_parent = QUARANTINE_DIR
            quarantined_count += 1
        else:
            dest_parent = ACTIVE_DIR
            moved_count += 1
            
        dest_path = dest_parent / canonical
        shutil.copytree(src_path, dest_path)
        print(f" moved {raw_name} -> {dest_path}")

    print(f"\n--- Phase 1: Label Canonicalization ---")
    labels_file = TARGET_ROOT / "labels.json"
    
    # Filter metadata to only include what's in ACTIVE
    active_labels = {}
    for d in ACTIVE_DIR.iterdir():
        if d.is_dir() and d.name in LABEL_METADATA:
            active_labels[d.name] = LABEL_METADATA[d.name]
            
    with open(labels_file, "w") as f:
        json.dump(active_labels, f, indent=2)
    print(f"Generated {labels_file}")

    print(f"\n--- Phase 2: Poison Data Removal ---")
    deleted_log = []
    
    # 1. Resolution Check (< 224px)
    # 2. Duplicate Check (MD5)
    # 3. Specific Poison File Check
    
    checksums = {} # md5 -> path
    
    for class_dir in ACTIVE_DIR.iterdir():
        if not class_dir.is_dir(): continue
        
        for img_path in list(class_dir.iterdir()):
            # A. Specific Poison List
            if img_path.name in POISON_FILES:
                img_path.unlink()
                deleted_log.append(f"{class_dir.name}/{img_path.name} [Reason: Blacklist]")
                continue
                
            try:
                # B. Resolution Check
                with Image.open(img_path) as img:
                    w, h = img.size
                    if min(w, h) < 224:
                        img.close() # Close before delete
                        img_path.unlink()
                        deleted_log.append(f"{class_dir.name}/{img_path.name} [Reason: Low Res {w}x{h}]")
                        continue
                        
                # C. Duplicate Check
                md5 = get_md5(img_path)
                if md5 in checksums:
                    existing = checksums[md5]
                    img_path.unlink()
                    deleted_log.append(f"{class_dir.name}/{img_path.name} [Reason: Duplicate of {existing.name}]")
                else:
                    checksums[md5] = img_path
                    
            except Exception as e:
                # Corrupt?
                deleted_log.append(f"{class_dir.name}/{img_path.name} [Reason: Error {e}]")
                try: img_path.unlink() 
                except: pass

    # Write deletion log
    with open(TARGET_ROOT / "deleted_files.log", "w") as f:
        for entry in deleted_log:
            f.write(entry + "\n")
            
    print(f"Deleted {len(deleted_log)} poison files.")
    print("Hardening Complete.")

if __name__ == "__main__":
    main()
