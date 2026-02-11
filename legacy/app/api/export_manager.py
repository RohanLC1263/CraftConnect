"""
app/api/export_manager.py

Unified Export Manager - Hardened for demo use.

Features:
- export_all: create per-platform JSON/CSV/TXT payloads for UI/inspection (non-destructive)
- export_package: create a ZIP package containing story, platform payloads, media (tts/reel), palette, and manifest
- safe filesystem handling with atomic move for package writes
- defensive normalization and helpful return metadata for UI to present download links
"""
from __future__ import annotations

import os
import json
import csv
import logging
import shutil
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from zipfile import ZipFile, ZIP_DEFLATED

logger = logging.getLogger("export_manager")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

EXPORT_DIR = Path(os.getenv("EXPORT_DIR", "data")) / "exports"
PACKAGE_DIR = EXPORT_DIR / "packages"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
PACKAGE_DIR.mkdir(parents=True, exist_ok=True)


def sanitize_filename(name: str) -> str:
    """Create a filesystem-safe short filename from an identifier."""
    safe = "".join(c if (c.isalnum() or c in ("-", "_", ".")) else "_" for c in str(name))
    return safe[:120]


def _atomic_move(src: Path, dest: Path) -> None:
    """Move a file atomically (best-effort)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        if dest.exists():
            dest.unlink(missing_ok=True)
        shutil.move(str(src), str(dest))
    except Exception:
        # fallback to copy+unlink
        try:
            shutil.copy2(str(src), str(dest))
            src.unlink(missing_ok=True)
        except Exception:
            logger.exception("Atomic move/copy failed for %s -> %s", src, dest)
            raise


class ExportManager:
    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = Path(output_dir) if output_dir else EXPORT_DIR
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            self._ready = True
        except Exception:
            logger.exception("Failed to initialize ExportManager output_dir=%s", self.output_dir)
            self._ready = False

    def is_ready(self) -> bool:
        return bool(self._ready)

    # -------------------------
    # Internal helpers
    # -------------------------
    def _truncate(self, text: Optional[str], max_length: int) -> str:
        if not text:
            return ""
        text = str(text)
        return text if len(text) <= max_length else text[: max_length - 3] + "..."

    def _safe_list(self, val):
        if not val:
            return []
        if isinstance(val, list):
            return val
        if isinstance(val, str):
            return [v.strip() for v in val.split(",") if v.strip()]
        try:
            return list(val)
        except Exception:
            return []

    def _get_title(self, content: Dict[str, Any], analysis: Dict[str, Any]) -> str:
        if content and content.get("title"):
            return content["title"]
        craft_type = analysis.get("craft_type") or analysis.get("craft_name") or "Handcrafted Item"
        region = analysis.get("region") or "Indian"
        return f"Authentic {region} {craft_type}"

    def _get_description(self, content: Dict[str, Any]) -> str:
        if not content:
            return ""
        for f in ("description", "story", "marketing_copy"):
            if content.get(f):
                return content[f]
        return ""

    def _get_materials(self, analysis: Dict[str, Any]) -> List[str]:
        mats = analysis.get("materials") if analysis else None
        mats = self._safe_list(mats)
        return mats if mats else ["Traditional materials"]

    def _get_keywords(self, content: Dict[str, Any], analysis: Dict[str, Any]) -> List[str]:
        keywords = []
        if content:
            if isinstance(content.get("seo_keywords"), list):
                keywords.extend(content["seo_keywords"])
            if isinstance(content.get("keywords"), list):
                keywords.extend(content["keywords"])
            elif isinstance(content.get("keywords"), str):
                keywords.extend([k.strip() for k in content["keywords"].split(",") if k.strip()])
        if analysis:
            if analysis.get("craft_type"):
                keywords.append(str(analysis.get("craft_type")).lower())
            if analysis.get("region"):
                keywords.append(str(analysis.get("region")).lower())
        keywords.extend(["handmade", "heritage", "authentic"])
        cleaned = []
        for k in keywords:
            ks = str(k).strip().lower()
            if ks and ks not in cleaned:
                cleaned.append(ks)
        return cleaned[:13]

    def _get_hashtags(self, content: Dict[str, Any], analysis: Dict[str, Any]) -> List[str]:
        tags = []
        if content and content.get("hashtags"):
            tags.extend([t.lstrip("#") for t in self._safe_list(content.get("hashtags"))])
        # from keywords
        tags.extend(self._get_keywords(content, analysis)[:10])
        tags.extend(["handcrafted", "madeinindia", "artisan", "craft"])
        cleaned = []
        for t in tags:
            ts = str(t).strip().replace(" ", "")
            if ts and ts not in cleaned:
                cleaned.append(ts)
        return cleaned[:30]

    def _dump_json(self, filename_base: str, payload: Dict[str, Any]) -> str:
        path = self.output_dir / f"{filename_base}.json"
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            logger.debug("Wrote JSON: %s", path)
            return str(path)
        except Exception as e:
            logger.exception("Failed to write json %s: %s", path, e)
            raise

    def _dump_csv(self, filename_base: str, row: Dict[str, Any]) -> str:
        path = self.output_dir / f"{filename_base}.csv"
        try:
            flat = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)) for k, v in row.items()}
            fieldnames = sorted(list(flat.keys()))
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerow({k: flat.get(k, "") for k in fieldnames})
            logger.debug("Wrote CSV: %s", path)
            return str(path)
        except Exception as e:
            logger.exception("Failed to write csv %s: %s", path, e)
            raise

    def _dump_text(self, filename_base: str, text: str) -> str:
        path = self.output_dir / f"{filename_base}.txt"
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text or "")
            logger.debug("Wrote text: %s", path)
            return str(path)
        except Exception as e:
            logger.exception("Failed to write text %s: %s", path, e)
            raise

    # -------------------------
    # Per-platform formatters
    # -------------------------
    def format_amazon(self, craft_data: Dict[str, Any]) -> Dict[str, Any]:
        content = craft_data.get("content", {}) or {}
        analysis = craft_data.get("analysis", {}) or {}
        pricing = craft_data.get("market", {}).get("pricing", {}) or {}
        return {
            "title": self._truncate(self._get_title(content, analysis), 50),
            "description": self._truncate(self._get_description(content), 2000),
            "materials": self._get_materials(analysis),
            "keywords": self._get_keywords(content, analysis)[:7],
            "price": pricing.get("recommended_price") or pricing.get("median") or None,
            "currency": pricing.get("currency") or "INR",
            "category": analysis.get("craft_type", "Handmade"),
            "region": analysis.get("region", "India"),
            "authenticity_score": craft_data.get("authenticity", {}).get("score") if isinstance(craft_data.get("authenticity", {}), dict) else None,
            "image_path": craft_data.get("image_path") or analysis.get("image_path"),
        }

    def format_etsy(self, craft_data: Dict[str, Any]) -> Dict[str, Any]:
        content = craft_data.get("content", {}) or {}
        analysis = craft_data.get("analysis", {}) or {}
        pricing = craft_data.get("market", {}).get("pricing", {}) or {}
        return {
            "title": self._truncate(self._get_title(content, analysis), 140),
            "description": self._truncate(self._get_description(content), 1000),
            "materials": ", ".join(self._get_materials(analysis)),
            "tags": self._get_keywords(content, analysis)[:13],
            "price": pricing.get("recommended_price") or pricing.get("median") or None,
            "currency": pricing.get("currency") or "INR",
            "style": (analysis.get("techniques") or ["Handmade"])[0] if analysis.get("techniques") else "Handmade",
            "origin": analysis.get("region", "India"),
            "authenticity_score": craft_data.get("authenticity", {}).get("score") if isinstance(craft_data.get("authenticity", {}), dict) else None,
            "image_path": craft_data.get("image_path") or analysis.get("image_path"),
        }

    def format_instagram(self, craft_data: Dict[str, Any]) -> Dict[str, Any]:
        content = craft_data.get("content", {}) or {}
        analysis = craft_data.get("analysis", {}) or {}
        caption = self._truncate(self._get_description(content), 2200)
        hashtags = self._get_hashtags(content, analysis)
        return {
            "caption": caption,
            "hashtags": hashtags[:30],
            "story": self._truncate(self._get_description(content), 300),
            "image_path": craft_data.get("image_path") or analysis.get("image_path"),
        }

    def format_facebook(self, craft_data: Dict[str, Any]) -> Dict[str, Any]:
        content = craft_data.get("content", {}) or {}
        analysis = craft_data.get("analysis", {}) or {}
        pricing = craft_data.get("market", {}).get("pricing", {}) or {}
        return {
            "title": self._truncate(self._get_title(content, analysis), 80),
            "description": self._truncate(self._get_description(content), 500),
            "price": pricing.get("recommended_price") or pricing.get("median") or None,
            "currency": pricing.get("currency") or "INR",
            "authenticity_score": craft_data.get("authenticity", {}).get("score") if isinstance(craft_data.get("authenticity", {}), dict) else None,
            "image_path": craft_data.get("image_path") or analysis.get("image_path"),
        }

    def format_pinterest(self, craft_data: Dict[str, Any]) -> Dict[str, Any]:
        content = craft_data.get("content", {}) or {}
        analysis = craft_data.get("analysis", {}) or {}
        return {
            "pin_description": self._truncate(self._get_description(content), 500),
            "board_suggestion": f"{analysis.get('region','India')} {analysis.get('craft_type','Handicraft')}",
            "image_path": craft_data.get("image_path") or analysis.get("image_path"),
        }

    # -------------------------
    # Top-level export (non-zipped)
    # -------------------------
    def export_all(self, craft_data: Dict[str, Any], craft_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Export craft_data to JSON/CSV/text for multiple platforms.
        Returns a dict containing metadata, payloads and locations of written files.
        """
        if not isinstance(craft_data, dict):
            raise ValueError("craft_data must be a dict")

        derived_id = craft_id or craft_data.get("craft_id") or craft_data.get("request_id") or f"craft_{int(time.time())}"
        safe_id = sanitize_filename(derived_id)
        timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        base = f"{safe_id}_{timestamp}"

        try:
            analysis = craft_data.get("analysis", {}) or {}
            content = craft_data.get("content", {}) or {}

            payloads = {
                "amazon": self.format_amazon(craft_data),
                "etsy": self.format_etsy(craft_data),
                "instagram": self.format_instagram(craft_data),
                "facebook": self.format_facebook(craft_data),
                "pinterest": self.format_pinterest(craft_data),
            }

            files: Dict[str, str] = {}
            for platform, payload in payloads.items():
                json_path = self._dump_json(f"{base}_{platform}", payload)
                text_field = payload.get("description") or payload.get("caption") or payload.get("pin_description") or ""
                txt_path = self._dump_text(f"{base}_{platform}_text", text_field)
                csv_path = self._dump_csv(f"{base}_{platform}_bulk", payload)
                files[f"{platform}_json"] = json_path
                files[f"{platform}_text"] = txt_path
                files[f"{platform}_csv"] = csv_path

            unified = {"craft": craft_data, "platforms": payloads, "metadata": {"craft_id": derived_id, "generated_at": datetime.utcnow().isoformat() + "Z"}}
            files["unified_json"] = self._dump_json(f"{base}_unified", unified)

            result = {"craft_id": derived_id, "payloads": payloads, "files": files, "metadata": unified["metadata"]}
            logger.info("ExportManager.export_all completed for %s", derived_id)
            return result
        except Exception:
            logger.exception("export_all failed for %s", derived_id)
            return {"error": "export_failed", "craft_id": derived_id}

    # -------------------------
    # Packaging into a ZIP
    # -------------------------
    def export_package(self, craft_data: Dict[str, Any], craft_id: Optional[str] = None, include_media: bool = True) -> Dict[str, Any]:
        """
        Create a ZIP package for a craft.

        Contents (best-effort):
         - story.json (unified craft_data)
         - platforms/*.json (amazon.json, etsy.json, etc.)
         - platforms/*.txt (plain text copy)
         - tts.mp3 (if craft_data['narration_path'] or provided)
         - reel.mp4 (if craft_data['reel'] or provided)
         - palette.json (if craft_data['palette'])
         - manifest.json (metadata about package)

        Returns dict:
         {
           "craft_id": ...,
           "zip_path": "<path to zip>",
           "files_included": [...],
           "metadata": {...}
         }
        """
        if not isinstance(craft_data, dict):
            raise ValueError("craft_data must be a dict")

        derived_id = craft_id or craft_data.get("craft_id") or craft_data.get("request_id") or f"craft_{int(time.time())}"
        safe_id = sanitize_filename(derived_id)
        timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        base = f"{safe_id}_{timestamp}"
        tmp_fd, tmp_zip_path = tempfile.mkstemp(prefix=f"{base}_", suffix=".zip", dir=PACKAGE_DIR)
        os.close(tmp_fd)
        tmp_zip_path = Path(tmp_zip_path)
        files_added: List[str] = []

        try:
            # Prepare standard files
            unified_json = json.dumps(craft_data, ensure_ascii=False, indent=2)
            story_name = f"{safe_id}_story.json"
            # Write story to a temp file to add to zip
            tmp_story = PACKAGE_DIR / f"{safe_id}_story_{timestamp}.json"
            tmp_story.write_text(unified_json, encoding="utf-8")
            # Open zip and write entries
            with ZipFile(tmp_zip_path, "w", ZIP_DEFLATED) as zf:
                zf.write(tmp_story, arcname=f"story/{story_name}")
                files_added.append(f"story/{story_name}")

                # platform JSONs
                platforms = {
                    "amazon": self.format_amazon(craft_data),
                    "etsy": self.format_etsy(craft_data),
                    "instagram": self.format_instagram(craft_data),
                    "facebook": self.format_facebook(craft_data),
                    "pinterest": self.format_pinterest(craft_data),
                }
                for pname, payload in platforms.items():
                    payload_text = json.dumps(payload, ensure_ascii=False, indent=2)
                    arc = f"platforms/{pname}.json"
                    # write a temp file
                    tmp_pf = PACKAGE_DIR / f"{safe_id}_{pname}_{timestamp}.json"
                    tmp_pf.write_text(payload_text, encoding="utf-8")
                    zf.write(tmp_pf, arcname=arc)
                    files_added.append(arc)
                    # also add a short text copy
                    txt = payload.get("description") or payload.get("caption") or payload.get("pin_description") or ""
                    if txt:
                        tmp_pt = PACKAGE_DIR / f"{safe_id}_{pname}_{timestamp}.txt"
                        tmp_pt.write_text(str(txt), encoding="utf-8")
                        zf.write(tmp_pt, arcname=f"platforms/{pname}.txt")
                        files_added.append(f"platforms/{pname}.txt")
                    # cleanup tmp_pf/tmp_pt after close - will be removed below

                # optionally include palette.json
                palette = craft_data.get("palette") or craft_data.get("palette", [])
                if palette:
                    ptext = json.dumps(palette, ensure_ascii=False, indent=2)
                    tmp_pal = PACKAGE_DIR / f"{safe_id}_palette_{timestamp}.json"
                    tmp_pal.write_text(ptext, encoding="utf-8")
                    zf.write(tmp_pal, arcname="assets/palette.json")
                    files_added.append("assets/palette.json")

                # include narration (tts) if present and readable
                if include_media:
                    tts_path = craft_data.get("narration_path") or craft_data.get("tts") or craft_data.get("audio") or craft_data.get("audio_path")
                    if tts_path:
                        tts_p = Path(str(tts_path))
                        if tts_p.exists():
                            try:
                                zf.write(tts_p, arcname=f"media/{tts_p.name}")
                                files_added.append(f"media/{tts_p.name}")
                            except Exception:
                                logger.exception("Failed to add TTS file to zip: %s", tts_p)
                        else:
                            logger.debug("TTS path provided but not found: %s", tts_p)

                    # include reel if present
                    reel_path = craft_data.get("reel") or craft_data.get("reel_path") or craft_data.get("video")
                    if reel_path:
                        r_p = Path(str(reel_path))
                        if r_p.exists():
                            try:
                                zf.write(r_p, arcname=f"media/{r_p.name}")
                                files_added.append(f"media/{r_p.name}")
                            except Exception:
                                logger.exception("Failed to add reel file to zip: %s", r_p)
                        else:
                            logger.debug("Reel path provided but not found: %s", r_p)

                # manifest
                manifest = {
                    "craft_id": derived_id,
                    "generated_at": datetime.utcnow().isoformat() + "Z",
                    "files": files_added,
                    "source": "CraftConnect ExportManager",
                }
                zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

            # cleanup temporary files that were created (tmp_story + platform tmp files + palette file)
            for tmp in PACKAGE_DIR.glob(f"{safe_id}_*_{timestamp}.*"):
                try:
                    tmp.unlink(missing_ok=True)
                except Exception:
                    pass

            # atomic move: place final zip into PACKAGE_DIR with a friendly name
            final_name = f"{base}.zip"
            final_path = PACKAGE_DIR / final_name
            # if tmp_zip_path is already in PACKAGE_DIR, just rename (atomic move)
            _atomic_move(tmp_zip_path, final_path)

            logger.info("Export package created: %s (files=%s)", final_path, len(files_added))
            return {"craft_id": derived_id, "zip_path": str(final_path), "files_included": files_added, "metadata": manifest}
        except Exception as e:
            logger.exception("export_package failed for %s: %s", derived_id, e)
            # cleanup tmp zip if exists
            try:
                tmp_zip_path.unlink(missing_ok=True)
            except Exception:
                pass
            return {"error": str(e), "craft_id": derived_id}


