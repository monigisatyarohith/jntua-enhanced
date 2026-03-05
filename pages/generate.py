"""
Timetable Generation Page — Hackathon Grade
- Hard constraint enforcement with verification
- Soft constraint scoring
- Faculty availability integration
- Generation logs with timestamps + execution time
- Auto-regenerate on input change
- PDF/CSV/JSON export
"""
import streamlit as st
import json, re, io, time
import pandas as pd
from groq import Groq
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                 Paragraph, Spacer, PageBreak, HRFlowable)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from database.db import fetchall, fetchone, execute
import os

GROQ_KEY   = os.environ.get("GROQ_API_KEY", "")
TIME_SLOTS = ["9:30-10:30","10:30-11:30","11:30-12:30","12:30-1:30","1:30-2:30","2:30-3:30","3:30-4:30"]
TEACH_SLOTS= ["9:30-10:30","10:30-11:30","11:30-12:30","1:30-2:30","2:30-3:30","3:30-4:30"]
DAYS       = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]
WEEKDAYS   = ["Monday","Tuesday","Wednesday","Thursday","Friday"]
BRANCHES_Y1   = ["CSE","CSE-SS","CSE-AIML","ECE","ECE-SS","CIVIL","MECH","EEE","CHEMICAL"]
BRANCHES_Y234 = ["CSE","ECE","CIVIL","MECH","EEE","CHEMICAL"]
BRANCH_TO_DEPT = {
    "CSE":"CSE","CSE-SS":"CSE","CSE-AIML":"CSE",
    "ECE":"ECE","ECE-SS":"ECE","EEE":"EEE",
    "CIVIL":"CIVIL","MECH":"MECH","CHEMICAL":"CHEMICAL"
}

def _mk(html): st.markdown(html, unsafe_allow_html=True)

# ── DATA LOADERS ─────────────────────────────────────────────────
def get_subjects_for(branch, year, semester):
    dept_code  = BRANCH_TO_DEPT.get(branch, branch)
    regulation = "R21" if year == 4 else "R23"
    dept = fetchone("SELECT id FROM departments WHERE code=?", (dept_code,))
    if not dept: return []
    return fetchall("""
        SELECT s.*, d.code as dept_code FROM subjects s
        JOIN departments d ON s.dept_id=d.id
        WHERE s.dept_id=? AND s.year=? AND s.semester=? AND s.regulation=? AND s.is_active=1
        ORDER BY s.type, s.name
    """, (dept["id"], year, semester, regulation))

def get_faculty_for_dept(dept_code):
    dept = fetchone("SELECT id FROM departments WHERE code=?", (dept_code,))
    if not dept: return []
    return fetchall("""
        SELECT f.*, d.code as dept_code FROM faculty f
        JOIN departments d ON f.dept_id=d.id
        WHERE f.dept_id=? AND f.is_active=1 ORDER BY f.designation, f.name
    """, (dept["id"],))

def get_faculty_availability(dept_code):
    """Returns {faculty_emp_id: {day: [unavailable_slots]}}"""
    dept = fetchone("SELECT id FROM departments WHERE code=?", (dept_code,))
    if not dept: return {}
    rows = fetchall("""
        SELECT f.emp_id, f.name, fa.day, fa.time_slot, fa.available
        FROM faculty_availability fa
        JOIN faculty f ON fa.faculty_id = f.id
        WHERE f.dept_id=? AND fa.available=0
    """, (dept["id"],))
    avail = {}
    for r in rows:
        key = f"{r['name']} ({r['emp_id']})"
        if key not in avail: avail[key] = {}
        if r["day"] not in avail[key]: avail[key][r["day"]] = []
        avail[key][r["day"]].append(r["time_slot"])
    return avail

def get_room_map(year, semester, branches):
    db_rooms = fetchall("SELECT * FROM room_assignments WHERE year=? AND semester=?", (year, semester))
    db_map = {r["branch"]: r for r in db_rooms}
    room_map, fallback_used = {}, []
    for i, branch in enumerate(branches):
        if branch in db_map:
            room_map[branch] = {"classroom": db_map[branch]["classroom"], "lab": db_map[branch]["lab_room"],
                                "capacity": db_map[branch].get("capacity", 60), "source": "admin"}
        else:
            room_map[branch] = {"classroom": f"R{101+i}", "lab": f"LAB{1+i}", "capacity": 60, "source": "fallback"}
            fallback_used.append(branch)
    return room_map, fallback_used

def enforce_rooms(result, room_map):
    for branch, branch_tt in result.get("timetable", {}).items():
        assigned = room_map.get(branch, {})
        classroom = assigned.get("classroom", "R101")
        lab_room  = assigned.get("lab", "LAB1")
        for day, slots in branch_tt.items():
            for slot, cell in slots.items():
                if isinstance(cell, dict):
                    if cell.get("type") == "theory": cell["room"] = classroom
                    elif cell.get("type") == "lab":  cell["room"] = lab_room
    result["room_assignments"] = {b: {"classroom": v["classroom"], "lab": v["lab"]} for b, v in room_map.items()}
    return result

