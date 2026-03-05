"""Manage Faculty Page — Professional Enhanced"""
import streamlit as st
import pandas as pd
from database.db import fetchall, fetchone, execute
from auth.security import require_login, current_role, current_dept_id

DESIGNATIONS = ["Professor","Associate Professor","Assistant Professor","Senior Assistant Professor","Lab Instructor"]

def _mk(html): st.markdown(html, unsafe_allow_html=True)

def page_header(title, subtitle, color="#f97316"):
    _mk(f"""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:0.5rem;">
    <div style="width:42px;height:42px;border-radius:12px;
    background:linear-gradient(135deg,{color},{color}cc);
    display:flex;align-items:center;justify-content:center;font-size:1.3rem;
    box-shadow:0 4px 14px {color}60;">👨‍🏫</div>
    <div><div style="font-size:1.6rem;font-weight:900;color:#111827;letter-spacing:-0.5px;">{title}</div>
    <div style="font-size:0.78rem;color:{color};font-weight:500;">{subtitle}</div>
    </div></div>
    <div style="height:2px;border-radius:2px;margin-bottom:1.2rem;
    background:linear-gradient(90deg,{color},#fbbf24,transparent);opacity:0.65;"></div>
    """)

def show():
    require_login()
    role    = current_role()
    dept_id = current_dept_id()

    page_header("Manage Faculty", "Add, edit, and control faculty workload limits")

    if role == "superadmin":
        depts = fetchall("SELECT id,code,name FROM departments ORDER BY code")
        dept_map = {f"{d['code']} — {d['name']}": d["id"] for d in depts}
        sel = st.selectbox("Select Department", list(dept_map.keys()))
        filter_dept_id = dept_map[sel]
        dept_info = fetchone("SELECT * FROM departments WHERE id=?", (filter_dept_id,))
    else:
        dept_info = fetchone("SELECT * FROM departments WHERE id=?", (dept_id,))
        filter_dept_id = dept_id
        _mk(f'<div style="background:#eff6ff;border:1.5px solid #bfdbfe;border-radius:9px;'
            f'padding:.6rem 1rem;margin-bottom:.8rem;font-size:.83rem;color:#1e40af;font-weight:600;">'
            f'🏛 Department: {dept_info["name"]}</div>')

    if not dept_info:
        st.error("Department not found"); return

    faculty = fetchall("""
        SELECT f.*, d.code as dept_code, d.name as dept_name
        FROM faculty f JOIN departments d ON f.dept_id=d.id
        WHERE f.dept_id=? ORDER BY f.is_active DESC, f.designation, f.name
    """, (filter_dept_id,))

    active_count   = sum(1 for f in faculty if f["is_active"])
    inactive_count = len(faculty) - active_count

    c1, c2, c3 = st.columns(3)
    for col, val, lbl, color in [
        (c1, len(faculty), "Total Faculty", "#1d4ed8"),
        (c2, active_count, "Active", "#059669"),
        (c3, inactive_count, "Inactive", "#dc2626"),
    ]:
        col.markdown(f"""<div style="background:#fff;border-radius:13px;padding:1rem;
        text-align:center;border:1.5px solid #e5e7eb;box-shadow:0 2px 8px rgba(0,0,0,.05);">
        <div style="font-size:2rem;font-weight:900;color:{color};">{val}</div>
        <div style="font-size:.72rem;font-weight:700;color:#6b7280;text-transform:uppercase;
        letter-spacing:.5px;">{lbl}</div></div>""", unsafe_allow_html=True)

    st.markdown(f"<br>", unsafe_allow_html=True)

    # Search
    search = st.text_input("🔍 Search faculty by name or employee ID", placeholder="e.g. Dr. Kumar or CSE001")

    filtered = faculty
    if search:
        q = search.lower()
        filtered = [f for f in faculty if q in f["name"].lower() or q in (f["emp_id"] or "").lower()]

    if filtered:
        _mk(f'<div style="font-size:.82rem;font-weight:700;color:#374151;margin-bottom:.5rem;">'
            f'Showing {len(filtered)} faculty member(s)</div>')

        for fac in filtered:
            status_color = "#059669" if fac["is_active"] else "#dc2626"
            status_text  = "Active" if fac["is_active"] else "Inactive"
            desg_color   = {"Professor":"#7c3aed","Associate Professor":"#1d4ed8","Assistant Professor":"#0891b2"}.get(fac["designation"],"#6b7280")

            with st.container():
                _mk(f"""<div style="background:#fff;border:1.5px solid {"#d1fae5" if fac["is_active"] else "#fee2e2"};
                border-radius:12px;padding:.9rem 1.1rem;margin-bottom:.5rem;
                box-shadow:0 1px 6px rgba(0,0,0,.05);">
                <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:.5rem;">
                <div style="display:flex;align-items:center;gap:10px;">
                <div style="width:40px;height:40px;border-radius:10px;background:linear-gradient(135deg,#f97316,#ea580c);
                display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:.9rem;">
                {"".join([w[0] for w in fac["name"].split()[:2]]).upper()}</div>
                <div>
                <div style="font-weight:800;font-size:.9rem;color:#111827;">{fac["name"]}</div>
                <div style="font-size:.72rem;color:{desg_color};font-weight:600;">{fac["designation"] or "—"}</div>
                </div></div>
                <div style="display:flex;align-items:center;gap:.8rem;flex-wrap:wrap;">
                <code style="font-size:.72rem;background:#f1f5f9;padding:2px 7px;border-radius:6px;">{fac["emp_id"]}</code>
                <span style="font-size:.72rem;background:{"#d1fae5" if fac["is_active"] else "#fee2e2"};
                color:{status_color};font-weight:700;padding:2px 9px;border-radius:20px;">{status_text}</span>
                <span style="font-size:.72rem;color:#6b7280;">Theory: <b>{fac["max_theory_hrs"]}h</b></span>
                <span style="font-size:.72rem;color:#6b7280;">Lab: <b>{fac["max_lab_hrs"]}h</b></span>
                </div></div></div>""")

                cols = st.columns([1,1,8])
                with cols[0]:
                    if st.button("✏️ Edit", key=f"fe_{fac['id']}", use_container_width=True):
                        st.session_state["edit_faculty"] = fac
                with cols[1]:
                    lbl = "🔴 Deactivate" if fac["is_active"] else "🟢 Activate"
                    if st.button(lbl, key=f"ft_{fac['id']}", use_container_width=True):
                        execute("UPDATE faculty SET is_active=? WHERE id=?", (0 if fac["is_active"] else 1, fac["id"]))
                        st.rerun()
    else:
        _mk('<div style="text-align:center;padding:2rem;background:#f9fafb;border-radius:12px;'
            'border:1.5px dashed #e5e7eb;color:#9ca3af;font-weight:600;">No faculty found</div>')

    if "edit_faculty" in st.session_state:
        fac = st.session_state["edit_faculty"]
        st.markdown(f"### ✏️ Edit: {fac['name']}")
        with st.form("edit_fac_form"):
            ec1, ec2 = st.columns(2)
            with ec1:
                new_name  = st.text_input("Full Name", value=fac["name"])
                new_email = st.text_input("Email", value=fac.get("email",""))
                new_desg  = st.selectbox("Designation", DESIGNATIONS,
                                         index=DESIGNATIONS.index(fac["designation"]) if fac["designation"] in DESIGNATIONS else 0)
            with ec2:
                new_th = st.number_input("Max Theory Hours/Week", 1, 10, int(fac["max_theory_hrs"]))
                new_lb = st.number_input("Max Lab Hours/Week",    1, 20, int(fac["max_lab_hrs"]))
            c1f, c2f = st.columns(2)
            with c1f:
                if st.form_submit_button("💾 Save Changes", use_container_width=True):
                    execute("UPDATE faculty SET name=?,designation=?,email=?,max_theory_hrs=?,max_lab_hrs=? WHERE id=?",
                            (new_name, new_desg, new_email, new_th, new_lb, fac["id"]))
                    del st.session_state["edit_faculty"]
                    st.success("✅ Updated!"); st.rerun()
            with c2f:
                if st.form_submit_button("Cancel", use_container_width=True):
                    del st.session_state["edit_faculty"]; st.rerun()


    # Add form — toggle button instead of st.expander
    st.markdown("---")
    if "show_add_faculty" not in st.session_state:
        st.session_state["show_add_faculty"] = False
    add_open = st.session_state["show_add_faculty"]
    if st.button("Hide Add Form" if add_open else "Add New Faculty Member",
                 key="toggle_add_faculty"):
        st.session_state["show_add_faculty"] = not add_open
        st.rerun()

    if st.session_state["show_add_faculty"]:
        with st.form("add_fac_form", clear_on_submit=True):
            f1, f2 = st.columns(2)
            with f1:
                emp_id = st.text_input("Employee ID *", placeholder="CSE001")
                name   = st.text_input("Full Name *",   placeholder="Dr. Example")
                desg   = st.selectbox("Designation", DESIGNATIONS)
                email  = st.text_input("Email",          placeholder="faculty@jntua.ac.in")
            with f2:
                if role == "superadmin":
                    depts2 = fetchall("SELECT id,code,name FROM departments ORDER BY code")
                    dept_opts = {f"{d['code']} — {d['name']}": d["id"] for d in depts2}
                    sel_dept2 = st.selectbox("Department", list(dept_opts.keys()))
                    add_dept_id = dept_opts[sel_dept2]
                else:
                    add_dept_id = dept_id
                    st.info(f"Department: {dept_info['name']}")
                max_th = st.number_input("Max Theory Hours/Week", 1, 10, 3)
                max_lb = st.number_input("Max Lab Hours/Week",    1, 20, 6)

            if st.form_submit_button("Add Faculty", use_container_width=True):
                if not emp_id or not name:
                    st.error("Employee ID and Name are required.")
                else:
                    existing = fetchone("SELECT id FROM faculty WHERE emp_id=?", (emp_id.strip(),))
                    if existing:
                        st.error(f"Employee ID '{emp_id}' already exists.")
                    else:
                        execute("INSERT INTO faculty(emp_id,name,designation,dept_id,email,max_theory_hrs,max_lab_hrs) VALUES(?,?,?,?,?,?,?)",
                                (emp_id.strip(), name.strip(), desg, add_dept_id, email.strip(), max_th, max_lb))
                        st.success(f"{name} added successfully!")
                        st.session_state["show_add_faculty"] = False
                        st.rerun()
