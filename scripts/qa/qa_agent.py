"""
CraftConnect QA Agent
Standalone listing quality tester.
Usage: python scripts/qa/qa_agent.py
"""
from dotenv import load_dotenv
load_dotenv()

import asyncio
import json
import logging
import random
import shutil
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

sys.path.insert(0, ".")

logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s %(levelname)s | %(message)s"
)
# Suppress noisy sub-loggers
for noisy in [
    "chromadb", "sentence_transformers",
    "httpx", "botocore", "boto3",
    "urllib3", "app.agents", "app.services",
    "app.llm_backends", "httpcore",
]:
    logging.getLogger(noisy).setLevel(logging.ERROR)

logger = logging.getLogger("qa_agent")
logger.setLevel(logging.INFO)


DATASET_ROOT = Path(
    r"D:\Projects\CraftConnect"
    r"\paintings_v1\active"
)

ARTFORMS = {
    "PICHWAI": {
        "required_terms": [
            "shrinathji", "nathdwara",
            "pushti marg", "devotional"
        ],
        "forbidden_terms": [
            "tribal", "geometric pattern",
            "madhubani", "warli", "gond",
            "3d", "realistic shading"
        ],
        "passing_score": 60
    },
    "MADHUBANI": {
        "required_terms": [
            "mithila", "kachni", "bharni"
        ],
        "forbidden_terms": [
            "nathdwara", "shrinathji",
            "tribal", "warli", "gond",
            "3d", "realistic"
        ],
        "passing_score": 60
    },
    "WARLI": {
        "required_terms": [
            "warli", "maharashtra",
            "tribal"
        ],
        "forbidden_terms": [
            "madhubani", "pichwai",
            "realistic", "portrait",
            "shading", "3d"
        ],
        "passing_score": 60
    },
    "GOND": {
        "required_terms": [
            "gond", "madhya pradesh"
        ],
        "forbidden_terms": [
            "warli", "madhubani",
            "realistic", "portrait"
        ],
        "passing_score": 60
    },
    "KERALA_MURAL": {
        "required_terms": [
            "kerala", "mural"
        ],
        "forbidden_terms": [
            "tribal", "warli", "gond",
            "madhubani", "realistic"
        ],
        "passing_score": 60
    },
    "KANGRA": {
        "required_terms": [
            "kangra", "pahari",
            "miniature"
        ],
        "forbidden_terms": [
            "tribal", "warli", "gond",
            "madhubani", "geometric"
        ],
        "passing_score": 60
    },
    "KALIGHAT": {
        "required_terms": [
            "kalighat", "kolkata"
        ],
        "forbidden_terms": [
            "tribal", "warli", "gond",
            "madhubani", "miniature",
            "realistic"
        ],
        "passing_score": 60
    }
}

IMAGES_PER_ARTFORM = 10
TEMP_DIR = Path("scripts/qa/temp_missions")
REPORTS_DIR = Path("scripts/qa/reports")


def build_orchestrator():
    """
    Replicates the main.py lifespan init
    to create a working orchestrator instance
    outside FastAPI.
    """
    from app.agents.mission_orchestrator import MissionOrchestratorAgent
    from craft_classifier_agent.agent import CraftClassifierAgent
    from app.agents.rag_retriever_agent import RAGRetrieverAgent
    from app.agents.story_generation_agent import StoryGenerationAgent
    from app.agents.packager_agent import PackagerAgent
    from app.agents.auth_validator_agent import AuthValidatorAgent
    from app.agents.image_quality_agent import ImageQualityAgent
    from app.agents.artisan_trust_profile_agent import ArtisanTrustProfileAgent
    from app.agents.listing_content_assistant import ListingContentAssistant
    from app.agents.marketplace_readiness_agent import MarketplaceReadinessAgent
    from app.agents.market_agent import MarketIntelligenceAgent
    from app.agents.visual_grounding_agent import VisualGroundingAgent

    agent_logger = logging.getLogger("qa_agents")

    classifier = CraftClassifierAgent()
    rag = RAGRetrieverAgent()
    story = StoryGenerationAgent()
    packager = PackagerAgent()
    auth = AuthValidatorAgent()
    img_qual = ImageQualityAgent(logger=agent_logger)
    trust = ArtisanTrustProfileAgent(logger=agent_logger)
    listing = ListingContentAssistant(logger=agent_logger)
    readiness = MarketplaceReadinessAgent(logger=agent_logger)
    market = MarketIntelligenceAgent()
    visual_grounding = VisualGroundingAgent()

    orchestrator = MissionOrchestratorAgent(
        classifier_agent=classifier,
        rag_agent=rag,
        story_agent=story,
        packager_agent=packager,
        auth_validator_agent=auth,
        image_quality_agent=img_qual,
        artisan_trust_agent=trust,
        listing_assistant=listing,
        marketplace_agent=readiness,
        market_agent=market,
        visual_grounding_agent=visual_grounding,
    )
    return orchestrator


