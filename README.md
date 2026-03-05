# JNTUA CEA Automated Timetable System — v4.0

## Hackathon-Grade Implementation

### Features (Full Spec Compliance)
- **AI-Powered Generation** — Groq LLaMA 3.3 70B, conflict-free in <15 seconds
- **Hard Constraint Enforcement** — Faculty clash, room clash, lunch block, lab rules
- **Soft Constraint Optimization** — Consecutive periods, subject distribution, scored 0–100
- **Faculty Availability Matrix** — Day×period availability, strictly respected
- **Generation Logs** — Timestamps, execution time, soft scores, full audit trail
- **CSV Import** — Bulk upload faculty and subjects with validation
- **Multi-View Export** — Class-wise, Faculty-wise, Room-wise timetable views
- **PDF/CSV/JSON Download** — All three formats supported
- **Auto-Regenerate** — Detects input changes, clears stale timetable
- **Infeasibility Reporting** — Clear conflict report when hard constraints violated

### Setup

```bash
pip install -r requirements.txt
# Create .env file:
echo "GROQ_API_KEY=your_key_here" > .env
streamlit run app.py
```

### Demo Credentials
- Super Admin: `admin` / `admin123`
- HOD (CSE): `cse_hod` / `hod123`

### Scale Support
- 30–50 faculty, 80–150 subjects, 15–25 rooms, 3–8 classes

### Pages
| Page | Access | Description |
|------|--------|-------------|
| Dashboard | Public | Stats, system health, demo credentials |
| Generate Timetable | Public | AI generation with constraint analysis |
| Manage Subjects | Admin | CRUD + CSV import |
| Manage Faculty | Admin | CRUD + availability |
| Faculty Availability | Admin | Day×period matrix |
| Manage Rooms | Admin | Classroom + lab per branch |
| CSV Import | Super Admin | Bulk faculty/subject upload |
| Generation Logs | Admin | Full audit trail |
