
import sys
import os
import shutil
import logging
from PIL import Image
from rich.console import Console
from rich.table import Table

# Add project root to path
sys.path.append(os.getcwd())

from app.agents.image_quality_agent import ImageQualityAgent, ImageQualityReport

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TestImageQuality")
console = Console()

TEST_DIR = "temp_test_images"

def setup_test_images():
    if os.path.exists(TEST_DIR):
        shutil.rmtree(TEST_DIR)
    os.makedirs(TEST_DIR)

    # 1. High Res (Perfect)
    img_perfect = Image.new('RGB', (1200, 1200), color='red')
    img_perfect.save(os.path.join(TEST_DIR, "high_res_1.jpg"))
    
    img_perfect_2 = Image.new('RGB', (1200, 1200), color='blue') # Distinct color -> distinct logic
    img_perfect_2.save(os.path.join(TEST_DIR, "high_res_2.jpg"))
    
    img_perfect_3 = Image.new('RGB', (1200, 1200), color='green')
    img_perfect_3.save(os.path.join(TEST_DIR, "high_res_3.jpg"))

    # 2. Low Res
    img_low = Image.new('RGB', (500, 500), color='yellow')
    img_low.save(os.path.join(TEST_DIR, "low_res.jpg"))

    # 3. Duplicate
    img_perfect.save(os.path.join(TEST_DIR, "dup_1.jpg"))
    img_perfect.save(os.path.join(TEST_DIR, "dup_2.jpg"))

def cleanup():
    if os.path.exists(TEST_DIR):
        shutil.rmtree(TEST_DIR)

def print_report(title, report: ImageQualityReport):
    console.print(f"\n[bold blue]=== {title} ===[/bold blue]")
    color = "green" if report.overall_readiness == "ready" else "red" if report.overall_readiness == "needs_improvement" else "yellow"
    console.print(f"Readiness: [{color}]{report.overall_readiness}[/{color}]")
    console.print(f"Summary: {report.summary}")
    
    # New: Print Recommendations
    if report.image_role_recommendations:
        console.print(f"[bold cyan]Next Steps (Role Recommendations):[/bold cyan]")
        for rec in report.image_role_recommendations:
             console.print(f"  • {rec}")
    
    table = Table(title="Checks")
    table.add_column("Check")
    table.add_column("Status")
    table.add_column("Impact Type")
    table.add_column("Rationale")
    
    for c in report.checks:
        status_color = "green" if c.status == "pass" else "red" if c.status == "needs_attention" else "yellow"
        table.add_row(
            c.display_name, 
            f"[{status_color}]{c.status}[/{status_color}]", 
            c.impact_type,
            c.rationale
        )
    console.print(table)

def run_tests():
    agent = ImageQualityAgent(logger)
    setup_test_images()

    try:
        # Scenario 1: Perfect Upload (3 distinct high-res)
        console.print("\nRunning Scenario 1: Perfect Upload")
        paths_1 = [
            os.path.join(TEST_DIR, "high_res_1.jpg"),
            os.path.join(TEST_DIR, "high_res_2.jpg"),
            os.path.join(TEST_DIR, "high_res_3.jpg")
        ]
        report_1 = agent.analyze(paths_1, "Craft", ["amazon"])
        print_report("Scenario 1", report_1)
        assert report_1.overall_readiness == "ready"
        assert len(report_1.image_role_recommendations) > 0, "Even ready listings should get 'Next Step' ideas like Packaging"

        # Scenario 2: Low Res Failure
        console.print("\nRunning Scenario 2: Low Res Failure")
        paths_2 = [os.path.join(TEST_DIR, "low_res.jpg")]
        report_2 = agent.analyze(paths_2, "Craft", ["amazon"])
        print_report("Scenario 2", report_2)
        assert report_2.overall_readiness == "needs_improvement"
        # Check impact_type logic
        res_check = next(c for c in report_2.checks if c.id == "IMG_RES")
        assert res_check.impact_type == "trust"
        assert "Angle" in report_2.image_role_recommendations[0] or "Detail" in report_2.image_role_recommendations[0] 

        # Scenario 3: Diversity Advisory (Duplicates)
        console.print("\nRunning Scenario 3: Diversity Check")
        paths_3 = [
            os.path.join(TEST_DIR, "dup_1.jpg"),
            os.path.join(TEST_DIR, "dup_2.jpg") 
        ]
        report_3 = agent.analyze(paths_3, "Craft", ["amazon"]) 
        print_report("Scenario 3", report_3)
        
        div_check = next(c for c in report_3.checks if c.id == "IMG_DIV")
        assert div_check.impact_type == "conversion"
        assert any("Angled" in r for r in report_3.image_role_recommendations), "Should recommend Angled view if duplicates found"

    finally:
        cleanup()

if __name__ == "__main__":
    run_tests()