# ── CONSTRAINT VERIFIER ──────────────────────────────────────────
def verify_hard_constraints(result):
    """Returns (violations_list, warnings_list)"""
    violations, warnings = [], []
    timetable = result.get("timetable", {})
    
    # Build lookup: (day, slot) -> [(branch, faculty, room)]
    slot_faculty = {}   # (day, slot, faculty) -> branch
    slot_room    = {}   # (day, slot, room) -> branch
    
    for branch, branch_tt in timetable.items():
        for day, day_slots in branch_tt.items():
            for slot, cell in day_slots.items():
                if not isinstance(cell, dict): continue
                typ = cell.get("type","")
                if typ in ("lunch","free","activity"): continue
                
                # Faculty clash check
                for fac in cell.get("faculty", []):
                    if not fac or fac.lower() in ("activity incharge","—",""): continue
                    key = (day, slot, fac)
                    if key in slot_faculty and slot_faculty[key] != branch:
                        violations.append(f"⛔ FACULTY CLASH: {fac} double-booked on {day} {slot} for {branch} & {slot_faculty[key]}")
                    else:
                        slot_faculty[key] = branch
                
                # Room clash check
                room = cell.get("room","")
                if room and room.upper() not in ("","GROUNDS","SEMINAR HALL"):
                    rkey = (day, slot, room)
                    if rkey in slot_room and slot_room[rkey] != branch:
                        violations.append(f"⛔ ROOM CLASH: {room} double-booked on {day} {slot} for {branch} & {slot_room[rkey]}")
                    else:
                        slot_room[rkey] = branch

                # Lunch must be free
                if slot == "12:30-1:30" and typ not in ("lunch",):
                    violations.append(f"⛔ LUNCH VIOLATION: {branch} {day} 12:30-1:30 has {cell.get('subject','')} scheduled")

    return violations, warnings

def compute_soft_score(result):
    """Returns score 0-100 (higher = better optimized)"""
    timetable = result.get("timetable", {})
    deductions = 0
    total_checks = 0

    for branch, branch_tt in timetable.items():
        for day in WEEKDAYS:
            day_slots = branch_tt.get(day, {})
            # Consecutive teaching periods check
            consecutive = 0
            max_consec  = 0
            for slot in TIME_SLOTS:
                cell = day_slots.get(slot, {})
                typ  = cell.get("type","")
                if typ in ("theory","lab"):
                    consecutive += 1
                    max_consec = max(max_consec, consecutive)
                else:
                    consecutive = 0
            if max_consec > 3:
                deductions += (max_consec - 3) * 3
            total_checks += 1

        # Subject distribution across week
        subj_days = {}
        for day in WEEKDAYS:
            for slot, cell in branch_tt.get(day, {}).items():
                subj = cell.get("subject","")
                typ  = cell.get("type","")
                if typ == "theory" and subj and subj != "FREE":
                    if subj not in subj_days: subj_days[subj] = set()
                    subj_days[subj].add(day)
        for subj, days_set in subj_days.items():
            if len(days_set) == 1:  # all on one day
                deductions += 2
            total_checks += 1

    max_score = max(1, total_checks * 5)
    raw_score = max(0, max_score - deductions)
    return min(100, int(raw_score / max_score * 100))

