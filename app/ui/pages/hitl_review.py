"""
HITL Review Page - Human-in-the-Loop Review Interface

Allows human reviewers to:
- Review mission outputs claim-by-claim
- Edit and approve content
- Listen to TTS audio
- Preview platform exports
- Sign off on final artifacts
"""

import streamlit as st
import json
from pathlib import Path
from datetime import datetime
import base64

from app.agents.artifact_manager import get_artifact_manager
from app.agents.schemas import MissionStatus, ClaimStatus, get_current_timestamp


def load_mission_for_review():
    """Load missions that require human review"""
    artifact_mgr = get_artifact_manager()
    missions_dir = artifact_mgr.base_dir
    
    review_missions = []
    
    if not missions_dir.exists():
        return []
    
    for mission_dir in missions_dir.iterdir():
        if mission_dir.is_dir():
            audit_trail_path = mission_dir / "mission_audit_trail.json"
            if audit_trail_path.exists():
                with open(audit_trail_path, "r", encoding="utf-8") as f:
                    audit_trail = json.load(f)
                
                if audit_trail.get("status") == MissionStatus.READY_FOR_REVIEW:
                    review_missions.append({
                        "mission_id": audit_trail["mission_id"],
                        "image_id": audit_trail["image_id"],
                        "start_time": audit_trail["start_time"],
                        "audit_trail": audit_trail
                    })
    
    # Sort by start time (newest first)
    review_missions.sort(key=lambda x: x["start_time"], reverse=True)
    return review_missions


def load_mission_artifacts(mission_id: str):
    """Load all artifacts for a mission"""
    artifact_mgr = get_artifact_manager()
    mission_dir = artifact_mgr.get_mission_dir(mission_id)
    
    artifacts = {}
    
    # Load story
    story_path = mission_dir / "story" / "heritage_story.md"
    if story_path.exists():
        artifacts["story"] = story_path.read_text(encoding="utf-8")
    
    # Load story claims
    claims_path = mission_dir / "story" / "story_claims.json"
    if claims_path.exists():
        with open(claims_path, "r", encoding="utf-8") as f:
            artifacts["claims"] = json.load(f)
    
    # Load authenticity report
    auth_path = mission_dir / "auth" / "authenticity_report.json"
    if auth_path.exists():
        with open(auth_path, "r", encoding="utf-8") as f:
            artifacts["auth_report"] = json.load(f)
    
    # Load RAG retrieval
    rag_path = mission_dir / "rag" / "rag_retrieval.json"
    if rag_path.exists():
        with open(rag_path, "r", encoding="utf-8") as f:
            artifacts["rag_retrieval"] = json.load(f)
    
    # Load export manifest
    manifest_path = mission_dir / "packager" / "export_manifest.json"
    if manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as f:
            artifacts["export_manifest"] = json.load(f)
    
    # Load QA report
    qa_path = mission_dir / "qa" / "qa_report.json"
    if qa_path.exists():
        with open(qa_path, "r", encoding="utf-8") as f:
            artifacts["qa_report"] = json.load(f)
    
    # Load vision output
    vision_path = mission_dir / "vision" / "vision_output.json"
    if vision_path.exists():
        with open(vision_path, "r", encoding="utf-8") as f:
            artifacts["vision_output"] = json.load(f)
    
    # Find audio files
    media_dir = mission_dir / "media"
    if media_dir.exists():
        audio_files = list(media_dir.glob("narration_*.mp3"))
        if audio_files:
            artifacts["audio_path"] = audio_files[0]
    
    # Find images
    ingest_dir = mission_dir / "ingest"
    vision_dir = mission_dir / "vision"
    
    # Try to find web image
    for img_dir in [ingest_dir, vision_dir]:
        if img_dir.exists():
            web_images = list(img_dir.glob("*_web.jpg"))
            if web_images:
                artifacts["image_path"] = web_images[0]
                break
    
    return artifacts


def get_audio_player_html(audio_path: Path) -> str:
    """Generate HTML for audio player"""
    with open(audio_path, "rb") as f:
        audio_bytes = f.read()
    
    audio_base64 = base64.b64encode(audio_bytes).decode()
    
    html = f"""
    <audio controls style="width: 100%;">
        <source src="data:audio/mp3;base64,{audio_base64}" type="audio/mp3">
        Your browser does not support the audio element.
    </audio>
    """
    return html


