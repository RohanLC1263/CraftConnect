import os
import random
import boto3
import json
import base64
from collections import defaultdict

# ==============================
# CONFIG
# ==============================
DATASET_PATH = r"d:\Projects\CraftConnect\paintings_v1\active"
SAMPLES_PER_CLASS = 7
REGION = "us-east-1"
MODEL_ID = "amazon.nova-lite-v1:0"

CLASSES = [
    'GOND',
    'KALIGHAT',
    'KANGRA',
    'KERALA_MURAL',
    'MADHUBANI',
    'PICHWAI',
    'WARLI'
]

random.seed(42)  # reproducibility

client = boto3.client("bedrock-runtime", region_name=REGION)

# ==============================
# SAMPLE IMAGES
# ==============================
samples = []

for class_name in CLASSES:
    class_path = os.path.join(DATASET_PATH, class_name)
    images = [
        img for img in os.listdir(class_path)
        if img.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

    selected = random.sample(images, min(SAMPLES_PER_CLASS, len(images)))

    for img_name in selected:
        samples.append((os.path.join(class_path, img_name), class_name))

print(f"\nTotal test samples: {len(samples)}\n")

# ==============================
# EVALUATION METRICS
# ==============================
correct = 0
total = 0
per_class = defaultdict(lambda: {"correct": 0, "total": 0})

# ==============================
# RUN BENCHMARK
# ==============================
for idx, (img_path, true_label) in enumerate(samples, 1):

    print(f"[{idx}/{len(samples)}] Testing: {img_path}")

    with open(img_path, "rb") as f:
        image_bytes = f.read()
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

    # Detect image format
    ext = img_path.split(".")[-1].lower()
    if ext == "jpg":
        ext = "jpeg"

    prompt = f"""
You are an expert in Indian traditional painting styles.

Choose ONLY one label from this list:
{CLASSES}

Respond ONLY in JSON format like:
{{"label": "CLASS_NAME"}}

Do not explain.
Do not add extra text.
"""

    body = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "image": {
                            "format": ext,
                            "source": {"bytes": image_base64}
                        }
                    },
                    {"text": prompt}
                ]
            }
        ]
    }

    try:
        response = client.invoke_model(
            modelId=MODEL_ID,
            body=json.dumps(body)
        )

        result = json.loads(response["body"].read())

        text_output = result["output"]["message"]["content"][0]["text"].strip()

        # Try parsing JSON safely
        try:
            parsed = json.loads(text_output)
            predicted_label = parsed["label"]
        except:
            print("⚠ Invalid JSON response:", text_output)
            continue

    except Exception as e:
        print(f"❌ API Error for {img_path}: {e}")
        continue

    total += 1
    per_class[true_label]["total"] += 1

    if predicted_label == true_label:
        correct += 1
        per_class[true_label]["correct"] += 1
    else:
        print("❌ Wrong Prediction")
        print(f"Predicted: {predicted_label}")
        print(f"Actual:    {true_label}")
        print("-" * 60)

# ==============================
# FINAL RESULTS
# ==============================
print("\n==============================")
print("NOVA LITE BENCHMARK RESULTS")
print("==============================")

if total > 0:
    print("Overall Accuracy:", round(correct / total, 4))
else:
    print("No valid predictions.")

print("\nPer Class Accuracy:")
for cls in CLASSES:
    if per_class[cls]["total"] > 0:
        acc = per_class[cls]["correct"] / per_class[cls]["total"]
        print(f"{cls}: {acc:.2f}")
    else:
        print(f"{cls}: No samples")