# app/ui/components/header.py
import streamlit as st

def render_header():
    st.markdown(
        """
        <style>
        .main-header { display:flex; align-items:center; gap:12px; margin-bottom: 12px; }
        .brand { font-weight:800; font-size:22px; }
        .subtitle { color: #666; font-size:13px; margin-top:-4px; }
        </style>
        <div class="main-header">
            <div style="display:flex;align-items:center;">
                <!-- Replace with your asset or remove the img tag -->
                <img src="https://raw.githubusercontent.com/your-repo/assets/main/logo.png" width="44" style="border-radius:8px;margin-right:8px;"/>
            </div>
            <div>
                <div class="brand">CraftConnect</div>
                <div class="subtitle">AI-powered artisan assistant — upload → analyze → export</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