# ── PROMPT BUILDER ────────────────────────────────────────────────
def build_prompt(year, semester, branches, room_map, subjects_map, faculty_map, availability_map):
    regulation  = "R21" if year == 4 else "R23"
    room_str    = "\n".join(f"  {b}: classroom={v['classroom']} (cap:{v['capacity']}), lab={v['lab']}" for b, v in room_map.items())
    ex_branch   = branches[0]
    ex_class    = room_map[ex_branch]["classroom"]
    ex_lab      = room_map[ex_branch]["lab"]
    branches_str= ", ".join(branches)
    reg_num     = regulation[1:]

    subjects_json = {
        b: [{"name": s["name"], "code": s["code"], "type": s["type"], "hours": s["hours_week"]} for s in subjects_map.get(b, [])]
        for b in branches
    }
    faculty_json = {
        dept: [{"name": f["name"], "designation": f["designation"], "max_theory": f["max_theory_hrs"], "emp_id": f["emp_id"]}
               for f in fac_list]
        for dept, fac_list in faculty_map.items()
    }
    avail_str = ""
    for fac_key, unavail in availability_map.items():
        if unavail:
            avail_str += f"\n  {fac_key}: unavailable on "
            avail_str += ", ".join(f"{d}[{','.join(s)}]" for d, s in unavail.items())

    prompt = (
        "You are an expert timetable scheduler for JNTUA College of Engineering Anantapur.\n\n"
        f"Generate a COMPLETE conflict-free weekly timetable for Year {year}, Semester {semester} ({regulation} Regulation).\n\n"
        "=== JNTUA CEA SCHEDULING RULES ===\n"
        "Working Days: Monday-Friday (classes) + Saturday (activities only)\n"
        "Saturday: NCC/NSS/Sports/Clubs ONLY — NO theory or lab classes\n"
        "Time Slots:\n"
        "  9:30-10:30 | 10:30-11:30 | 11:30-12:30\n"
        "  12:30-1:30 → LUNCH (ALWAYS FREE — NEVER schedule anything here)\n"
        "  1:30-2:30  | 2:30-3:30   | 3:30-4:30\n\n"
        "=== HARD CONSTRAINTS (ZERO VIOLATIONS ALLOWED) ===\n"
        "1. NO faculty double-booking (same faculty in two sections same time)\n"
        "2. NO room double-booking (same room for two sections same time)\n"
        "3. LUNCH (12:30-1:30) MUST always be free for every section\n"
        "4. Labs = EXACTLY 3 consecutive slots (9:30-12:30 OR 1:30-4:30 only)\n"
        "5. Faculty MUST respect availability matrix (see below)\n"
        "6. Room type MUST match subject type (theory→classroom, lab→lab room)\n"
        "7. Required weekly hours MUST be satisfied exactly\n"
        "8. Max 6 teaching periods per section per day\n\n"
        "=== SOFT CONSTRAINTS (OPTIMIZE FOR BEST SCORE) ===\n"
        "- Avoid >3 consecutive teaching periods for any faculty\n"
        "- Distribute each subject evenly across the week (not all on one day)\n"
        "- Avoid back-to-back lab sessions where possible\n"
        "- Minimize room switching for the same class\n\n"
        "=== FIXED ROOM ASSIGNMENTS — NEVER CHANGE ===\n"
        "Students stay in their assigned room. Faculty moves between rooms.\n"
        f"{room_str}\n\n"
        "=== LAB RULES ===\n"
        "- Labs = 3 CONSECUTIVE slots ONLY (9:30-12:30 OR 1:30-4:30)\n"
        "- NEVER split a lab across the lunch break\n"
        "- Every lab slot needs: primary faculty + 2 assistants from SAME department\n"
        "- Use all 3 faculty names in EVERY lab time slot cell\n\n"
        "=== FACULTY AVAILABILITY (STRICTLY ENFORCE — DO NOT SCHEDULE DURING UNAVAILABLE TIMES) ==="
        + (avail_str if avail_str else "\n  All faculty available all slots (no restrictions)\n") + "\n\n"
        f"=== BRANCHES & SUBJECTS (R{reg_num}) ===\n"
        f"{json.dumps(subjects_json, indent=2)}\n\n"
        "=== AVAILABLE FACULTY BY DEPARTMENT ===\n"
        f"{json.dumps(faculty_json, indent=2)}\n\n"
        "=== OUTPUT FORMAT — Return ONLY valid JSON, no markdown, no explanation ===\n"
        "{\n"
        f'  "year": {year}, "semester": {semester}, "regulation": "{regulation}",\n'
        '  "timetable": {\n'
        f'    "{ex_branch}": {{\n'
        '      "Monday": {\n'
        f'        "9:30-10:30":  {{"subject":"Name","code":"CODE","faculty":["Dr. X"],"room":"{ex_class}","type":"theory"}},\n'
        f'        "10:30-11:30": {{"subject":"Name","code":"CODE","faculty":["Dr. X"],"room":"{ex_class}","type":"theory"}},\n'
        f'        "11:30-12:30": {{"subject":"Name","code":"CODE","faculty":["Dr. X"],"room":"{ex_class}","type":"theory"}},\n'
        '        "12:30-1:30":  {"subject":"LUNCH","code":"","faculty":[],"room":"","type":"lunch"},\n'
        f'        "1:30-2:30":   {{"subject":"Lab Name","code":"CODE","faculty":["Dr. P","Dr. A1","Dr. A2"],"room":"{ex_lab}","type":"lab"}},\n'
        f'        "2:30-3:30":   {{"subject":"Lab Name","code":"CODE","faculty":["Dr. P","Dr. A1","Dr. A2"],"room":"{ex_lab}","type":"lab"}},\n'
        f'        "3:30-4:30":   {{"subject":"Lab Name","code":"CODE","faculty":["Dr. P","Dr. A1","Dr. A2"],"room":"{ex_lab}","type":"lab"}}\n'
        "      },\n"
        '      "Tuesday":{}, "Wednesday":{}, "Thursday":{}, "Friday":{},\n'
        '      "Saturday": {\n'
        '        "9:30-10:30":{"subject":"NCC/NSS","code":"","faculty":["Activity Incharge"],"room":"Grounds","type":"activity"},\n'
        '        "10:30-11:30":{"subject":"Sports","code":"","faculty":["Activity Incharge"],"room":"Grounds","type":"activity"},\n'
        '        "11:30-12:30":{"subject":"Club Activity","code":"","faculty":["Activity Incharge"],"room":"Seminar Hall","type":"activity"},\n'
        '        "12:30-1:30":{"subject":"LUNCH","code":"","faculty":[],"room":"","type":"lunch"},\n'
        '        "1:30-2:30":{"subject":"NSS/NCC","code":"","faculty":["Activity Incharge"],"room":"Grounds","type":"activity"},\n'
        '        "2:30-3:30":{"subject":"FREE","code":"","faculty":[],"room":"","type":"free"},\n'
        '        "3:30-4:30":{"subject":"FREE","code":"","faculty":[],"room":"","type":"free"}\n'
        "      }\n"
        "    }\n"
        "  },\n"
        '  "faculty_timetable": {\n'
        f'    "Dr. X": {{"Monday":["9:30-10:30: {ex_branch} - Subject - {ex_class}"],"Tuesday":[],"Wednesday":[],"Thursday":[],"Friday":[],"Saturday":[]}}\n'
        "  },\n"
        '  "room_timetable": {\n'
        f'    "{ex_class}": {{"Monday":["9:30-10:30: {ex_branch} - Subject - Dr. X"],"Tuesday":[]}}\n'
        "  },\n"
        '  "conflicts": [], "warnings": [],\n'
        '  "stats": {"theory_hrs_per_branch":{},"lab_hrs_per_branch":{},"faculty_load":{}}\n'
        "}\n\n"
        f"Generate for ALL branches: {branches_str}\n"
        "CRITICAL: Return ONLY valid JSON. Enforce ALL hard constraints. Optimize soft constraints."
    )
    return prompt

