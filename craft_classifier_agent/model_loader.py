import os
import json
import numpy as np
from pathlib import Path
from typing import Dict
from PIL import Image
import onnxruntime as ort
from .contract import CraftClass

# ── Path config ──────────────────
# Works on Windows locally AND
# Linux in Docker container
MODEL_DIR = Path(os.getenv("CRAFT_MODEL_DIR", "models/vit_paintings_v1"))

ONNX_PATH  = MODEL_DIR / "vit_best.onnx"
INDEX_PATH = MODEL_DIR / "class_index.json"

# Normalization values must match
# training script exactly
NORM_MEAN = np.array(
    [0.485, 0.456, 0.406],
    dtype=np.float32
)
NORM_STD = np.array(
    [0.229, 0.224, 0.225],
    dtype=np.float32
)


class ViTModelWrapper:
    """
    Wraps the ONNX ViT model for inference.
    Drop-in replacement for PyTorch version.
    Same input, same output, no torch needed.
    """

    def __init__(
        self,
        model_path: Path = ONNX_PATH,
        index_path: Path = INDEX_PATH
    ):
        self.session  = self._load_model(model_path)
        self.class_map = self._load_index(index_path)

    def _load_index(
        self,
        path: Path
    ) -> Dict[int, CraftClass]:
        if not path.exists():
            raise FileNotFoundError(
                f"Class index not found at {path}"
            )
        with open(path, "r") as f:
            raw_idx = json.load(f)
        return {
            int(k): CraftClass(v)
            for k, v in raw_idx.items()
        }

    def _load_model(
        self,
        path: Path
    ) -> ort.InferenceSession:
        if not path.exists():
            raise FileNotFoundError(
                f"ONNX model not found at {path}"
            )
        # Both vit_best.onnx and
        # vit_best.onnx.data must be
        # in the same folder.
        # ONNX Runtime finds .data
        # automatically from .onnx path.
        session = ort.InferenceSession(
            str(path),
            providers=["CPUExecutionProvider"]
        )
        return session

    def _preprocess(
        self,
        pil_image: Image.Image
    ) -> np.ndarray:
        """
        Preprocessing must match training
        val_tf EXACTLY:
        Resize(256) → CenterCrop(224)
        → Normalize(mean, std)
        """
        # Handle RGBA images
        # (same logic as PyTorch version)
        if pil_image.mode == "RGBA":
            rgb = Image.new(
                "RGB",
                pil_image.size,
                (255, 255, 255)
            )
            rgb.paste(
                pil_image,
                mask=pil_image.split()[3]
            )
            pil_image = rgb
        else:
            pil_image = pil_image.convert("RGB")

        # Step 1 — Resize to 256x256
        pil_image = pil_image.resize(
            (256, 256),
            Image.BILINEAR
        )

        # Step 2 — CenterCrop to 224x224
        left = (256 - 224) // 2  # = 16
        top  = (256 - 224) // 2  # = 16
        pil_image = pil_image.crop((
            left,
            top,
            left + 224,
            top  + 224
        ))

        # Step 3 — To float32 numpy [0,1]
        img = np.array(pil_image)\
            .astype(np.float32) / 255.0

        # Step 4 — Normalize
        # Same as transforms.Normalize(
        #   [0.485,0.456,0.406],
        #   [0.229,0.224,0.225]
        # )
        img = (img - NORM_MEAN) / NORM_STD

        # Step 5 — HWC → CHW → NCHW
        # [224,224,3] → [3,224,224]
        #             → [1,3,224,224]
        img = img.transpose(2, 0, 1)
        img = np.expand_dims(img, axis=0)\
            .astype(np.float32)

        return img

    def predict(
        self,
        pil_image: Image.Image
    ) -> Dict[CraftClass, float]:
        """
        Returns dictionary of
        class → probability.
        Sum is guaranteed to be 1.0.
        Identical output to PyTorch version.
        """
        # Preprocess
        img_array = self._preprocess(pil_image)

        # Run ONNX inference
        # Input name is "input" as set
        # during ONNX export in Colab
        raw_output = self.session.run(
            None,
            {"input": img_array}
        )[0]  # shape: (1, 7)

        logits = raw_output[0]  # shape: (7,)

        # Softmax — numerically stable
        exp_logits = np.exp(
            logits - logits.max()
        )
        probs = exp_logits / exp_logits.sum()

        # Build output dict
        # Same format as PyTorch version:
        # {CraftClass.WARLI: 0.95, ...}
        result = {}
        for idx, prob in enumerate(probs):
            craft_class = self.class_map[idx]
            result[craft_class] = float(prob)

        return result
