import os
import random
from pathlib import Path

DATASET_ROOT = Path(r"D:\Projects\CraftConnect\archive")
OUTPUT_HTML = "background_analysis.html"
SAMPLES_PER_CLASS = 10

def generate_gallery():
    html_content = ["""
<!DOCTYPE html>
<html>
<head>
    <title>Background Bias Analysis</title>
    <style>
        body { font-family: sans-serif; background: #222; color: #eee; }
        table { width: 100%; border-collapse: collapse; }
        th { text-align: left; padding: 10px; background: #333; position: sticky; top: 0; }
        td { padding: 5px; vertical-align: top; border-bottom: 1px solid #444; }
        img { width: 150px; height: 150px; object-fit: cover; border: 1px solid #555; }
        .row-header { font-weight: bold; width: 100px; }
    </style>
</head>
<body>
    <h1>Background & Framing Random Sample (10/class)</h1>
    <table>
        <thead>
            <tr>
                <th>Class</th>
                <th colspan="10">Samples</th>
            </tr>
        </thead>
        <tbody>
"""]

    # Get classes
    classes = [d for d in DATASET_ROOT.iterdir() if d.is_dir()]
    classes.sort(key=lambda x: x.name)

    for class_dir in classes:
        images = [f for f in class_dir.iterdir() if f.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'}]
        sample = random.sample(images, min(len(images), SAMPLES_PER_CLASS))
        
        row_html = f"<tr><td class='row-header'>{class_dir.name}</td>"
        for img_path in sample:
            rel_path = f"./archive/{class_dir.name}/{img_path.name}"
            row_html += f"<td><img src='{rel_path}' loading='lazy'></td>"
        
        # Fill empty cells if < 10 samples
        for _ in range(SAMPLES_PER_CLASS - len(sample)):
            row_html += "<td></td>"
            
        row_html += "</tr>"
        html_content.append(row_html)

    html_content.append("""
        </tbody>
    </table>
</body>
</html>
""")

    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write("".join(html_content))
    
    print(f"Generated {OUTPUT_HTML} with random samples.")

if __name__ == "__main__":
    generate_gallery()
