"""Dashboard — Professional Hackathon Grade"""
import streamlit as st
from database.db import fetchone, fetchall
from auth.security import current_role, current_dept_id
from datetime import datetime
import os

def _mk(html): st.markdown(html, unsafe_allow_html=True)

COLORS = [
    ("#f97316","#ea580c","rgba(249,115,22,.14)"),
    ("#fbbf24","#d97706","rgba(251,191,36,.14)"),
    ("#fb7185","#e11d48","rgba(251,113,133,.14)"),
    ("#059669","#047857","rgba(5,150,105,.14)"),
    ("#0891b2","#0e7490","rgba(8,145,178,.14)"),
    ("#6366f1","#4f46e5","rgba(99,102,241,.14)"),
]

def _stat_card(icon, value, label, gf, gt, glow):
    return (
        f'<div style="background:#fff;border-radius:15px;padding:1.1rem 1rem;'
        f'text-align:center;border:1.5px solid rgba(0,0,0,.06);box-shadow:0 3px 14px rgba(0,0,0,.06);">'
        f'<div style="position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,{gf},{gt});border-radius:15px 15px 0 0;"></div>'
        f'<div style="width:44px;height:44px;margin:0 auto .55rem;border-radius:12px;'
        f'background:linear-gradient(135deg,{gf},{gt});'
        f'display:flex;align-items:center;justify-content:center;'
        f'font-size:1.2rem;box-shadow:0 4px 12px {glow};">{icon}</div>'
        f'<div style="font-size:2rem;font-weight:900;letter-spacing:-1px;'
        f'background:linear-gradient(135deg,{gf},{gt});'
        f'-webkit-background-clip:text;-webkit-text-fill-color:transparent;">{value}</div>'
        f'<div style="font-size:.68rem;font-weight:700;color:#6b7280;text-transform:uppercase;'
        f'letter-spacing:.6px;margin-top:.3rem;">{label}</div>'
        f'</div>'
    )

def _section_header(icon, title, subtitle=""):
    sub = f'<div style="color:#6b7280;font-size:.73rem;margin-top:1px;">{subtitle}</div>' if subtitle else ""
    _mk(
        f'<div style="display:flex;align-items:center;gap:9px;margin:1.5rem 0 .65rem;">'
        f'<div style="width:34px;height:34px;border-radius:9px;'
        f'background:linear-gradient(135deg,#f97316,#ea580c);'
        f'display:flex;align-items:center;justify-content:center;'
        f'font-size:.95rem;box-shadow:0 3px 10px rgba(249,115,22,.34);">{icon}</div>'
        f'<div><div style="font-size:.98rem;font-weight:800;color:#111827;">{title}</div>{sub}</div></div>'
        f'<div style="height:1.5px;border-radius:2px;margin-bottom:.8rem;'
        f'background:linear-gradient(90deg,#f97316,#fbbf24,#fb7185,transparent);opacity:.55;"></div>'
    )