def render_claim_editor(claim: dict, claim_idx: int, sources: dict):
    """Render claim editor with validation"""
    
    claim_id = claim["claim_id"]
    claim_text = claim["text"]
    source_ids = claim.get("source_ids", [])
    confidence = claim.get("confidence", 0.5)
    
    st.markdown(f"### Claim {claim_idx + 1}: `{claim_id}`")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Editable claim text
        edited_text = st.text_area(
            "Claim Text",
            value=claim_text,
            key=f"claim_text_{claim_id}",
            height=100
        )
    
    with col2:
        st.metric("Confidence", f"{confidence:.0%}")
        
        # Status indicator
        if source_ids:
            st.success(f"✓ {len(source_ids)} sources")
        else:
            st.warning("⚠ No sources")
    
    # Show sources
    if source_ids:
        with st.expander("📚 View Sources"):
            for source_id in source_ids:
                # Find source in RAG retrieval
                source_found = False
                for retrieval in sources.get("retrievals", []):
                    if retrieval["source_id"] == source_id:
                        st.markdown(f"**{source_id}** (similarity: {retrieval['similarity']:.2f})")
                        st.caption(retrieval["text_snippet"])
                        if retrieval.get("url"):
                            st.caption(f"🔗 [{retrieval['url']}]({retrieval['url']})")
                        source_found = True
                        break
                
                if not source_found:
                    st.error(f"⚠️ Source not found: {source_id}")
    
    # Action buttons
    col1, col2, col3 = st.columns(3)
    
    with col1:
        approve = st.checkbox("✓ Approve", key=f"approve_{claim_id}")
    
    with col2:
        needs_edit = st.checkbox("✏️ Needs Edit", key=f"edit_{claim_id}")
    
    with col3:
        reject = st.checkbox("✗ Reject", key=f"reject_{claim_id}")
    
    st.divider()
    
    return {
        "claim_id": claim_id,
        "original_text": claim_text,
        "edited_text": edited_text,
        "approved": approve,
        "needs_edit": needs_edit,
        "rejected": reject,
        "has_changes": edited_text != claim_text
    }


def save_human_edits(mission_id: str, edits: list, reviewer_id: str):
    """Save human edits to mission"""
    artifact_mgr = get_artifact_manager()
    
    edit_patch = {
        "mission_id": mission_id,
        "reviewer_id": reviewer_id,
        "edits": edits,
        "reviewed_at": get_current_timestamp()
    }
    
    # Save edit patch
    artifact_mgr.save_artifact(
        mission_id=mission_id,
        agent_name="hitl",
        artifact_name="human_edits.patch.json",
        data=edit_patch,
        validate=False
    )
    
    return edit_patch


def approve_mission(mission_id: str, reviewer_id: str, notes: str):
    """Approve mission and update audit trail"""
    artifact_mgr = get_artifact_manager()
    
    # Load audit trail
    audit_trail = artifact_mgr.load_artifact(
        mission_id=mission_id,
        agent_name="",
        artifact_name="mission_audit_trail.json"
    )
    
    # Add approval
    approval = {
        "reviewer_id": reviewer_id,
        "approved_at": get_current_timestamp(),
        "notes": notes
    }
    
    audit_trail["human_approvals"].append(approval)
    audit_trail["status"] = MissionStatus.COMPLETED
    
    # Save updated audit trail
    artifact_mgr.save_artifact(
        mission_id=mission_id,
        agent_name="",
        artifact_name="mission_audit_trail.json",
        data=audit_trail,
        validate=True
    )
    
    return True


