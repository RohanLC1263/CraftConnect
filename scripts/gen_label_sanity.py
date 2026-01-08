import os
import random
from pathlib import Path

DATASET_ROOT = Path(r"D:\Projects\CraftConnect\archive")
OUTPUT_HTML = "label_sanity.html"
SAMPLES_PER_CLASS = 12

def generate_gallery():
    html_content = ["""
<!DOCTYPE html>
<html>
<head>
    <title>Label Sanity Check</title>
    <style>
        body { font-family: sans-serif; background: #222; color: #eee; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; padding: 20px; }
        .card { background: #333; padding: 5px; border: 1px solid #444; }
        img { width: 100%; height: 120px; object-fit: cover; }
        .meta { font-size: 10px; color: #aaa; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
        h2 { margin-left: 20px; border-bottom: 1px solid #555; padding-bottom: 5px; }
    </style>
</head>
<body>
    <h1>Label Sanity (Random 12 samples/class)</h1>
"""]

    # Get classes
    classes = [d for d in DATASET_ROOT.iterdir() if d.is_dir()]
    classes.sort(key=lambda x: x.name)

    for class_dir in classes:
        images = [f for f in class_dir.iterdir() if f.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'}]
        sample = random.sample(images, min(len(images), SAMPLES_PER_CLASS))
        
        html_content.append(f"<h2>{class_dir.name}</h2><div class='grid'>")
        
        for img_path in sample:
            rel_path = f"./archive/{class_dir.name}/{img_path.name}"
            html_content.append(f"""
            <div class='card'>
                <img src='{rel_path}' loading='lazy' title='{img_path.name}'>
                <div class='meta'>{img_path.name}</div>
            </div>
            """)
        
        html_content.append("</div>")

    html_content.append("</body></html>")

    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write("".join(html_content))
    
    print(f"Generated {OUTPUT_HTML} with random samples.")

if __name__ == "__main__":
    generate_gallery()
