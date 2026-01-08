import os
import hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from collections import defaultdict

DATASET_ROOT = Path(r"D:\Projects\CraftConnect\archive")
EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.tiff'}

def get_md5(file_path):
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def dhash(image, hash_size=8):
    # Difference Hash
    # 1. Resize to (hash_size + 1, hash_size)
    image = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = list(image.getdata())
    
    # 2. Compare adjacent pixels
    diff = []
    for row in range(hash_size):
        for col in range(hash_size):
            pixel_left = image.getpixel((col, row))
            pixel_right = image.getpixel((col + 1, row))
            diff.append(pixel_left > pixel_right)
            
    # 3. Convert to hex
    decimal_value = 0
    hex_string = []
    for index, value in enumerate(diff):
        if value:
            decimal_value += 2**(index % 8)
        if (index % 8) == 7:
            hex_string.append(hex(decimal_value)[2:].rjust(2, '0'))
            decimal_value = 0
            
    return "".join(hex_string)

def hamming_distance(s1, s2):
    # Return number of different bits
    if len(s1) != len(s2): return float('inf')
    return bin(int(s1, 16) ^ int(s2, 16)).count('1')

def check_duplicates():
    print(f"Scanning {DATASET_ROOT} for duplicates...")
    
    all_images = []
    for root, dirs, files in os.walk(DATASET_ROOT):
        for f in files:
            if Path(f).suffix.lower() in EXTENSIONS:
                all_images.append(Path(root) / f)
                
    print(f"Total images to scan: {len(all_images)}")
    
    # 1. Exact Duplicates (MD5)
    md5_map = defaultdict(list)
    for p in all_images:
        try:
            h = get_md5(p)
            md5_map[h].append(p)
        except Exception as e:
            print(f"Error hashing {p}: {e}")

    exact_dupes_count = 0
    exact_groups = []
    for h, paths in md5_map.items():
        if len(paths) > 1:
            exact_dupes_count += len(paths) - 1
            exact_groups.append(paths)

    # 2. Near Duplicates (dHash)
    # Only hash the first of each exact group to save time, or just all invalidating exacts?
    # Let's just hash everything to be safe, but skip known exact duplicates in report to avoid double counting
    
    hashes = []
    print("Computing perceptual hashes...")
    for p in all_images:
        try:
            with Image.open(p) as img:
                h = dhash(img)
                hashes.append((p, h, p.parent.name))
        except Exception as e:
            pass # corrupted, handled elsewhere
            
    near_dupes_count = 0
    near_groups = []
    checked = set()
    
    # Simple O(N^2) comparison - for 1000 images, 500k comparisons is fast enough
    for i in range(len(hashes)):
        for j in range(i + 1, len(hashes)):
            path1, h1, cls1 = hashes[i]
            path2, h2, cls2 = hashes[j]
            
            # Skip if same file (shouldn't happen with range)
            
            # Distance
            dist = hamming_distance(h1, h2)
            
            # Threshold: < 4 bits different (out of 64) is extremely similar
            if dist < 4:
                # Check if this pair is already an exact duplicate
                if path1 in md5_map and path2 in md5_map and get_md5(path1) == get_md5(path2):
                    continue # Already counted in exact
                
                near_dupes_count += 1
                near_groups.append((dist, path1, path2, cls1, cls2))

    # REPORT
    with open("duplicate_report.md", "w", encoding="utf-8") as f:
        f.write("# Duplicate Detection Report\n")
        f.write(f"- **Total Scanned:** {len(all_images)}\n")
        f.write(f"- **Exact Duplicates:** {exact_dupes_count} images (identical files)\n")
        f.write(f"- **Near Duplicates (dHash dist < 4):** {near_dupes_count} pairs\n\n")
        
        if exact_dupes_count > 0:
            f.write("## Exact Duplicates (CRITICAL REMOVE)\n")
            for paths in exact_groups:
                f.write(f"- Group ({paths[0].parent.name}):\n")
                for p in paths:
                    f.write(f"  - `{p.name}`\n")
        
        if near_groups:
            f.write("\n## Near Duplicates (Visual Clones)\n")
            f.write("| Class A | Class B | File A | File B | Distance |\n")
            f.write("|---|---|---|---|---|\n")
            for dist, p1, p2, c1, c2 in near_groups:
                cross_class = "**CROSS-CLASS**" if c1 != c2 else ""
                f.write(f"| {c1} | {c2} {cross_class} | `{p1.name}` | `{p2.name}` | {dist} |\n")
                
        f.write("\n## Analysis\n")
        if exact_dupes_count == 0 and near_dupes_count == 0:
            f.write("Clean dataset. No obvious duplicates found.\n")
        else:
            f.write("### Risks\n")
            if exact_dupes_count > 0:
                f.write("- **Data Leakage:** Exact duplicates usually end up in both Train and Val if split randomly, inflating accuracy.\n")
            
            cross_class_dupes = [g for g in near_groups if g[3] != g[4]]
            if cross_class_dupes:
                f.write(f"- **Label Noise:** Found {len(cross_class_dupes)} pairs of similar images labeled as DIFFERENT classes. This causes confusion.\n")

    print("Duplicate report written to duplicate_report.md")

if __name__ == "__main__":
    check_duplicates()