def show():
    role      = current_role()
    dept_id   = current_dept_id()
    full_name = st.session_state.get("full_name","User")

    if not st.session_state.get("logged_in", False):
        _public_dashboard()
        return

    # Greeting banner
    hour = datetime.now().hour
    greeting, g_icon = (("Good Morning","🌅") if hour<12 else ("Good Afternoon","☀") if hour<17 else ("Good Evening","🌙"))
    role_display = "Super Admin" if role=="superadmin" else "HOD"
    role_color   = "#f59e0b"     if role=="superadmin" else "#10b981"

    _mk(
        f'<div style="background:linear-gradient(135deg,#fff 0%,#fffbf5 100%);'
        f'border:1.5px solid rgba(249,115,22,.14);border-radius:18px;'
        f'padding:1.5rem 2rem;margin-bottom:1.2rem;position:relative;overflow:hidden;'
        f'box-shadow:0 4px 22px rgba(249,115,22,.07);">'
        f'<div style="position:absolute;top:0;left:0;right:0;height:3px;border-radius:18px 18px 0 0;'
        f'background:linear-gradient(90deg,#f97316,#fbbf24,#fb7185,#6366f1);"></div>'
        f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:1rem;">'
        f'<div><div style="font-size:.73rem;color:#f97316;font-weight:800;letter-spacing:1.5px;'
        f'text-transform:uppercase;margin-bottom:3px;">{g_icon} {greeting}</div>'
        f'<div style="font-size:1.55rem;font-weight:900;letter-spacing:-.6px;'
        f'background:linear-gradient(135deg,#111827,#374151);'
        f'-webkit-background-clip:text;-webkit-text-fill-color:transparent;">'
        f'Welcome back, {full_name}</div>'
        f'<div style="color:#6b7280;font-size:.78rem;margin-top:3px;">Logged in as '
        f'<span style="color:{role_color};font-weight:800;">{role_display}</span></div>'
        f'</div>'
        f'<div style="background:#f1f5f9;border:1.5px solid #e2e8f0;border-radius:12px;'
        f'padding:.55rem 1rem;text-align:center;min-width:80px;">'
        f'<div style="font-size:1.1rem;font-weight:900;color:#374151;">{datetime.now().strftime("%d %b")}</div>'
        f'<div style="font-size:.62rem;color:#9ca3af;font-weight:700;text-transform:uppercase;">'
        f'{datetime.now().strftime("%A")}</div>'
        f'</div></div></div>'
    )

    if role == "superadmin":
        _superadmin_view()
    else:
        _hod_view(dept_id)

    # Quick actions
    _section_header("🚀","Quick Actions","Navigate to key areas")
    qc1,qc2,qc3,qc4,qc5 = st.columns(5)
    actions = [
        (qc1,"📚","Subjects","Manage course subjects","subjects",COLORS[5]),
        (qc2,"👨‍🏫","Faculty","Workload & assignments","faculty",COLORS[3]),
        (qc3,"🏠","Rooms","Room assignments","rooms",COLORS[1]),
        (qc4,"📅","Generate","AI timetable generation","generate",COLORS[0]),
        (qc5,"📋","Logs","View generation history","logs",COLORS[4]),
    ]
    for col,ico,ttl,dsc,key,theme in actions:
        with col:
            col.markdown(
                f'<div style="background:#fff;border-radius:13px;padding:1rem;text-align:center;'
                f'border:1.5px solid rgba(0,0,0,.06);box-shadow:0 2px 10px rgba(0,0,0,.05);">'
                f'<div style="font-size:1.5rem;margin-bottom:.35rem;">{ico}</div>'
                f'<div style="font-size:.85rem;font-weight:800;color:{theme[0]};">{ttl}</div>'
                f'<div style="font-size:.70rem;color:#9ca3af;">{dsc}</div></div>',
                unsafe_allow_html=True)
            with st.form(key=f"qa_form_{key}", clear_on_submit=False):
                if st.form_submit_button("Open", use_container_width=True):
                    st.session_state["page"] = key; st.rerun()

