import json
import torch
import torch.nn as nn
from torchvision import models, transforms
from pathlib import Path
from typing import Dict, Optional, List
from PIL import Image
from .contract import CraftClass

# Config matches training script
MODEL_DIR = Path(r"D:\Projects\CraftConnect\models\vit_paintings_v1")
MODEL_PATH = MODEL_DIR / "vit_best.pt"
INDEX_PATH = MODEL_DIR / "class_index.json"

class ViTModelWrapper:
    """
    Wraps the PyTorch ViT model for inference.
    Handles loading, preprocessing, and prediction.
    """
    
    def __init__(self, model_path: Path = MODEL_PATH, index_path: Path = INDEX_PATH):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = self._load_model(model_path)
        self.class_map = self._load_index(index_path)
        self.preprocess = self._get_transforms()
        
    def _load_index(self, path: Path) -> Dict[int, CraftClass]:
        if not path.exists():
            raise FileNotFoundError(f"Class index not found at {path}")
            
        with open(path, 'r') as f:
            raw_idx = json.load(f)
            # raw_idx checks: "0": "GOND"
            # verify values map to CraftClass enum
            return {int(k): CraftClass(v) for k, v in raw_idx.items()}

    def _load_model(self, path: Path) -> nn.Module:
        if not path.exists():
            raise FileNotFoundError(f"Model weights not found at {path}")
            
        # Reconstruct Architecture (Same as training)
        model = models.vit_b_16(weights=None) # No need to download pretrained, we load ours
        num_classes = 7
        num_ftrs = model.heads.head.in_features
        model.heads.head = nn.Linear(num_ftrs, num_classes)
        
        # Load Checkpoint
        checkpoint = torch.load(path, map_location=self.device)
        
        # Extract model_state from checkpoint dict
        if isinstance(checkpoint, dict) and 'model_state' in checkpoint:
            state_dict = checkpoint['model_state']
        else:
            # Fallback: assume checkpoint is the state_dict itself
            state_dict = checkpoint
        
        model.load_state_dict(state_dict)
        
        model.to(self.device)
        model.eval()
        return model

    def _get_transforms(self):
        # Must match validation transforms from training
        return transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])

    def predict(self, pil_image) -> Dict[CraftClass, float]:
        """
        Returns dictionary of class -> probability.
        Sum is guaranteed to be 1.0 (Softmax).
        """
        # Fix: Convert RGBA to RGB if necessary (prevents tensor size mismatch)
        if pil_image.mode == 'RGBA':
            # Create white background and composite
            rgb_image = Image.new('RGB', pil_image.size, (255, 255, 255))
            rgb_image.paste(pil_image, mask=pil_image.split()[3])  # Use alpha channel as mask
            pil_image = rgb_image
        else:
            pil_image = pil_image.convert('RGB')
        
        img_tensor = self.preprocess(pil_image).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(img_tensor)
            probs = torch.softmax(outputs, dim=1)[0]
            
        result = {}
        for idx, prob in enumerate(probs):
            class_enum = self.class_map[idx]
            result[class_enum] = float(prob)
            
        return result

