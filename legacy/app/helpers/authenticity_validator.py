# app/helpers/authenticity_validator.py
"""
Deterministic, explainable authenticity validator for CraftConnect.

Outputs a structured dict:
{
  "score": int (0-100),
  "confidence": float (0.0-1.0),
  "reasons": [str,...],            # human readable bullets for UI
  "flags": { ... },                # boolean signals about checks
  "breakdown": { check_name: points, ... }  # numeric contribution per check (for transparency)
}

Design goals:
- Deterministic and transparent (no ML models required).
- Useful defaults for demos / hackathons.
- Easy to unit-test and to map to UI badges and tooltips.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional
import logging
import re

logger = logging.getLogger("authenticity_validator")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)


# ---------- Lightweight lookup tables (extendable) ----------
REGION_KEYWORDS = {
    "karnataka": ["channapatna", "mysore", "karnataka", "channapatna toys"],
    "rajasthan": ["rajasthan", "jaipur", "kathputli", "kota", "bundi"],
    "west bengal": ["west bengal", "kolkata", "baluchari", "kantha", "bishnupur"],
    "gujarat": ["gujarat", "kutch", "bandhani", "patola"],
    "tamil nadu": ["tamil nadu", "kanchipuram", "madurai", "kora"],
    "odisha": ["odisha", "puri", "ikat", "pipili"],
}

# small helpers
_WORD_RE = re.compile(r"\w+")


# ---------- Dataclasses for clarity ----------
@dataclass
class AuthenticityResult:
    score: int
    confidence: float
    reasons: List[str]
    flags: Dict[str, bool]
    breakdown: Dict[str, float]
    matched_heritage_key: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------- Helper functions ----------
def _normalize_text(s: Optional[str]) -> str:
    if not s:
        return ""
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s


def _token_set_similarity(a: str, b: str) -> float:
    """
    Rough token-set overlap ratio in [0,1] between two normalized strings.
    """
    if not a or not b:
        return 0.0
    ta = set(_WORD_RE.findall(a))
    tb = set(_WORD_RE.findall(b))
    if not ta or not tb:
        return 0.0
    inter = ta.intersection(tb)
    union = ta.union(tb)
    return len(inter) / len(union)


def _fuzzy_ratio(a: str, b: str) -> float:
    """
    SequenceMatcher ratio (0..1). Useful for fuzzy matching small strings.
    """
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _match_region_from_filename(fname: str) -> Optional[str]:
    """
    Try to infer a candidate region name from filename using REGION_KEYWORDS.
    Returns canonical region key (title case) or None.
    """
    n = _normalize_text(Path(fname).stem)
    for region, kws in REGION_KEYWORDS.items():
        for kw in kws:
            if kw in n:
                return region.title()
    return None


def _simple_list_present(lst: Any) -> bool:
    if not lst:
        return False
    if isinstance(lst, list):
        return any(bool(str(x).strip()) for x in lst)
    if isinstance(lst, str):
        return bool(str(lst).strip())
    return False


# ---------- Main scoring function ----------
def score_authenticity(vision: Dict[str, Any], heritage_db: Optional[Dict[str, Any]] = None, verbose: bool = False) -> Dict[str, Any]:
    """
    Compute an explainable authenticity score from 'vision' metadata.

    Args:
      vision: dict produced by vision pipeline (keys: craft_type, craft_name, materials, techniques, region, unique_features, image_path)
      heritage_db: optional mapping of canonical craft names -> metadata for stronger matches
      verbose: if True, includes matched_heritage_key and slightly more logs

    Returns:
      dict suitable for UI consumption (see top of file)
    """
    # canonicalize inputs
    craft_type = str(vision.get("craft_type") or "").strip()
    craft_name = str(vision.get("craft_name") or "").strip()
    region = str(vision.get("region") or "").strip()
    materials = vision.get("materials") or []
    techniques = vision.get("techniques") or []
    uniques = vision.get("unique_features") or []
    image_filename = str(vision.get("image_filename") or vision.get("image_path") or "")

    reasons: List[str] = []
    flags: Dict[str, bool] = {}
    breakdown: Dict[str, float] = {}

    # baseline (kept out of breakdown to avoid double-counting)
    base_score = 40.0

    # 1) Region signal (up to +15)
    region_norm = _normalize_text(region)
    fname_region = _match_region_from_filename(image_filename)
    region_score = 0.0
    if region_norm:
        reasons.append(f"Region provided: {region}")
        region_score += 10.0
        flags["region_provided"] = True
        # filename match bonus
        if fname_region and fname_region.lower() in region_norm:
            reasons.append(f"Filename contains region hint: {fname_region}")
            region_score += 5.0
            flags["filename_region_match"] = True
        else:
            flags["filename_region_match"] = False
    else:
        # if no region provided, but inferrable from filename
        if fname_region:
            reasons.append(f"Region inferred from filename: {fname_region}")
            region_score += 6.0
            flags["inferred_region_from_filename"] = True
        else:
            flags["inferred_region_from_filename"] = False
    breakdown["region"] = region_score

    # 2) Materials check (up to +12)
    mats_ok = _simple_list_present(materials)
    mat_score = 0.0
    if mats_ok:
        mat_score += 8.0
        reasons.append("Material(s) detected in vision metadata.")
        flags["materials_present"] = True
    else:
        reasons.append("No materials detected.")
        flags["materials_present"] = False
    breakdown["materials"] = mat_score

    # 3) Technique check (up to +12)
    tech_ok = _simple_list_present(techniques)
    tech_score = 0.0
    if tech_ok:
        tech_score += 8.0
        reasons.append("Technique hints available in vision metadata.")
        flags["techniques_present"] = True
    else:
        reasons.append("No technique hints detected.")
        flags["techniques_present"] = False
    breakdown["techniques"] = tech_score

    # 4) Unique features / motif (up to +8)
    unique_score = 0.0
    if _simple_list_present(uniques):
        unique_score += 6.0
        reasons.append("Unique motif/features detected.")
        flags["unique_features_present"] = True
    else:
        flags["unique_features_present"] = False
    breakdown["unique_features"] = unique_score

    # 5) Heritage DB match (strong signal: up to +20)
    heritage_score = 0.0
    matched_key: Optional[str] = None
    if heritage_db and isinstance(heritage_db, dict) and (craft_name or craft_type):
        # normalize keys once
        try:
            search_target = _normalize_text(craft_name or craft_type)
            best_key = None
            best_ratio = 0.0
            for key in heritage_db.keys():
                key_norm = _normalize_text(key)
                # mix token-set overlap and fuzzy ratio
                token_sim = _token_set_similarity(search_target, key_norm)
                fuzzy = _fuzzy_ratio(search_target, key_norm)
                score_combo = max(token_sim, fuzzy)
                if score_combo > best_ratio:
                    best_ratio = score_combo
                    best_key = key
            # thresholds: >0.85 likely exact, 0.6+ partial
            if best_key and best_ratio >= 0.60:
                matched_key = best_key
                heritage_score = 20.0 * min(1.0, best_ratio)  # scale up to 20
                reasons.append(f"Heritage DB match: {best_key} (confidence {best_ratio:.2f})")
                flags["heritage_db_match"] = True
            else:
                flags["heritage_db_match"] = False
        except Exception:
            logger.exception("Heritage DB matching failed")
            flags["heritage_db_match"] = False
    else:
        flags["heritage_db_match"] = False
    breakdown["heritage_db"] = heritage_score

    # 6) Filename / craft name heuristics (up to +8)
    fname = _normalize_text(Path(image_filename).stem)
    name_score = 0.0
    if craft_name:
        name_norm = _normalize_text(craft_name)
        token_sim = _token_set_similarity(name_norm, fname)
        fuzzy = _fuzzy_ratio(name_norm, fname)
        combo = max(token_sim, fuzzy)
        if combo > 0.5:
            name_score = 8.0 * combo
            reasons.append("Filename and craft name show similarity.")
            flags["name_filename_similarity"] = True
        else:
            flags["name_filename_similarity"] = False
    else:
        flags["name_filename_similarity"] = False
    breakdown["name_filename"] = name_score

    # 7) Metadata density boosts / penalties
    metadata_score = 0.0
    meta_items = 0
    if mats_ok:
        meta_items += 1
    if tech_ok:
        meta_items += 1
    if _simple_list_present(uniques):
        meta_items += 1
    if region_norm or fname_region:
        meta_items += 1
    # small boost if at least 2 metadata pieces present
    if meta_items >= 2:
        metadata_score = 4.0
        reasons.append("Sufficient metadata density for reliable checking.")
        flags["metadata_density_ok"] = True
    else:
        flags["metadata_density_ok"] = False
    breakdown["metadata_density"] = metadata_score

    # Aggregate points: baseline + breakdown components
    total_points = base_score + sum(breakdown.values())

    # Post adjustments
    # If very little metadata, reduce score (penalty)
    if meta_items == 0 and not (region_norm or fname_region):
        reasons.append("Very little metadata available; result is uncertain.")
        total_points = max(10.0, total_points - 12.0)
        flags["very_little_metadata"] = True
    else:
        flags["very_little_metadata"] = False

    # Clamp 0..100
    total_points = max(0.0, min(100.0, total_points))

    # Confidence estimation: map metadata completeness + match strength to [0.0, 1.0]
    confidence_base = 0.25
    # add bits for metadata density
    confidence = confidence_base + (0.15 * meta_items)  # each meta item adds 0.15 up to 0.6
    # add heritage db signal
    if flags.get("heritage_db_match"):
        confidence += 0.20
    # add filename/craft name signal
    if flags.get("name_filename_similarity"):
        confidence += 0.10
    # clamp
    confidence = float(max(0.0, min(1.0, confidence)))

    # Round and prepare reasons to be succinct
    result_reasons = []
    # compress repeated/long reasons
    for r in reasons:
        if isinstance(r, str) and r not in result_reasons:
            result_reasons.append(r)

    res = AuthenticityResult(
        score=int(round(total_points)),
        confidence=round(confidence, 2),
        reasons=result_reasons,
        flags=flags,
        breakdown={k: round(float(v), 2) for k, v in breakdown.items()},
        matched_heritage_key=matched_key if verbose else None,
    )
    return res.to_dict()


# alias for compatibility
validate_authenticity = score_authenticity


# ---------- CLI/demo ----------
if __name__ == "__main__":
    import json
    sample = {
        "craft_type": "Banarasi saree",
        "craft_name": "Banarasi Silk Saree",
        "region": "Varanasi",
        "materials": ["silk", "zari"],
        "techniques": ["brocade weaving"],
        "unique_features": ["paisley motifs", "gold thread"],
        "image_path": "assets/demo_crafts/varanasi_banarasi_01.jpg",
        "image_filename": "varanasi_banarasi_01.jpg"
    }
    # small fake heritage db sample
    heritage_db = {
        "Banarasi saree": {"region": "Varanasi", "notes": "Traditional brocade weave"}
    }
    out = score_authenticity(sample, heritage_db=heritage_db, verbose=True)
    print(json.dumps(out, indent=2, ensure_ascii=False))