def _superadmin_view():
    tf = fetchone("SELECT COUNT(*) as c FROM faculty WHERE is_active=1")
    ts = fetchone("SELECT COUNT(*) as c FROM subjects WHERE is_active=1")
    td = fetchone("SELECT COUNT(*) as c FROM departments")
    tu = fetchone("SELECT COUNT(*) as c FROM users WHERE is_active=1")
    tr = fetchone("SELECT COUNT(*) as c FROM room_assignments")
    tt = fetchone("SELECT COUNT(DISTINCT branch||year||semester) as c FROM timetable_slots")
    lg = fetchone("SELECT COUNT(*) as c FROM generation_logs")

    cols = st.columns(6)
    for col,(ico,val,lbl,ci) in zip(cols,[
        ("🏛",td["c"],"Departments",0),
        ("👨‍🏫",tf["c"],"Active Faculty",3),
        ("📚",ts["c"],"Subjects",1),
        ("👥",tu["c"],"System Users",2),
        ("🏠",tr["c"],"Rooms Set",4),
        ("📅",tt["c"],"Timetables",5),
    ]):
        col.markdown('<div style="position:relative;">' + _stat_card(ico,val,lbl,*COLORS[ci]) + '</div>', unsafe_allow_html=True)

    _mk("<br>")

    # System health
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "jntua.db")
    db_mb   = round(os.path.getsize(db_path)/1024/1024,2) if os.path.exists(db_path) else 0
    last_gen= fetchone("SELECT MAX(generated_at) as g FROM timetable_slots")
    lg_time = last_gen["g"][:16] if last_gen and last_gen["g"] else "Never"
    last_log= fetchone("SELECT status,soft_score,execution_time FROM generation_logs ORDER BY created_at DESC LIMIT 1")

    _mk(
        '<div style="background:#fff;border:1.5px solid #e5e7eb;border-radius:13px;'
        'padding:.8rem 1.2rem;margin:.6rem 0;display:flex;gap:2rem;flex-wrap:wrap;align-items:center;">'
        '<div style="display:flex;align-items:center;gap:6px;">'
        '<div style="width:8px;height:8px;background:#10b981;border-radius:50%;'
        'box-shadow:0 0 7px rgba(16,185,129,.60);"></div>'
        '<span style="color:#374151;font-size:.76rem;font-weight:700;">System Online</span>'
        '</div>'
        f'<span style="color:#6b7280;font-size:.76rem;font-weight:600;">💾 DB: <b style="color:#374151;">{db_mb} MB</b></span>'
        f'<span style="color:#6b7280;font-size:.76rem;font-weight:600;">⚡ Last Gen: <b style="color:#374151;">{lg_time}</b></span>'
        f'<span style="color:#6b7280;font-size:.76rem;font-weight:600;">🤖 Model: <b style="color:#059669;">Groq LLaMA 3.3 70B</b></span>'
        + (f'<span style="color:#6b7280;font-size:.76rem;font-weight:600;">🎯 Last Score: <b style="color:#f97316;">{last_log["soft_score"]}/100</b></span>' if last_log and last_log["soft_score"] else "")
        + '</div>'
    )

    # Recent logs
    _section_header("📋","Recent Generation Logs","Last 5 runs")
    recent_logs = fetchall("SELECT * FROM generation_logs ORDER BY created_at DESC LIMIT 5")
    if recent_logs:
        for log in recent_logs:
            icon = "✅" if log["status"]=="success" else ("⚠️" if log["status"]=="partial" else "❌")
            color = "#059669" if log["status"]=="success" else ("#d97706" if log["status"]=="partial" else "#dc2626")
            bg    = "#f0fdf4" if log["status"]=="success" else ("#fffbeb" if log["status"]=="partial" else "#fff1f2")
            _mk(
                f'<div style="background:{bg};border:1.5px solid {color}30;border-radius:10px;'
                f'padding:.6rem 1rem;margin-bottom:.3rem;display:flex;align-items:center;gap:12px;flex-wrap:wrap;">'
                f'<span style="font-size:1.1rem;">{icon}</span>'
                f'<span style="font-size:.8rem;font-weight:700;color:#111827;">'
                f'Y{log["year"]} S{log["semester"]} · {log["branches"] or "—"}</span>'
                f'<span style="font-size:.75rem;color:#6b7280;">{(log["created_at"] or "")[:16]}</span>'
                f'<span style="font-size:.75rem;color:{color};font-weight:700;">{log["status"].capitalize()}</span>'
                + (f'<span style="font-size:.72rem;color:#374151;">⚡ {log["execution_time"]:.1f}s</span>' if log["execution_time"] else "")
                + (f'<span style="font-size:.72rem;color:#374151;">🎯 {log["soft_score"]}/100</span>' if log["soft_score"] else "")
                + '</div>'
            )

    # Dept summary
    _section_header("📊","Department Summary","Faculty and subjects per department")
    import pandas as pd
    dept_stats = fetchall(
        "SELECT d.code,d.name,"
        "COUNT(DISTINCT CASE WHEN f.is_active=1 THEN f.id END) as faculty_count,"
        "COUNT(DISTINCT CASE WHEN s.is_active=1 THEN s.id END) as subject_count "
        "FROM departments d "
        "LEFT JOIN faculty f ON f.dept_id=d.id "
        "LEFT JOIN subjects s ON s.dept_id=d.id "
        "GROUP BY d.id ORDER BY d.code"
    )
    if dept_stats:
        df = pd.DataFrame(dept_stats)
        df.columns = ["Code","Department","Active Faculty","Active Subjects"]
        st.dataframe(df, use_container_width=True, hide_index=True)

