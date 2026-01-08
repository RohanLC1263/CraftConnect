# app/ui/pages/community_page.py
import streamlit as st
from app.ui.components.header import render_header
import requests
import os
import bleach

API_BASE = os.getenv("COMMUNITY_API_URL", "http://localhost:8000")
DEMO_KEY = os.getenv("DEMO_API_KEY", "craft_demo_key_2025")

def _get_headers():
    # Prefer Demo Key for local/demo mode; otherwise use token
    token = st.session_state.get("mock_token")
    if token:
        return {"Authorization": token}
    # Fallback to demo key
    return {"X-API-Key": DEMO_KEY, "X-Demo-User-ID": st.session_state.get("username", "guest_artisan")}


def page():
    render_header()
    st.title("Artisan Community")
    st.write("Share updates, comment, and connect with other artisans (demo).")

    st.subheader("Create a Post")
    artisan_id = st.text_input("Your artisan id", value=st.session_state.get("username") or "")
    content = st.text_area("Content", value="", help="Share news or a short story (max 500 chars).")

    if st.button("Post"):
        # client-side sanitize
        sanitized = bleach.clean(content, tags=[], attributes={}, strip=True)
        if len(sanitized) == 0:
            st.error("Content is empty after sanitization.")
        else:
            try:
                headers = _get_headers()
                payload = {"artisan_id": artisan_id, "content": sanitized}
                resp = requests.post(f"{API_BASE}/posts", json=payload, headers=headers, timeout=6)
                if resp.status_code in (200,201):
                    st.success("Posted to community.")
                else:
                    st.error(f"Failed to post: {resp.status_code} {resp.text}")
            except Exception as e:
                st.error(f"Error posting: {e}")

    st.subheader("Feed")
    try:
        resp = requests.get(f"{API_BASE}/feed", timeout=6)
        if resp.status_code == 200:
            posts = resp.json()
            for p in posts:
                st.markdown(f"**{p.get('artisan_id')}** — {p.get('timestamp')}")
                st.write(bleach.clean(p.get("content", ""), tags=[], attributes={}, strip=True))
                if p.get("images"):
                    for img in p.get("images"):
                        st.image(img, width=240)
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Flag", key=f"flag_{p.get('post_id')}"):
                        try:
                            headers = _get_headers()
                            resp2 = requests.post(f"{API_BASE}/posts/{p.get('post_id')}/flag", headers=headers, timeout=4)
                            if resp2.status_code == 200:
                                st.success("Flagged for review.")
                            else:
                                st.error("Flag failed.")
                        except Exception as e:
                            st.error(f"Flag error: {e}")
                with col2:
                    st.write(f"Likes: {p.get('likes',0)}  Flags: {p.get('flags',0)}")
        else:
            st.error("Could not load feed.")
    except Exception as e:
        st.error(f"Community API unreachable: {e}")
