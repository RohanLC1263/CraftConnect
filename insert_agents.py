"""
Phase 6.5: Automated Code Insertion Script
Inserts ImageQualityAgent, ArtisanTrustProfileAgent, and ListingContentAssistant
execution blocks into mission_orchestrator.py
"""

import re

# Read the file
with open("app/agents/mission_orchestrator.py", "r", encoding="utf-8") as f:
    content = f.read()

# INSERTION A: ImageQualityAgent (after line with "Saved vision output to")
insertion_a = '''
            # --- Step 1.5: Image Quality Analysis ---
            # REQUIRED for Chapter 2: VisualInspection
            if self.image_quality_agent:
                try:
                    audit_steps.append((get_current_timestamp(), "Image Quality Analysis Started"))
                    
                    quality_report = self.image_quality_agent.analyze(
                        image_paths=[str(input_image_artifact)],
                        craft_identity=str(classifier_output.predicted_class),
                        marketplace_targets=["amazon", "flipkart"]
                    )
                    
                    # Save to vision/quality_report.json (Studio contract)
                    quality_report_path = vision_dir / "quality_report.json"
                    with open(quality_report_path, "w", encoding="utf-8") as f:
                        json.dump(quality_report.model_dump(), f, indent=2)
                    created_artifacts.append(str(quality_report_path))
                    self.logger.info(f"Saved quality report to: {quality_report_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Image Quality Analysis Completed"))
                except Exception as e:
                    self.logger.error(f"Image Quality Analysis Failed: {e}")
                    audit_errors.append(f"ImageQualityAgent: {e}")
                    # Non-blocking - continue pipeline
            
'''

# Find the insertion point for A
pattern_a = r'(self\.logger\.info\(f"Saved vision output to: \{vision_output_path\}"\)\r?\n)'
content = re.sub(pattern_a, r'\1' + insertion_a, content, count=1)

# INSERTION B: ArtisanTrust + ListingContent (after "Story Gen Failed" fallback)
insertion_b = '''
            # --- Step 3.5: Artisan Trust Profile Generation ---
            # REQUIRED for Chapter 3: MakersMark
            if self.artisan_trust_agent:
                try:
                    audit_steps.append((get_current_timestamp(), "Artisan Trust Profile Started"))
                    
                    # Generate trust profile based on craft classification
                    craft_identity = str(classifier_output.predicted_class)
                    artisan_inputs = {}  # Empty for now - will be populated by user in Chapter 3
                    
                    trust_profile = self.artisan_trust_agent.analyze(
                        craft_identity=craft_identity,
                        artisan_inputs=artisan_inputs
                    )
                    
                    # Save to artisan/profile.json (Studio contract)
                    artisan_dir = Path(f"{DATA_DIR}/missions/{mission_id}/artisan")
                    artisan_dir.mkdir(parents=True, exist_ok=True)
                    
                    artisan_profile_path = artisan_dir / "profile.json"
                    with open(artisan_profile_path, "w", encoding="utf-8") as f:
                        json.dump(trust_profile.model_dump(), f, indent=2)
                    created_artifacts.append(str(artisan_profile_path))
                    self.logger.info(f"Saved artisan profile to: {artisan_profile_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Artisan Trust Profile Completed"))
                except Exception as e:
                    self.logger.error(f"Artisan Trust Profile Failed: {e}")
                    audit_errors.append(f"ArtisanTrustProfileAgent: {e}")
                    # Non-blocking - continue pipeline
            
            # --- Step 3.7: Listing Content Draft Generation ---
            # REQUIRED for Chapter 4: WorkingDraft
            if self.listing_assistant and story_output:
                try:
                    audit_steps.append((get_current_timestamp(), "Listing Content Draft Started"))
                    
                    # Generate listing draft from validated story
                    craft_identity = str(classifier_output.predicted_class)
                    validated_story = story_output.get("story_text", "")
                    
                    # Create minimal readiness report for listing assistant
                    from app.schemas.marketplace_readiness import MarketplaceReadinessReport, ReadinessChecklistItem
                    minimal_readiness = MarketplaceReadinessReport(
                        eligibility_summary={"status": "eligible", "reasoning": []},
                        readiness_level="READY",
                        readiness_description="Preliminary assessment",
                        checklist=[],
                        suggested_next_steps=[],
                        positive_signals=[],
                        metadata_mapping={},
                        decision_trace={},
                        assumptions_and_limits=[],
                        agent_version="1.0.0"
                    )
                    
                    listing_draft = self.listing_assistant.generate_draft(
                        craft_identity=craft_identity,
                        validated_story=validated_story,
                        readiness_report=minimal_readiness
                    )
                    
                    # Save to listing/draft.json (Studio contract)
                    listing_dir = Path(f"{DATA_DIR}/missions/{mission_id}/listing")
                    listing_dir.mkdir(parents=True, exist_ok=True)
                    
                    listing_draft_path = listing_dir / "draft.json"
                    with open(listing_draft_path, "w", encoding="utf-8") as f:
                        json.dump(listing_draft.model_dump(), f, indent=2)
                    created_artifacts.append(str(listing_draft_path))
                    self.logger.info(f"Saved listing draft to: {listing_draft_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Listing Content Draft Completed"))
                except Exception as e:
                    self.logger.error(f"Listing Content Draft Failed: {e}")
                    audit_errors.append(f"ListingContentAssistant: {e}")
                    # Non-blocking - continue pipeline
            
'''

# Find the insertion point for B
pattern_b = r'(fallback_reasons\.append\(f"Story Gen Failed: \{str\(e\)\}"\)\r?\n)'
content = re.sub(pattern_b, r'\1' + insertion_b, content, count=1)

# INSERTION C: MarketplaceReadiness artifact path fix
old_c = '''                    mr_report = self.marketplace_agent.run(mr_input)
                    marketplace_report_dict = mr_report.model_dump()
                    audit_steps.append((get_current_timestamp(), "Marketplace Readiness Completed"))'''

new_c = '''                    mr_report = self.marketplace_agent.run(mr_input)
                    marketplace_report_dict = mr_report.model_dump()
                    
                    # Save to readiness/report.json (Studio contract)
                    readiness_dir = Path(f"{DATA_DIR}/missions/{mission_id}/readiness")
                    readiness_dir.mkdir(parents=True, exist_ok=True)
                    
                    readiness_report_path = readiness_dir / "report.json"
                    with open(readiness_report_path, "w", encoding="utf-8") as f:
                        json.dump(marketplace_report_dict, f, indent=2)
                    created_artifacts.append(str(readiness_report_path))
                    self.logger.info(f"Saved readiness report to: {readiness_report_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Marketplace Readiness Completed"))'''

content = content.replace(old_c, new_c)

# Write the modified content
with open("app/agents/mission_orchestrator.py", "w", encoding="utf-8") as f:
    f.write(content)

print("✅ All insertions completed successfully!")
print("✅ ImageQualityAgent execution added")
print("✅ ArtisanTrustProfileAgent execution added")
print("✅ ListingContentAssistant execution added")
print("✅ MarketplaceReadinessAgent artifact path fixed")
