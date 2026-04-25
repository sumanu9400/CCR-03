"""
agent/app.py — PREMIUM SAAS COMPLIANCE UI (HARD OVERRIDE)
-----------------------------------------
Forced override of Streamlit UI components using high-priority CSS.
"""

import sys, time, re
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
from agent.compliance_agent import ComplianceAgent

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CCR Intelligence · Neural Engine",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────────────────────
# PREMIUM NEURAL INTERFACE CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&family=Orbitron:wght@400;700&family=Roboto+Mono:wght@400;500&display=swap" rel="stylesheet">

<style>
    /* BASE OVERRIDES */
    .stApp {
        background: #050608 !important;
        color: #E0E0E0 !important;
        font-family: 'Inter', sans-serif !important;
    }

    /* HIDE DEFAULTS */
    header, footer, .stDeployButton, #MainMenu { display: none !important; }
    .block-container { padding-top: 2rem !important; max-width: 1100px !important; }

    /* GLASSMORPHISM CONTAINER */
    .neural-container {
        padding: 2rem;
        animation: fadeIn 1.5s ease-out;
    }

    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    /* HEADER STYLING */
    .system-status {
        display: inline-flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.5rem 1.25rem;
        background: rgba(0, 242, 255, 0.05);
        border: 1px solid rgba(0, 242, 255, 0.2);
        border-radius: 100px;
        margin-bottom: 2rem;
    }
    .status-dot {
        width: 8px;
        height: 8px;
        background: #00f2ff;
        border-radius: 50%;
        box-shadow: 0 0 10px #00f2ff;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0% { transform: scale(1); opacity: 1; }
        50% { transform: scale(1.5); opacity: 0.5; }
        100% { transform: scale(1); opacity: 1; }
    }
    .status-text {
        font-family: 'Roboto Mono', monospace;
        font-size: 0.7rem;
        letter-spacing: 2px;
        color: #00f2ff;
    }

    .main-title {
        font-family: 'Orbitron', sans-serif;
        font-size: 4rem;
        font-weight: 700;
        letter-spacing: 8px;
        background: linear-gradient(180deg, #FFFFFF 0%, #94A3B8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
        filter: drop-shadow(0 0 15px rgba(0, 242, 255, 0.3));
    }
    .subtitle {
        font-size: 0.85rem;
        letter-spacing: 4px;
        color: #94A3B8;
        text-transform: uppercase;
        margin-bottom: 3rem;
    }

    /* STATS GRID */
    .stats-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 1.5rem;
        margin-bottom: 4rem;
    }
    .stat-card {
        background: rgba(15, 18, 24, 0.5);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 1.5rem;
        text-align: center;
        transition: all 0.4s ease;
    }
    .stat-card:hover {
        border-color: rgba(0, 242, 255, 0.4);
        transform: translateY(-5px);
        background: rgba(255, 255, 255, 0.03);
    }
    .stat-value {
        font-family: 'Orbitron', sans-serif;
        font-size: 2rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-bottom: 0.25rem;
    }
    .stat-label {
        font-size: 0.65rem;
        letter-spacing: 2px;
        color: #94A3B8;
        font-weight: 600;
        text-transform: uppercase;
    }

    /* INPUT FIELD */
    .stTextArea textarea {
        background: rgba(10, 11, 14, 0.8) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 12px !important;
        color: white !important;
        padding: 1.5rem !important;
        font-size: 1.1rem !important;
        line-height: 1.6 !important;
        transition: all 0.3s !important;
    }
    .stTextArea textarea:focus {
        border-color: #00f2ff !important;
        box-shadow: 0 0 20px rgba(0, 242, 255, 0.15) !important;
    }

    /* BUTTON */
    button[kind="primary"] {
        background: linear-gradient(135deg, #00f2ff, #8a2be2) !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.75rem 3rem !important;
        font-family: 'Orbitron', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: 2px !important;
        transition: all 0.3s !important;
        width: 100% !important;
    }
    button[kind="primary"]:hover {
        transform: scale(1.02) !important;
        box-shadow: 0 0 30px rgba(0, 242, 255, 0.4) !important;
    }

    /* RESULTS */
    .result-node {
        background: rgba(15, 18, 24, 0.4);
        border: 1px solid rgba(0, 242, 255, 0.1);
        border-radius: 20px;
        padding: 2.5rem;
        margin-top: 3rem;
        backdrop-filter: blur(20px);
    }
    .result-header {
        font-family: 'Roboto Mono', monospace;
        color: #00f2ff;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 3px;
        margin-bottom: 1.5rem;
        text-transform: uppercase;
    }
    .result-text {
        font-size: 1.15rem;
        line-height: 1.8;
        color: #E2E8F0;
    }

    /* CITATION CARDS */
    .citation-card {
        background: rgba(255, 255, 255, 0.02);
        border-left: 3px solid #8a2be2;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 0 8px 8px 0;
    }
    
    /* CUSTOM CHIPS */
    .chip-container {
        display: flex;
        gap: 1rem;
        justify-content: center;
        margin-top: 2rem;
    }
    .chip {
        padding: 0.5rem 1.25rem;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 100px;
        color: #94A3B8;
        font-size: 0.8rem;
        cursor: pointer;
        transition: all 0.2s;
    }
    .chip:hover {
        background: rgba(255, 255, 255, 0.08);
        color: #FFFFFF;
        border-color: #00f2ff;
    }

</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# UI LAYOUT
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="neural-container">', unsafe_allow_html=True)

# Header
st.markdown("""
<div style="text-align: center;">
    <div class="system-status">
        <span class="status-dot"></span>
        <span class="status-text">NEURAL ENGINE ACTIVE</span>
    </div>
    <h1 class="main-title">CCR INTELLIGENCE</h1>
    <p class="subtitle">California Code of Regulations • RAG v2.1</p>
</div>
""", unsafe_allow_html=True)

# Stats
st.markdown("""
<div class="stats-grid">
    <div class="stat-card">
        <div class="stat-value">65,402</div>
        <div class="stat-label">Indexed Sections</div>
    </div>
    <div class="stat-card" style="border-color: rgba(138, 43, 226, 0.3);">
        <div class="stat-value">Gemini 3</div>
        <div class="stat-label">Model Architecture</div>
    </div>
    <div class="stat-card">
        <div class="stat-value">768-D</div>
        <div class="stat-label">Vector Space</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Logic Initialization
if "query" not in st.session_state: st.session_state.query = ""
if "result" not in st.session_state: st.session_state.result = None

@st.cache_resource(show_spinner=False)
def get_agent():
    return ComplianceAgent(top_k=8)

# Input Area
col_in, col_btn = st.columns([4, 1])

with col_in:
    user_query = st.text_area(
        "Search Query",
        placeholder="Initialize query parameter (e.g., 'What are the food safety requirements for Title 17?')",
        label_visibility="collapsed",
        height=100,
        key="main_input"
    )

with col_btn:
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    execute = st.button("EXECUTE ANALYSIS", type="primary")

# Suggestion Chips
st.markdown("""
<div class="chip-container">
    <div class="chip">🔥 Heat Illness (Title 8)</div>
    <div class="chip">🏥 First Aid Protocols</div>
    <div class="chip">🏢 ADA Compliance</div>
</div>
""", unsafe_allow_html=True)

# Analysis Logic
if execute and user_query.strip():
    with st.status("🧠 ACCESSING NEURAL NODES...", expanded=False) as status:
        try:
            agent = get_agent()
            start_time = time.time()
            res = agent.answer(user_query)
            elapsed = time.time() - start_time
            
            st.session_state.result = res
            st.session_state.query = user_query
            status.update(label=f"✅ ANALYSIS COMPLETE ({elapsed:.2f}s)", state="complete")
        except Exception as e:
            status.update(label="❌ SEQUENCE INTERRUPTED", state="error")
            st.error(f"ENGINE ERROR: {str(e)}")

# Display Results
if st.session_state.result:
    res = st.session_state.result
    
    st.markdown(f"""
    <div class="result-node">
        <div class="result-header">Intelligence Extraction Report</div>
        <div class="result-text">{res['answer'].replace('\\n', '<br>')}</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown('<div style="color:#00f2ff; font-family:Roboto Mono; font-size:0.7rem; letter-spacing:2px; font-weight:700; margin-bottom:1.5rem;">VERIFIED SOURCE CITATIONS</div>', unsafe_allow_html=True)
    
    for i, src in enumerate(res.get("sources", [])):
        with st.expander(f"📍 CITATION: {src['citation']} — {src['title'][:60]}...", expanded=(i==0)):
            st.markdown(f"""
            <div style="font-family: 'Roboto Mono', monospace; font-size: 0.8rem; color: #94A3B8; margin-bottom: 1rem;">
                RELEVANCE SCORE: <span style="color: #00f2ff;">{src['score']:.4f}</span>
            </div>
            <div style="line-height: 1.6; color: #CBD5E1;">
                {src['content'][:1500]}...
            </div>
            <div style="margin-top: 1rem;">
                <a href="{src['source_url']}" target="_blank" style="color: #8a2be2; text-decoration: none; font-size: 0.8rem; font-weight: 600;">VIEW ORIGINAL SOURCE ↗</a>
            </div>
            """, unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)
st.markdown("<div style='margin-bottom: 15rem;'></div>", unsafe_allow_html=True)

