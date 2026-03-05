"""Manage Rooms — Enhanced with capacity"""
import streamlit as st
from database.db import fetchall, fetchone, execute
from auth.security import is_logged_in, current_role

BRANCHES_Y1   = ["CSE","CSE-SS","CSE-AIML","ECE","ECE-SS","CIVIL","MECH","EEE","CHEMICAL"]
BRANCHES_Y234 = ["CSE","ECE","CIVIL","MECH","EEE","CHEMICAL"]

def get_branches(year): return BRANCHES_Y1 if year == 1 else BRANCHES_Y234
def load_rooms(year, sem): return {r["branch"]: r for r in fetchall("SELECT * FROM room_assignments WHERE year=? AND semester=? ORDER BY branch", (year,sem))}

def save_room(year, sem, branch, classroom, lab_room, capacity):
    ex = fetchone("SELECT id FROM room_assignments WHERE year=? AND semester=? AND branch=?", (year,sem,branch))
    if ex:
        execute("UPDATE room_assignments SET classroom=?,lab_room=?,capacity=?,updated_at=datetime('now') WHERE year=? AND semester=? AND branch=?",
                (classroom,lab_room,capacity,year,sem,branch))
    else:
        execute("INSERT INTO room_assignments(year,semester,branch,classroom,lab_room,capacity) VALUES(?,?,?,?,?,?)",
                (year,sem,branch,classroom,lab_room,capacity))

def _mk(html): st.markdown(html, unsafe_allow_html=True)

def show():
    if not is_logged_in():
        _mk('<div style="text-align:center;padding:3rem;"><div style="font-size:3rem;">🔐</div>'
            '<div style="font-size:1.1rem;font-weight:700;color:#374151;margin-top:.5rem;">Admin Login Required</div></div>')
        return

    _mk("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:0.5rem;">
    <div style="width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,#7c3aed,#6d28d9);
    display:flex;align-items:center;justify-content:center;font-size:1.3rem;
    box-shadow:0 4px 14px rgba(124,58,237,0.38);">🏠</div>
    <div><div style="font-size:1.6rem;font-weight:900;color:#111827;letter-spacing:-0.5px;">
    Manage Room Assignments</div>
    <div style="font-size:0.78rem;color:#7c3aed;font-weight:500;">
    Assign permanent classroom &amp; lab per branch · Used automatically during generation</div>
    </div></div>
    <div style="height:2px;border-radius:2px;margin-bottom:1.2rem;
    background:linear-gradient(90deg,#7c3aed,#a78bfa,transparent);opacity:0.65;"></div>
    """)

    c1, c2 = st.columns(2)
    with c1: year     = st.selectbox("Academic Year", [1,2,3,4], key="rm_year")
    with c2: semester = st.selectbox("Semester",      [1,2],     key="rm_sem")

    regulation = "R21" if year == 4 else "R23"
    branches   = get_branches(year)
    db_rooms   = load_rooms(year, semester)

    _mk(f'<div style="background:#f5f3ff;border:1.5px solid #c4b5fd;border-radius:9px;'
        f'padding:.6rem 1rem;margin-bottom:1rem;font-size:.83rem;color:#5b21b6;font-weight:600;">'
        f'📋 Year {year} · Semester {semester} · {regulation} · {len(branches)} branches</div>')

    st.markdown("### Room Assignments")
    for branch in branches:
        existing = db_rooms.get(branch)
        classroom = existing["classroom"] if existing else ""
        lab_room  = existing["lab_room"]  if existing else ""
        capacity  = existing.get("capacity", 60) if existing else 60
        status_label = "SET" if existing else "NOT SET"
        status_color = "#059669" if existing else "#dc2626"
        status_bg    = "#f0fdf4" if existing else "#fff1f2"
        status_border= "#86efac" if existing else "#fca5a5"

        # Card header — plain HTML, no st.expander
        _mk(f"""<div style="background:{status_bg};border:1.5px solid {status_border};
        border-radius:10px 10px 0 0;padding:.6rem 1rem;margin-top:.6rem;
        display:flex;align-items:center;gap:10px;">
        <span style="font-size:.72rem;font-weight:800;padding:2px 9px;border-radius:20px;
        background:white;color:{status_color};border:1px solid {status_border};">{status_label}</span>
        <span style="font-weight:800;font-size:.92rem;color:#111827;">{branch}</span>
        </div>""")

        with st.form(f"room_form_{year}_{semester}_{branch}", clear_on_submit=False):
            col1, col2, col3 = st.columns(3)
            with col1:
                new_cls = st.text_input("Classroom", value=classroom, placeholder="e.g. CS-101", key=f"cls_{branch}")
            with col2:
                new_lab = st.text_input("Lab Room",  value=lab_room,  placeholder="e.g. CS-LAB1", key=f"lab_{branch}")
            with col3:
                new_cap = st.number_input("Capacity", 10, 300, int(capacity), step=10, key=f"cap_{branch}")
            save_col, del_col = st.columns(2)
            with save_col:
                if st.form_submit_button("Save", use_container_width=True):
                    if not new_cls or not new_lab:
                        st.error("Both classroom and lab are required.")
                    else:
                        save_room(year, semester, branch, new_cls.strip(), new_lab.strip(), new_cap)
                        st.success(f"{branch} rooms saved!"); st.rerun()
            with del_col:
                if existing:
                    if st.form_submit_button("Remove", use_container_width=True):
                        execute("DELETE FROM room_assignments WHERE year=? AND semester=? AND branch=?", (year, semester, branch))
                        st.rerun()

    # Summary table
    st.markdown("### 📊 Summary")
    rows = []
    for b in branches:
        ex = db_rooms.get(b)
        rows.append({"Branch": b, "Classroom": ex["classroom"] if ex else "—",
                     "Lab": ex["lab_room"] if ex else "—",
                     "Capacity": ex.get("capacity",60) if ex else "—",
                     "Status": "✅ Set" if ex else "⭕ Not Set"})
    import pandas as pd
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