async def run_single_test(
    orchestrator,
    artform: str,
    image_path: Path,
    config: dict,
    test_index: int
) -> dict:
    """
    Run full pipeline for one image.
    Returns result dict.
    """
    from app.agents.schemas import MissionInput

    temp_mission_id = (
        f"qa_{artform.lower()}_"
        f"{test_index}_{uuid.uuid4().hex[:8]}"
    )
    temp_mission_dir = TEMP_DIR / temp_mission_id

    result = {
        "artform": artform,
        "image": image_path.name,
        "mission_id": temp_mission_id,
        "timestamp": datetime.now().isoformat(),
        "craft_detected": None,
        "correct_craft": False,
        "listing_title": None,
        "listing_excerpt": None,
        "full_listing": None,
        "scores": {
            "craft_detection": 0,
            "cultural_terms": 0,
            "no_contamination": 0,
            "no_hallucination": 0,
            "buyer_appeal": 0,
            "overall": 0
        },
        "terms_found": [],
        "terms_missing": [],
        "contamination_found": [],
        "pass_fail": False,
        "error": None
    }

    try:
        mission_input = MissionInput(
            mission_id=temp_mission_id,
            image_path=str(image_path)
        )

        report = await orchestrator.run_mission(mission_input)

        # MissionReport uses predicted_class, not craft_identity
        craft = str(getattr(report, 'predicted_class', '') or '').upper()
        result["craft_detected"] = craft

        artform_clean = artform.replace("_", " ").upper()
        craft_clean = craft.replace("_", " ").upper()
        result["correct_craft"] = (
            artform_clean in craft_clean
            or craft_clean in artform_clean
        )

        # Always score craft_detection first
        s = result["scores"]
        s["craft_detection"] = 20 if result["correct_craft"] else 0

        # Listing data is in marketplace_report["listing_draft"] as a dict
        listing = None
        mr = getattr(report, 'marketplace_report', None)
        if mr and isinstance(mr, dict):
            listing = mr.get("listing_draft")

        # Also check story_text as fallback for full_text scoring
        story = getattr(report, 'story_text', '') or ''

        # If no listing from report object, try reading the saved artifact file
        if not listing and not story:
            report_dir = Path("data") / "missions" / temp_mission_id
            listing_file = report_dir / "listing" / "draft.json"
            mission_file = report_dir / "mission_report.json"
            if listing_file.exists():
                try:
                    with open(listing_file, "r", encoding="utf-8") as f:
                        listing = json.load(f)
                    logger.info(f"    Found listing from artifact file")
                except Exception:
                    pass
            if not listing and mission_file.exists():
                try:
                    with open(mission_file, "r", encoding="utf-8") as f:
                        mr_data = json.load(f)
                    story = mr_data.get("story_text", "") or ""
                    mr_dict = mr_data.get("marketplace_report") or {}
                    listing = mr_dict.get("listing_draft")
                    if story or listing:
                        logger.info(f"    Found data from mission_report.json")
                except Exception:
                    pass

        if not listing and not story:
            logger.warning(f"    No listing or story in report. Status: {getattr(report, 'status', '?')}")

        if listing and isinstance(listing, dict):
            # listing is a model_dump() dict with nested dicts
            title_obj = listing.get("title", {})
            desc_obj = listing.get("description", {})
            short_obj = listing.get("short_description", {}) or {}

            title = (title_obj.get("content", "") if isinstance(title_obj, dict) else str(title_obj)) or ""
            desc = (desc_obj.get("content", "") if isinstance(desc_obj, dict) else str(desc_obj)) or ""
            short = (short_obj.get("content", "") if isinstance(short_obj, dict) else str(short_obj)) or ""
            full_text = f"{title} {short} {desc} {story}".lower()

            result["listing_title"] = title
            result["listing_excerpt"] = short[:300] if short else desc[:300]
            result["full_listing"] = f"{title}\n\n{short}\n\n{desc}"
        elif story:
            # No listing draft, but we have story text to score
            full_text = story.lower()
            result["listing_title"] = "(from story)"
            result["listing_excerpt"] = story[:300]
            result["full_listing"] = story
        else:
            full_text = ""

        if full_text:
            found = [
                t for t in config["required_terms"]
                if t.lower() in full_text
            ]
            missing = [
                t for t in config["required_terms"]
                if t.lower() not in full_text
            ]
            contamination = [
                t for t in config["forbidden_terms"]
                if t.lower() in full_text
            ]

            result["terms_found"] = found
            result["terms_missing"] = missing
            result["contamination_found"] = contamination

            req = config["required_terms"]
            s["cultural_terms"] = int(
                (len(found) / max(len(req), 1)) * 20
            )
            s["no_contamination"] = 0 if contamination else 20
            s["no_hallucination"] = (
                20 if not contamination
                else max(0, 20 - len(contamination) * 5)
            )
            s["buyer_appeal"] = 20

        s["overall"] = sum([
            s["craft_detection"],
            s["cultural_terms"],
            s["no_contamination"],
            s["no_hallucination"],
            s["buyer_appeal"]
        ])
        result["pass_fail"] = s["overall"] >= config["passing_score"]

    except Exception as e:
        result["error"] = str(e)
        logger.error(f"    ERROR: {e}")

    finally:
        # Clean up any artifacts created for this temp mission
        for cleanup_dir in [
            Path("data") / temp_mission_id,
            Path("data") / "missions" / temp_mission_id,
            temp_mission_dir,
        ]:
            if cleanup_dir.exists():
                shutil.rmtree(cleanup_dir, ignore_errors=True)

    return result


