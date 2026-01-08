import sys
import os
import logging
from rich.console import Console
from rich.table import Table

# Add project root to path
sys.path.append(os.getcwd())

from app.agents.artisan_trust_profile_agent import ArtisanTrustProfileAgent, ArtisanTrustProfile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TestTrustProfile")
console = Console()

def print_profile(title, profile: ArtisanTrustProfile):
    console.print(f"\n[bold blue]=== {title} ===[/bold blue]")
    
    # Trust Level
    color = "green" if profile.trust_level == "STRONG" else "yellow" if profile.trust_level == "MEDIUM" else "red"
    console.print(f"Trust Level: [{color}]{profile.trust_level}[/{color}] - {profile.trust_description}")
    
    # Badges
    console.print(f"\n[bold]Badges:[/bold]")
    for b in profile.trust_badges:
        console.print(f" • {b.label} ({b.confidence_type})")
        
    # Flags
    if profile.marketplace_flags:
        console.print(f"\n[bold red]Advisory Flags:[/bold red]")
        for f in profile.marketplace_flags:
            console.print(f" • [{f.marketplace}] {f.message}")

    # Signals
    if profile.positive_signals:
        console.print(f"\n[bold green]Positive Signals:[/bold green]")
        for s in profile.positive_signals:
            console.print(f" {s}")
            
    # Trace
    console.print("\n[dim]Decision Trace:[/dim]")
    console.print(profile.decision_trace)

def run_tests():
    agent = ArtisanTrustProfileAgent(logger)

    # ---------------------------------------------------------
    # SCENARIO 1: Full Input (Strong)
    # ---------------------------------------------------------
    inputs_1 = {
        "artisan_name": "Devi",
        "region": "Mithila",
        "years_of_practice": "15",
        "gi_authorized_user": True
    }
    profile_1 = agent.analyze("Madhubani", inputs_1)
    print_profile("Scenario 1: Full Input (Strong)", profile_1)
    
    assert profile_1.trust_level == "STRONG"
    assert "Well-described" in profile_1.trust_description
    assert any(b.id == "GI_LINKED_CRAFT" for b in profile_1.trust_badges)
    assert any(b.id == "LONG_PRACTICE_DECLARED" for b in profile_1.trust_badges)
    assert not profile_1.marketplace_flags # Should be no flags as GI authorized = True

    # ---------------------------------------------------------
    # SCENARIO 2: Minimal Input (Medium + Warning)
    # ---------------------------------------------------------
    inputs_2 = {}
    profile_2 = agent.analyze("Madhubani", inputs_2)
    print_profile("Scenario 2: Minimal Input (Medium)", profile_2)
    
    assert profile_2.trust_level == "MEDIUM"
    assert "artisan details recommended" in profile_2.trust_description
    # Should have GI Flag because Madhubani is GI but auth not provided
    flag = next((f for f in profile_2.marketplace_flags if f.marketplace == "amazon"), None)
    assert flag is not None
    assert "GI protected" in flag.message

    # ---------------------------------------------------------
    # SCENARIO 3: Safety Check (Disallowed Terms)
    # ---------------------------------------------------------
    inputs_3 = {
        "artisan_name": "Guaranteed Verified Artist", # "Verified" is banned
    }
    # This just logs a warning, but we check the output doesn't crash
    profile_3 = agent.analyze("UnknownCraft", inputs_3)
    print_profile("Scenario 3: Safety Check", profile_3)
    assert profile_3.trust_level == "LOW"

    console.print("\n[bold green]✔ All Assertions Passed![/bold green]")

if __name__ == "__main__":
    run_tests()
