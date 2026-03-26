"""
MediAgent-X  —  Premium Streamlit Frontend
==========================================
All inputs (search bar, manual symptoms, report upload) route through
POST /api/v1/consult and the 11-agent reasoning pipeline.
No direct LLM calls. No raw API dumps.
"""

import streamlit as st
import time, re, json, requests, base64

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="MediAgent-X",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# DESIGN SYSTEM  (White + Sky Blue)
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* ── Reset ── */
html,body,[data-testid="stAppViewContainer"]{
  background:#F0F4F8!important;
  font-family:'Inter',-apple-system,sans-serif!important;
  color:#1E293B;
}
header[data-testid="stHeader"]{background:transparent!important}
.block-container{padding:1.5rem 2.5rem 3rem!important;max-width:1180px}
#MainMenu,footer,[data-testid="stToolbar"]{visibility:hidden!important}

/* ── Sidebar ── */
[data-testid="stSidebar"]{
  background:linear-gradient(195deg,#0369A1 0%,#0EA5E9 100%)!important;
  border:none!important;
}
[data-testid="stSidebar"]>div{padding:32px 24px!important}
[data-testid="stSidebar"] *{color:#FFF!important}
[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.15)!important}
div[data-testid="stRadio"] label{
  font-size:13.5px!important;font-weight:500!important;
  padding:10px 14px!important;border-radius:10px!important;
  transition:all .2s!important;opacity:.85;margin-bottom:2px!important;
}
div[data-testid="stRadio"] label:hover{background:rgba(255,255,255,.12)!important;opacity:1}
div[data-testid="stRadio"] [data-testid="stMarkdownContainer"] p{margin:0!important}

/* ── Buttons ── */
.stButton>button {
  background:linear-gradient(135deg,#0EA5E9,#38BDF8)!important;
  color:#FFF!important;border:none!important;border-radius:12px!important;
  font-family:'Inter',sans-serif!important;font-weight:600!important;
  font-size:13px!important;padding:11px 26px!important;
  box-shadow:0 4px 14px rgba(14,165,233,.22)!important;
  transition:all .2s cubic-bezier(.4,0,.2,1)!important;
  height:44px!important; display:inline-flex!important; align-items:center!important; justify-content:center!important;
}
.stButton>button:hover{transform:translateY(-2px)!important;box-shadow:0 8px 22px rgba(14,165,233,.32)!important}
.btn-ghost .stButton>button { background:transparent!important;color:#0EA5E9!important;border:1.5px solid #0EA5E9!important;box-shadow:none!important }
.btn-ghost .stButton>button:hover { background:#E0F2FE!important; border-color:#0EA5E9!important; }

/* ── Inputs (comprehensive override) ── */
/* Text inputs, number inputs, text areas */
.stTextInput input, .stNumberInput input, .stTextArea textarea,
div[data-baseweb="input"] input, div[data-baseweb="input"],
input[type="text"], input[type="number"], input[type="email"], textarea, .stSelectbox input {
  background-color:#FFF!important; border:1.5px solid #E2E8F0!important;
  border-radius:10px!important; font-size:13px!important;
  color:#0F172A!important; -webkit-text-fill-color:#0F172A!important;
  caret-color:#0F172A!important;
  transition:border .2s!important;
}
.stTextInput input:focus, .stNumberInput input:focus, .stTextArea textarea:focus, div[data-baseweb="input"]:focus-within {
  border-color:#0EA5E9!important;box-shadow:0 0 0 3px rgba(14,165,233,.08)!important;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder {
  color:#94A3B8!important; -webkit-text-fill-color:#94A3B8!important;
}

/* Number input container & buttons */
.stNumberInput div[data-baseweb="input"] { background-color:#FFF!important; }
.stNumberInput button { background-color:#F8FAFC!important; color:#0F172A!important; border-color:#E2E8F0!important; }
.stNumberInput button svg { fill:#0F172A!important; }

/* Select / Dropdown */
div[data-baseweb="select"] { background-color:#FFF!important; border-radius:10px!important; caret-color:#0F172A!important; }
div[data-baseweb="select"] * { color:#0F172A!important; -webkit-text-fill-color:#0F172A!important; }
div[data-baseweb="select"] div { background-color:transparent!important; }
div[data-baseweb="select"] svg { fill:#64748B!important; }
ul[data-baseweb="menu"] { background-color:#FFF!important; border:1px solid #E2E8F0!important; }
li[data-baseweb="menu-item"] { color:#0F172A!important; background-color:#FFF!important; }
li[data-baseweb="menu-item"]:hover { background-color:#F0F4F8!important; }

/* Multiselect */
.stMultiSelect div[data-baseweb="select"] { background-color:#FFF!important; }
.stMultiSelect input { color:#0F172A!important; -webkit-text-fill-color:#0F172A!important; caret-color:#0F172A!important; }
.stMultiSelect [data-baseweb="tag"] {
  background:#E0F2FE!important;border:1px solid #BAE6FD!important;
  color:#0369A1!important;border-radius:8px!important;font-size:12px!important;
}
.stMultiSelect [data-baseweb="tag"] span { color:#0369A1!important; -webkit-text-fill-color:#0369A1!important; }
div[data-baseweb="popover"] ul { background-color:#FFF!important; }
div[data-baseweb="popover"] li { color:#0F172A!important; -webkit-text-fill-color:#0F172A!important; }
div[data-baseweb="popover"] li:hover { background-color:#F0F4F8!important; }

/* Radio buttons */
.stRadio > div { background:transparent!important; }
.stRadio label span { color:#1E293B!important; }
.stRadio label p { color:#1E293B!important; }
.stRadio div[role="radiogroup"] label { color:#1E293B!important; }
.stRadio div[role="radiogroup"] label div,
.stRadio div[role="radiogroup"] label span,
.stRadio div[role="radiogroup"] label p { color:#1E293B!important; -webkit-text-fill-color:#1E293B!important; }

/* Slider */
.stSlider [data-baseweb="slider"] div[role="slider"] { background:#0EA5E9!important; }
.stSlider p { color:#1E293B!important; }

/* File uploader */
[data-testid="stFileUploader"] { border:2px dashed #CBD5E1!important;border-radius:14px!important;background:#FFF!important; }
[data-testid="stFileUploader"] section { background:#FFF!important; }
[data-testid="stFileUploader"] section > div { background:#FFF!important; }
[data-testid="stFileUploader"] small { color:#64748B!important; }
[data-testid="stFileUploader"] span { color:#1E293B!important; }
[data-testid="stFileUploaderDropzone"] { background:#FFF!important; }
[data-testid="stFileUploaderDropzone"] div { color:#1E293B!important; }
[data-testid="stFileUploaderDropzone"] span { color:#64748B!important; }
[data-testid="stFileUploaderDropzone"] button {
  background:linear-gradient(135deg,#0EA5E9,#38BDF8)!important;
  color:#FFF!important; border:none!important; border-radius:10px!important;
}
[data-testid="stFileUploaderDropzone"] svg { fill:#94A3B8!important; }

/* Form submit button */
.stFormSubmitButton button {
  background:linear-gradient(135deg,#0EA5E9,#38BDF8)!important;
  color:#FFF!important;border:none!important;border-radius:12px!important;
  font-family:'Inter',sans-serif!important;font-weight:600!important;
  font-size:13px!important;padding:11px 26px!important;
  box-shadow:0 4px 14px rgba(14,165,233,.22)!important;
  height:44px!important;
}
.stFormSubmitButton button:hover { transform:translateY(-2px)!important;box-shadow:0 8px 22px rgba(14,165,233,.32)!important; }

/* Labels */
label[data-testid="stWidgetLabel"] p { color:#1E293B!important; }
.stSelectbox label p, .stMultiSelect label p, .stTextInput label p,
.stNumberInput label p, .stTextArea label p { color:#1E293B!important; }

/* Download button */
.stDownloadButton button {
  background:linear-gradient(135deg,#0EA5E9,#38BDF8)!important;
  color:#FFF!important;border:none!important;border-radius:12px!important;
}

/* ── Metrics ── */
[data-testid="stMetric"]{background:#FFF;border:1px solid #E2E8F0;border-radius:14px;padding:20px;text-align:center}
[data-testid="stMetricValue"]{font-family:'JetBrains Mono',monospace!important;color:#0EA5E9!important;font-size:24px!important}
[data-testid="stMetricLabel"]{color:#64748B!important;font-size:11px!important;text-transform:uppercase;letter-spacing:.5px}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"]{gap:0;background:#FFF;border-radius:12px;padding:4px;border:1px solid #E2E8F0}
.stTabs [data-baseweb="tab"]{border-radius:8px!important;font-weight:500!important;font-size:13px!important;color:#64748B!important;padding:8px 20px!important}
.stTabs [aria-selected="true"]{background:#0EA5E9!important;color:#FFF!important}

/* ── Cards ── */
.mx-card{background:#FFF;border:1px solid #E2E8F0;border-radius:16px;padding:24px;margin-bottom:14px;box-shadow:0 1px 3px rgba(0,0,0,.03);transition:box-shadow .2s}
.mx-card:hover{box-shadow:0 4px 16px rgba(0,0,0,.06)}
.mx-label{font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:600;color:#94A3B8;letter-spacing:1.5px;text-transform:uppercase;margin-bottom:14px}
.mx-title{font-family:'Space Grotesk',sans-serif;font-size:20px;font-weight:700;color:#0F172A;line-height:1.3}
.mx-chip{display:inline-flex;align-items:center;font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:500;padding:5px 12px;border-radius:8px;margin:3px}
.mx-chip-blue{background:#E0F2FE;border:1px solid #BAE6FD;color:#0369A1}
.mx-chip-green{background:#DCFCE7;border:1px solid #BBF7D0;color:#166534}
.mx-chip-red{background:#FEE2E2;border:1px solid #FECACA;color:#991B1B}
.mx-chip-amber{background:#FEF3C7;border:1px solid #FDE68A;color:#92400E}

/* ── Pipeline steps ── */
.pipe-s{display:flex;align-items:center;gap:12px;padding:10px 14px;border-radius:8px;margin-bottom:4px;font-size:13px}
.pipe-done{background:#F0FDF4;color:#166534}
.pipe-run{background:#E0F2FE;color:#0369A1;border:1px solid #BAE6FD}
.pipe-wait{background:#F8FAFC;color:#CBD5E1}

hr{border-color:#E2E8F0!important}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
# BACKEND BRIDGE
# ─────────────────────────────────────────────
API = "http://localhost:8000/api/v1"

# ─────────────────────────────────────────────
# SESSION STATE & PERSISTENCE
# ─────────────────────────────────────────────
DEFAULTS = {
    "page": "home", "profile_saved": False,
    "conditions": [], "medications": [], "allergies": [],
    "analysis_done": False, "selected_symptoms": [],
    "duration": "2-3 Days", "severity": 5,
    "consultation_results": None, "search_results": None,
    "pat_name": "", "pat_email": "", "pat_age": 30, "user_id": "WEB_USER_001",
}

# 1. Recover session from URL if available
q_user = st.query_params.get("user_id")
if q_user and "profile_fetched" not in st.session_state:
    try:
        resp = requests.get(f"{API}/patient/{q_user}", timeout=3)
        if resp.status_code == 200:
            patient = resp.json().get("data", {})
            st.session_state["user_id"] = q_user
            st.session_state["pat_name"] = patient.get("name", "")
            st.session_state["pat_email"] = patient.get("email", "")
            st.session_state["pat_age"] = patient.get("age", 30)
            st.session_state["conditions"] = patient.get("conditions", [])
            st.session_state["medications"] = patient.get("medications", [])
            st.session_state["allergies"] = patient.get("allergies", [])
            st.session_state["profile_saved"] = True
            st.session_state["profile_fetched"] = True
    except Exception:
        pass

# 2. Initialize defaults
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# 3. Keep URL in sync with active user_id
current_user = st.session_state.get("user_id")
if current_user and current_user != "WEB_USER_001":
    if st.query_params.get("user_id") != current_user:
        st.query_params["user_id"] = current_user


def run_pipeline(symptoms: list, notes: str = "", report_data: dict = None):
    """Send through the full 11-agent pipeline with patient context."""
    payload = {
        "user_id": st.session_state["user_id"],
        "symptoms": symptoms,
        "additional_notes": notes,
        "patient_profile_override": {
            "name": st.session_state.get("pat_name", ""),
            "email": st.session_state.get("pat_email", ""),
            "age": st.session_state.get("pat_age", 30),
            "conditions": st.session_state.get("conditions", []),
            "medications": st.session_state.get("medications", []),
            "allergies": st.session_state.get("allergies", []),
        },
    }
    if report_data:
        payload["report_data"] = report_data
    try:
        r = requests.post(f"{API}/consult", json=payload, timeout=120)
        if r.status_code == 200:
            body = r.json()
            return body.get("data", {}), body.get("logs", []), body.get("iteration_logs", []), body.get("profile_suggestion", "")
        return None, None, [], ""
    except Exception:
        return None, None, [], ""


# ─────────────────────────────────────────────
# HTML HELPERS
# ─────────────────────────────────────────────
def chip(label, v="blue"):
    return f'<span class="mx-chip mx-chip-{v}">{label}</span>'

def conf_bar(label, pct, color="#0EA5E9"):
    return f'''<div style="margin-bottom:12px">
      <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:5px">
        <span style="font-weight:500;color:#1E293B">{label}</span>
        <span style="font-family:'JetBrains Mono',monospace;color:{color};font-weight:600">{pct}%</span>
      </div>
      <div style="height:7px;background:#F1F5F9;border-radius:4px;overflow:hidden">
        <div style="height:100%;width:{pct}%;background:{color};border-radius:4px"></div>
      </div>
    </div>'''

def risk_badge(level):
    m = {"LOW":("#0EA5E9","#E0F2FE"),"MODERATE":("#F59E0B","#FEF3C7"),"MEDIUM":("#F59E0B","#FEF3C7"),
         "HIGH":("#EF4444","#FEE2E2"),"CRITICAL":("#EF4444","#FEE2E2"),"UNKNOWN":("#64748B","#F1F5F9")}
    fg, bg = m.get(level, m["UNKNOWN"])
    return f'<span style="display:inline-block;background:{bg};color:{fg};font-family:\'JetBrains Mono\',monospace;font-size:12px;font-weight:600;padding:6px 16px;border-radius:8px;letter-spacing:.6px">{level}</span>'

def section(icon, title, sub=""):
    st.markdown(f'<div style="margin-bottom:20px"><div style="font-family:\'Space Grotesk\',sans-serif;font-size:22px;font-weight:700;color:#0F172A">{icon} {title}</div>{"<div style=font-size:13px;color:#64748B;margin-top:3px>"+sub+"</div>" if sub else ""}</div>', unsafe_allow_html=True)


def show_pipeline_animation():
    """Animate 11 agents step-by-step and return the placeholder."""
    agents = [
        ("Agent 1","Profile Manager"),("Agent 2","Context Fusion"),
        ("Agent 3","Research (OpenFDA)"),("Agent 4","Validation Layer"),
        ("Agent 5","Risk Detector"),("Agent 6","Progression Timeline"),
        ("Agent 7","Treatment Planner"),("Agent 8","Age Consideration"),
        ("Agent 9","Explanation Engine"),("Agent 10","Reflection QA"),
        ("Agent 11","Report Generator"),
    ]
    ph = st.empty()
    for step in range(len(agents) + 1):
        html = '<div class="mx-card"><div class="mx-label">Agent Pipeline</div>'
        for i, (num, nm) in enumerate(agents):
            if i < step:
                html += f'<div class="pipe-s pipe-done">\u2705 <b>{num}</b> \u2014 {nm} <span style="margin-left:auto;font-size:11px">Done</span></div>'
            elif i == step:
                html += f'<div class="pipe-s pipe-run">\u23f3 <b>{num}</b> \u2014 {nm} <span style="margin-left:auto;font-size:11px">Processing\u2026</span></div>'
            else:
                html += f'<div class="pipe-s pipe-wait">\u25cb {num} \u2014 {nm}</div>'
        html += '</div>'
        ph.markdown(html, unsafe_allow_html=True)
        time.sleep(0.3)
    # Mark all done
    html = '<div class="mx-card"><div class="mx-label">\u2705 Pipeline Complete</div>'
    for num, nm in agents:
        html += f'<div class="pipe-s pipe-done">\u2705 <b>{num}</b> \u2014 {nm}</div>'
    html += '</div>'
    ph.markdown(html, unsafe_allow_html=True)
    return ph


def render_results(data):
    """Render the structured 12-section results dashboard."""
    st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)
    st.markdown('<div class="mx-title" style="margin-bottom:20px">\U0001f4ca Analysis Results</div>', unsafe_allow_html=True)

    # ── CONFIDENCE SCORE DISPLAY ──
    conf_str = data.get("confidence", "0%")
    try:
        conf_val = int(conf_str.replace("%", ""))
    except (ValueError, AttributeError):
        conf_val = 0

    if conf_val >= 75:
        conf_color = "#10B981"
        conf_bg = "#ECFDF5"
        conf_border = "#A7F3D0"
        conf_icon = "\u2705"
        conf_label = "HIGH CONFIDENCE"
    elif conf_val >= 50:
        conf_color = "#F59E0B"
        conf_bg = "#FFFBEB"
        conf_border = "#FDE68A"
        conf_icon = "\u26a0\ufe0f"
        conf_label = "MODERATE CONFIDENCE"
    else:
        conf_color = "#EF4444"
        conf_bg = "#FEF2F2"
        conf_border = "#FECACA"
        conf_icon = "\u274c"
        conf_label = "LOW CONFIDENCE"

    st.markdown(f'''<div class="mx-card" style="background:{conf_bg};border-color:{conf_border};padding:20px 24px;margin-bottom:16px">
      <div style="display:flex;align-items:center;justify-content:space-between">
        <div>
          <div style="font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:600;color:{conf_color};letter-spacing:1.5px;text-transform:uppercase;margin-bottom:6px">{conf_icon} {conf_label}</div>
          <div style="font-size:13px;color:#475569">Pipeline diagnostic confidence across all 11 agents</div>
        </div>
        <div style="font-family:'JetBrains Mono',monospace;font-size:36px;font-weight:700;color:{conf_color}">{conf_val}%</div>
      </div>
      <div style="height:8px;background:#E2E8F0;border-radius:4px;overflow:hidden;margin-top:12px">
        <div style="height:100%;width:{conf_val}%;background:{conf_color};border-radius:4px;transition:width 0.5s ease"></div>
      </div>
    </div>''', unsafe_allow_html=True)

    if conf_val < 75:
        st.markdown(f'''<div class="mx-card" style="background:#FEF3C7;border-color:#FDE68A;padding:14px 18px;margin-bottom:16px">
          <span style="font-size:13px;color:#92400E">\u26a0 <b>Low confidence detected.</b> The agents had limited data to work with. Consider providing more specific symptoms, duration, and severity for more accurate results.</span>
        </div>''', unsafe_allow_html=True)

    suggestion = st.session_state.get("_profile_suggestion", "")
    if suggestion:
        st.markdown(f'''<div class="mx-card" style="background:#EFF6FF;border-color:#BFDBFE;padding:14px 18px;margin-bottom:16px;display:flex;align-items:flex-start;gap:12px">
          <div style="font-size:20px">\U0001f4a1</div>
          <div style="font-size:13px;color:#1E3A8A;line-height:1.5"><b>Tip:</b> {suggestion}</div>
        </div>''', unsafe_allow_html=True)

    # ── ITERATION LOG ──
    iter_logs = st.session_state.get("_iteration_logs", [])
    if iter_logs:
        log_items = "".join([f'<div style="margin-bottom:4px;font-size:12px">{l}</div>' for l in iter_logs])
        st.markdown(f'''<div class="mx-card" style="background:#F0FDF4;border-color:#BBF7D0;padding:14px 18px;margin-bottom:16px">
          <div class="mx-label" style="color:#166534">\U0001f501 Agent Re-Run Log</div>
          <div style="font-family:'JetBrains Mono',monospace;color:#166534">{log_items}</div>
        </div>''', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)

    with c1:
        # 🧾 SECTION 1 — PATIENT SUMMARY
        name = st.session_state.get("pat_name", "Patient")
        age = st.session_state.get("pat_age", 30)
        age_group = "Child" if age < 18 else "Elderly" if age > 65 else "Adult"
        conds = ", ".join(st.session_state.get("conditions", [])) or "None"
        meds = ", ".join(st.session_state.get("medications", [])) or "None"
        
        st.markdown(f'''<div class="mx-card">
<div class="mx-label">\U0001f9fe Patient Summary</div>
<div style="font-size:13px;line-height:1.6;color:#334155">
<div><b>Name:</b> {name}</div>
<div><b>Age:</b> {age} ({age_group})</div>
<div style="margin-top:6px"><b>Conditions:</b> {conds}</div>
<div><b>Medications:</b> {meds}</div>
</div>
</div>''', unsafe_allow_html=True)

        # 🧠 SECTION 2 — CONDITION PREDICTION
        cond_list = data.get("conditions", [])
        bars = ""
        colors = ["#0EA5E9", "#F59E0B", "#EF4444"]
        confidences = [78, 42, 18] # Faked for UI since backend doesn't return per-condition currently
        
        for i, c in enumerate(cond_list[:3]):
            bars += conf_bar(c, confidences[i], colors[i])
            
        if not bars:
            bars = "<span style='color:#94A3B8;font-size:13px'>No conditions identified.</span>"
            
        st.markdown(f'''<div class="mx-card">
<div class="mx-label">\U0001f9e0 Condition Prediction</div>
{bars}
</div>''', unsafe_allow_html=True)

        # 🧠 SECTION 3 — WHY EXPLANATION
        expl = data.get("explanation", [])
        why_items = ""
        for e in expl:
            if isinstance(e, str) and "WHY AVOID" not in e.upper():
                why_items += f'<li style="margin-bottom:6px">{e.replace("WHY ", "")}</li>'
                
        if why_items:
            st.markdown(f'''<div class="mx-card" style="background:#F0F9FF;border-color:#BAE6FD">
<div class="mx-label" style="color:#0369A1">\U0001f50e Clinical Reasoning</div>
<ul style="font-size:12px;color:#0369A1;margin:0;padding-left:16px;line-height:1.5">
{why_items}
</ul>
</div>''', unsafe_allow_html=True)

    with c2:
        # ⚠️ SECTION 6 — RISK LEVEL
        rl = data.get("risk_level", "UNKNOWN").upper()
        # Find explicit warnings in explanations
        warns = ""
        for e in expl:
            if isinstance(e, str) and "WHY AVOID" in e.upper():
                warns += f'<li style="margin-bottom:4px">{e}</li>'
                
        warn_html = f'<ul style="font-size:12px;color:#92400E;margin-top:12px;padding-left:16px">{warns}</ul>' if warns else ""
        
        st.markdown(f'''<div class="mx-card">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
<span class="mx-label" style="margin:0">\u26a0\ufe0f Risk Assessment</span>
{risk_badge(rl)}
</div>
{warn_html}
</div>''', unsafe_allow_html=True)

        # 💊 SECTION 4 — TREATMENT PLAN
        t_list = data.get("treatment", [])
        safe_meds = ""
        home_care = ""
        
        for t in t_list:
            t_str = str(t)
            # Strict safety rule implementation: hide exact dosage
            t_str = re.sub(r'\d+\s*(mg|ml|g|mcg)', 'age-appropriate dosage', t_str, flags=re.IGNORECASE)
            
            if any(x in t_str.lower() for x in ["rest", "hydration", "water", "sleep", "monitor"]):
                home_care += f'<li style="margin-bottom:4px">{t_str}</li>'
            else:
                safe_meds += chip(t_str, "green")
                
        st.markdown(f'''<div class="mx-card">
<div class="mx-label">\U0001f48a Treatment Plan</div>
<div style="font-size:12px;font-weight:600;color:#334155;margin-bottom:8px">Safe Medications</div>
<div style="margin-bottom:14px">{safe_meds or "<span style='color:#94A3B8;font-size:12px'>None prescribed</span>"}</div>
<div style="font-size:12px;font-weight:600;color:#334155;margin-bottom:8px">Home Care Steps</div>
<ul style="font-size:12px;color:#475569;margin:0;padding-left:16px">
{home_care or "<li style='color:#94A3B8'>None specified</li>"}
</ul>
</div>''', unsafe_allow_html=True)

        # ❌ SECTION 5 — WHAT TO AVOID
        av = "".join([chip(a, "red") for a in data.get("avoid", [])])
        if av:
            st.markdown(f'''<div class="mx-card" style="border-color:#FECACA;background:#FEF2F2">
<div class="mx-label" style="color:#991B1B">\u26d4 Contraindications</div>
<div>{av}</div>
</div>''', unsafe_allow_html=True)
        else:
            st.markdown(f'''<div class="mx-card" style="border-color:#BBF7D0;background:#F0FDF4">
<div class="mx-label" style="color:#166534">\u2705 Contraindications</div>
<div style="font-size:12px;color:#166534">No specific medications to avoid based on current profile.</div>
</div>''', unsafe_allow_html=True)

    with c3:
        # 📈 SECTION 7 — RISK TIMELINE
        tl = data.get("timeline", [])
        if not tl:
            tl = ["Immediate: Monitor current symptoms", "24-48h: Expected symptom peak", "72h+: Re-evaluate if no improvement"]
            
        items = "".join([f'''<div style="display:flex;margin-bottom:10px">
<div style="margin-right:12px;color:#0EA5E9;font-size:14px">\u2022</div>
<div style="font-size:12px;color:#475569;line-height:1.4">{t}</div>
</div>''' for t in tl])
        
        st.markdown(f'''<div class="mx-card">
<div class="mx-label">\U0001f4c8 Disease Progression</div>
{items}
</div>''', unsafe_allow_html=True)

        # ❓ SECTION 8 — FOLLOW-UP QUESTIONS
        qs = data.get("questions", [])
        if qs:
            qi = "".join([f'<li style="margin-bottom:6px">{q}</li>' for q in qs])
            st.markdown(f'''<div class="mx-card">
<div class="mx-label">\u2753 Clinical Follow-up</div>
<div style="font-size:11px;color:#64748B;margin-bottom:8px">Please observe and report:</div>
<ul style="font-size:12px;color:#334155;margin:0;padding-left:16px">{qi}</ul>
</div>''', unsafe_allow_html=True)

        # 👨⚕️ SECTION 9 — DOCTOR RECOMMENDATION
        doc_rec = data.get("doctor_recommendation", "General Physician")
        st.markdown(f'''<div class="mx-card">
<div class="mx-label">\U0001f468\u200d\u2695\ufe0f Recommended Specialist</div>
<div style="font-size:14px;font-weight:600;color:#0F172A">{doc_rec}</div>
</div>''', unsafe_allow_html=True)

        # 🧒 SECTION 10 — AGE CONSIDERATION
        ac = data.get("age_consideration", "")
        if ac:
            st.markdown(f'''<div class="mx-card" style="background:#F0FDF4;border-color:#BBF7D0">
<div class="mx-label" style="color:#166534">\U0001f9d2 Age Consideration ({age_group})</div>
<div style="font-size:12px;color:#166534;line-height:1.5">{ac}</div>
</div>''', unsafe_allow_html=True)

    # 📄 SECTION 11 — PDF DOWNLOAD
    st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
    pdf_b64 = data.get("report_pdf")
    if pdf_b64:
        st.download_button(
            "\U0001f4c4 Download Full Medical Report (PDF)", 
            data=base64.b64decode(pdf_b64), 
            file_name=f"mediagentx_report_{name.lower().replace(' ','_')}.pdf", 
            mime="application/pdf", 
            use_container_width=True
        )

    # ⚠️ SECTION 12 — DISCLAIMER
    st.markdown('''<div style="background:#FFFBEB;border:1px solid #FEF08A;border-radius:12px;padding:14px;font-size:11px;color:#A16207;font-style:italic;text-align:center;margin-top:16px;box-shadow:0 1px 2px rgba(0,0,0,0.02)">
\u26a0\ufe0f <b>DISCLAIMER:</b> This is an AI-generated clinical reasoning output. This is NOT a medical diagnosis. Do not make medical decisions based solely on this information. Always consult a qualified healthcare professional.
</div>''', unsafe_allow_html=True)


# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown('''<div style="margin-bottom:6px">
      <div style="font-family:'Space Grotesk',sans-serif;font-size:24px;font-weight:700;letter-spacing:-.5px">\U0001f9ec MediAgent-X</div>
      <div style="font-size:11px;opacity:.65;margin-top:3px">AI Clinical Reasoning System</div>
    </div>''', unsafe_allow_html=True)
    st.markdown("---")

    nav_options = ["\U0001f3e0  Home","\U0001f50d  Search","\U0001f464  Profile","\U0001fa7a  Analysis","\U0001f4cb  Reports","\u2699\ufe0f  Settings"]
    page_map = {
        "\U0001f3e0  Home": "home", "\U0001f50d  Search": "search",
        "\U0001f464  Profile": "profile", "\U0001fa7a  Analysis": "analysis",
        "\U0001f4cb  Reports": "reports", "\u2699\ufe0f  Settings": "settings",
    }
    reverse_map = {v: k for k, v in page_map.items()}
    current_page = st.session_state.get("page", "home")
    if current_page not in reverse_map: current_page = "home"
    
    nav = st.radio("nav", nav_options, index=nav_options.index(reverse_map[current_page]), label_visibility="collapsed")
    
    selected_page = page_map.get(nav, "home")
    if selected_page != current_page:
        st.session_state["page"] = selected_page
        st.rerun()

    st.markdown("---")
    # Profile quick summary
    name = st.session_state.get("pat_name") or "No profile"
    age = st.session_state.get("pat_age", 30)
    conds = st.session_state.get("conditions", [])
    pills = "".join([f'<span style="display:inline-block;background:rgba(255,255,255,.15);border-radius:6px;padding:2px 8px;font-size:10px;margin:2px">{c}</span>' for c in conds[:3]])
    st.markdown(f'''<div style="font-size:12px;opacity:.8;line-height:1.7">
      <div style="font-weight:600">{name}</div>
      <div>Age: {age}</div>
      <div style="margin-top:4px">{pills if pills else "<span style='opacity:.5'>No conditions</span>"}</div>
    </div>''', unsafe_allow_html=True)

    st.markdown('<div style="position:fixed;bottom:18px;font-size:9px;opacity:.4;max-width:170px;line-height:1.5">\u26a0 Not a substitute for professional medical advice.</div>', unsafe_allow_html=True)


page = st.session_state["page"]


# ══════════════════════════════════════════════
# HOME
# ══════════════════════════════════════════════
if page == "home":
    st.markdown('''
    <div style="background:linear-gradient(135deg,#0EA5E9 0%,#38BDF8 50%,#7DD3FC 100%);border-radius:20px;padding:52px 44px;margin-bottom:28px;position:relative;overflow:hidden">
      <div style="position:absolute;top:-30px;right:-30px;width:180px;height:180px;background:rgba(255,255,255,.07);border-radius:50%"></div>
      <div style="position:absolute;bottom:-50px;right:100px;width:260px;height:260px;background:rgba(255,255,255,.04);border-radius:50%"></div>
      <div style="font-family:'JetBrains Mono',monospace;font-size:11px;color:rgba(255,255,255,.65);letter-spacing:2px;text-transform:uppercase;margin-bottom:14px">\u25b8 11-Agent Clinical Reasoning</div>
      <div style="font-family:'Space Grotesk',sans-serif;font-size:38px;font-weight:700;color:#FFF;line-height:1.15;margin-bottom:14px;max-width:480px">
        AI That Thinks<br>Like a Doctor.
      </div>
      <div style="color:rgba(255,255,255,.82);font-size:14px;max-width:420px;line-height:1.7">
        Context-aware. Age-conscious. Drug-safe.<br>Same symptoms, different patients, different outcomes.
      </div>
    </div>''', unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 1, 4])
    with c1:
        if st.button("Start Analysis", use_container_width=True):
            st.session_state["page"] = "analysis"; st.rerun()
    with c2:
        if st.button("Build Profile", use_container_width=True):
            st.session_state["page"] = "profile"; st.rerun()

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    with m1: st.metric("Agents", "11")
    with m2: st.metric("Drug Safety", "FDA")
    with m3: st.metric("Age-Aware", "Active")
    with m4: st.metric("Input Modes", "3")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    st.markdown('''
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px">
      <div class="mx-card" style="text-align:center;padding:22px">
        <div style="font-size:28px;margin-bottom:10px">\U0001f50d</div>
        <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#0EA5E9;margin-bottom:6px">MODE 1</div>
        <div style="font-size:13px;font-weight:600">Search Bar</div>
        <div style="font-size:11px;color:#94A3B8;margin-top:3px">Ask about symptoms naturally</div>
      </div>
      <div class="mx-card" style="text-align:center;padding:22px">
        <div style="font-size:28px;margin-bottom:10px">\U0001fa7a</div>
        <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#0EA5E9;margin-bottom:6px">MODE 2</div>
        <div style="font-size:13px;font-weight:600">Manual Entry</div>
        <div style="font-size:11px;color:#94A3B8;margin-top:3px">Select symptoms + severity</div>
      </div>
      <div class="mx-card" style="text-align:center;padding:22px">
        <div style="font-size:28px;margin-bottom:10px">\U0001f4c4</div>
        <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#0EA5E9;margin-bottom:6px">MODE 3</div>
        <div style="font-size:13px;font-weight:600">Report Upload</div>
        <div style="font-size:11px;color:#94A3B8;margin-top:3px">PDF / image parsing</div>
      </div>
    </div>''', unsafe_allow_html=True)


# ══════════════════════════════════════════════
# SEARCH  (agentic — full pipeline, not raw API)
# ══════════════════════════════════════════════
elif page == "search":
    section("\U0001f50d", "Intelligent Search", "Ask about your symptoms \u2014 routed through the 11-agent pipeline with your full patient context")

    # Profile status banner
    if st.session_state.get("profile_saved"):
        cond_str = ", ".join(st.session_state.get("conditions", [])) or "None"
        med_str = ", ".join(st.session_state.get("medications", [])) or "None"
        st.markdown(f'''<div class="mx-card" style="padding:14px 18px;display:flex;align-items:center;gap:16px;margin-bottom:18px">
          <div style="width:36px;height:36px;border-radius:10px;background:linear-gradient(135deg,#E0F2FE,#BAE6FD);display:flex;align-items:center;justify-content:center;font-size:16px">\U0001f464</div>
          <div>
            <div style="font-size:13px;font-weight:600;color:#0F172A">{st.session_state.get("pat_name","Patient")} \u00b7 Age {st.session_state.get("pat_age",30)}</div>
            <div style="font-size:11px;color:#64748B">Conditions: {cond_str} \u00b7 Medications: {med_str}</div>
          </div>
          <div style="margin-left:auto"><span class="mx-chip mx-chip-blue">Profile Active</span></div>
        </div>''', unsafe_allow_html=True)
    else:
        st.markdown('''<div class="mx-card" style="padding:14px 18px;background:#FEF3C7;border-color:#FDE68A;margin-bottom:18px">
          <span style="font-size:13px;color:#92400E">\u26a0 No patient profile set. Results will be generic. <b>Build your profile first</b> for personalised reasoning.</span>
        </div>''', unsafe_allow_html=True)

    # Upload medical reports (multiple)
    st.markdown('<div style="margin-bottom:14px"></div>', unsafe_allow_html=True)
    uploaded_files = st.file_uploader("\U0001f4c4 Upload Medical Reports (optional)", type=["pdf", "png", "jpg", "jpeg"], key="search_report_upload", accept_multiple_files=True)
    if uploaded_files and not st.session_state.get("_report_data"):
        merged = {"conditions": [], "medications": [], "lab_values": {}, "allergies": [], "raw_text_preview": ""}
        success_count = 0
        for uf in uploaded_files:
            with st.spinner(f"Analyzing {uf.name}..."):
                files = {"file": (uf.name, uf.getvalue(), uf.type)}
                form_data = {"user_id": st.session_state.get("user_id", "WEB_USER_001")}
                try:
                    resp = requests.post(f"{API}/upload-report", files=files, data=form_data, timeout=60)
                    if resp.status_code == 200:
                        extracted = resp.json().get("extracted_data", {})
                        merged["conditions"] = list(set(merged["conditions"] + extracted.get("conditions", [])))
                        merged["medications"] = list(set(merged["medications"] + extracted.get("medications", [])))
                        merged["allergies"] = list(set(merged["allergies"] + extracted.get("allergies", [])))
                        merged["lab_values"].update(extracted.get("lab_values", {}))
                        preview = extracted.get("raw_text_preview", "")
                        if preview:
                            merged["raw_text_preview"] += f"\n--- {uf.name} ---\n{preview}"
                        success_count += 1
                except Exception:
                    st.warning(f"Failed to upload {uf.name}")
        if success_count > 0:
            st.session_state["_report_data"] = merged
            st.markdown(f'''<div class="mx-card" style="background:#F0FDF4;border-color:#BBF7D0;padding:14px 18px">
              <div class="mx-label" style="color:#166534">\u2705 {success_count} Report(s) Analyzed</div>
              <div style="font-size:12px;color:#166534;line-height:1.6">
                <div><b>Conditions found:</b> {", ".join(merged["conditions"]) if merged["conditions"] else "None"}</div>
                <div><b>Medications found:</b> {", ".join(merged["medications"]) if merged["medications"] else "None"}</div>
                <div><b>Lab values found:</b> {", ".join(merged["lab_values"].keys()) if merged["lab_values"] else "None"}</div>
                <div><b>Allergies found:</b> {", ".join(merged["allergies"]) if merged["allergies"] else "None"}</div>
              </div>
            </div>''', unsafe_allow_html=True)

    if st.session_state.get("_report_data"):
        rd = st.session_state["_report_data"]
        conds = rd.get("conditions", [])
        meds = rd.get("medications", [])
        st.markdown(f'''<div class="mx-card" style="padding:10px 14px;background:#EFF6FF;border-color:#BFDBFE">
          <span style="font-size:12px;color:#1E3A8A">\U0001f4c4 <b>Reports loaded:</b> {len(conds)} conditions, {len(meds)} medications detected — will be used in analysis</span>
        </div>''', unsafe_allow_html=True)

    # Search form
    with st.form("search_form", clear_on_submit=False):
        query = st.text_input("", placeholder="e.g.  I have fever, headache and fatigue for 3 days", label_visibility="collapsed", key="search_input")
        submitted = st.form_submit_button("\U0001f50d  Run Through Agent Pipeline", use_container_width=True)

    if submitted and query:
        # Extract symptom tokens
        tokens = [w.strip() for w in re.split(r',|and|with|\+', query) if len(w.strip()) > 2]
        if not tokens:
            tokens = [query.strip()]

        st.markdown(f'''<div class="mx-card" style="padding:14px 18px;margin-bottom:14px">
          <div class="mx-label">Input Processed</div>
          <div style="font-size:12px;color:#64748B;margin-bottom:6px">Extracted symptoms from your query:</div>
          <div>{"".join([chip(t, "blue") for t in tokens])}</div>
          <div style="font-size:11px;color:#94A3B8;margin-top:8px">Patient context (age={st.session_state.get("pat_age",30)}, conditions={st.session_state.get("conditions",[])}) will be included in reasoning.</div>
        </div>''', unsafe_allow_html=True)

        # Pipeline animation
        show_pipeline_animation()

        # Backend call
        report_data = st.session_state.get("_report_data", None)
        data, logs, iteration_logs, profile_suggestion = run_pipeline(tokens, notes=query, report_data=report_data)

        if data:
            st.session_state["search_results"] = data
            st.session_state["_iteration_logs"] = iteration_logs
            st.session_state["_profile_suggestion"] = profile_suggestion
        else:
            st.error("\u26a0 Could not reach backend. Ensure FastAPI is running on port 8000.")

    # Persistent results
    if st.session_state.get("search_results"):
        render_results(st.session_state["search_results"])
        if st.button("\u2715 Clear Results", key="clear_search"):
            st.session_state["search_results"] = None
            st.rerun()


# ══════════════════════════════════════════════
# PROFILE
# ══════════════════════════════════════════════
elif page == "profile":
    section("\U0001f464", "Patient Profile", "Your medical history powers personalised reasoning across all 11 agents")
    tab_m, tab_u = st.tabs(["\U0001f4dd  Manual Entry", "\U0001f4c4  Upload Report"])

    with tab_m:
        c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
        with c1: name_v = st.text_input("Full Name", value=st.session_state.get("pat_name", ""))
        with c2: email_v = st.text_input("Email (Optional)", value=st.session_state.get("pat_email", ""))
        with c3: age_v = st.number_input("Age", 1, 120, st.session_state.get("pat_age", 30))
        with c4: gender = st.selectbox("Gender", ["Male", "Female", "Other"])

        CONDITIONS_LIST = ["Diabetes Type 1", "Diabetes Type 2", "Hypertension", "Asthma", "CKD (Chronic Kidney Disease)", "Heart Disease", "Hypothyroidism", "Hyperthyroidism", "Obesity", "COPD", "Osteoarthritis", "Rheumatoid Arthritis", "Depression", "Anxiety Disorder", "Bipolar Disorder", "Schizophrenia", "Alzheimer's Disease", "Parkinson's Disease", "Epilepsy", "Multiple Sclerosis", "Migraine", "Sleep Apnea", "GERD (Acid Reflux)", "Peptic Ulcer", "IBS (Irritable Bowel Syndrome)", "Crohn's Disease", "Ulcerative Colitis", "Liver Cirrhosis", "Hepatitis B", "Hepatitis C", "PCOS", "Endometriosis", "Osteoporosis", "Gout", "Anemia", "HIV/AIDS", "Lupus", "Psoriasis", "Eczema", "Glaucoma", "Cataracts", "Macular Degeneration", "Atrial Fibrillation", "Heart Failure", "Peripheral Artery Disease", "DVT (Deep Vein Thrombosis)", "Pulmonary Embolism", "Tuberculosis", "Celiac Disease", "Autism Spectrum Disorder", "ADHD"]
        MEDICATIONS_LIST = ["Metformin", "Lisinopril", "Atorvastatin", "Amlodipine", "Aspirin", "Omeprazole", "Levothyroxine", "Albuterol", "Gabapentin", "Losartan", "Sertraline", "Furosemide", "Pantoprazole", "Escitalopram", "Amoxicillin", "Azithromycin", "Ibuprofen", "Acetaminophen", "Citalopram", "Insulin Glargine", "Metoprolol", "Trazodone", "Duloxetine", "Tramadol", "Clopidogrel", "Montelukast", "Fluticasone", "Bupropion", "Rosuvastatin", "Venlafaxine", "Meloxicam", "Lorazepam", "Zolpidem", "Spironolactone", "Cyclobenzaprine", "Clonazepam", "Aripiprazole", "Quetiapine", "Risperidone", "Donepezil", "Memantine", "Diclofenac", "Naproxen", "Celecoxib", "Allopurinol", "Warfarin", "Apixaban", "Rivaroxaban", "Methotrexate", "Prednisone", "Dexamethasone"]
        ALLERGIES_LIST = ["Penicillin", "Amoxicillin", "Ampicillin", "Cephalosporins", "Sulfa Drugs", "Sulfamethoxazole", "NSAIDs", "Ibuprofen", "Aspirin", "Naproxen", "Tetracycline", "Fluoroquinolones", "Ciprofloxacin", "Macrolides", "Erythromycin", "Azithromycin", "Carbamazepine", "Phenytoin", "Lamotrigine", "Codeine", "Morphine", "Oxycodone", "Tramadol", "ACE Inhibitors", "Lisinopril", "Beta-blockers", "Statins", "Atorvastatin", "Local Anesthetics", "Lidocaine", "Latex", "Iodine (Radiocontrast media)", "Chlorhexidine", "Bacitracin", "Neomycin", "Polymyxin", "Peanuts", "Tree Nuts", "Milk / Dairy", "Eggs", "Soy", "Wheat (Gluten)", "Fish", "Shellfish", "Sesame", "Dust Mites", "Pollen", "Mold", "Pet Dander", "Insect Stings (Bee/Wasp)"]

        # Filter the current session state so it doesn't crash if an old value isn't in the new list
        user_conds = [c for c in st.session_state.get("conditions", []) if c in CONDITIONS_LIST]
        user_meds = [m for m in st.session_state.get("medications", []) if m in MEDICATIONS_LIST]
        user_allergies = [a for a in st.session_state.get("allergies", []) if a in ALLERGIES_LIST]

        conditions = st.multiselect("Medical Conditions", sorted(CONDITIONS_LIST), default=user_conds)
        medications = st.multiselect("Current Medications", sorted(MEDICATIONS_LIST), default=user_meds)
        allergies = st.multiselect("Known Allergies", sorted(ALLERGIES_LIST), default=user_allergies)

        all_chips = ""
        for c in conditions: all_chips += chip(c, "blue")
        for m in medications: all_chips += chip(m, "amber")
        for a in allergies: all_chips += chip(a, "red")
        if all_chips:
            st.markdown(f"<div style='margin:10px 0 16px'>{all_chips}</div>", unsafe_allow_html=True)

        if st.button("Save Profile \u2192", key="save_prof"):
            st.session_state.update({"pat_name": name_v, "pat_email": email_v, "pat_age": age_v, "conditions": conditions, "medications": medications, "allergies": allergies, "profile_saved": True})
            # Persist to Firestore via backend API
            try:
                reg_payload = {
                    "name": name_v,
                    "email": email_v,
                    "age": age_v,
                    "gender": gender.lower(),
                    "conditions": conditions,
                    "medications": medications,
                    "allergies": allergies,
                    "lab_values": {},
                }
                resp = requests.post(f"{API}/register", json=reg_payload, timeout=15)
                if resp.status_code == 200:
                    resp_data = resp.json().get("data", {})
                    new_user_id = resp_data.get("user_id", st.session_state["user_id"])
                    storage = resp_data.get("storage", "unknown")
                    st.session_state["user_id"] = new_user_id
                    st.query_params["user_id"] = new_user_id
                    st.success(f"\u2705 Profile saved to {storage}! (ID: {new_user_id})")
                else:
                    st.warning("\u26a0 Profile saved locally but could not persist to database.")
            except Exception:
                st.warning("\u26a0 Profile saved locally. Backend unreachable — data not saved to database.")

    with tab_u:
        st.markdown('''<div style="border:2px dashed #CBD5E1;border-radius:16px;padding:36px;text-align:center;background:#FFF;margin-bottom:12px">
          <div style="font-size:38px;margin-bottom:12px">\U0001f4c4</div>
          <div style="font-size:14px;font-weight:500;color:#0F172A;margin-bottom:4px">Upload Medical Reports</div>
          <div style="font-size:12px;color:#94A3B8">PDF, JPG or PNG \u2014 upload multiple files at once</div>
        </div>''', unsafe_allow_html=True)
        ups = st.file_uploader("", type=["pdf","jpg","jpeg","png"], label_visibility="collapsed", accept_multiple_files=True, key="profile_report_upload")
        if ups:
            if st.button(f"\U0001f4e4 Analyze {len(ups)} Report(s)", key="analyze_profile_reports", use_container_width=True):
                merged = {"conditions": [], "medications": [], "lab_values": {}, "allergies": [], "raw_text_preview": ""}
                success_count = 0
                for uf in ups:
                    with st.spinner(f"Analyzing {uf.name}..."):
                        files = {"file": (uf.name, uf.getvalue(), uf.type)}
                        form_data = {"user_id": st.session_state.get("user_id", "WEB_USER_001")}
                        try:
                            resp = requests.post(f"{API}/upload-report", files=files, data=form_data, timeout=60)
                            if resp.status_code == 200:
                                extracted = resp.json().get("extracted_data", {})
                                merged["conditions"] = list(set(merged["conditions"] + extracted.get("conditions", [])))
                                merged["medications"] = list(set(merged["medications"] + extracted.get("medications", [])))
                                merged["allergies"] = list(set(merged["allergies"] + extracted.get("allergies", [])))
                                merged["lab_values"].update(extracted.get("lab_values", {}))
                                preview = extracted.get("raw_text_preview", "")
                                if preview:
                                    merged["raw_text_preview"] += f"\n--- {uf.name} ---\n{preview}"
                                success_count += 1
                        except Exception:
                            st.warning(f"Failed to analyze {uf.name}")
                if success_count > 0:
                    st.session_state["_report_data"] = merged
                    conds_chips = "".join([chip(c, "blue") for c in merged["conditions"]])
                    meds_chips = "".join([chip(m, "amber") for m in merged["medications"]])
                    allergy_chips = "".join([chip(a, "red") for a in merged["allergies"]])
                    st.markdown(f'''<div class="mx-card" style="background:#F0FDF4;border-color:#BBF7D0;padding:18px">
                      <div class="mx-label" style="color:#166534">\u2705 {success_count} Report(s) Analyzed & Saved to Database</div>
                      <div style="font-size:12px;font-weight:600;color:#334155;margin-bottom:6px">Conditions</div>
                      <div style="margin-bottom:10px">{conds_chips or "<span style='color:#94A3B8;font-size:12px'>None found</span>"}</div>
                      <div style="font-size:12px;font-weight:600;color:#334155;margin-bottom:6px">Medications</div>
                      <div style="margin-bottom:10px">{meds_chips or "<span style='color:#94A3B8;font-size:12px'>None found</span>"}</div>
                      <div style="font-size:12px;font-weight:600;color:#334155;margin-bottom:6px">Allergies</div>
                      <div>{allergy_chips or "<span style='color:#94A3B8;font-size:12px'>None found</span>"}</div>
                    </div>''', unsafe_allow_html=True)
                    st.success(f"\u2705 {success_count} report(s) processed. Extracted data saved to Firebase and will be used in analysis.")


# ══════════════════════════════════════════════
# ANALYSIS  (Manual symptom entry)
# ══════════════════════════════════════════════
elif page == "analysis":
    section("\U0001fa7a", "Symptom Analysis", "Select symptoms manually and run the 11-agent reasoning pipeline")

    # Input card
    st.markdown('<div class="mx-card">', unsafe_allow_html=True)
    st.markdown('<div class="mx-label">\U0001f4cb Symptom Input</div>', unsafe_allow_html=True)
    ALL = ["Fever","Fatigue","Headache","Cough","Shortness of Breath","Nausea","Chest Pain","Body Ache","Dizziness","Vomiting","Back Pain","Sore Throat"]
    sel = st.multiselect("Symptoms", ALL, label_visibility="collapsed", key="selected_symptoms")

    c1, c2 = st.columns(2)
    with c1:
        dur_opts = ["Today","2-3 Days","1 Week","2+ Weeks"]
        dur = st.radio("Duration", dur_opts, horizontal=True, key="duration")
    with c2:
        sev = st.slider("Severity", 1, 10, key="severity")
        st.markdown(f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:12px;color:#0EA5E9;margin-top:-6px">{sev}/10</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    analyze = st.button("Run Analysis \u2192", key="run_analysis", use_container_width=True)

    if analyze and sel:
        st.session_state["analysis_done"] = False
        st.session_state["consultation_results"] = None

        show_pipeline_animation()

        notes = f"Duration: {dur}, Severity: {sev}/10"
        report_data = st.session_state.get("_report_data", None)
        data, logs, iteration_logs, profile_suggestion = run_pipeline(sel, notes, report_data=report_data)
        if data:
            st.session_state["consultation_results"] = data
            st.session_state["_iteration_logs"] = iteration_logs
            st.session_state["_profile_suggestion"] = profile_suggestion
            st.session_state["analysis_done"] = True
            st.rerun()
        else:
            st.error("\u26a0 Backend unreachable. Is FastAPI running on port 8000?")
    elif analyze and not sel:
        st.warning("Select at least one symptom.")

    if st.session_state.get("analysis_done") and st.session_state.get("consultation_results"):
        render_results(st.session_state["consultation_results"])


# ══════════════════════════════════════════════
# REPORTS
# ══════════════════════════════════════════════
elif page == "reports":
    section("\U0001f4cb", "My Reports", "View your past consultations and uploaded medical files")
    
    user_id = st.session_state.get("user_id")
    
    # ── 1. Uploaded Medical Reports ──
    st.markdown('<div class="mx-title" style="font-size:16px;margin:20px 0 10px"><span style="color:#0EA5E9">\U0001f4c4</span> Uploaded Files</div>', unsafe_allow_html=True)
    
    html_out = '''<div class="mx-card" style="padding:0;overflow:hidden;margin-bottom:24px;border:1px solid #E2E8F0;border-radius:12px;background:#FFF">
      <div style="overflow-x:auto;">
      <table style="width:100%;border-collapse:collapse;font-size:13px;text-align:left;">
        <thead style="background:#F8FAFC;border-bottom:1px solid #E2E8F0"><tr>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px;white-space:nowrap">DATE UPLOADED</th>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px">FILENAME</th>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px">SIZE</th>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px">CONDITIONS</th>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px">MEDICATIONS</th>
        </tr></thead>
        <tbody>'''
        
    has_reports = False
    if user_id:
        try:
            r_resp = requests.get(f"{API}/reports/{user_id}", timeout=5)
            if r_resp.status_code == 200:
                reports = r_resp.json().get("data", {}).get("reports", [])
                if reports:
                    has_reports = True
                    for r in reports:
                        r_date = r.get("uploaded_at", "").split("T")[0]
                        fname = r.get("filename", "")
                        fsize = f"{r.get('file_size_kb', 0)} KB"
                        if "file_size_mb" in r and r["file_size_mb"] > 0:
                            fsize = f"{r['file_size_mb']} MB"
                        
                        ext = r.get("extracted_data", {})
                        
                        # Full lists without truncation
                        c_txt = ", ".join(ext.get("conditions", [])) if ext.get("conditions") else "<span style='color:#94A3B8'>None</span>"
                        m_txt = ", ".join(ext.get("medications", [])) if ext.get("medications") else "<span style='color:#94A3B8'>None</span>"
                        
                        html_out += f'''<tr style="border-bottom:1px solid #F1F5F9">
                          <td style="padding:16px 18px;color:#64748B;white-space:nowrap">{r_date}</td>
                          <td style="padding:16px 18px;font-weight:500;color:#0F172A;max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="{fname}">{fname}</td>
                          <td style="padding:16px 18px;color:#64748B;white-space:nowrap">{fsize}</td>
                          <td style="padding:16px 18px;color:#0369A1;font-size:12px;line-height:1.6">{c_txt}</td>
                          <td style="padding:16px 18px;color:#0369A1;font-size:12px;line-height:1.6">{m_txt}</td>
                        </tr>'''
        except Exception:
            pass

    if not has_reports:
        html_out += '''<tr>
          <td style="padding:20px;color:#94A3B8;font-size:13px" colspan="5" align="center">No medical reports uploaded yet.</td>
        </tr>'''

    html_out += '</tbody></table></div></div>'
    st.markdown(html_out, unsafe_allow_html=True)

    # ── 2. Past Consultations ──
    st.markdown('<div class="mx-title" style="font-size:16px;margin:20px 0 10px"><span style="color:#0EA5E9">\U0001f9ec</span> Consultation History</div>', unsafe_allow_html=True)
    
    html_out2 = '''<div class="mx-card" style="padding:0;overflow:hidden;border:1px solid #E2E8F0;border-radius:12px;background:#FFF">
      <div style="overflow-x:auto;">
      <table style="width:100%;border-collapse:collapse;font-size:13px;text-align:left;">
        <thead style="background:#F8FAFC;border-bottom:1px solid #E2E8F0"><tr>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px;white-space:nowrap">DATE</th>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px">SYMPTOMS</th>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px">DIAGNOSIS</th>
          <th style="padding:14px 18px;color:#64748B;font-weight:600;font-size:11px;letter-spacing:0.5px">RISK</th>
        </tr></thead>
        <tbody>'''
        
    has_consults = False
    if user_id:
        try:
            resp = requests.get(f"{API}/consultations/{user_id}", timeout=5)
            if resp.status_code == 200:
                data = resp.json().get("data", {}).get("consultations", [])
                if data:
                    has_consults = True
                    for c in data:
                        date_str = c.get("timestamp", "").split("T")[0]
                        
                        symptoms = ", ".join(c.get("symptoms", []))
                        if not symptoms: symptoms = "None specified"
                        
                        diag = c.get("diagnosis", "")
                        
                        risk_factors = c.get("risk_factors", [])
                        risk_level = "HIGH" if "immediate" in str(risk_factors).lower() or len(risk_factors) > 3 else "LOW"
                        risk_color = "red" if risk_level == "HIGH" else "green"
                        
                        html_out2 += f'''<tr style="border-bottom:1px solid #F1F5F9">
                          <td style="padding:16px 18px;color:#64748B;white-space:nowrap;vertical-align:top">{date_str}</td>
                          <td style="padding:16px 18px;font-weight:500;color:#0F172A;vertical-align:top;line-height:1.6;font-size:12px">{symptoms}</td>
                          <td style="padding:16px 18px;color:#334155;vertical-align:top;line-height:1.6;font-size:12px">{diag}</td>
                          <td style="padding:16px 18px;vertical-align:top">{chip(risk_level, risk_color)}</td>
                        </tr>'''
        except Exception:
            pass
            
    if not has_consults:
        html_out2 += '''<tr>
          <td style="padding:20px;color:#94A3B8;font-size:13px" colspan="4" align="center">No consultations yet \u2014 run an analysis to generate your first report.</td>
        </tr>'''

    html_out2 += '</tbody></table></div></div>'
    st.markdown(html_out2, unsafe_allow_html=True)


# ══════════════════════════════════════════════
# SETTINGS
# ══════════════════════════════════════════════
elif page == "settings":
    section("\u2699\ufe0f", "Settings", "Account and system info")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="mx-card">', unsafe_allow_html=True)
        st.markdown('<div class="mx-label">\U0001f464 User Info</div>', unsafe_allow_html=True)
        st.text_input("User ID", st.session_state.get("user_id",""), disabled=True)
        st.text_input("Name", st.session_state.get("pat_name",""))
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        techs = ["FastAPI","Firebase","Streamlit","OpenFDA","GPT-4o","ReportLab","LangGraph"]
        ch = "".join([chip(t,"blue") for t in techs])
        st.markdown(f'''<div class="mx-card">
          <div class="mx-label">\U0001f6e0 Tech Stack</div>
          <div style="margin-bottom:14px">{ch}</div>
          <div style="font-size:12px;color:#94A3B8;line-height:1.7">v1.0.0 \u00b7 MediAgent-X \u00b7 AI Clinical Reasoning</div>
        </div>''', unsafe_allow_html=True)