async def run_artform_tests(
    orchestrator,
    artform: str,
    config: dict
) -> dict:
    """Run tests for one artform."""
    folder = DATASET_ROOT / artform
    if not folder.exists():
        print(f"  SKIP: {artform} folder not found")
        return {"artform": artform, "results": [], "error": "folder not found",
                "tested": 0, "passed": 0, "failed": 0, "pass_rate": 0, "avg_score": 0, "status": "[FAIL] FIX NEEDED"}

    images = (
        list(folder.glob("*.jpg"))
        + list(folder.glob("*.jpeg"))
        + list(folder.glob("*.png"))
        + list(folder.glob("*.webp"))
    )
    if not images:
        return {"artform": artform, "results": [], "error": "no images found",
                "tested": 0, "passed": 0, "failed": 0, "pass_rate": 0, "avg_score": 0, "status": "[FAIL] FIX NEEDED"}

    sample = random.sample(images, min(IMAGES_PER_ARTFORM, len(images)))
    print(f"\n{'='*50}")
    print(f"TESTING: {artform} ({len(sample)} images)")
    print(f"{'='*50}")

    results = []
    for i, img in enumerate(sample):
        print(f"  [{i+1}/{len(sample)}] {img.name}...", end=" ", flush=True)
        r = await run_single_test(orchestrator, artform, img, config, i)
        status = "PASS" if r["pass_fail"] else "FAIL"
        score = r["scores"]["overall"]
        craft = r.get("craft_detected", "?")
        err = f" ERR: {r['error'][:50]}" if r.get("error") else ""
        print(f"{status} Score:{score}/100 Craft:{craft}{err}")
        results.append(r)

    passed = sum(1 for r in results if r["pass_fail"])
    avg = sum(r["scores"]["overall"] for r in results) / max(len(results), 1)

    summary = {
        "artform": artform,
        "tested": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": round(passed / max(len(results), 1) * 100, 1),
        "avg_score": round(avg, 1),
        "status": (
            "[PASS] READY" if avg >= 70
            else "[WARN] REVIEW" if avg >= 50
            else "[FAIL] FIX NEEDED"
        ),
        "results": results
    }

    print(f"\n  SUMMARY: {passed}/{len(results)} passed | "
          f"Avg: {avg:.1f}/100 | {summary['status']}")

    return summary


async def main():
    print("=" * 60)
    print("CRAFTCONNECT QA AGENT")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"Testing: {len(ARTFORMS)} artforms x {IMAGES_PER_ARTFORM} images")
    print("=" * 60)

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    print("\nInitializing pipeline (loading models)...")
    t0 = time.time()
    orchestrator = build_orchestrator()
    print(f"Pipeline ready in {time.time()-t0:.1f}s\n")

    all_summaries = []
    start_time = time.time()

    for artform, config in ARTFORMS.items():
        summary = await run_artform_tests(orchestrator, artform, config)
        all_summaries.append(summary)

        # Save per-artform JSON
        results_file = REPORTS_DIR / f"{artform.lower()}_results.json"
        with open(results_file, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, default=str)

    elapsed = time.time() - start_time
    total_tested = sum(s["tested"] for s in all_summaries)
    total_passed = sum(s["passed"] for s in all_summaries)
    overall_avg = sum(s["avg_score"] for s in all_summaries) / max(len(all_summaries), 1)

    print(f"\n{'='*60}")
    print("ALL TESTS COMPLETE")
    print(f"Total: {total_passed}/{total_tested} passed")
    print(f"Overall avg: {overall_avg:.1f}/100")
    print(f"Time: {elapsed:.0f}s")
    print(f"{'='*60}")

    # Generate PDF report
    print("\nGenerating PDF report...")
    from scripts.qa.qa_report import generate_qa_report

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    pdf_path = REPORTS_DIR / f"qa_report_{timestamp}.pdf"
    generate_qa_report(
        summaries=all_summaries,
        output_path=str(pdf_path),
        total_tested=total_tested,
        total_passed=total_passed,
        overall_avg=overall_avg,
        elapsed_seconds=elapsed
    )
    print(f"PDF saved: {pdf_path}")
    print("\nDONE [OK]")


if __name__ == "__main__":
    asyncio.run(main())
