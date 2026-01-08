# app/ui/pages/__init__.py
"""
Page package for CraftConnect UI pages.
This file exposes pages as named imports so that app.ui.main can import them:
    from app.ui.pages import upload_page, results_page, community_page, mentor_page, co_creation_page
If a page isn't implemented yet, we expose a simple stub page that shows a helpful message.
"""

from typing import Any

# Import the upload page (you already implemented it)
try:
    from app.ui.pages import upload_page  # type: ignore
except Exception:
    # fallback to relative import if package layout differs
    try:
        from . import upload_page  # type: ignore
    except Exception:
        upload_page = None  # type: ignore

# Import results page (ensure this exists)
try:
    from app.ui.pages import results_page  # type: ignore
except Exception:
    try:
        from . import results_page  # type: ignore
    except Exception:
        results_page = None  # type: ignore

# Provide lightweight stubs for pages you may not have yet
def _make_stub(name: str):
    def page():
        import streamlit as st
        st.header(f"{name} (Not implemented)")
        st.info(f"The {name} page is not implemented yet. Please add app/ui/pages/{name.lower().replace(' ', '_')}.py")
    return page

# If any page import failed, create a stub so main.py doesn't crash
if upload_page is None:
    class _UP:
        def page(self):  # type: ignore
            import streamlit as st
            st.header("Upload & Analyze (stub)")
            st.write("Upload page is not available.")
    upload_page = _UP()  # type: ignore

if results_page is None:
    class _RP:
        def page(self):  # type: ignore
            import streamlit as st
            st.header("Results (stub)")
            st.write("Results page is not available.")
    results_page = _RP()  # type: ignore

# Expose names expected by app.ui.main
__all__ = ["upload_page", "results_page", "community_page", "mentor_page", "co_creation_page"]

# Provide basic stubs for other pages to avoid import errors in main.py
try:
    from app.ui.pages import community_page  # type: ignore
except Exception:
    class _CP:
        def page(self):
            import streamlit as st
            st.header("Community (stub)")
            st.write("Community page not implemented.")
    community_page = _CP()  # type: ignore

try:
    from app.ui.pages import mentor_page  # type: ignore
except Exception:
    class _MP:
        def page(self):
            import streamlit as st
            st.header("Mentor (stub)")
            st.write("Mentor page not implemented.")
    mentor_page = _MP()  # type: ignore

try:
    from app.ui.pages import co_creation_page  # type: ignore
except Exception:
    class _CP2:
        def page(self):
            import streamlit as st
            st.header("Co-Creation Studio (stub)")
            st.write("Co-Creation Studio page not implemented.")
    co_creation_page = _CP2()  # type: ignore
