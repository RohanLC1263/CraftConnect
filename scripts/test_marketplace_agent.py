
import sys
import os
import logging
import json
from rich.console import Console
from rich.table import Table
from rich import print as rprint

# Add project root to path
sys.path.append(os.getcwd())

from app.agents.marketplace_readiness_agent import MarketplaceReadinessAgent
from app.schemas.marketplace_readiness import MarketplaceReadinessInput, ImageMetadata

# Setup simple logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ManualTest")
console = Console()

def print_report(scenario_name: str, report):
    """Pretty print the report using Rich."""
    console.print(f"\n[bold blue]=== TEST SCENARIO: {scenario_name} ===[/bold blue]")
    
    # Eligibility & Readiness
    elig_color = "green" if report.eligibility_summary['status'] == 'eligible' else "yellow"
    ready_color = "green" if report.readiness_level == "HIGH" else "red" if report.readiness_level == "LOW" else "yellow"
    
    console.print(f"Eligibility: [{elig_color}]{report.eligibility_summary['status']}[/{elig_color}]")
    console.print(f"Readiness Level: [{ready_color}]{report.readiness_level}[/{ready_color}] ({report.readiness_description})")

    # Positive Signals
    if report.positive_signals:
        console.print("\n[bold green]Positive Signals:[/bold green]")
        for signal in report.positive_signals:
            console.print(f"  {signal}")

    # Checklist Table
    table = Table(title="Readiness Checklist (Hardened)")
    table.add_column("Item", style="cyan")
    table.add_column("Status", style="magenta")
    table.add_column("Impact", style="yellow")
    table.add_column("Rationale", style="white")
    table.add_column("Non-AI", style="red")

    for item in report.checklist:
        status_color = "green" if item.status == "complete" else "red" if item.status == "needs_input" else "yellow"
        is_non_ai = "YES" if item.non_ai_field else ""
        table.add_row(
            item.display_name, 
            f"[{status_color}]{item.status}[/{status_color}]", 
            item.impact_type,
            item.rationale,
            is_non_ai
        )

    console.print(table)
    
    console.print("\n[bold]Next Steps:[/bold]")
    for step in report.suggested_next_steps:
        console.print(f"- {step}")
        
    console.print("\n[dim]Decision Trace (Hidden Artifact):[/dim]")
    console.print(report.decision_trace)

def run_tests():
    agent = MarketplaceReadinessAgent(logger)

    # ---------------------------------------------------------
    # SCENARIO 1: The "Perfect" Listing
    # ---------------------------------------------------------
    input_perfect = MarketplaceReadinessInput(
        craft_identity="Wooden Toy",
        confidence_score=0.95,
        validated_story="This exquisite handmade wooden toy (100% teak wood) is crafted...",
        citations_used=["SRC-001"],
        retrievals=[],
        image_metadata=ImageMetadata(
            count=4,
            resolutions=[(1000, 1000)],
            average_aspect_ratio=1.0,
            has_white_background="yes"
        )
    )
    report_perfect = agent.run(input_perfect)
    print_report("Perfect Listing", report_perfect)

    # ---------------------------------------------------------
    # SCENARIO 2: The "Current Demo" Result (Madhubani)
    # ---------------------------------------------------------
    input_demo_approx = MarketplaceReadinessInput(
        craft_identity="Madhubani",
        confidence_score=0.99,
        validated_story="Madhubani painting using natural dyes on handmade paper...",
        citations_used=["MAD-001"],
        retrievals=[],
        image_metadata=ImageMetadata(
            count=1,
            resolutions=[(800, 600)],
            average_aspect_ratio=1.33,
            has_white_background="unknown"
        )
    )
    report_demo = agent.run(input_demo_approx)
    print_report("Typical Demo Result (Madhubani)", report_demo)

if __name__ == "__main__":
    run_tests()
