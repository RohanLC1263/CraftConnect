import os
import json
import random
import time
import copy
from pathlib import Path
from collections import Counter

import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, models, transforms
from torch.utils.data import DataLoader, Subset
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix, classification_report, precision_recall_fscore_support
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# --- Configuration ---
DATA_DIR = Path(r"D:\Projects\CraftConnect\paintings_v1\active")
OUTPUT_DIR = Path(r"D:\Projects\CraftConnect\models\vit_paintings_v1")
LABELS_FILE = Path(r"D:\Projects\CraftConnect\paintings_v1\labels.json")

SEED = 42
NUM_CLASSES = 7
BATCH_SIZE = 16  # Safe for most GPUs/CPUs
NUM_EPOCHS = 20  # Sufficient for transfer learning on small data
LEARNING_RATE = 3e-4
PATIENCE = 5     # Early stopping

# Canonical Class Order (Alphabetical to ensure stability)
CLASSES = sorted([
    "GOND", "KALIGHAT", "KANGRA", "KERALA_MURAL", 
    "MADHUBANI", "PICHWAI", "WARLI"
])

def set_seed(seed):
    random.seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed(seed)
    torch.backends.cudnn.deterministic = True

def get_transforms():
    """
    Safe augmentations as per contract.
    NO motif distortion.
    """
    train_transforms = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.6, 1.0)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    
    val_transforms = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    
    return train_transforms, val_transforms

def prepare_datasets():
    print("Preparing datasets...")
    # standard ImageFolder to get paths
    full_dataset = datasets.ImageFolder(DATA_DIR)
    
    # Verify classes match canonical
    if full_dataset.classes != CLASSES:
        raise ValueError(f"Dataset classes {full_dataset.classes} do not match canonical {CLASSES}")
        
    targets = full_dataset.targets
    
    # Stratified Split
    # 80% Train, 10% Val, 10% Test
    train_idx, temp_idx = train_test_split(
        np.arange(len(targets)), 
        test_size=0.2, 
        stratify=targets, 
        random_state=SEED
    )
    
    val_idx, test_idx = train_test_split(
        temp_idx, 
        test_size=0.5, 
        stratify=np.array(targets)[temp_idx], 
        random_state=SEED
    )
    
    train_transforms, val_transforms = get_transforms()
    
    # Create Subsets with appropriate transforms
    # Note: Subset doesn't allow setting transform directly easily without wrapping
    # So we wrap them.
    class TransformedSubset(torch.utils.data.Dataset):
        def __init__(self, subset, transform=None):
            self.subset = subset
            self.transform = transform
            
        def __getitem__(self, index):
            x, y = self.subset[index]
            if self.transform:
                x = self.transform(x)
            return x, y
        
        def __len__(self):
            return len(self.subset)

    train_ds = TransformedSubset(Subset(full_dataset, train_idx), transform=train_transforms)
    val_ds = TransformedSubset(Subset(full_dataset, val_idx), transform=val_transforms)
    test_ds = TransformedSubset(Subset(full_dataset, test_idx), transform=val_transforms)
    
    print(f"Train: {len(train_ds)}, Val: {len(val_ds)}, Test: {len(test_ds)}")
    
    dataloaders = {
        'train': DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, num_workers=0),
        'val': DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0),
        'test': DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
    }
    
    return dataloaders, full_dataset.classes

def train_model(model, dataloaders, criterion, optimizer, scheduler, device):
    since = time.time()
    
    best_model_wts = copy.deepcopy(model.state_dict())
    best_acc = 0.0
    
    history = {'train_loss': [], 'train_acc': [], 'val_loss': [], 'val_acc': []}
    
    epochs_no_improve = 0
    
    for epoch in range(NUM_EPOCHS):
        print(f'Epoch {epoch}/{NUM_EPOCHS - 1}')
        print('-' * 10)
        
        for phase in ['train', 'val']:
            if phase == 'train':
                model.train()
            else:
                model.eval()
                
            running_loss = 0.0
            running_corrects = 0
            
            for inputs, labels in dataloaders[phase]:
                inputs = inputs.to(device)
                labels = labels.to(device)
                
                optimizer.zero_grad()
                
                with torch.set_grad_enabled(phase == 'train'):
                    outputs = model(inputs)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, labels)
                    
                    if phase == 'train':
                        loss.backward()
                        optimizer.step()
                        
                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)
                
            if phase == 'train':
                scheduler.step()
                
            epoch_loss = running_loss / len(dataloaders[phase].dataset)
            epoch_acc = running_corrects.double() / len(dataloaders[phase].dataset)
            
            history[f'{phase}_loss'].append(epoch_loss)
            history[f'{phase}_acc'].append(epoch_acc.item())
            
            print(f'{phase} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')
            
            # Deep copy the model
            if phase == 'val':
                if epoch_acc > best_acc:
                    best_acc = epoch_acc
                    best_model_wts = copy.deepcopy(model.state_dict())
                    epochs_no_improve = 0
                else:
                    epochs_no_improve += 1
        
        if epochs_no_improve >= PATIENCE:
            print("Early stopping triggered")
            break
            
    time_elapsed = time.time() - since
    print(f'Training complete in {time_elapsed // 60:.0f}m {time_elapsed % 60:.0f}s')
    print(f'Best val Acc: {best_acc:4f}')
    
    model.load_state_dict(best_model_wts)
    return model, history

