# HealthGuide 🩺

**Rule-based symptom awareness and urgency guidance tool.**

No AI. No ML. No external APIs. Just transparent, deterministic rules.

---

## What It Does

HealthGuide helps users:
1. Select and organize their symptoms
2. Answer simple follow-up questions
3. Get a transparent urgency assessment (RED / ORANGE / GREEN)
4. Generate a doctor visit summary they can print or share

**It does NOT diagnose diseases.** It helps people recognize warning signs and communicate more clearly with healthcare professionals.

---

## Quick Start

```bash
cd "Hackathon Real"
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open [http://localhost:5000](http://localhost:5000)

---

## Demo Flow

```
User opens HealthGuide
  → Selects symptoms (searchable, categorized, or custom)
  → Enters basic info (age group, duration, severity, trend)
  → Answers yes/no follow-up questions (one at a time)
  → Rule engine checks red flags + symptom combinations
  → System shows urgency level with guidance
  → User generates a doctor-ready symptom summary
  → Summary can be copied or downloaded
```

---

## Architecture

```
Hackathon Real/
├── app.py              # Flask routes + API endpoints
├── triage_rules.py     # Rule engine (all triage logic lives here)
├── requirements.txt    # Just Flask
├── static/
│   └── style.css       # Design system (calming healthcare palette)
├── templates/
│   ├── index.html      # Welcome / landing page
│   └── check.html      # Multi-step symptom checker (SPA-style)
└── README.md
```

---

## How the Rules Work (for Judges)

### Urgency Levels

| Level | Meaning | Trigger |
|-------|---------|---------|
| 🚨 RED | Urgent | Any red-flag follow-up answered "yes", or dangerous symptom combinations |
| 🟠 ORANGE | Consult | Inherently concerning symptoms, high severity, long duration + worsening |
| 🟢 GREEN | Monitor | No red flags, no escalation triggers |

### Rule Categories (in `triage_rules.py`)

1. **Follow-up red flags** — specific yes/no questions marked as red_flag=True
2. **Symptom combinations** — e.g., chest discomfort + difficulty breathing
3. **Severity escalation** — severity 9-10 → ORANGE, severity 8+ and worsening → ORANGE
4. **Duration escalation** — symptoms >7 days and still worsening → ORANGE
5. **Inherently concerning** — chest discomfort, difficulty breathing, fainting, confusion → always ORANGE minimum

### Safety Guarantee

**RED always wins.** If any red-flag condition is triggered, the result is RED regardless of all other answers. There is no way for mild answers to override a red flag.

---

## What It Explicitly Does NOT Do

- ❌ Diagnose diseases
- ❌ Prescribe medications
- ❌ Use AI, ML, or LLM APIs
- ❌ Claim certainty about causes
- ❌ Store personal health data
- ❌ Replace healthcare professionals

---

## Value Proposition

> "HealthGuide doesn't try to replace doctors or diagnose patients. It helps people organize their symptoms, recognize potentially urgent warning signs, and communicate more clearly with healthcare professionals."
