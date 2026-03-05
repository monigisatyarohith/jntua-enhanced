"""Generation Logs Page — System Observability"""
import streamlit as st
import pandas as pd
from database.db import fetchall, fetchone
from auth.security import require_login

def _mk(html): st.markdown(html, unsafe_allow_html=True)

def show():
    require_login()
    _mk("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:0.5rem;">
    <div style="width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,#6366f1,#8b5cf6);
    display:flex;align-items:center;justify-content:center;font-size:1.3rem;
    box-shadow:0 4px 14px rgba(99,102,241,0.38);">📋</div>
    <div><div style="font-size:1.6rem;font-weight:900;color:#1c0a00;letter-spacing:-0.5px;">
    Generation Logs</div>
    <div style="font-size:0.78rem;color:#6366f1;font-weight:500;">
    Full audit trail · Timestamps · Performance metrics</div></div></div>
    <div style="height:2px;border-radius:2px;margin-bottom:1.2rem;
    background:linear-gradient(90deg,#6366f1,#8b5cf6,#a78bfa,transparent);opacity:0.65;"></div>
    """)

    logs = fetchall("SELECT * FROM generation_logs ORDER BY created_at DESC LIMIT 100")

    if not logs:
        _mk("""<div style="text-align:center;padding:3rem;background:#fff;border-radius:16px;
        border:1.5px solid #e5e7eb;">
        <div style="font-size:3rem;margin-bottom:1rem;">📋</div>
        <div style="font-size:1.1rem;font-weight:700;color:#374151;">No Logs Yet</div>
        <div style="color:#6b7280;font-size:0.85rem;margin-top:0.5rem;">
        Generation logs will appear here after timetables are created.</div></div>""")
        return

    # Summary stats
    total = len(logs)
    success = sum(1 for l in logs if l["status"] == "success")
    failed  = sum(1 for l in logs if l["status"] == "failed")
    avg_time = sum(l["execution_time"] or 0 for l in logs if l["execution_time"]) / max(1, sum(1 for l in logs if l["execution_time"]))

    c1, c2, c3, c4 = st.columns(4)
    stats = [
        (c1, "📊", total,   "Total Runs",       "#6366f1","#4f46e5","rgba(99,102,241,.14)"),
        (c2, "✅", success, "Successful",        "#059669","#047857","rgba(5,150,105,.14)"),
        (c3, "❌", failed,  "Failed",            "#dc2626","#b91c1c","rgba(220,38,38,.14)"),
        (c4, "⚡", f"{avg_time:.1f}s", "Avg Time","#f97316","#ea580c","rgba(249,115,22,.14)"),
    ]
    for col, ico, val, lbl, gf, gt, glow in stats:
        col.markdown(f"""<div style="background:#fff;border-radius:15px;padding:1.1rem 1rem;
        text-align:center;border:1.5px solid rgba(0,0,0,.06);box-shadow:0 4px 16px rgba(0,0,0,.07);">
        <div style="width:40px;height:40px;margin:0 auto .5rem;border-radius:11px;
        background:linear-gradient(135deg,{gf},{gt});
        display:flex;align-items:center;justify-content:center;font-size:1.1rem;
        box-shadow:0 4px 12px {glow};">{ico}</div>
        <div style="font-size:1.8rem;font-weight:900;letter-spacing:-1px;
        background:linear-gradient(135deg,{gf},{gt});
        -webkit-background-clip:text;-webkit-text-fill-color:transparent;">{val}</div>
        <div style="font-size:.68rem;font-weight:700;color:#78350f;text-transform:uppercase;
        letter-spacing:.6px;">{lbl}</div></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Log table
    df_data = []
    for l in logs:
        status_icon = "✅" if l["status"] == "success" else ("❌" if l["status"] == "failed" else "⚠️")
        df_data.append({
            "Status": f"{status_icon} {l['status'].capitalize()}",
            "Timestamp": l["created_at"][:16] if l["created_at"] else "—",
            "Year/Sem": f"Y{l['year']} S{l['semester']}" if l["year"] else "—",
            "Regulation": l["regulation"] or "—",
            "Branches": l["branches"] or "—",
            "Exec Time": f"{l['execution_time']:.2f}s" if l["execution_time"] else "—",
            "Soft Score": l["soft_score"] or "—",
            "Conflicts": l["conflict_count"] or 0,
            "Model": (l["model_used"] or "")[:25],
            "Trigger": l["triggered_by"] or "manual",
            "Error": (l["error_message"] or "")[:60],
        })
    df = pd.DataFrame(df_data)
    st.dataframe(df, use_container_width=True, hide_index=True,
                 column_config={
                     "Status": st.column_config.TextColumn("Status", width=100),
                     "Exec Time": st.column_config.TextColumn("Time", width=80),
                     "Soft Score": st.column_config.TextColumn("Score", width=60),
                 })

    # Download logs
    st.download_button("⬇️ Export Logs as CSV", data=df.to_csv(index=False),
                       file_name="generation_logs.csv", mime="text/csv")