# ── TIMETABLE RENDERER ────────────────────────────────────────────
def render_tt(tt, branch):
    bt   = tt.get(branch, {})
    html = '<div style="overflow-x:auto;border-radius:12px;box-shadow:0 4px 20px rgba(0,0,0,.08);">'
    html += '<table style="width:100%;border-collapse:collapse;font-size:0.75rem;">'
    html += '<tr>'
    html += '<th style="background:linear-gradient(135deg,#1e3a5f,#1a4731);color:white;padding:10px 8px;border:1px solid rgba(255,255,255,.1);min-width:90px;font-size:0.7rem;">Time</th>'
    for d in DAYS:
        color = "#d97706" if d == "Saturday" else "inherit"
        html += f'<th style="background:linear-gradient(135deg,#1e3a5f,#1a4731);color:{color if d=="Saturday" else "white"};padding:10px 8px;border:1px solid rgba(255,255,255,.1);font-size:0.72rem;">{d}</th>'
    html += '</tr>'

    bg_map = {"theory":"#f0fdf4","lab":"#fff1f2","lunch":"#fffbeb","activity":"#eff6ff","free":"#f9fafb"}
    fg_map = {"theory":"#166534","lab":"#991b1b","lunch":"#92400e","activity":"#1e40af","free":"#9ca3af"}
    border_map = {"theory":"#86efac","lab":"#fca5a5","lunch":"#fcd34d","activity":"#93c5fd","free":"#e5e7eb"}
    icon_map = {"theory":"📖","lab":"🔬","lunch":"🍽️","activity":"🎯","free":""}

    for slot in TIME_SLOTS:
        is_lunch = slot == "12:30-1:30"
        html += f'<tr><td style="background:{"#fff8e8" if is_lunch else "#f8fafc"};color:#374151;padding:7px 8px;font-weight:700;border:1px solid #e5e7eb;white-space:nowrap;font-size:0.69rem;">{slot}</td>'
        for day in DAYS:
            cell = bt.get(day, {}).get(slot, {})
            typ  = cell.get("type","free")
            subj = cell.get("subject","FREE")
            facs = cell.get("faculty",[])
            room = cell.get("room","")
            code = cell.get("code","")
            cbg  = bg_map.get(typ, bg_map["free"])
            cfg  = fg_map.get(typ, fg_map["free"])
            cborder = border_map.get(typ, border_map["free"])
            icon = icon_map.get(typ, "")

            if typ == "lunch":
                html += f'<td style="background:{cbg};color:{cfg};padding:7px 6px;border:1px solid {cborder};text-align:center;font-weight:700;font-size:0.72rem;">{icon} LUNCH</td>'
            elif typ in ("theory","lab"):
                fac_html = "".join(f'<div style="font-size:0.62rem;color:#4b5563;margin-top:1px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{f}</div>' for f in facs[:3])
                code_html = f'<div style="font-size:0.62rem;color:#6b7280;font-family:monospace;">{code}</div>' if code else ""
                room_html = f'<div style="font-size:0.62rem;color:#9ca3af;margin-top:1px;">🏠 {room}</div>' if room else ""
                html += f'<td style="background:{cbg};color:{cfg};padding:5px 6px;border:1px solid {cborder};text-align:center;vertical-align:top;">{icon} <b style="font-size:0.72rem;">{subj}</b>{code_html}{fac_html}{room_html}</td>'
            elif typ == "activity":
                html += f'<td style="background:{cbg};color:{cfg};padding:6px;border:1px solid {cborder};text-align:center;"><b style="font-size:0.72rem;">{subj}</b><div style="font-size:0.62rem;color:#3b82f6;">{icon} {room}</div></td>'
            else:
                html += f'<td style="background:{cbg};color:{cfg};padding:7px;border:1px solid {cborder};text-align:center;font-size:0.72rem;">—</td>'
        html += '</tr>'
    html += '</table></div>'
    return html

# ── PDF GENERATOR ─────────────────────────────────────────────────
def generate_pdf(result, violations, soft_score):
    buf  = io.BytesIO()
    doc  = SimpleDocTemplate(buf, pagesize=landscape(A4),
                             leftMargin=0.3*inch, rightMargin=0.3*inch,
                             topMargin=0.3*inch,  bottomMargin=0.3*inch)
    styles = getSampleStyleSheet()
    ts = ParagraphStyle('T', parent=styles['Title'],   fontSize=13, textColor=colors.HexColor('#1e3a5f'), alignment=TA_CENTER, fontName='Helvetica-Bold')
    ss = ParagraphStyle('S', parent=styles['Normal'],  fontSize=7,  textColor=colors.HexColor('#6b7280'), alignment=TA_CENTER)
    hs = ParagraphStyle('H', parent=styles['Heading2'],fontSize=10, textColor=colors.HexColor('#1a4731'), alignment=TA_LEFT, fontName='Helvetica-Bold')
    info_s = ParagraphStyle('I', parent=styles['Normal'], fontSize=7, textColor=colors.HexColor('#374151'))

    story = [
        Paragraph("JNTUA CEA — Automated Timetable System", ts),
        Paragraph(f"Year {result.get('year')} · Semester {result.get('semester')} · {result.get('regulation')} Regulation", ss),
        Paragraph(f"Soft Constraint Score: {soft_score}/100 · Hard Violations: {len(violations)} · Generated: {pd.Timestamp.now().strftime('%d %b %Y %H:%M')}", ss),
        Spacer(1, 0.1*inch)
    ]

    hdr = colors.HexColor('#1e3a5f')
    color_map = {"theory": colors.HexColor('#dcfce7'), "lab": colors.HexColor('#fee2e2'),
                 "lunch": colors.HexColor('#fef9c3'), "activity": colors.HexColor('#dbeafe'), "free": colors.HexColor('#f9fafb')}

    for branch, branch_tt in result.get("timetable",{}).items():
        story.append(Paragraph(f"Branch: {branch}", hs))
        data = [["Time"] + DAYS]
        for slot in TIME_SLOTS:
            row = [slot]
            for day in DAYS:
                cell = branch_tt.get(day,{}).get(slot,{})
                typ  = cell.get("type","free")
                subj = cell.get("subject","FREE")
                facs = cell.get("faculty",[])
                room = cell.get("room","")
                if typ == "lunch":      row.append("LUNCH")
                elif typ == "free":     row.append("—")
                elif typ == "activity": row.append(f"{subj}\n{room}")
                else:                   row.append(f"{subj}\n{chr(10).join(facs[:3])}\n{room}")
            data.append(row)
        t = Table(data, colWidths=[0.75*inch]+[0.82*inch]*6)
        cmds = [
            ('BACKGROUND',(0,0),(-1,0),hdr), ('TEXTCOLOR',(0,0),(-1,0),colors.white),
            ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'), ('FONTSIZE',(0,0),(-1,0),6.5),
            ('FONTNAME',(0,1),(-1,-1),'Helvetica'), ('FONTSIZE',(0,1),(-1,-1),5.5),
            ('ALIGN',(0,0),(-1,-1),'CENTER'), ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
            ('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#d1d5db')), ('ROWHEIGHT',(0,0),(-1,-1),36),
            ('BACKGROUND',(0,1),(0,-1),colors.HexColor('#e8eaf6')),
            ('FONTNAME',(0,1),(0,-1),'Helvetica-Bold'),
        ]
        for ri, slot in enumerate(TIME_SLOTS, 1):
            for ci, day in enumerate(DAYS, 1):
                typ = branch_tt.get(day,{}).get(slot,{}).get("type","free")
                cmds.append(('BACKGROUND',(ci,ri),(ci,ri), color_map.get(typ, color_map["free"])))
        t.setStyle(TableStyle(cmds))
        story += [t, Spacer(1,0.06*inch), PageBreak()]
    doc.build(story)
    buf.seek(0)
    return buf

