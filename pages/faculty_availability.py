"""Faculty Availability Manager — Day×Period Matrix"""
import streamlit as st
from database.db import fetchall, fetchone, execute, executemany
from auth.security import require_login, current_role, current_dept_id

DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]
SLOTS = ["9:30-10:30","10:30-11:30","11:30-12:30","1:30-2:30","2:30-3:30","3:30-4:30"]

def get_availability(faculty_id):
    rows = fetchall("SELECT day,time_slot,available FROM faculty_availability WHERE faculty_id=?", (faculty_id,))
    avail = {}
    for r in rows:
        avail[(r["day"], r["time_slot"])] = bool(r["available"])
    return avail

def save_availability(faculty_id, avail_dict):
    execute("DELETE FROM faculty_availability WHERE faculty_id=?", (faculty_id,))
    rows = [(faculty_id, day, slot, 1 if avail else 0) for (day, slot), avail in avail_dict.items()]
    executemany("INSERT INTO faculty_availability(faculty_id,day,time_slot,available) VALUES(?,?,?,?)", rows)

def _mk(html): st.markdown(html, unsafe_allow_html=True)

def show():
    require_login()
    role    = current_role()
    dept_id = current_dept_id()

    _mk("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:0.5rem;">
    <div style="width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,#0891b2,#0e7490);
    display:flex;align-items:center;justify-content:center;font-size:1.3rem;
    box-shadow:0 4px 14px rgba(8,145,178,0.38);">📆</div>
    <div><div style="font-size:1.6rem;font-weight:900;color:#1c0a00;letter-spacing:-0.5px;">
    Faculty Availability</div>
    <div style="font-size:0.78rem;color:#0891b2;font-weight:500;">
    Day-wise &amp; period-wise availability matrix · Respected strictly during generation</div>
    </div></div>
    <div style="height:2px;border-radius:2px;margin-bottom:1.2rem;
    background:linear-gradient(90deg,#0891b2,#0e7490,transparent);opacity:0.65;"></div>
    """)

    if role == "superadmin":
        depts = fetchall("SELECT id,code,name FROM departments ORDER BY code")
        dept_map = {f"{d['code']} — {d['name']}": d["id"] for d in depts}
        sel = st.selectbox("Department", list(dept_map.keys()))
        filter_dept_id = dept_map[sel]
    else:
        dept_info = fetchone("SELECT id,code,name FROM departments WHERE id=?", (dept_id,))
        filter_dept_id = dept_id
        st.info(f"Department: **{dept_info['name']}**")

    faculty_list = fetchall("SELECT id,emp_id,name,designation FROM faculty WHERE dept_id=? AND is_active=1 ORDER BY name", (filter_dept_id,))
    if not faculty_list:
        st.warning("No active faculty in this department.")
        return

    fac_map = {f"{f['name']} ({f['emp_id']})": f["id"] for f in faculty_list}
    selected_fac = st.selectbox("Select Faculty Member", list(fac_map.keys()))
    fac_id = fac_map[selected_fac]

    avail = get_availability(fac_id)
    if not avail:
        # Default: all available
        avail = {(d,s): True for d in DAYS for s in SLOTS}

    st.markdown("### Availability Matrix")
    _mk("""<div style="background:#f0f9ff;border:1.5px solid #bae6fd;border-radius:10px;
    padding:0.75rem 1rem;margin-bottom:1rem;font-size:0.82rem;color:#0369a1;font-weight:600;">
    ✅ Checked = Available &nbsp;&nbsp; ❌ Unchecked = Unavailable (will not be assigned during generation)</div>""")

    new_avail = {}
    col_headers = ["Time Slot"] + DAYS
    header_html = "<div style='display:grid;grid-template-columns:120px " + " ".join(["1fr"]*6) + ";gap:4px;margin-bottom:4px;'>"
    for h in col_headers:
        header_html += f"<div style='font-size:0.72rem;font-weight:800;color:#92400e;text-align:center;padding:4px;'>{h}</div>"
    header_html += "</div>"
    _mk(header_html)

    for slot in SLOTS:
        cols = st.columns([1.5] + [1]*6)
        with cols[0]:
            st.markdown(f"<div style='font-size:0.78rem;font-weight:700;color:#374151;padding-top:8px;'>{slot}</div>", unsafe_allow_html=True)
        for i, day in enumerate(DAYS):
            with cols[i+1]:
                key = f"av_{fac_id}_{day}_{slot}"
                checked = avail.get((day, slot), True)
                val = st.checkbox("", value=checked, key=key, label_visibility="collapsed")
                new_avail[(day, slot)] = val

    col1, col2, col3 = st.columns([1,1,3])
    with col1:
        if st.button("💾 Save Availability", use_container_width=True, type="primary"):
            save_availability(fac_id, new_avail)
            st.success(f"✅ Availability saved for {selected_fac}")
    with col2:
        if st.button("✅ Mark All Available", use_container_width=True):
            save_availability(fac_id, {(d,s): True for d in DAYS for s in SLOTS})
            st.rerun()

    # Summary
    available_count = sum(1 for v in new_avail.values() if v)
    total_slots = len(DAYS) * len(SLOTS)
    pct = int(available_count/total_slots*100)
    st.progress(pct/100)
    st.caption(f"{available_count}/{total_slots} slots available ({pct}%)")