def main():
    st.set_page_config(
        page_title="HITL Review - CraftConnect",
        page_icon="✅",
        layout="wide"
    )
    
    st.title("🔍 Human-in-the-Loop Review")
    st.caption("Review and approve AI-generated heritage content")
    
    # Load missions requiring review
    review_missions = load_mission_for_review()
    
    if not review_missions:
        st.info("📭 No missions currently require human review.")
        st.markdown("---")
        st.markdown("**Missions enter review when:**")
        st.markdown("- Authenticity score < 95")
        st.markdown("- Conflicting sources detected")
        st.markdown("- QA checks fail critically")
        return
    
    st.success(f"📋 **{len(review_missions)} mission(s) awaiting review**")
    
    # Mission selector
    mission_options = [
        f"{m['mission_id']} - {m['image_id']} ({m['start_time'][:10]})"
        for m in review_missions
    ]
    
    selected_idx = st.selectbox(
        "Select Mission to Review",
        range(len(mission_options)),
        format_func=lambda i: mission_options[i]
    )
    
    selected_mission = review_missions[selected_idx]
    mission_id = selected_mission["mission_id"]
    
    st.markdown("---")
    
    # Load artifacts
    artifacts = load_mission_artifacts(mission_id)
    
    # Tabs for different review sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📝 Story & Claims",
        "🖼️ Visual Preview",
        "📊 Quality Reports",
        "📦 Platform Exports",
        "✅ Final Approval"
    ])
    
    # Tab 1: Story & Claims Review
    with tab1:
        st.header("Heritage Story Review")
        
        # Show authenticity score
        if "auth_report" in artifacts:
            auth_report = artifacts["auth_report"]
            score = auth_report["authenticity_score"]
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Authenticity Score", f"{score}/100")
            with col2:
                requires_review = auth_report.get("requires_human_review", False)
                st.metric("Review Required", "Yes" if requires_review else "No")
            with col3:
                sensitive = auth_report.get("sensitive_cultural_flag", False)
                if sensitive:
                    st.error("⚠️ Sensitive Content")
                else:
                    st.success("✓ No Flags")
        
        st.markdown("---")
        
        # Show full story
        if "story" in artifacts:
            st.subheader("📖 Full Story")
            with st.expander("View Complete Heritage Story", expanded=False):
                st.markdown(artifacts["story"])
        
        st.markdown("---")
        
        # Claim-by-claim review
        if "claims" in artifacts and "rag_retrieval" in artifacts:
            st.subheader("🔍 Claim-by-Claim Validation")
            
            claims = artifacts["claims"]["claims"]
            rag_retrieval = artifacts["rag_retrieval"]
            
            st.info(f"**{len(claims)} claims** to review")
            
            # Store edits in session state
            if "claim_edits" not in st.session_state:
                st.session_state.claim_edits = []
            
            claim_edits = []
            
            for idx, claim in enumerate(claims):
                edit_result = render_claim_editor(claim, idx, rag_retrieval)
                claim_edits.append(edit_result)
            
            st.session_state.claim_edits = claim_edits
            
            # Summary
            approved_count = sum(1 for e in claim_edits if e["approved"])
            rejected_count = sum(1 for e in claim_edits if e["rejected"])
            edited_count = sum(1 for e in claim_edits if e["has_changes"])
            
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Approved", approved_count)
            with col2:
                st.metric("Edited", edited_count)
            with col3:
                st.metric("Rejected", rejected_count)
    
    # Tab 2: Visual Preview
    with tab2:
        st.header("Visual Preview")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            if "image_path" in artifacts:
                st.image(str(artifacts["image_path"]), caption="Craft Image", use_container_width=True)
            else:
                st.warning("Image not found")
        
        with col2:
            if "vision_output" in artifacts:
                vision = artifacts["vision_output"]
                
                st.subheader("Vision Analysis")
                
                if vision.get("predictions"):
                    st.markdown("**Top Predictions:**")
                    for pred in vision["predictions"][:3]:
                        st.markdown(f"- {pred['label']} ({pred['confidence']:.0%})")
                
                if vision.get("materials"):
                    st.markdown("**Materials:**")
                    for mat in vision["materials"][:3]:
                        st.markdown(f"- {mat['material']} ({mat['confidence']:.0%})")
                
                if vision.get("low_confidence"):
                    st.warning("⚠️ Low confidence detection")
        
        # Audio player
        if "audio_path" in artifacts:
            st.markdown("---")
            st.subheader("🎙️ TTS Narration")
            st.markdown(get_audio_player_html(artifacts["audio_path"]), unsafe_allow_html=True)
    
    # Tab 3: Quality Reports
    with tab3:
        st.header("Quality & Authenticity Reports")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if "auth_report" in artifacts:
                st.subheader("🔒 Authenticity Report")
                auth_report = artifacts["auth_report"]
                
                st.json({
                    "score": auth_report["authenticity_score"],
                    "requires_review": auth_report.get("requires_human_review"),
                    "sensitive_flag": auth_report.get("sensitive_cultural_flag"),
                    "formula": auth_report.get("formula_used")
                })
                
                if auth_report.get("claim_results"):
                    st.markdown("**Claim Results:**")
                    for result in auth_report["claim_results"][:5]:
                        status_icon = "✓" if result["status"] == "VERIFIED" else "⚠️"
                        st.markdown(f"{status_icon} {result['claim_id']}: {result['status']}")
        
        with col2:
            if "qa_report" in artifacts:
                st.subheader("✅ QA Report")
                qa_report = artifacts["qa_report"]
                
                overall_status = qa_report.get("overall_status", "UNKNOWN")
                status_color = {
                    "PASS": "success",
                    "WARN": "warning",
                    "FAIL": "error",
                    "HOLD": "error"
                }.get(overall_status, "info")
                
                getattr(st, status_color)(f"Status: {overall_status}")
                
                if qa_report.get("checks"):
                    st.markdown("**QA Checks:**")
                    for check in qa_report["checks"][:10]:
                        icon = "✓" if check["status"] == "PASS" else "⚠️" if check["status"] == "WARN" else "✗"
                        st.markdown(f"{icon} {check['check_name']}: {check['status']}")
                
                if qa_report.get("remediation_steps"):
                    with st.expander("🔧 Remediation Steps"):
                        for step in qa_report["remediation_steps"]:
                            st.markdown(f"- {step}")
    
    # Tab 4: Platform Exports
    with tab4:
        st.header("Platform Export Preview")
        
        if "export_manifest" in artifacts:
            manifest = artifacts["export_manifest"]
            platforms = manifest.get("platforms", {})
            
            platform_tabs = st.tabs(list(platforms.keys()))
            
            for idx, (platform, data) in enumerate(platforms.items()):
                with platform_tabs[idx]:
                    st.subheader(f"{platform.title()} Export")
                    
                    if "title" in data:
                        st.markdown(f"**Title:** {data['title']}")
                    
                    if "description" in data:
                        st.markdown(f"**Description:**")
                        st.text_area("", data['description'], height=150, key=f"desc_{platform}", disabled=True)
                    
                    if "caption" in data:
                        st.markdown(f"**Caption:**")
                        st.text_area("", data['caption'], height=150, key=f"cap_{platform}", disabled=True)
                    
                    if "tags" in data:
                        st.markdown(f"**Tags:** {', '.join(data['tags'])}")
                    
                    if "price" in data:
                        st.markdown(f"**Price:** {data.get('currency', 'INR')} {data['price']}")
        else:
            st.warning("No export manifest found")
    
    # Tab 5: Final Approval
    with tab5:
        st.header("✅ Final Sign-Off")
        
        st.markdown("### Review Summary")
        
        # Show summary
        if "claim_edits" in st.session_state:
            edits = st.session_state.claim_edits
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Claims", len(edits))
            with col2:
                approved = sum(1 for e in edits if e["approved"])
                st.metric("Approved", approved)
            with col3:
                edited = sum(1 for e in edits if e["has_changes"])
                st.metric("Edited", edited)
            with col4:
                rejected = sum(1 for e in edits if e["rejected"])
                st.metric("Rejected", rejected)
        
        st.markdown("---")
        
        # Reviewer info
        reviewer_id = st.text_input("Reviewer ID", value="reviewer_001")
        
        # Approval notes
        notes = st.text_area(
            "Review Notes",
            placeholder="Add any notes about this review...",
            height=100
        )
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Edits Only", type="secondary", use_container_width=True):
                if "claim_edits" in st.session_state:
                    # Filter to only edited claims
                    edited_claims = [
                        e for e in st.session_state.claim_edits
                        if e["has_changes"] or e["approved"] or e["rejected"]
                    ]
                    
                    if edited_claims:
                        save_human_edits(mission_id, edited_claims, reviewer_id)
                        st.success(f"✓ Saved {len(edited_claims)} edits")
                    else:
                        st.warning("No edits to save")
        
        with col2:
            if st.button("✅ Approve & Complete Mission", type="primary", use_container_width=True):
                # Save edits first
                if "claim_edits" in st.session_state:
                    edited_claims = [
                        e for e in st.session_state.claim_edits
                        if e["has_changes"] or e["approved"] or e["rejected"]
                    ]
                    if edited_claims:
                        save_human_edits(mission_id, edited_claims, reviewer_id)
                
                # Approve mission
                approve_mission(mission_id, reviewer_id, notes)
                
                st.success("✅ Mission approved and completed!")
                st.balloons()
                
                # Clear session state
                if "claim_edits" in st.session_state:
                    del st.session_state.claim_edits
                
                st.info("Refresh the page to see updated mission list")


if __name__ == "__main__":
    main()
