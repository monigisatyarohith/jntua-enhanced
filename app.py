"""
app.py — JNTUA CEA Timetable System (Hackathon Enhanced)
Professional Dark-Slate & Amber Theme · Full Spec Compliance
"""
import streamlit as st
import os

st.set_page_config(
    page_title="JNTUA CEA — Timetable System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

def load_env():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    os.environ[k.strip()] = v.strip()
load_env()

from database.db import init_db
from database.seed_data import seed_all
if "db_ready" not in st.session_state:
    init_db(); seed_all()
    st.session_state["db_ready"] = True

from auth.security import is_logged_in, logout_user, current_role
from pages import login, dashboard, manage_subjects, manage_faculty, generate, manage_rooms
from pages import logs, faculty_availability, csv_import

if "page"      not in st.session_state: st.session_state["page"]      = "dashboard"
if "logged_in" not in st.session_state: st.session_state["logged_in"] = False
if "show_pwd"  not in st.session_state: st.session_state["show_pwd"]  = False

# ── GLOBAL CSS ─────────────────────────────────────────────────────
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap');
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&display=swap');

* { font-family:'Outfit',-apple-system,BlinkMacSystemFont,sans-serif !important; }
code, .stCode { font-family:'JetBrains Mono',monospace !important; }

/* Main background — refined cream with subtle texture */
.stApp {
    background:#fafaf8 !important;
    background-image:
        radial-gradient(ellipse at 15% 0%, rgba(251,146,60,.06) 0%,transparent 50%),
        radial-gradient(ellipse at 85% 0%, rgba(99,102,241,.04) 0%,transparent 50%),
        radial-gradient(ellipse at 50% 100%, rgba(234,88,12,.02) 0%,transparent 50%) !important;
}

/* Sidebar — premium deep slate */
section[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#0f172a 0%,#1e293b 35%,#0f172a 70%,#020617 100%) !important;
    border-right:1px solid rgba(251,146,60,.20) !important;
    box-shadow:4px 0 32px rgba(0,0,0,.35) !important;
}
section[data-testid="stSidebar"] > div { padding-top:0 !important; }

/* Sidebar nav buttons */
section[data-testid="stSidebar"] .stButton > button {
    background:rgba(248,250,252,.04) !important;
    color:#cbd5e1 !important;
    border:1px solid rgba(248,250,252,.08) !important;
    border-radius:10px !important;
    font-weight:600 !important;
    font-size:.84rem !important;
    padding:.58rem 1rem !important;
    text-align:left !important;
    width:100% !important;
    transition:all .18s ease !important;
    letter-spacing:.1px !important;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background:rgba(251,146,60,.12) !important;
    border-color:rgba(251,146,60,.35) !important;
    color:#fed7aa !important;
    transform:translateX(3px) !important;
    box-shadow:0 2px 12px rgba(251,146,60,.15) !important;
}

/* Main action buttons */
.main .stButton > button {
    background:linear-gradient(135deg,#f97316,#ea580c) !important;
    color:#fff !important;
    border:none !important;
    border-radius:10px !important;
    font-weight:700 !important;
    font-size:.85rem !important;
    padding:.55rem 1.1rem !important;
    transition:all .18s ease !important;
    box-shadow:0 3px 12px rgba(249,115,22,.28) !important;
    letter-spacing:.2px !important;
}
.main .stButton > button:hover {
    background:linear-gradient(135deg,#ea580c,#c2410c) !important;
    transform:translateY(-1px) !important;
    box-shadow:0 6px 20px rgba(249,115,22,.38) !important;
}
.main .stButton > button[kind="primary"] {
    background:linear-gradient(135deg,#1d4ed8,#1e40af) !important;
    box-shadow:0 3px 12px rgba(29,78,216,.28) !important;
}
.main .stButton > button[kind="primary"]:hover {
    background:linear-gradient(135deg,#1e40af,#1e3a8a) !important;
    box-shadow:0 6px 20px rgba(29,78,216,.38) !important;
}

/* Input labels */
.stTextInput>label,.stSelectbox>label,.stNumberInput>label,.stMultiSelect>label,.stSlider>label {
    color:#374151 !important;
    font-size:.78rem !important;
    font-weight:700 !important;
    letter-spacing:.3px !important;
    text-transform:uppercase !important;
}

/* Text inputs */
.stTextInput>div>div>input {
    background:#fff !important;
    border:1.5px solid #e5e7eb !important;
    border-radius:9px !important;
    color:#111827 !important;
    font-size:.88rem !important;
    transition:all .18s ease !important;
}
.stTextInput>div>div>input:focus {
    border-color:#f97316 !important;
    box-shadow:0 0 0 3px rgba(249,115,22,.10) !important;
}

/* Selects */
div[data-baseweb="select"]>div {
    background:#fff !important;
    border:1.5px solid #e5e7eb !important;
    border-radius:9px !important;
    color:#111827 !important;
}
div[data-baseweb="select"]>div:hover { border-color:#f97316 !important; }
.stNumberInput>div>div>input {
    background:#fff !important; border:1.5px solid #e5e7eb !important;
    border-radius:9px !important; color:#111827 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background:#f1f5f9 !important; border-radius:12px !important;
    padding:4px !important; gap:3px !important;
    border:1.5px solid #e2e8f0 !important;
}
.stTabs [data-baseweb="tab"] {
    color:#64748b !important; font-weight:600 !important;
    font-size:.81rem !important; border-radius:9px !important;
    padding:.42rem 1rem !important; transition:all .18s ease !important;
}
.stTabs [data-baseweb="tab"]:hover { background:rgba(249,115,22,.07) !important; }
.stTabs [aria-selected="true"] {
    background:linear-gradient(135deg,#f97316,#ea580c) !important;
    color:#fff !important;
    box-shadow:0 3px 10px rgba(249,115,22,.30) !important;
}

/* ── FIX: Hide Streamlit 1.37+ keyboard_double_arrow_right icon on ALL buttons ──
   Streamlit ≥1.37 injects a Material Icon <span data-testid="stIconMaterial">
   containing the text "keyboard_double_arrow_right" before every button label.
   Hide it globally across all buttons in the entire app. */
[data-testid="stIconMaterial"],
[data-testid="stIconEmoji"],
[data-testid="stBaseButton-content"] > span:first-child:not(:only-child),
button p ~ span[data-testid],
.stButton button > div > span:not([class]) {
    display: none !important;
    width: 0 !important;
    height: 0 !important;
    overflow: hidden !important;
    font-size: 0 !important;
}


    background:#f8fafc !important; border:1.5px solid #e2e8f0 !important;
    border-radius:10px !important; color:#374151 !important;
    font-size:.83rem !important; font-weight:700 !important;
    transition:all .18s ease !important;
}
.streamlit-expanderHeader:hover { border-color:#f97316 !important; }
.streamlit-expanderContent {
    background:#fff !important; border:1.5px solid #e2e8f0 !important;
    border-top:none !important; border-radius:0 0 10px 10px !important;
}

/* Dataframes */
.stDataFrame { border-radius:12px !important; overflow:hidden !important; }
[data-testid="stDataFrameResizable"] {
    background:#fff !important; border:1.5px solid #e5e7eb !important;
    border-radius:12px !important; box-shadow:0 2px 8px rgba(0,0,0,.05) !important;
}

/* Alerts */
.stSuccess{background:#f0fdf4 !important;border-radius:10px !important;border-left:4px solid #16a34a !important;}
.stError  {background:#fff1f2 !important;border-radius:10px !important;border-left:4px solid #dc2626 !important;}
.stWarning{background:#fffbeb !important;border-radius:10px !important;border-left:4px solid #d97706 !important;}
.stInfo   {background:#eff6ff !important;border-radius:10px !important;border-left:4px solid #3b82f6 !important;}

/* Metrics */
[data-testid="metric-container"] {
    background:#fff !important; border:1.5px solid #e5e7eb !important;
    border-radius:14px !important; padding:1rem !important;
    box-shadow:0 2px 8px rgba(0,0,0,.05) !important;
    transition:all .18s ease !important;
}
[data-testid="metric-container"]:hover {
    border-color:#f97316 !important; transform:translateY(-1px) !important;
    box-shadow:0 5px 18px rgba(249,115,22,.12) !important;
}

/* Misc */
hr { border-color:#e5e7eb !important; margin:.8rem 0 !important; }
::-webkit-scrollbar { width:5px; height:5px; }
::-webkit-scrollbar-track { background:#f1f5f9; }
::-webkit-scrollbar-thumb { background:linear-gradient(180deg,#f97316,#ea580c); border-radius:5px; }
.stCheckbox>label { color:#374151 !important; font-weight:600 !important; }
.stProgress>div>div>div {
    background:linear-gradient(90deg,#fb923c,#f97316,#ea580c) !important;
    border-radius:6px !important;
}
[data-testid="stFormSubmitButton"]>button {
    background:linear-gradient(135deg,#f97316,#ea580c) !important;
    color:#fff !important; border:none !important; border-radius:10px !important;
    font-weight:800 !important; padding:.62rem 1.5rem !important;
    box-shadow:0 4px 14px rgba(249,115,22,.34) !important;
}
.main .block-container { padding:1.5rem 2.5rem !important; max-width:100% !important; }
span[data-baseweb="tag"] {
    background:rgba(249,115,22,.08) !important;
    border:1px solid rgba(249,115,22,.30) !important;
    border-radius:8px !important; color:#c2410c !important; font-weight:600 !important;
}
.main h1,.main h2,.main h3 { color:#111827 !important; font-weight:800 !important; }
.main p,.main li { color:#374151 !important; }
.stDownloadButton>button {
    background:linear-gradient(135deg,#059669,#047857) !important;
    color:#fff !important; border:none !important;
    border-radius:10px !important; font-weight:700 !important;
}
.stSpinner>div { border-top-color:#f97316 !important; }
[data-baseweb="popover"] {
    background:#fff !important; border:1.5px solid #e5e7eb !important;
    border-radius:12px !important; box-shadow:0 8px 28px rgba(0,0,0,.10) !important;
}
</style>""", unsafe_allow_html=True)


def _mk(html): st.markdown(html, unsafe_allow_html=True)


def render_sidebar():
    with st.sidebar:

        # ── LOGO ──────────────────────────────────────────────
        _mk(
            '<div style="padding:1.6rem 1rem 1.1rem;border-bottom:1px solid rgba(248,250,252,.10);margin-bottom:.8rem;">'
            '<div style="display:flex;align-items:center;gap:11px;margin-bottom:10px;">'
            '<div style="width:46px;height:46px;border-radius:14px;flex-shrink:0;'
            'background:linear-gradient(135deg,#f97316,#ea580c);'
            'display:flex;align-items:center;justify-content:center;font-size:1.5rem;'
            'box-shadow:0 5px 18px rgba(249,115,22,.46);">🎓</div>'
            '<div>'
            '<div style="font-size:1.1rem;font-weight:900;letter-spacing:-.3px;'
            'background:linear-gradient(135deg,#fde68a,#fb923c);'
            '-webkit-background-clip:text;-webkit-text-fill-color:transparent;">JNTUA CEA</div>'
            '<div style="font-size:.58rem;font-weight:800;letter-spacing:2.2px;'
            'text-transform:uppercase;color:#94a3b8;">Timetable System v4</div>'
            '</div></div>'
            '<div style="height:1.5px;border-radius:2px;'
            'background:linear-gradient(90deg,transparent,#f97316,#fbbf24,transparent);"></div>'
            '</div>'
        )

        # ── MAIN NAVIGATION ───────────────────────────────────
        _mk('<div style="padding:.1rem .9rem .35rem;font-size:.58rem;font-weight:800;'
            'color:#64748b;letter-spacing:2px;text-transform:uppercase;">Navigation</div>')

        def nav_btn(icon, label, key, locked=False, accent="#f97316"):
            active = st.session_state.get("page") == key
            lock_badge = (' <span style="font-size:.58rem;opacity:.7;'
                          'border:1px solid rgba(255,255,255,.2);border-radius:4px;'
                          'padding:1px 4px;">🔒</span>' if locked else "")
            if active:
                _mk(f'<div style="background:rgba(249,115,22,.18);'
                    f'border:1px solid rgba(249,115,22,.50);'
                    f'border-radius:10px;padding:.55rem 1rem;margin:.18rem .1rem;'
                    f'color:#fed7aa;font-weight:700;font-size:.84rem;">'
                    f'{icon}  {label}{lock_badge}</div>')
            else:
                # Render as plain text button label — NO emoji in the button itself
                # to avoid Streamlit prepending keyboard_double_arrow_right icon
                clicked = st.button(
                    label=f"{icon}  {label}" + (" 🔒" if locked else ""),
                    key="nav_" + key,
                    use_container_width=True,
                )
                # Override Streamlit's default button style with CSS targeting the key
                _mk(f'''<style>
                    div[data-testid="stButton"] button[kind="secondary"][data-testid*="nav_{key}"],
                    div[data-testid="stButton"]:has(button[key="nav_{key}"]) button {{
                        background: transparent !important;
                        border: 1px solid rgba(248,250,252,.12) !important;
                        color: #cbd5e1 !important;
                        font-weight: 600 !important;
                        font-size: .84rem !important;
                        border-radius: 10px !important;
                        text-align: left !important;
                        padding: .50rem 1rem !important;
                    }}
                    div[data-testid="stButton"]:has(button[key="nav_{key}"]) button:hover {{
                        background: rgba(248,250,252,.07) !important;
                        border-color: rgba(249,115,22,.35) !important;
                        color: #f1f5f9 !important;
                    }}
                </style>''')
                if clicked:
                    if locked and not is_logged_in():
                        st.session_state["redirect_after"] = key
                        st.session_state["page"] = "login"
                    else:
                        st.session_state["page"] = key
                    st.rerun()

        nav_btn("🏠", "Dashboard",          "dashboard")
        nav_btn("📅", "Generate Timetable", "generate")

        # ── ADMIN PANEL ───────────────────────────────────────
        _mk('<div style="padding:.6rem .9rem .35rem;font-size:.58rem;font-weight:800;'
            'color:#fbbf24;letter-spacing:2px;text-transform:uppercase;margin-top:.2rem;">'
            'Admin Panel</div>')

        nav_btn("📚", "Manage Subjects",      "subjects",     locked=True)
        nav_btn("👨‍🏫", "Manage Faculty",     "faculty",      locked=True)
        nav_btn("🏠", "Manage Rooms",         "rooms",        locked=True)
        nav_btn("📆", "Faculty Availability", "availability", locked=True)
        nav_btn("📤", "CSV Import",           "csv_import",   locked=True)

        # ── REPORTS ───────────────────────────────────────────
        _mk('<div style="padding:.6rem .9rem .35rem;font-size:.58rem;font-weight:800;'
            'color:#818cf8;letter-spacing:2px;text-transform:uppercase;margin-top:.2rem;">'
            'Reports</div>')

        nav_btn("📋", "Generation Logs", "logs", locked=True)

        st.divider()

        # ── AUTH ──────────────────────────────────────────────
        if is_logged_in():
            role      = current_role()
            full_name = st.session_state.get("full_name", "")
            is_super  = role == "superadmin"
            bc  = "#f59e0b" if is_super else "#10b981"
            bbg = "rgba(245,158,11,.10)" if is_super else "rgba(16,185,129,.10)"
            blbl= "⚡ Super Admin" if is_super else "🏛 HOD"
            initials = "".join([w[0].upper() for w in full_name.split()[:2]]) if full_name else "U"

            _mk(
                '<div style="background:rgba(248,250,252,.05);'
                'border:1px solid rgba(248,250,252,.12);border-radius:13px;'
                'padding:.85rem;margin-bottom:.6rem;">'
                '<div style="display:flex;align-items:center;gap:10px;">'
                '<div style="width:40px;height:40px;border-radius:11px;flex-shrink:0;'
                'background:linear-gradient(135deg,#f97316,#ea580c);'
                'display:flex;align-items:center;justify-content:center;'
                'font-size:.86rem;font-weight:900;color:#fff;'
                'box-shadow:0 4px 11px rgba(249,115,22,.40);">' + initials + '</div>'
                '<div style="overflow:hidden;min-width:0;">'
                '<div style="color:#e2e8f0;font-weight:700;font-size:.83rem;'
                'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">'
                + (full_name or "User") + '</div>'
                '<div style="display:inline-block;padding:2px 7px;border-radius:20px;'
                'font-size:.60rem;font-weight:800;margin-top:2px;'
                'background:' + bbg + ';color:' + bc + ';border:1px solid ' + bc + '30;">'
                + blbl + '</div>'
                '</div></div></div>'
            )

            pwd_open = st.session_state.get("show_pwd", False)
            if st.button(("Password (hide)" if pwd_open else "Change Password"), key="pwd_toggle_btn", use_container_width=True):
                st.session_state["show_pwd"] = not pwd_open

            if st.session_state.get("show_pwd", False):
                with st.form("pwd_form", clear_on_submit=True):
                    old_pwd = st.text_input("Current Password", type="password")
                    new_pwd = st.text_input("New Password", type="password")
                    cnf_pwd = st.text_input("Confirm Password", type="password")
                    if st.form_submit_button("Update Password", use_container_width=True):
                        from auth.security import change_password
                        if new_pwd != cnf_pwd:
                            st.error("Passwords don't match!")
                        else:
                            res = change_password(st.session_state["user_id"], old_pwd, new_pwd)
                            if "error" in res:
                                st.error(res["error"])
                            else:
                                st.success("Password updated!")
                                st.session_state["show_pwd"] = False

            st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
            if st.button("Sign Out", use_container_width=True, key="logout_btn"):
                logout_user()
                st.session_state["page"]     = "dashboard"
                st.session_state["show_pwd"] = False
                st.rerun()

        else:
            _mk('<div style="text-align:center;padding:.85rem;'
                'background:rgba(248,250,252,.04);'
                'border:1px solid rgba(248,250,252,.10);border-radius:12px;margin-bottom:.5rem;">'
                '<div style="font-size:1.3rem;margin-bottom:4px;">🔐</div>'
                '<div style="color:#94a3b8;font-size:.75rem;font-weight:600;line-height:1.5;">'
                'Admin access required<br>to manage data</div>'
                '</div>')
            if st.button("Admin Login", use_container_width=True, key="sidebar_login"):
                st.session_state["page"] = "login"
                st.rerun()

        # ── FOOTER ────────────────────────────────────────────
        _mk('<div style="margin-top:1.5rem;padding:.7rem .5rem;'
            'border-top:1px solid rgba(248,250,252,.08);text-align:center;">'
            '<div style="display:inline-flex;align-items:center;gap:5px;'
            'background:rgba(248,250,252,.04);border:1px solid rgba(248,250,252,.08);'
            'border-radius:7px;padding:3px 9px;margin-bottom:4px;">'
            '<div style="width:6px;height:6px;border-radius:50%;background:#10b981;'
            'box-shadow:0 0 6px rgba(16,185,129,.60);"></div>'
            '<span style="font-size:.60rem;color:#64748b;font-weight:700;">System Online</span>'
            '</div>'
            '<div style="font-size:.59rem;color:#475569;">R23 (Y1–Y3) · R21 (Y4) · v4.0</div>'
            '<div style="font-size:.57rem;color:#334155;margin-top:2px;">JNTUA CEA Anantapur</div>'
            '</div>')


# ── RENDER ─────────────────────────────────────────────────────────
render_sidebar()

page = st.session_state.get("page", "dashboard")
protected_pages = ("subjects","faculty","rooms","availability","csv_import","logs")

if page in protected_pages and not is_logged_in():
    st.session_state["redirect_after"] = page
    page = "login"

if page == "login":
    login.show()
    if is_logged_in() and "redirect_after" in st.session_state:
        st.session_state["page"] = st.session_state.pop("redirect_after")
        st.rerun()
elif page == "dashboard":    dashboard.show()
elif page == "generate":     generate.show()
elif page == "subjects":     manage_subjects.show()
elif page == "faculty":      manage_faculty.show()
elif page == "rooms":        manage_rooms.show()
elif page == "availability": faculty_availability.show()
elif page == "csv_import":   csv_import.show()
elif page == "logs":         logs.show()
else:                        dashboard.show()