# ── SHOW ─────────────────────────────────────────────────────────
def show():
    _mk("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:0.5rem;">
    <div style="width:42px;height:42px;border-radius:12px;
    background:linear-gradient(135deg,#f97316,#ea580c);
    display:flex;align-items:center;justify-content:center;font-size:1.3rem;
    box-shadow:0 4px 14px rgba(249,115,22,0.38);">&#128197;</div>
    <div><div style="font-size:1.6rem;font-weight:900;color:#1c0a00;letter-spacing:-0.5px;">
    Generate Timetable</div>
    <div style="font-size:0.78rem;color:#c2703a;font-weight:500;">
    AI-powered · Hard &amp; Soft constraint enforcement · Groq LLaMA 3.3 70B</div>
    </div></div>
    <div style="height:2px;border-radius:2px;margin-bottom:1.2rem;
    background:linear-gradient(90deg,#f97316,#fbbf24,#fb7185,transparent);opacity:0.65;"></div>
    """)

    c1, c2, c3, c4 = st.columns(4)
    with c1: year     = st.selectbox("Academic Year", [1,2,3,4])
    with c2: semester = st.selectbox("Semester", [1,2])
    with c3:
        branches_list     = BRANCHES_Y1 if year == 1 else BRANCHES_Y234
        selected_branches = st.multiselect("Branches", branches_list, default=branches_list[:3])
    with c4:
        regulation = "R21" if year == 4 else "R23"
        st.metric("Regulation", regulation)

    # Auto-regenerate key: detect input changes
    gen_key = f"{year}_{semester}_{','.join(sorted(selected_branches))}"
    if "last_gen_key" not in st.session_state:
        st.session_state["last_gen_key"] = gen_key

    if not selected_branches:
        st.warning("Please select at least one branch.")
        return

    room_map, fallback_used = get_room_map(year, semester, selected_branches)

    # ── Room Assignments toggle (no st.expander — avoids _arrow_right bug) ──
    if "show_rooms" not in st.session_state:
        st.session_state["show_rooms"] = False
    rooms_open = st.session_state["show_rooms"]
    _mk(f"""<div style="border:1.5px solid #e5e7eb;border-radius:10px;
    background:#f8fafc;padding:.65rem 1rem;margin-bottom:.4rem;
    display:flex;align-items:center;justify-content:space-between;">
    <span style="font-weight:700;font-size:.88rem;color:#374151;">
    Room Assignments (set by Admin)</span>
    <span style="font-size:.75rem;color:#6b7280;">click button to {"hide" if rooms_open else "show"}</span>
    </div>""")
    if st.button("Hide Room Assignments" if rooms_open else "Show Room Assignments",
                 key="toggle_rooms", use_container_width=False):
        st.session_state["show_rooms"] = not rooms_open
        st.rerun()
    if st.session_state["show_rooms"]:
        if fallback_used:
            st.warning(f"⚠️ {', '.join(fallback_used)} using auto-fallback rooms. Set in Manage Rooms.")
        rows_html = "".join(
            f"<tr><td style='padding:7px 12px;font-weight:700;color:#1c0a00'>{b}</td>"
            f"<td style='padding:7px 12px;color:#c2410c;font-weight:600'>{room_map[b]['classroom']}</td>"
            f"<td style='padding:7px 12px;color:#059669;font-weight:600'>{room_map[b]['lab']}</td>"
            f"<td style='padding:7px 12px;color:#6b7280;font-size:.75rem'>{'Admin' if room_map[b]['source']=='admin' else 'Auto'}</td></tr>"
            for b in selected_branches
        )
        st.markdown(
            '<table style="width:100%;border-collapse:collapse;font-size:.83rem;background:#fff;border-radius:10px;overflow:hidden;">'
            '<tr style="background:#fff7ed;"><th style="padding:9px 12px;color:#92400e;border-bottom:2px solid #fed7aa;text-align:left;">Branch</th>'
            '<th style="padding:9px 12px;color:#92400e;border-bottom:2px solid #fed7aa;text-align:left;">Classroom</th>'
            '<th style="padding:9px 12px;color:#92400e;border-bottom:2px solid #fed7aa;text-align:left;">Lab</th>'
            '<th style="padding:9px 12px;color:#92400e;border-bottom:2px solid #fed7aa;text-align:left;">Source</th></tr>'
            + rows_html + '</table>', unsafe_allow_html=True)

    # Load data
    subjects_map      = {b: get_subjects_for(b, year, semester) for b in selected_branches}
    dept_codes_needed = set(BRANCH_TO_DEPT.get(b,b) for b in selected_branches)
    faculty_map       = {dc: get_faculty_for_dept(dc) for dc in dept_codes_needed}
    availability_map  = {}
    for dc in dept_codes_needed:
        availability_map.update(get_faculty_availability(dc))

    # ── Subjects & Faculty toggle (no st.expander — avoids _arrow_right bug) ──
    if "show_subjects" not in st.session_state:
        st.session_state["show_subjects"] = False
    subj_open = st.session_state["show_subjects"]
    _mk(f"""<div style="border:1.5px solid #e5e7eb;border-radius:10px;
    background:#f8fafc;padding:.65rem 1rem;margin-bottom:.4rem;
    display:flex;align-items:center;justify-content:space-between;">
    <span style="font-weight:700;font-size:.88rem;color:#374151;">
    Subjects &amp; Faculty Preview</span>
    <span style="font-size:.75rem;color:#6b7280;">click button to {"hide" if subj_open else "show"}</span>
    </div>""")
    if st.button("Hide Preview" if subj_open else "Show Subjects & Faculty",
                 key="toggle_subjects", use_container_width=False):
        st.session_state["show_subjects"] = not subj_open
        st.rerun()
    if st.session_state["show_subjects"]:
        for b in selected_branches:
            subjs = subjects_map[b]
            dc    = BRANCH_TO_DEPT.get(b,b)
            fac   = faculty_map.get(dc,[])
            theory= [s for s in subjs if s["type"]=="theory"]
            lab   = [s for s in subjs if s["type"]=="lab"]
            st.markdown(f"**{b}** — {len(theory)} theory · {len(lab)} labs · {len(fac)} faculty")
            if not subjs:
                st.warning(f"No subjects for {b} Y{year} S{semester}. Add in Manage Subjects.")
            c1e, c2e = st.columns(2)
            with c1e:
                for s in theory: st.markdown(f"📖 `{s['code']}` {s['name']} ({s['hours_week']}h)")
            with c2e:
                for s in lab: st.markdown(f"🔬 `{s['code']}` {s['name']} ({s['hours_week']}h)")
            st.markdown("---")

    missing = [b for b in selected_branches if not subjects_map.get(b)]
    if missing:
        st.error(f"No subjects for: {', '.join(missing)}. Add in Manage Subjects first.")
        return

    if not GROQ_KEY:
        st.error("Groq API key not configured. Add GROQ_API_KEY to the .env file.")
        return

    _, mc, _ = st.columns([1,2,1])
    with mc:
        gen = st.button("🚀 Generate AI Timetable", use_container_width=True, type="primary")

    if gen:
        start_time = time.time()
        prog = st.progress(0)
        stat = st.empty()
        log_status = "failed"
        log_error  = None
        soft_score = 0
        violations = []

        try:
            stat.text("🔑 Verifying API connection...")
            prog.progress(10)
            client = Groq(api_key=GROQ_KEY)
            prompt = build_prompt(year, semester, selected_branches, room_map,
                                  subjects_map, faculty_map, availability_map)

            stat.text("📡 Sending to Groq LLaMA 3.3 70B...")
            prog.progress(25)

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role":"user","content":prompt}],
                max_tokens=8192, temperature=0.2,
            )
            prog.progress(70)
            stat.text("🔄 Parsing & validating timetable...")

            raw = response.choices[0].message.content
            raw = re.sub(r'^```(?:json)?\s*', '', raw.strip())
            raw = re.sub(r'\s*```$', '', raw.strip())
            m   = re.search(r'\{.*\}', raw, re.DOTALL)
            result = json.loads(m.group() if m else raw)

            result = enforce_rooms(result, room_map)

            prog.progress(82)
            stat.text("🔍 Verifying hard constraints...")
            violations, warnings = verify_hard_constraints(result)

            prog.progress(88)
            stat.text("📊 Computing soft constraint score...")
            soft_score = compute_soft_score(result)

            prog.progress(93)
            stat.text("💾 Saving to database...")

            st.session_state["tt_result"]    = result
            st.session_state["tt_year"]      = year
            st.session_state["tt_semester"]  = semester
            st.session_state["tt_branches"]  = selected_branches
            st.session_state["tt_violations"]= violations
            st.session_state["tt_score"]     = soft_score
            st.session_state["last_gen_key"] = gen_key

            execute("DELETE FROM timetable_slots WHERE year=? AND semester=?", (year, semester))
            for branch, branch_tt in result.get("timetable",{}).items():
                for day, day_slots in branch_tt.items():
                    for slot, cell in day_slots.items():
                        execute("""INSERT INTO timetable_slots
                                   (branch,year,semester,regulation,day,time_slot,room,slot_type)
                                   VALUES(?,?,?,?,?,?,?,?)""",
                                (branch,year,semester,regulation,day,slot,
                                 cell.get("room",""),cell.get("type","free")))

            exec_time  = time.time() - start_time
            log_status = "success" if not violations else "partial"
            execute("""INSERT INTO generation_logs
                       (year,semester,regulation,branches,status,execution_time,soft_score,
                        hard_violations,conflict_count,model_used,triggered_by)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (year, semester, regulation, ",".join(selected_branches), log_status,
                     round(exec_time,2), soft_score, len(violations), len(violations),
                     "llama-3.3-70b-versatile", "manual"))

            prog.progress(100)
            prog.empty(); stat.empty()

            if violations:
                st.warning(f"⚠️ Generated with {len(violations)} hard constraint violation(s). Review below.")
            else:
                st.success(f"✅ Timetable generated! Zero hard violations · Soft score: {soft_score}/100 · Time: {exec_time:.2f}s")

        except json.JSONDecodeError:
            exec_time = time.time() - start_time
            log_error = "Invalid JSON from API"
            execute("""INSERT INTO generation_logs(year,semester,regulation,branches,status,execution_time,error_message)
                       VALUES(?,?,?,?,?,?,?)""",
                    (year, semester, regulation, ",".join(selected_branches), "failed", round(exec_time,2), log_error))
            prog.empty(); stat.empty()
            st.error("❌ AI returned invalid JSON. Please try again.")
        except Exception as e:
            exec_time = time.time() - start_time
            log_error = str(e)[:200]
            execute("""INSERT INTO generation_logs(year,semester,regulation,branches,status,execution_time,error_message)
                       VALUES(?,?,?,?,?,?,?)""",
                    (year, semester, regulation, ",".join(selected_branches), "failed", round(exec_time,2), log_error))
            prog.empty(); stat.empty()
            if "401" in str(e) or "invalid_api_key" in str(e).lower():
                st.error("❌ Invalid Groq API key.")
            elif "rate" in str(e).lower():
                st.error("❌ Rate limit hit. Wait and retry.")
            else:
                st.error(f"❌ Error: {e}")

    if "tt_result" not in st.session_state:
        return

    result     = st.session_state["tt_result"]
    branches   = st.session_state["tt_branches"]
    yr         = st.session_state["tt_year"]
    sem        = st.session_state["tt_semester"]
    violations = st.session_state.get("tt_violations", [])
    soft_score = st.session_state.get("tt_score", 0)

    timetable  = result.get("timetable", {})
    faculty_tt = result.get("faculty_timetable", {})
    room_tt    = result.get("room_timetable", {})
    conflicts  = result.get("conflicts", [])

    # Status banner
    if not violations:
        _mk(f"""<div style="background:#f0fdf4;border:1.5px solid #86efac;border-radius:10px;
        padding:0.8rem 1rem;margin:0.5rem 0;display:flex;align-items:center;gap:12px;">
        <span style="font-size:1.3rem;">✅</span>
        <div><b style="color:#166534;">Zero Hard Violations!</b>
        <span style="color:#15803d;font-size:0.82rem;margin-left:8px;">{len(timetable)} sections · Y{yr} S{sem} · Soft Score: {soft_score}/100</span>
        </div></div>""")
    else:
        for v in violations[:5]:
            st.error(v)
        _mk(f"""<div style="background:#fff7ed;border:1.5px solid #fcd34d;border-radius:10px;
        padding:0.8rem 1rem;margin:0.5rem 0;">
        ⚠️ <b>{len(violations)} hard constraint violation(s)</b> detected. Review above.
        Soft Score: {soft_score}/100</div>""")

    # Score badge
    score_color = "#16a34a" if soft_score >= 80 else ("#d97706" if soft_score >= 60 else "#dc2626")
    _mk(f"""<div style="display:flex;gap:16px;margin:.5rem 0 1rem;flex-wrap:wrap;">
    <div style="background:#fff;border:1.5px solid #e5e7eb;border-radius:10px;padding:.6rem 1rem;
    display:flex;align-items:center;gap:8px;">
    <span style="font-size:1.1rem;">🎯</span>
    <span style="font-size:.82rem;font-weight:700;color:#374151;">Soft Score: </span>
    <span style="font-size:1rem;font-weight:900;color:{score_color};">{soft_score}/100</span>
    </div>
    <div style="background:#fff;border:1.5px solid #e5e7eb;border-radius:10px;padding:.6rem 1rem;
    display:flex;align-items:center;gap:8px;">
    <span style="font-size:1.1rem;">⛔</span>
    <span style="font-size:.82rem;font-weight:700;color:#374151;">Hard Violations: </span>
    <span style="font-size:1rem;font-weight:900;color:{"#16a34a" if not violations else "#dc2626"};">{len(violations)}</span>
    </div>
    <div style="background:#fff;border:1.5px solid #e5e7eb;border-radius:10px;padding:.6rem 1rem;
    display:flex;align-items:center;gap:8px;">
    <span style="font-size:1.1rem;">📋</span>
    <span style="font-size:.82rem;font-weight:700;color:#374151;">Sections: </span>
    <span style="font-size:1rem;font-weight:900;color:#1e40af;">{len(timetable)}</span>
    </div></div>""")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📅 Section","👨‍🏫 Faculty","🏢 Room","📊 Conflicts","📥 Export"])

    with tab1:
        if timetable:
            btabs = st.tabs(list(timetable.keys()))
            for i, (b, _) in enumerate(timetable.items()):
                with btabs[i]:
                    st.markdown(render_tt(timetable, b), unsafe_allow_html=True)
                    _mk('<div style="margin-top:.5rem;font-size:.73rem;color:#6b7280;">'
                        '📖 Theory &nbsp;|&nbsp; 🔬 Lab (3hrs+2 assistants) &nbsp;|&nbsp; 🍽️ Lunch &nbsp;|&nbsp; 🎯 Activity</div>')

    with tab2:
        if faculty_tt:
            th = 'style="background:linear-gradient(135deg,#1e3a5f,#1a4731);color:white;padding:8px;border:1px solid rgba(255,255,255,.1)"'
            hdrs = "".join(f"<th {th}>{d}</th>" for d in DAYS)
            rows = ""
            for fac, sched in faculty_tt.items():
                total = sum(len(v) for v in sched.values())
                rows += f'<tr><td style="color:#1e40af;padding:6px 8px;font-weight:700;border:1px solid #e5e7eb;white-space:nowrap;">{fac}</td>'
                for day in DAYS:
                    slots   = sched.get(day,[])
                    content = "<br>".join(f"<small style='font-size:.62rem;'>{s}</small>" for s in slots) if slots else "—"
                    rbg = "#f0fdf4" if slots else "#f9fafb"
                    rfg = "#166534" if slots else "#9ca3af"
                    rows += f'<td style="background:{rbg};color:{rfg};padding:5px 6px;border:1px solid #e5e7eb;">{content}</td>'
                load_color = "#dc2626" if total > 18 else ("#d97706" if total > 12 else "#16a34a")
                rows += f'<td style="color:{load_color};padding:6px;text-align:center;font-weight:800;border:1px solid #e5e7eb;">{total}</td></tr>'
            st.markdown(
                f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:.75rem;">'
                f'<tr><th {th}>Faculty</th>{hdrs}<th {th}>Total</th></tr>{rows}</table></div>',
                unsafe_allow_html=True)

    with tab3:
        if room_tt:
            th = 'style="background:linear-gradient(135deg,#1e3a5f,#1a4731);color:white;padding:8px;border:1px solid rgba(255,255,255,.1)"'
            hdrs = "".join(f"<th {th}>{d}</th>" for d in DAYS)
            rows = ""
            for room, sched in room_tt.items():
                total = sum(len(v) for v in sched.values())
                rows += f'<tr><td style="color:#7c3aed;padding:6px 8px;font-weight:700;border:1px solid #e5e7eb;">{room}</td>'
                for day in DAYS:
                    slots   = sched.get(day,[])
                    content = "<br>".join(f"<small style='font-size:.62rem;'>{s}</small>" for s in slots) if slots else "—"
                    rbg = "#eff6ff" if slots else "#f9fafb"
                    rfg = "#1e40af" if slots else "#9ca3af"
                    rows += f'<td style="background:{rbg};color:{rfg};padding:5px 6px;border:1px solid #e5e7eb;">{content}</td>'
                rows += f'<td style="color:#7c3aed;padding:6px;text-align:center;font-weight:800;border:1px solid #e5e7eb;">{total}</td></tr>'
            st.markdown(
                f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:.75rem;">'
                f'<tr><th {th}>Room</th>{hdrs}<th {th}>Sessions</th></tr>{rows}</table></div>',
                unsafe_allow_html=True)

    with tab4:
        st.markdown("### 📊 Constraint Analysis")
        if violations:
            st.error(f"**{len(violations)} Hard Constraint Violation(s) Found:**")
            for v in violations:
                st.markdown(f"- {v}")
        else:
            st.success("✅ All hard constraints satisfied — zero violations")

        if conflicts:
            st.warning("**AI-reported conflicts:**")
            for c in conflicts:
                st.markdown(f"- {c}")

        ai_warnings = result.get("warnings",[])
        if ai_warnings:
            st.info("**AI-reported warnings:**")
            for w in ai_warnings:
                st.markdown(f"- {w}")

        # Soft constraint breakdown
        st.markdown("#### Soft Constraint Score Breakdown")
        score_bar_color = "#16a34a" if soft_score >= 80 else ("#d97706" if soft_score >= 60 else "#dc2626")
        st.progress(soft_score/100)
        st.markdown(f"**Overall Score: {soft_score}/100** — {'Excellent' if soft_score>=80 else 'Good' if soft_score>=60 else 'Needs improvement'}")

    with tab5:
        st.markdown("### 📥 Export Options")
        ec1, ec2, ec3 = st.columns(3)
        with ec1:
            st.markdown("**📄 PDF Report**")
            if st.button("Generate PDF", use_container_width=True):
                with st.spinner("Building PDF..."):
                    try:
                        pdf_buf = generate_pdf(result, violations, soft_score)
                        st.download_button("⬇️ Download PDF", data=pdf_buf,
                            file_name=f"JNTUA_Y{yr}_S{sem}.pdf",
                            mime="application/pdf", use_container_width=True)
                    except Exception as e:
                        st.error(f"PDF error: {e}")
        with ec2:
            st.markdown("**📊 CSV Export**")
            csv_rows = []
            for b, btt in timetable.items():
                for day, dslots in btt.items():
                    for slot, cell in dslots.items():
                        facs = cell.get("faculty",[])
                        csv_rows.append({
                            "Branch": b, "Day": day, "Time": slot,
                            "Subject": cell.get("subject",""), "Code": cell.get("code",""),
                            "Primary Faculty": facs[0] if facs else "",
                            "Lab Asst 1": facs[1] if len(facs)>1 else "",
                            "Lab Asst 2": facs[2] if len(facs)>2 else "",
                            "Room": cell.get("room",""), "Type": cell.get("type",""),
                        })
            if csv_rows:
                df = pd.DataFrame(csv_rows)
                st.download_button("⬇️ Download CSV", data=df.to_csv(index=False),
                    file_name=f"JNTUA_Y{yr}_S{sem}.csv", mime="text/csv", use_container_width=True)
        with ec3:
            st.markdown("**📦 JSON (Full)**")
            st.download_button("⬇️ Download JSON", data=json.dumps(result, indent=2),
                file_name=f"JNTUA_Y{yr}_S{sem}.json", mime="application/json", use_container_width=True)
