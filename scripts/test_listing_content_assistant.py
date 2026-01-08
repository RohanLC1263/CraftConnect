import sys
import os
import logging
from rich.console import Console
from rich.table import Table

# Add project root to path
sys.path.append(os.getcwd())

from app.agents.listing_content_assistant import ListingContentAssistant
from app.schemas.marketplace_readiness import MarketplaceReadinessReport, MarketplaceReadinessInput, ImageMetadata

# Setup simple logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ManualTest")
console = Console()

def print_result(scenario_name: str, draft):
    console.print(f"\n[bold blue]=== TEST SCENARIO: {scenario_name} ===[/bold blue]")
    
    # 1. Verify Non-AI Fields (Crucial)
    table = Table(title="Non-AI Field Compliance Check")
    table.add_column("Field", style="cyan")
    table.add_column("Content", style="white")
    table.add_column("Source", style="yellow")
    table.add_column("Is Non-AI?", style="magenta")
    
    fields_to_check = [
        ("materials", draft.materials),
        ("care_instructions", draft.care_instructions)
    ]
    
    for name, field in fields_to_check:
        content_safe = "SAFE (None)" if field.content is None else f"UNSAFE ({field.content})"
        color = "green" if field.content is None and field.non_ai_field else "red"
        table.add_row(name, f"[{color}]{content_safe}[/{color}]", field.source, str(field.non_ai_field))
        
    console.print(table)
    
    # 2. Verify Generated Content
    console.print("\n[bold]Generated Title:[/bold]")
    console.print(draft.title.content)
    
    console.print("\n[bold]Marketplace Hints:[/bold]")
    console.print(draft.marketplace_hints)

    # 3. Verify Decision Trace
    console.print("\n[dim]Decision Trace:[/dim]")
    console.print(draft.decision_trace)

def run_tests():
    agent = ListingContentAssistant(logger)

    # Mock Readiness Report (Minimal needed for input)
    # The agent mostly uses craft_identity and verified_story
    mock_report = MarketplaceReadinessReport(
        eligibility_summary={"status": "eligible", "reasoning": []},
        readiness_level="HIGH",
        readiness_description="Ready to Draft",
        checklist=[],
        suggested_next_steps=[],
        metadata_mapping={"keywords": ["art"]},
        assumptions_and_limits=[]
    )

    # ---------------------------------------------------------
    # SCENARIO 1: Full Data
    # ---------------------------------------------------------
    draft_1 = agent.generate_draft(
        craft_identity="Madhubani",
        validated_story="Madhubani painting is a traditional art form from Mithila. It uses natural pigments.",
        readiness_report=mock_report
    )
    print_result("Full Data", draft_1)
    
    # Assertions
    assert draft_1.materials.content is None, "Materials MUST be None"
    assert draft_1.materials.non_ai_field is True, "Materials MUST be non_ai_field"
    assert draft_1.care_instructions.content is None, "Care Instructions MUST be None"

    console.print("\n[bold green]✔ All Safety Assertions Passed![/bold green]")

if __name__ == "__main__":
    run_tests()
