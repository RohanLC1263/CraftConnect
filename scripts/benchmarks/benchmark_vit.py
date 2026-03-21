import os
import random
import torch
import torch.nn as nn
from torchvision import transforms
from torchvision.models import vit_b_16
from PIL import Image
from collections import defaultdict

# ---- CONFIG ----
MODEL_PATH = r"d:\Projects\CraftConnect\models\vit_paintings_v1\vit_best.pt"
DATASET_PATH = r"d:\Projects\CraftConnect\paintings_v1\active"
DEVICE = "cpu"
SAMPLES_PER_CLASS = 7

# ---- Load Checkpoint ----
ckpt = torch.load(MODEL_PATH, map_location=DEVICE)

classes = ckpt["classes"]
num_classes = len(classes)

model = vit_b_16(weights=None)
model.heads.head = nn.Linear(model.heads.head.in_features, num_classes)
model.load_state_dict(ckpt["model_state"])
model.to(DEVICE)
model.eval()

print("Loaded ViT Model")
print("Classes:", classes)

# ---- Transform ----
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
])

# ---- Sample Images ----
samples = []

for class_name in classes:
    class_path = os.path.join(DATASET_PATH, class_name)
    images = os.listdir(class_path)
    selected = random.sample(images, min(SAMPLES_PER_CLASS, len(images)))

    for img_name in selected:
        samples.append((os.path.join(class_path, img_name), class_name))

print(f"Total test samples: {len(samples)}")

# ---- Evaluate ----
correct = 0
total = 0
per_class = defaultdict(lambda: {"correct": 0, "total": 0})

for img_path, true_label in samples:
    image = Image.open(img_path).convert("RGB")
    image = transform(image).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        output = model(image)
        pred_idx = torch.argmax(output, dim=1).item()

    pred_label = classes[pred_idx]

    total += 1
    per_class[true_label]["total"] += 1

    if pred_label == true_label:
        correct += 1
        per_class[true_label]["correct"] += 1
    else:
        print(f"Wrong: {img_path}")
        print(f"Predicted: {pred_label}, Actual: {true_label}")
        print("-" * 50)

print("\nOverall Accuracy:", correct / total)

print("\nPer Class Accuracy:")
for cls in per_class:
    acc = per_class[cls]["correct"] / per_class[cls]["total"]
    print(f"{cls}: {acc:.2f}")