def evaluate_model(model, dataloaders, device, classes):
    model.eval()
    all_preds = []
    all_labels = []
    all_probs = []
    
    with torch.no_grad():
        for inputs, labels in dataloaders['test']:
            inputs = inputs.to(device)
            labels = labels.to(device)
            outputs = model(inputs)
            probs = torch.softmax(outputs, dim=1)
            _, preds = torch.max(outputs, 1)
            
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
            all_probs.extend(probs.cpu().numpy())
            
    # Metrics
    report = classification_report(all_labels, all_preds, target_names=classes, output_dict=True)
    cm = confusion_matrix(all_labels, all_preds)
    
    # Save Confusion Matrix
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', xticklabels=classes, yticklabels=classes, cmap='Blues')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.title('Confusion Matrix')
    plt.savefig(OUTPUT_DIR / 'confusion_matrix.png')
    plt.close()
    
    # Confusion Analysis (Specific Pairs)
    confusion_analysis = {}
    
    def get_confusion(cls1, cls2):
        try:
            idx1 = classes.index(cls1)
            idx2 = classes.index(cls2)
            # True 1 predicted as 2
            conf_1_2 = int(cm[idx1][idx2])
            # True 2 predicted as 1
            conf_2_1 = int(cm[idx2][idx1])
            return conf_1_2, conf_2_1
        except:
            return 0, 0

    pairs = [("WARLI", "GOND"), ("GOND", "MADHUBANI"), ("WARLI", "MADHUBANI")]
    for p1, p2 in pairs:
        c12, c21 = get_confusion(p1, p2)
        confusion_analysis[f"{p1}_vs_{p2}"] = {
            f"{p1}_misclassified_as_{p2}": c12,
            f"{p2}_misclassified_as_{p1}": c21
        }

    return report, cm, confusion_analysis

def main():
    set_seed(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    dataloaders, classes = prepare_datasets()
    
    # Model Setup
    print("Initializing ViT-B/16...")
    model = models.vit_b_16(weights=models.ViT_B_16_Weights.IMAGENET1K_V1)
    
    # Replace head
    num_ftrs = model.heads.head.in_features
    model.heads.head = nn.Linear(num_ftrs, NUM_CLASSES)
    
    model = model.to(device)
    
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    optimizer = optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=NUM_EPOCHS)
    
    # Train
    model, history = train_model(model, dataloaders, criterion, optimizer, scheduler, device)
    
    # Evaluate
    print("Evaluating on Test Set...")
    report, cm, confusion_analysis = evaluate_model(model, dataloaders, device, classes)
    
    # Save Artifacts
    print("Saving artifacts...")
    
    # 1. Model
    torch.save(model.state_dict(), OUTPUT_DIR / 'model.pt')
    
    # 2. Class Index
    class_index = {i: c for i, c in enumerate(classes)}
    with open(OUTPUT_DIR / 'class_index.json', 'w') as f:
        json.dump(class_index, f, indent=2)
        
    # 3. Training Config
    config = {
        "seed": SEED,
        "batch_size": BATCH_SIZE,
        "epochs": NUM_EPOCHS,
        "lr": LEARNING_RATE,
        "optimizer": "AdamW",
        "scheduler": "CosineAnnealingLR",
        "augmentations": ["RandomResizedCrop", "HorizontalFlip", "ColorJitter"],
        "split": "80/10/10 Stratified"
    }
    with open(OUTPUT_DIR / 'training_config.json', 'w') as f:
        json.dump(config, f, indent=2)
        
    # 4. Metrics
    metrics = {
        "classification_report": report,
        "confusion_analysis": confusion_analysis,
        "history": history
    }
    # Convert numpy types to native for JSON serialization
    def convert(o):
        if isinstance(o, np.int64): return int(o)
        if isinstance(o, np.float64): return float(o)
        return o

    with open(OUTPUT_DIR / 'metrics.json', 'w') as f:
        json.dump(metrics, f, indent=2, default=convert)
        
    # 5. README
    readme_content = f"""# ViT Model for Indian Paintings (v1)

## Performance
- **Accuracy:** {report['accuracy']:.2%}
- **Precision (Macro):** {report['macro avg']['precision']:.2f}
- **Recall (Macro):** {report['macro avg']['recall']:.2f}

## Confusion Risks (Test Set)
- WARLI vs GOND: {confusion_analysis['WARLI_vs_GOND']}
- GOND vs MADHUBANI: {confusion_analysis['GOND_vs_MADHUBANI']}

## Usage
Input: 224x224 RGB Image
Output: Softmax(7 classes)
Map: See `class_index.json`
"""
    with open(OUTPUT_DIR / 'README.md', 'w') as f:
        f.write(readme_content)
        
    print(f"Training complete. Artifacts saved to {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