# module-level convenience
_default_export_manager: Optional[ExportManager] = None


def get_default_export_manager() -> ExportManager:
    global _default_export_manager
    if _default_export_manager is None:
        _default_export_manager = ExportManager()
    return _default_export_manager


# -------------------------
# Quick CLI demo
# -------------------------
if __name__ == "__main__":
    import argparse, pprint

    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Create demo export package from sample json (if present)")
    parser.add_argument("--input", type=str, default="data/demo_samples/sample_results.json", help="Input craft JSON")
    args = parser.parse_args()

    if args.demo:
        in_path = Path(args.input)
        if not in_path.exists():
            print("Sample input not found:", in_path)
        else:
            data = json.loads(in_path.read_text(encoding="utf-8"))
            # if the sample file contains a list, pick the first item and wrap into craft_data shape
            if isinstance(data, list):
                sample = data[0]
                craft_data = {
                    "craft_id": sample.get("craft_name") or sample.get("image_filename") or "demo_1",
                    "request_id": sample.get("image_filename") or sample.get("craft_name") or "demo_1",
                    "image_path": str(Path("data/demo_samples") / sample.get("image_filename", "")),
                    "narration_path": os.getenv("VOICE_OUTPUT_DIR", "data/audio_outputs"),
                    "analysis": sample,
                    "content": {"title": sample.get("craft_name"), "story": "Demo story generated from fallback sample."},
                    "authenticity": {"score": 60, "confidence": 0.6},
                }
            elif isinstance(data, dict):
                craft_data = data
            else:
                craft_data = {"craft_id": "demo_1", "content": {}, "analysis": {}}

            mgr = get_default_export_manager()
            res_all = mgr.export_all(craft_data, craft_id=craft_data.get("craft_id") or "demo_123")
            pprint.pprint(res_all)
            pkg = mgr.export_package(craft_data, craft_id=craft_data.get("craft_id") or "demo_123")
            pprint.pprint(pkg)
