import os
import csv
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

# Try importing PIL for deep inspection
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("WARNING: PIL not found. Deep image inspection (corrupt checks) will be skipped.")

DATASET_ROOT = Path(r"D:\Projects\CraftConnect\archive")
CSV_PATH = DATASET_ROOT / "classes.csv"

def analyze_dataset():
    print(f"Analyzing dataset at: {DATASET_ROOT}")
    
    # 1. Load CSV Metadata
    csv_data = {} # filename -> {width, height, class}
    if CSV_PATH.exists():
        with open(CSV_PATH, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                csv_data[row['image']] = row
    
    # 2. Walk Directory
    disk_stats = defaultdict(int)
    disk_files = defaultdict(list)
    corrupt_files = []
    resolutions = defaultdict(list)
    image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.tiff'}
    
    all_files_on_disk = []
    
    for class_dir in DATASET_ROOT.iterdir():
        if class_dir.is_dir():
            class_name = class_dir.name
            files = [f for f in class_dir.iterdir() if f.suffix.lower() in image_extensions]
            disk_stats[class_name] = len(files)
            disk_files[class_name] = files
            all_files_on_disk.extend(files)
            
            for file_path in files:
                # Basic sanity check
                if PIL_AVAILABLE:
                    try:
                        with Image.open(file_path) as img:
                            img.verify() # fast check
                            # Re-open for info because verify closes file
                            with Image.open(file_path) as img2:
                                resolutions[class_name].append(img2.size)
                    except Exception as e:
                        corrupt_files.append(str(file_path))
                else:
                    # Fallback so we at least verify existence vs CSV
                    if file_path.name in csv_data:
                        w = int(csv_data[file_path.name]['width'])
                        h = int(csv_data[file_path.name]['height'])
                        resolutions[class_name].append((w, h))

    # Write to file
    with open("dataset_analysis_result.md", "w", encoding="utf-8") as f:
        f.write("\n--- Detailed Resolution & Aspect Ratio Analysis ---\n")
        f.write(f"{'Class':<20} | {'Count':<5} | {'Min Res':<10} | {'Max Res':<10} | {'Median Res':<12} | {'<224px':<6} | {'Square':<6} | {'Port':<6} | {'Land':<6}\n")
        f.write("-" * 110 + "\n")

        for cls in sorted(disk_stats.keys()):
            files = disk_files[cls]
            res_list = resolutions[cls]
            if not res_list: continue

            widths = [r[0] for r in res_list]
            heights = [r[1] for r in res_list]

            min_dim_val = min([min(w, h) for w, h in res_list])
            med_w = int(statistics.median(widths))
            med_h = int(statistics.median(heights))
            low_res_count = sum(1 for w, h in res_list if min(w, h) < 224)

            squares = sum(1 for w, h in res_list if 0.95 <= w/h <= 1.05)
            portraits = sum(1 for w, h in res_list if w/h < 0.95)
            landscapes = sum(1 for w, h in res_list if w/h > 1.05)

            count = len(res_list)
            
            # Safe percentages
            sq_pct = int((squares/count)*100)
            po_pct = int((portraits/count)*100)
            la_pct = int((landscapes/count)*100)

            f.write(f"{cls:<20} | {count:<5} | {min_dim_val:<10} | {max(widths)}x{max(heights)} | {med_w}x{med_h:<7} | {low_res_count:<6} | {sq_pct}%    | {po_pct}%    | {la_pct}%\n")

        f.write("-" * 110 + "\n")
        f.write("Legend:\n")
        f.write("  <224px: Count of images where shortest side < 224 pixels (ViT risk)\n")
        f.write("  Square: 0.95 <= Aspect Ratio <= 1.05\n")
    
    print("Report written to dataset_analysis_result.md")

if __name__ == "__main__":
    analyze_dataset()
