"""CSV Import Page — Bulk upload for faculty and subjects"""
import streamlit as st
import pandas as pd
import io
from database.db import fetchall, fetchone, execute
from auth.security import require_login, current_role

def _mk(html): st.markdown(html, unsafe_allow_html=True)

FACULTY_COLS = ["emp_id","name","designation","dept_code","email","max_theory_hrs","max_lab_hrs"]
SUBJECT_COLS = ["code","name","dept_code","year","semester","type","hours_week","credits"]

def import_faculty(df):
    results = {"inserted": 0, "skipped": 0, "errors": []}
    for _, row in df.iterrows():
        try:
            dept = fetchone("SELECT id FROM departments WHERE code=?", (str(row["dept_code"]).strip(),))
            if not dept:
                results["errors"].append(f"Row {row['emp_id']}: Dept '{row['dept_code']}' not found")
                continue
            existing = fetchone("SELECT id FROM faculty WHERE emp_id=?", (str(row["emp_id"]).strip(),))
            if existing:
                results["skipped"] += 1
                continue
            execute("""INSERT INTO faculty(emp_id,name,designation,dept_id,email,max_theory_hrs,max_lab_hrs)
                       VALUES(?,?,?,?,?,?,?)""",
                    (str(row["emp_id"]).strip(), str(row["name"]).strip(),
                     str(row.get("designation","")).strip(), dept["id"],
                     str(row.get("email","")).strip(),
                     int(row.get("max_theory_hrs",3)), int(row.get("max_lab_hrs",6))))
            results["inserted"] += 1
        except Exception as e:
            results["errors"].append(f"Row {row.get('emp_id','?')}: {e}")
    return results

def import_subjects(df):
    results = {"inserted": 0, "skipped": 0, "errors": []}
    for _, row in df.iterrows():
        try:
            dept = fetchone("SELECT id FROM departments WHERE code=?", (str(row["dept_code"]).strip(),))
            if not dept:
                results["errors"].append(f"Row {row['code']}: Dept '{row['dept_code']}' not found")
                continue
            year = int(row["year"])
            regulation = "R21" if year == 4 else "R23"
            existing = fetchone("SELECT id FROM subjects WHERE code=? AND regulation=?", (str(row["code"]).strip(), regulation))
            if existing:
                results["skipped"] += 1
                continue
            execute("""INSERT INTO subjects(code,name,dept_id,year,semester,regulation,type,hours_week,credits)
                       VALUES(?,?,?,?,?,?,?,?,?)""",
                    (str(row["code"]).strip(), str(row["name"]).strip(), dept["id"],
                     year, int(row["semester"]), regulation,
                     str(row["type"]).strip(), int(row["hours_week"]), float(row["credits"])))
            results["inserted"] += 1
        except Exception as e:
            results["errors"].append(f"Row {row.get('code','?')}: {e}")
    return results

def show():
    require_login()
    if current_role() != "superadmin":
        st.error("⛔ Super Admin access required for CSV import.")
        return

    _mk("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:0.5rem;">
    <div style="width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,#059669,#047857);
    display:flex;align-items:center;justify-content:center;font-size:1.3rem;
    box-shadow:0 4px 14px rgba(5,150,105,0.38);">📤</div>
    <div><div style="font-size:1.6rem;font-weight:900;color:#1c0a00;letter-spacing:-0.5px;">
    CSV Import</div>
    <div style="font-size:0.78rem;color:#059669;font-weight:500;">
    Bulk upload faculty &amp; subjects · Duplicates auto-rejected · Validated on upload</div>
    </div></div>
    <div style="height:2px;border-radius:2px;margin-bottom:1.2rem;
    background:linear-gradient(90deg,#059669,#10b981,transparent);opacity:0.65;"></div>
    """)

    tab1, tab2 = st.tabs(["👨‍🏫 Import Faculty", "📚 Import Subjects"])

    with tab1:
        _mk("""<div style="background:#f0fdf4;border:1.5px solid #86efac;border-radius:10px;
        padding:0.8rem 1rem;margin-bottom:1rem;">
        <b>Required CSV columns:</b> emp_id, name, designation, dept_code, email, max_theory_hrs, max_lab_hrs
        </div>""")

        # Template download
        template_df = pd.DataFrame([{
            "emp_id": "CSE001", "name": "Dr. Example Faculty", "designation": "Professor",
            "dept_code": "CSE", "email": "faculty@jntua.ac.in", "max_theory_hrs": 3, "max_lab_hrs": 6
        }])
        st.download_button("⬇️ Download Faculty Template CSV", data=template_df.to_csv(index=False),
                           file_name="faculty_template.csv", mime="text/csv")

        f_file = st.file_uploader("Upload Faculty CSV", type=["csv"], key="fac_csv")
        if f_file:
            try:
                df = pd.read_csv(f_file)
                st.markdown(f"**Preview** — {len(df)} rows")
                st.dataframe(df.head(10), use_container_width=True, hide_index=True)

                missing = [c for c in FACULTY_COLS if c not in df.columns]
                if missing:
                    st.error(f"Missing columns: {missing}")
                else:
                    if st.button("📥 Import Faculty", use_container_width=True, type="primary"):
                        res = import_faculty(df)
                        st.success(f"✅ Inserted: {res['inserted']} | Skipped (dup): {res['skipped']}")
                        if res["errors"]:
                            for e in res["errors"][:5]:
                                st.warning(e)
            except Exception as e:
                st.error(f"CSV parse error: {e}")

    with tab2:
        _mk("""<div style="background:#f0fdf4;border:1.5px solid #86efac;border-radius:10px;
        padding:0.8rem 1rem;margin-bottom:1rem;">
        <b>Required CSV columns:</b> code, name, dept_code, year, semester, type (theory/lab), hours_week, credits
        </div>""")

        template_df2 = pd.DataFrame([{
            "code": "23A05301", "name": "Discrete Mathematics", "dept_code": "CSE",
            "year": 2, "semester": 1, "type": "theory", "hours_week": 3, "credits": 3.0
        }])
        st.download_button("⬇️ Download Subject Template CSV", data=template_df2.to_csv(index=False),
                           file_name="subject_template.csv", mime="text/csv")

        s_file = st.file_uploader("Upload Subjects CSV", type=["csv"], key="subj_csv")
        if s_file:
            try:
                df = pd.read_csv(s_file)
                st.markdown(f"**Preview** — {len(df)} rows")
                st.dataframe(df.head(10), use_container_width=True, hide_index=True)

                missing = [c for c in SUBJECT_COLS if c not in df.columns]
                if missing:
                    st.error(f"Missing columns: {missing}")
                else:
                    if st.button("📥 Import Subjects", use_container_width=True, type="primary"):
                        res = import_subjects(df)
                        st.success(f"✅ Inserted: {res['inserted']} | Skipped (dup): {res['skipped']}")
                        if res["errors"]:
                            for e in res["errors"][:5]:
                                st.warning(e)
            except Exception as e:
                st.error(f"CSV parse error: {e}")