def _hod_view(dept_id):
    dept = fetchone("SELECT * FROM departments WHERE id=?", (dept_id,))
    if not dept: return
    _mk(f'<div style="background:#fff;border:1.5px solid rgba(249,115,22,.18);border-radius:14px;'
        f'padding:.9rem 1.2rem;margin-bottom:1rem;display:flex;align-items:center;gap:12px;">'
        f'<div style="width:46px;height:46px;border-radius:12px;'
        f'background:linear-gradient(135deg,#f97316,#ea580c);'
        f'display:flex;align-items:center;justify-content:center;font-size:1.4rem;">🏛</div>'
        f'<div><div style="font-size:1.1rem;font-weight:900;color:#111827;">{dept["name"]}</div>'
        f'<div style="font-size:.78rem;font-weight:700;color:#f97316;">{dept["code"]} Department</div>'
        f'</div></div>')
    fc = fetchone("SELECT COUNT(*) as c FROM faculty WHERE dept_id=? AND is_active=1", (dept_id,))
    sc = fetchone("SELECT COUNT(*) as c FROM subjects WHERE dept_id=? AND is_active=1", (dept_id,))
    c1,c2 = st.columns(2)
    c1.markdown('<div style="position:relative;">' + _stat_card("👨‍🏫",fc["c"],"Active Faculty",*COLORS[3]) + '</div>', unsafe_allow_html=True)
    c2.markdown('<div style="position:relative;">' + _stat_card("📚",sc["c"],"Active Subjects",*COLORS[1]) + '</div>', unsafe_allow_html=True)

