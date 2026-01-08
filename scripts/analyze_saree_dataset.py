import os
import hashlib
import statistics
import random
from pathlib import Path
from collections import defaultdict
from PIL import Image

# Configuration
DATASET_ROOT = Path(r"D:\Projects\CraftConnect\CraftConnect-Neural Loom Saree Dataset")
REPORT_FILE = "saree_dataset_stats.md"
HTML_GALLERY = "saree_visual_analysis.html"
EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.tiff'}

def get_md5(file_path):
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except:
        return None

def dhash(image, hash_size=8):
    try:
        image = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
        pixels = list(image.getdata())
        diff = []
        for row in range(hash_size):
            for col in range(hash_size):
                pixel_left = image.getpixel((col, row))
                pixel_right = image.getpixel((col + 1, row))
                diff.append(pixel_left > pixel_right)
        decimal_value = 0
        hex_string = []
        for index, value in enumerate(diff):
            if value:
                decimal_value += 2**(index % 8)
            if (index % 8) == 7:
                hex_string.append(hex(decimal_value)[2:].rjust(2, '0'))
                decimal_value = 0
        return "".join(hex_string)
    except:
        return None

def hamming_distance(s1, s2):
    if not s1 or not s2 or len(s1) != len(s2): return float('inf')
    return bin(int(s1, 16) ^ int(s2, 16)).count('1')

def analyze():
    print(f"Starting analysis of {DATASET_ROOT}...")
    
    # Data gathering structures
    class_stats = defaultdict(list) # class -> list of (path, width, height)
    all_files = []
    corrupt_files = []
    md5_map = defaultdict(list)
    dhash_list = [] # (path, hash, class)

    # 1. Walk and Basic Stats
    classes = [d for d in DATASET_ROOT.iterdir() if d.is_dir()]
    classes.sort(key=lambda x: x.name)
    
    print(f"Found classes: {[c.name for c in classes]}")

    for class_dir in classes:
        cls_name = class_dir.name
        files = [f for f in class_dir.iterdir() if f.suffix.lower() in EXTENSIONS]
        
        for f in files:
            try:
                with Image.open(f) as img:
                    img.verify() # Corrupt check
                    
                with Image.open(f) as img: # Re-open for data
                    w, h = img.size
                    class_stats[cls_name].append((f, w, h))
                    all_files.append(f)
                    
                    # Hashing
                    m = get_md5(f)
                    if m: md5_map[m].append(f)
                    
                    dh = dhash(img)
                    if dh: dhash_list.append((f, dh, cls_name))
                    
            except Exception as e:
                corrupt_files.append((f, str(e)))

    # 2. Duplicate Analysis
    exact_duplicates = 0
    exact_duplicate_groups = []
    for m, paths in md5_map.items():
        if len(paths) > 1:
            exact_duplicates += len(paths) - 1
            exact_duplicate_groups.append(paths)

    near_duplicates = 0
    cross_class_duplicates = []
    
    # subset for speed if needed, but <2000 images is fine O(N^2)
    for i in range(len(dhash_list)):
        for j in range(i + 1, len(dhash_list)):
            p1, h1, c1 = dhash_list[i]
            p2, h2, c2 = dhash_list[j]
            
            # Skip exacts (approx)
            if p1 in md5_map and p2 in md5_map and get_md5(p1) == get_md5(p2):
                continue

            dist = hamming_distance(h1, h2)
            if dist < 4:
                near_duplicates += 1
                if c1 != c2:
                    cross_class_duplicates.append((p1, p2, c1, c2, dist))

    # 3. Generate Report
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("# Saree Dataset Analysis Report\n\n")
        
        # Overview
        total = sum(len(v) for v in class_stats.values())
        f.write("## 1. Overview\n")
        f.write(f"- **Total Images:** {total}\n")
        f.write(f"- **Classes:** {len(class_stats)}\n")
        f.write(f"- **Corrupt Files:** {len(corrupt_files)}\n\n")
        
        if corrupt_files:
            f.write("### Corrupt Files:\n")
            for p, err in corrupt_files:
                f.write(f"- `{p.name}`: {err}\n")
            f.write("\n")

        # Class Stats
        f.write("## 2. Class Statistics & Quality\n")
        f.write("| Class | Count | Share | Avg Res | Min Res | <224px | AR (Sq/Port/Land) |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        
        for cls in sorted(class_stats.keys()):
            data = class_stats[cls]
            count = len(data)
            share = count / total if total > 0 else 0
            
            widths = [x[1] for x in data]
            heights = [x[2] for x in data]
            
            avg_res = f"{int(statistics.mean(widths))}x{int(statistics.mean(heights))}"
            min_dim_val = min([min(x[1], x[2]) for x in data]) if data else 0
            low_res = sum(1 for x in data if min(x[1], x[2]) < 224)
            
            squares = sum(1 for x in data if 0.95 <= x[1]/x[2] <= 1.05)
            portraits = sum(1 for x in data if x[1]/x[2] < 0.95)
            landscapes = sum(1 for x in data if x[1]/x[2] > 1.05)
            
            sq_p = int(squares/count*100)
            po_p = int(portraits/count*100)
            la_p = int(landscapes/count*100)
            
            f.write(f"| **{cls}** | {count} | {share:.1%} | {avg_res} | {min_dim_val} px | {low_res} | {sq_p}% / {po_p}% / {la_p}% |\n")
            
        f.write("\n")
        
        # Duplicates
        f.write("## 3. Duplicate Analysis\n")
        f.write(f"- **Exact Duplicates:** {exact_duplicates}\n")
        f.write(f"- **Near Duplicates (dHash < 4):** {near_duplicates}\n")
        if cross_class_duplicates:
            f.write("### CRITICAL: Cross-Class Leaks\n")
            for p1, p2, c1, c2, d in cross_class_duplicates:
                f.write(f"- `{p1.name}` ({c1}) <--> `{p2.name}` ({c2}) [Dist: {d}]\n")
        else:
            f.write("- No cross-class leaks found.\n")

    print(f"Stats written to {REPORT_FILE}")

    # 4. HTML Gallery
    html = ["""
<!DOCTYPE html>
<html>
<head>
<title>Saree Visual Inspection</title>
<style>
body { font-family: sans-serif; background: #222; color: #eee; }
.row { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; border-bottom: 1px solid #444; padding-bottom: 10px; }
.card { width: 140px; }
img { width: 100%; height: 140px; object-fit: cover; border: 1px solid #555; }
.label { font-size: 11px; color: #aaa; overflow: hidden; white-space: nowrap; }
h2 { color: #fff; border-left: 4px solid #00afff; padding-left: 10px; }
</style>
</head>
<body>
<h1>Saree Dataset: Visual Sanity & Bias Check (Random 12)</h1>
"""]
    
    for cls in sorted(class_stats.keys()):
        data = class_stats[cls]
        sample = random.sample(data, min(len(data), 12))
        html.append(f"<h2>{cls} ({len(data)} images)</h2><div class='row'>")
        for item in sample:
            fpath = item[0]
            rel_path = os.path.relpath(fpath, os.getcwd())
            html.append(f"""
            <div class='card'>
                <img src='{rel_path}' loading='lazy'>
                <div class='label'>{fpath.name}</div>
            </div>""")
        html.append("</div>")
        
    html.append("</body></html>")
    
    with open(HTML_GALLERY, "w", encoding="utf-8") as f:
        f.write("".join(html))
        
    print(f"Gallery written to {HTML_GALLERY}")

if __name__ == "__main__":
    analyze()