def _public_dashboard():
    _mk(
        '<div style="background:linear-gradient(135deg,#fff 0%,#fffbf5 60%,#fff8f0 100%);'
        'border:1.5px solid rgba(249,115,22,.16);border-radius:22px;'
        'padding:2.5rem 2.2rem;margin-bottom:2rem;position:relative;overflow:hidden;'
        'box-shadow:0 8px 36px rgba(249,115,22,.08);">'
        '<div style="position:absolute;top:0;left:0;right:0;height:4px;border-radius:22px 22px 0 0;'
        'background:linear-gradient(90deg,#f97316,#fbbf24,#fb7185,#6366f1,#f97316);"></div>'
        '<div style="text-align:center;">'
        '<div style="font-size:2.8rem;margin-bottom:.5rem;">🎓</div>'
        '<div style="font-size:1.9rem;font-weight:900;letter-spacing:-.7px;'
        'background:linear-gradient(135deg,#ea580c,#d97706,#f97316);'
        '-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:.4rem;">'
        'JNTUA CEA Timetable System</div>'
        '<div style="color:#6b7280;font-size:.88rem;max-width:480px;margin:0 auto;line-height:1.65;">'
        'Automated AI-powered scheduling for<br>'
        '<span style="font-weight:700;color:#c2410c;">Jawaharlal Nehru Technological University Anantapur</span>'
        '</div>'
        '<div style="display:inline-flex;align-items:center;gap:7px;margin-top:1rem;'
        'background:#fff;border:1.5px solid rgba(249,115,22,.20);'
        'border-radius:30px;padding:5px 15px;box-shadow:0 2px 8px rgba(249,115,22,.09);">'
        '<div style="width:7px;height:7px;background:#10b981;border-radius:50%;'
        'box-shadow:0 0 6px rgba(16,185,129,.60);"></div>'
        '<span style="font-size:.75rem;font-weight:700;color:#c2410c;">System Active</span>'
        '</div></div></div>'
    )

    # Stats
    try:
        d = fetchone("SELECT COUNT(*) as c FROM departments")
        f = fetchone("SELECT COUNT(*) as c FROM faculty WHERE is_active=1")
        s = fetchone("SELECT COUNT(*) as c FROM subjects WHERE is_active=1")
        t = fetchone("SELECT COUNT(DISTINCT branch||year||semester) as c FROM timetable_slots")
        c1,c2,c3,c4 = st.columns(4)
        for col,ico,val,lbl,ci in [(c1,"🏛",d["c"],"Departments",0),(c2,"👨‍🏫",f["c"],"Faculty",3),(c3,"📚",s["c"],"Subjects",1),(c4,"📅",t["c"],"Timetables",5)]:
            col.markdown('<div style="position:relative;">' + _stat_card(ico,val,lbl,*COLORS[ci]) + '</div>', unsafe_allow_html=True)
    except: pass

    _mk("<br>")
    _section_header("✨","System Capabilities")

    features = [
        ("🤖","AI-Powered","Groq LLaMA 3.3 70B generates conflict-free timetables in seconds",COLORS[0]),
        ("⛔","Zero Hard Violations","Faculty clashes, room clashes, and lunch blocks strictly enforced",COLORS[2]),
        ("🎯","Soft Optimization","Minimize consecutive classes, distribute subjects evenly across week",COLORS[5]),
        ("📆","Availability Matrix","Faculty day/period availability strictly respected during generation",COLORS[4]),
        ("📋","Generation Logs","Full audit trail with timestamps, execution time, and scores",COLORS[3]),
        ("📤","CSV Import","Bulk upload faculty and subjects via CSV with validation",COLORS[1]),
    ]
    r1 = st.columns(3)
    r2 = st.columns(3)
    for i,(ico,ttl,dsc,theme) in enumerate(features):
        (r1+r2)[i].markdown(
            f'<div style="background:#fff;border-radius:13px;padding:1.1rem;'
            f'border:1.5px solid rgba(0,0,0,.06);box-shadow:0 2px 10px rgba(0,0,0,.05);margin-bottom:.6rem;">'
            f'<div style="font-size:1.4rem;margin-bottom:.45rem;">{ico}</div>'
            f'<div style="font-size:.86rem;font-weight:800;color:{theme[0]};margin-bottom:.2rem;">{ttl}</div>'
            f'<div style="font-size:.73rem;color:#6b7280;line-height:1.5;">{dsc}</div>'
            f'</div>', unsafe_allow_html=True)

    _mk("<br>")
    _section_header("🚀","Get Started")
    c1,c2 = st.columns(2)
    with c1:
        _mk('<div style="background:#fff;border-radius:14px;padding:1.2rem;text-align:center;'
            'border:1.5px solid rgba(249,115,22,.18);box-shadow:0 4px 16px rgba(249,115,22,.08);">'
            '<div style="font-size:1.7rem;margin-bottom:.4rem;">📅</div>'
            '<div style="font-size:.92rem;font-weight:800;color:#c2410c;margin-bottom:.2rem;">Generate Timetable</div>'
            '<div style="font-size:.75rem;color:#6b7280;">AI-powered conflict-free scheduling</div></div>')
        with st.form("pub_gen_form"):
            if st.form_submit_button("Open Generator", use_container_width=True):
                st.session_state["page"] = "generate"; st.rerun()
    with c2:
        _mk('<div style="background:#fff;border-radius:14px;padding:1.2rem;text-align:center;'
            'border:1.5px solid rgba(99,102,241,.18);box-shadow:0 4px 16px rgba(99,102,241,.08);">'
            '<div style="font-size:1.7rem;margin-bottom:.4rem;">🔑</div>'
            '<div style="font-size:.92rem;font-weight:800;color:#4f46e5;margin-bottom:.2rem;">Admin Login</div>'
            '<div style="font-size:.75rem;color:#6b7280;">Manage data and view reports</div></div>')
        with st.form("pub_login_form"):
            if st.form_submit_button("Admin Login", use_container_width=True):
                st.session_state["page"] = "login"; st.rerun()

    _mk("<br>")
    _section_header("🧪","Demo Credentials")
    dc1,dc2 = st.columns(2)
    with dc1:
        _mk('<div style="background:#fff;border-radius:12px;padding:1rem;'
            'border:1.5px solid rgba(249,115,22,.18);">'
            '<div style="font-size:.85rem;font-weight:800;color:#c2410c;margin-bottom:.5rem;">⚡ Super Admin</div>'
            '<div style="font-size:.76rem;color:#374151;line-height:2;">'
            '<b>Username:</b> admin<br><b>Password:</b> admin123</div></div>')
    with dc2:
        _mk('<div style="background:#fff;border-radius:12px;padding:1rem;'
            'border:1.5px solid rgba(251,191,36,.25);">'
            '<div style="font-size:.85rem;font-weight:800;color:#92400e;margin-bottom:.5rem;">🏛 HOD Login</div>'
            '<div style="font-size:.76rem;color:#374151;line-height:2;">'
            '<b>Username:</b> cse_hod<br><b>Password:</b> hod123</div></div>')
