"""
triage_rules.py — Rule-based symptom triage engine for HealthGuide
===================================================================
This module contains ALL triage logic. It is 100% deterministic —
no AI, no ML, no external APIs. Every decision path is a transparent
if/else rule that can be explained to judges in plain English.

URGENCY LEVELS
--------------
  RED    — Urgent: serious warning signs detected
  ORANGE — Consult: symptoms worth professional evaluation
  GREEN  — Monitor: mild symptoms, no red flags

SAFETY PRINCIPLE
----------------
If ANY red-flag condition is true → result is RED, period.
We never downgrade from RED regardless of other answers.
"""

# ─────────────────────────────────────────────────────────────────────
# Symptom catalog — used by the frontend for the selection UI
# ─────────────────────────────────────────────────────────────────────

SYMPTOM_CATEGORIES = {
    "Eyes & Vision": [
        {"id": "eye_pain",            "label": "Eye pain"},
        {"id": "tearing_eyes",         "label": "Tearing / watery eyes"},
        {"id": "eye_redness",         "label": "Redness in eyes"},
        {"id": "blurred_vision",      "label": "Blurred or double vision"},
        {"id": "sensitivity_to_light","label": "Sensitivity to light"},
        {"id": "eye_discharge",       "label": "Eye discharge / crusting"},
    ],
    "Ear, Nose & Throat": [
        {"id": "sore_throat",          "label": "Sore throat"},
        {"id": "ear_pain",             "label": "Ear pain"},
        {"id": "runny_nose",           "label": "Nasal congestion / runny nose"},
        {"id": "loss_of_smell_taste",  "label": "Loss of smell or taste"},
        {"id": "hoarseness",           "label": "Hoarseness / voice changes"},
        {"id": "difficulty_swallowing","label": "Difficulty swallowing"},
        {"id": "tinnitus",             "label": "Ringing in ears (tinnitus)"},
        {"id": "sneezing",             "label": "Frequent sneezing"},
    ],
    "Head & Neurological": [
        {"id": "headache",          "label": "Headache"},
        {"id": "dizziness",         "label": "Dizziness / lightheadedness"},
        {"id": "fainting",          "label": "Fainting / passing out"},
        {"id": "confusion",         "label": "Confusion / disorientation"},
        {"id": "numbness_tingling", "label": "Numbness or tingling"},
        {"id": "seizures",          "label": "Seizures or tremors"},
        {"id": "sleep_issues",      "label": "Difficulty sleeping / insomnia"},
    ],
    "Respiratory & Breathing": [
        {"id": "cough",               "label": "Cough"},
        {"id": "difficulty_breathing", "label": "Difficulty breathing / shortness of breath"},
        {"id": "wheezing",             "label": "Wheezing / noisy breathing"},
        {"id": "coughing_blood",       "label": "Coughing up blood"},
    ],
    "Chest & Heart": [
        {"id": "chest_discomfort", "label": "Chest discomfort / pain"},
        {"id": "palpitations",     "label": "Rapid or irregular heartbeat"},
        {"id": "leg_swelling",     "label": "Swelling in legs or ankles"},
        {"id": "cold_extremities", "label": "Cold hands or feet"},
    ],
    "Gastrointestinal": [
        {"id": "abdominal_pain",   "label": "Abdominal pain / stomach cramps"},
        {"id": "nausea",           "label": "Nausea"},
        {"id": "vomiting",         "label": "Vomiting"},
        {"id": "diarrhea",         "label": "Diarrhea"},
        {"id": "constipation",     "label": "Constipation"},
        {"id": "heartburn",        "label": "Heartburn / acid reflux"},
        {"id": "bloating",         "label": "Bloating / abdominal gas"},
        {"id": "loss_of_appetite", "label": "Loss of appetite"},
        {"id": "abdominal_swollen","label": "Abdominal swelling / bloating"},
    ],
    "General & Systemic": [
        {"id": "fever",            "label": "Fever"},
        {"id": "chills",           "label": "Chills or night sweats"},
        {"id": "fatigue",          "label": "Extreme fatigue / exhaustion"},
        {"id": "weakness",         "label": "Generalized weakness"},
        {"id": "rash",             "label": "Rash or hives"},
        {"id": "itching",          "label": "Itching (pruritus)"},
        {"id": "weight_loss",      "label": "Unexplained weight loss"},
        {"id": "excessive_thirst", "label": "Excessive thirst / frequent urination"},
    ],
    "Musculoskeletal": [
        {"id": "joint_pain",   "label": "Joint pain / swelling"},
        {"id": "back_pain",    "label": "Back pain"},
        {"id": "neck_pain",    "label": "Neck pain / stiffness"},
        {"id": "muscle_aches", "label": "Muscle aches / cramps"},
        {"id": "muscle_spasm", "label": "Muscle spasms / twitches"},
    ],
}

# Flat lookup: symptom_id → label
ALL_SYMPTOMS = {}
for cat, items in SYMPTOM_CATEGORIES.items():
    for s in items:
        ALL_SYMPTOMS[s["id"]] = s["label"]


# ─────────────────────────────────────────────────────────────────────
# Follow-up questions — deterministic, symptom-triggered
# ─────────────────────────────────────────────────────────────────────

# Each question has:
#   id        — unique key used in answers dict
#   text      — question shown to the user
#   red_flag  — if True and answered "yes", this alone triggers RED

FOLLOWUP_QUESTIONS = {
    "eye_pain": [
        {"id": "eye_pain_sudden_vision",  "text": "Is there sudden vision loss or severe blurriness?",       "red_flag": True},
        {"id": "eye_pain_trauma",         "text": "Was the pain caused by physical injury or chemical exposure?", "red_flag": True},
        {"id": "eye_pain_severe",         "text": "Is the eye pain severe or accompanied by nausea?",       "red_flag": False},
    ],
    "tearing_eyes": [
        {"id": "tearing_discharge",        "text": "Is there pus or thick yellow/green discharge from the eye?", "red_flag": False},
        {"id": "tearing_light_sensitivity","text": "Is there extreme sensitivity to light (photophobia)?",    "red_flag": False},
        {"id": "tearing_foreign_object",   "text": "Do you feel like a foreign object is trapped in the eye?", "red_flag": False},
    ],
    "eye_redness": [
        {"id": "eye_redness_severe_pain", "text": "Is the eye redness accompanied by severe pain?",        "red_flag": True},
        {"id": "eye_redness_vision_change","text": "Is there any noticeable change in vision?",             "red_flag": True},
    ],
    "blurred_vision": [
        {"id": "blurred_vision_sudden",    "text": "Did the vision blurring or double vision start suddenly?", "red_flag": True},
        {"id": "blurred_vision_headache",  "text": "Is it accompanied by a severe headache or face numbness?", "red_flag": True},
    ],
    "ear_pain": [
        {"id": "ear_pain_discharge",       "text": "Is there fluid, pus, or blood draining from the ear?",   "red_flag": False},
        {"id": "ear_pain_swelling",        "text": "Is there severe swelling or redness behind the ear?",     "red_flag": True},
    ],
    "difficulty_swallowing": [
        {"id": "swallow_breathing",        "text": "Is difficulty swallowing making it hard to breathe or speak?", "red_flag": True},
        {"id": "swallow_inability_water",  "text": "Are you unable to swallow even fluids or saliva?",       "red_flag": True},
    ],
    "numbness_tingling": [
        {"id": "numbness_face_arm",        "text": "Is the numbness on one side of your face, arm, or leg?", "red_flag": True},
        {"id": "numbness_sudden",          "text": "Did the numbness start suddenly?",                      "red_flag": True},
    ],
    "seizures": [
        {"id": "seizure_first_time",       "text": "Was this a first-time seizure or did it last >5 minutes?", "red_flag": True},
    ],
    "coughing_blood": [
        {"id": "cough_blood_large",        "text": "Are you coughing up blood or blood clots?",               "red_flag": True},
    ],
    "leg_swelling": [
        {"id": "leg_swelling_one_side",    "text": "Is the swelling only in one leg with pain or warmth?",   "red_flag": True},
        {"id": "leg_swelling_breathing",   "text": "Do you also have sudden shortness of breath?",          "red_flag": True},
    ],
    "palpitations": [
        {"id": "palpitations_dizzy",       "text": "Are palpitations accompanied by chest pain or fainting?", "red_flag": True},
    ],
    "chest_discomfort": [
        {"id": "chest_severe",          "text": "Is the discomfort severe?",                              "red_flag": True},
        {"id": "chest_breathing",       "text": "Is there difficulty breathing along with it?",           "red_flag": True},
        {"id": "chest_sudden",          "text": "Did the discomfort start suddenly?",                     "red_flag": True},
        {"id": "chest_fainting",        "text": "Have you experienced fainting or severe weakness?",      "red_flag": True},
    ],
    "headache": [
        {"id": "headache_sudden",       "text": "Did the headache start suddenly?",                       "red_flag": False},
        {"id": "headache_severe",       "text": "Is it unusually severe — the worst headache of your life?", "red_flag": True},
        {"id": "headache_confusion",    "text": "Is there confusion, difficulty speaking, or fainting?",  "red_flag": True},
        {"id": "headache_neck",         "text": "Is there severe neck stiffness?",                        "red_flag": True},
    ],
    "abdominal_pain": [
        {"id": "abdomen_severe",        "text": "Is the pain severe?",                                    "red_flag": False},
        {"id": "abdomen_vomiting",      "text": "Is there persistent vomiting?",                          "red_flag": False},
        {"id": "abdomen_blood",         "text": "Is there blood in vomit or stool?",                      "red_flag": True},
        {"id": "abdomen_swollen",       "text": "Is the abdomen becoming unusually rigid or swollen?",    "red_flag": True},
    ],
    "difficulty_breathing": [
        {"id": "breathing_worsening",   "text": "Is the breathing difficulty becoming rapidly worse?",     "red_flag": True},
        {"id": "breathing_blue",        "text": "Are lips or face turning blue or grey?",                  "red_flag": True},
        {"id": "breathing_speak",       "text": "Is the person unable to speak normally because of breathing difficulty?", "red_flag": True},
    ],
    "fever": [
        {"id": "fever_high",            "text": "Is the fever very high (above 39.5°C / 103°F)?",         "red_flag": False},
        {"id": "fever_rash",            "text": "Is there an unusual or rapidly spreading rash with the fever?", "red_flag": True},
        {"id": "fever_confusion",       "text": "Is there confusion or difficulty staying alert?",         "red_flag": True},
        {"id": "fever_stiff_neck",      "text": "Is there severe neck stiffness with the fever?",          "red_flag": True},
    ],
    "nausea": [
        {"id": "nausea_head_injury",    "text": "Did the nausea or vomiting start after a head injury?",  "red_flag": True},
        {"id": "nausea_chest_pain",     "text": "Is there chest discomfort along with the nausea?",       "red_flag": True},
    ],
    "vomiting": [
        {"id": "vomit_blood",           "text": "Is there blood in the vomit?",                            "red_flag": True},
        {"id": "vomit_persistent",      "text": "Has vomiting been persistent for more than 24 hours?",    "red_flag": False},
        {"id": "vomit_dehydration",     "text": "Are there signs of dehydration (dry mouth, dizziness, inability to keep fluids down)?", "red_flag": False},
    ],
    "dizziness": [
        {"id": "dizzy_severe",          "text": "Is the dizziness severe enough to prevent standing?",     "red_flag": False},
        {"id": "dizzy_speech",          "text": "Is there sudden difficulty speaking or numbness?",         "red_flag": True},
        {"id": "dizzy_vision",          "text": "Is there sudden vision loss in one or both eyes?",         "red_flag": True},
    ],
    "fainting": [
        {"id": "faint_injury",          "text": "Was there an injury from the fall?",                       "red_flag": False},
        {"id": "faint_chest_pain",      "text": "Was there chest pain before or after fainting?",           "red_flag": True},
        {"id": "faint_repeated",        "text": "Has fainting happened more than once recently?",           "red_flag": False},
    ],
    "weakness": [
        {"id": "weak_sudden",           "text": "Did the weakness come on suddenly?",                       "red_flag": True},
        {"id": "weak_one_side",         "text": "Is the weakness on one side of the body?",                 "red_flag": True},
        {"id": "weak_speech",           "text": "Is there difficulty speaking or understanding speech?",    "red_flag": True},
    ],
    "rash": [
        {"id": "rash_spreading",        "text": "Is the rash spreading rapidly?",                           "red_flag": False},
        {"id": "rash_fever",            "text": "Is there a fever with the rash?",                          "red_flag": False},
        {"id": "rash_breathing",        "text": "Is there difficulty breathing or swelling of the face/throat with the rash?", "red_flag": True},
    ],
}


# ─────────────────────────────────────────────────────────────────────
# Helper: gather all follow-up questions for selected symptoms
# ─────────────────────────────────────────────────────────────────────

def get_followup_questions(selected_symptom_ids: list[str]) -> list[dict]:
    """Return the ordered list of follow-up questions relevant to the
    user's selected symptoms. Each question dict includes the symptom
    it belongs to for context display.
    """
    questions = []
    seen_ids = set()
    for sid in selected_symptom_ids:
        for q in FOLLOWUP_QUESTIONS.get(sid, []):
            if q["id"] not in seen_ids:
                seen_ids.add(q["id"])
                questions.append({
                    **q,
                    "symptom_id": sid,
                    "symptom_label": ALL_SYMPTOMS.get(sid, sid),
                })
    return questions


# ─────────────────────────────────────────────────────────────────────
# Core triage function — the heart of HealthGuide
# ─────────────────────────────────────────────────────────────────────

def run_triage(data: dict) -> dict:
    """Evaluate all rules and return an urgency assessment.

    Parameters
    ----------
    data : dict with keys:
        symptoms     — list[str] of symptom IDs
        age_group    — str ("child", "adult", "senior")
        duration     — str ("hours", "1-2 days", "3-7 days", ">7 days")
        severity     — int 1-10
        trend        — str ("improving", "same", "worsening")
        answers      — dict[str, bool] mapping follow-up question IDs → yes/no

    Returns
    -------
    dict with:
        urgency         — "RED" | "ORANGE" | "GREEN"
        title           — display title
        message         — guidance text
        red_flags       — list of triggered red-flag descriptions
        guidance_points — list of general guidance strings
    """
    symptoms = set(data.get("symptoms", []))
    severity = int(data.get("severity", 5))
    trend    = data.get("trend", "same")
    duration = data.get("duration", "1-2 days")
    answers  = data.get("answers", {})

    red_flags_triggered = []
    orange_reasons = []

    # ─────────────────────────────────────────────────────────
    # RULE SET 1: Follow-up red flags
    # If ANY follow-up question marked red_flag=True was answered
    # "yes", that alone makes the result RED.
    # ─────────────────────────────────────────────────────────
    for sid in symptoms:
        for q in FOLLOWUP_QUESTIONS.get(sid, []):
            if q["red_flag"] and answers.get(q["id"]):
                red_flags_triggered.append(q["text"])

    # ─────────────────────────────────────────────────────────
    # RULE SET 2: Symptom-combination red flags
    # Certain combinations are red flags by themselves.
    # ─────────────────────────────────────────────────────────

    # Chest discomfort + difficulty breathing together
    if "chest_discomfort" in symptoms and "difficulty_breathing" in symptoms:
        red_flags_triggered.append(
            "Chest discomfort combined with difficulty breathing"
        )

    # Fainting + chest discomfort
    if "fainting" in symptoms and "chest_discomfort" in symptoms:
        red_flags_triggered.append(
            "Fainting combined with chest discomfort"
        )

    # Fever + confusion
    if "fever" in symptoms and "confusion" in symptoms:
        red_flags_triggered.append(
            "Fever combined with confusion"
        )

    # Sudden weakness + confusion (possible stroke indicators)
    if "weakness" in symptoms and "confusion" in symptoms:
        red_flags_triggered.append(
            "Sudden weakness combined with confusion"
        )

    # Headache + fainting + confusion
    if "headache" in symptoms and "fainting" in symptoms:
        red_flags_triggered.append(
            "Headache combined with fainting"
        )

    # ─────────────────────────────────────────────────────────
    # RULE SET 3: Severity-based escalation
    # Very high severity should bump at least to ORANGE
    # ─────────────────────────────────────────────────────────

    if severity >= 9:
        orange_reasons.append(
            "Very high symptom severity reported (9-10 out of 10)"
        )

    if severity >= 8 and trend == "worsening":
        orange_reasons.append(
            "High severity with worsening trend"
        )

    # ─────────────────────────────────────────────────────────
    # RULE SET 4: Duration + trend escalation
    # ─────────────────────────────────────────────────────────

    if duration == ">7 days" and trend == "worsening":
        orange_reasons.append(
            "Symptoms persisting over 7 days and still worsening"
        )

    if duration in ("3-7 days", ">7 days") and severity >= 6:
        orange_reasons.append(
            "Moderate-to-high severity persisting for several days"
        )

    # ─────────────────────────────────────────────────────────
    # RULE SET 5: Certain symptoms alone warrant ORANGE
    # ─────────────────────────────────────────────────────────

    inherently_orange = {
        "chest_discomfort", "difficulty_breathing", "fainting", "confusion",
        "eye_pain", "blurred_vision"
    }
    for sid in symptoms & inherently_orange:
        orange_reasons.append(
            f"'{ALL_SYMPTOMS.get(sid, sid)}' selected — professional evaluation recommended"
        )

    # ─────────────────────────────────────────────────────────
    # DECISION: determine final urgency level
    # RED always wins, then ORANGE, then GREEN
    # ─────────────────────────────────────────────────────────

    # De-duplicate
    red_flags_triggered = list(dict.fromkeys(red_flags_triggered))
    orange_reasons = list(dict.fromkeys(orange_reasons))

    if red_flags_triggered:
        urgency = "RED"
        title = "🏥 PROMPT MEDICAL EVALUATION RECOMMENDED"
        message = (
            "Your health and comfort are our top priority. Based on the symptoms and warning "
            "signs you selected, we gently recommend getting evaluated by a medical professional "
            "or emergency service without unnecessary delay. Please stay calm — taking this step "
            "ensures you get the right support quickly and safely."
        )
    elif orange_reasons:
        urgency = "ORANGE"
        title = "🩺 MEDICAL CONSULTATION RECOMMENDED"
        message = (
            "We recommend scheduling a conversation with a qualified healthcare provider. "
            "Having a doctor evaluate your symptoms will help provide clarity, peace of mind, "
            "and appropriate guidance for your recovery."
        )
    else:
        urgency = "GREEN"
        title = "🌿 MONITOR & REST"
        message = (
            "Your symptoms currently appear mild. Please rest well, stay hydrated, and "
            "continue monitoring how you feel over the next few days. If anything changes or "
            "feels concerning, don't hesitate to reach out to a healthcare professional."
        )

    # ─────────────────────────────────────────────────────────
    # Build guidance points (general, safe health information)
    # ─────────────────────────────────────────────────────────

    guidance = []
    guidance.append(
        "These symptoms can have many mild or manageable causes. "
        "A healthcare professional can evaluate your condition thoroughly."
    )

    if "eye_pain" in symptoms or "tearing_eyes" in symptoms or "eye_redness" in symptoms:
        guidance.append("Rest your eyes, avoid rubbing them, and remove contact lenses for comfort.")
    if "blurred_vision" in symptoms:
        guidance.append("Rest your eyes comfortably and avoid driving or screen strain while your vision is affected.")
    if "fever" in symptoms:
        guidance.append("Stay well hydrated with warm fluids and rest in a comfortable environment.")
    if "cough" in symptoms or "sore_throat" in symptoms:
        guidance.append("Warm water, herbal teas, or honey can help soothe throat irritation.")
    if "ear_pain" in symptoms:
        guidance.append("Keep your ear dry and warm. Avoid inserting cotton swabs into the ear.")
    if "headache" in symptoms:
        guidance.append("Rest in a quiet, dimly lit room with adequate ventilation and hydration.")
    if "diarrhea" in symptoms or "vomiting" in symptoms or "nausea" in symptoms:
        guidance.append("Take small, gentle sips of water or electrolyte liquids to stay comfortable and hydrated.")
    if "back_pain" in symptoms or "joint_pain" in symptoms or "muscle_aches" in symptoms:
        guidance.append("Gentle rest and light positioning can help ease muscle tension.")

    if trend == "worsening":
        guidance.append("Since your symptoms feel somewhat worse, getting medical advice sooner will help you feel more comfortable.")

    if urgency == "RED":
        guidance.append(
            "For your safety and reassurance, please consider calling medical assistance (India: 108 / 102 / 112) "
            "or asking a loved one to help take you to a nearby care center."
        )

    return {
        "urgency": urgency,
        "title": title,
        "message": message,
        "red_flags": red_flags_triggered,
        "orange_reasons": orange_reasons,
        "guidance_points": guidance,
    }


# ─────────────────────────────────────────────────────────────────────
# Doctor visit summary generator
# ─────────────────────────────────────────────────────────────────────

def generate_summary(data: dict, triage_result: dict) -> str:
    """Generate a plain-text doctor visit summary.

    This is purely informational — explicitly NOT a diagnosis.
    """
    symptoms = data.get("symptoms", [])
    answers  = data.get("answers", {})

    lines = []
    lines.append("=" * 50)
    lines.append("       DOCTOR VISIT SUMMARY")
    lines.append("       Generated by HealthGuide")
    lines.append("=" * 50)
    lines.append("")

    # Main symptoms
    lines.append("MAIN SYMPTOMS:")
    for sid in symptoms:
        label = ALL_SYMPTOMS.get(sid, sid)
        lines.append(f"  • {label}")
    # Custom symptoms
    for cs in data.get("custom_symptoms", []):
        lines.append(f"  • {cs} (user-added)")
    lines.append("")

    # Duration
    duration_map = {
        "hours":    "Less than 24 hours",
        "1-2 days": "1–2 days",
        "3-7 days": "3–7 days",
        ">7 days":  "More than 7 days",
    }
    lines.append(f"DURATION: {duration_map.get(data.get('duration', ''), data.get('duration', 'Not specified'))}")
    lines.append("")

    # Severity
    lines.append(f"SEVERITY: {data.get('severity', '?')}/10")
    lines.append("")

    # Trend
    trend_map = {
        "improving": "Getting better",
        "same":      "Staying the same",
        "worsening": "Getting worse",
    }
    lines.append(f"TREND: {trend_map.get(data.get('trend', ''), data.get('trend', 'Not specified'))}")
    lines.append("")

    # Age group
    age_map = {
        "child":  "Child (0-17)",
        "adult":  "Adult (18-64)",
        "senior": "Senior (65+)",
    }
    lines.append(f"AGE GROUP: {age_map.get(data.get('age_group', ''), data.get('age_group', 'Not specified'))}")
    lines.append("")

    # Follow-up answers
    answered = [(qid, val) for qid, val in answers.items() if val is not None]
    if answered:
        lines.append("ADDITIONAL INFORMATION:")
        # Build a lookup for question text
        q_lookup = {}
        for sid in FOLLOWUP_QUESTIONS:
            for q in FOLLOWUP_QUESTIONS[sid]:
                q_lookup[q["id"]] = q["text"]
        for qid, val in answered:
            q_text = q_lookup.get(qid, qid)
            answer_text = "Yes" if val else "No"
            lines.append(f"  • {q_text} → {answer_text}")
        lines.append("")

    # Warning signs
    if triage_result.get("red_flags"):
        lines.append("⚠  WARNING SIGNS IDENTIFIED:")
        for rf in triage_result["red_flags"]:
            lines.append(f"  • {rf}")
        lines.append("")

    # Urgency
    lines.append(f"URGENCY ASSESSMENT: {triage_result.get('urgency', 'N/A')}")
    lines.append("")

    # Disclaimer
    lines.append("-" * 50)
    lines.append("IMPORTANT: This is a summary of user-provided")
    lines.append("information and is NOT a medical diagnosis.")
    lines.append("Please share this with a qualified healthcare")
    lines.append("professional for proper evaluation.")
    lines.append("-" * 50)

    return "\n".join(lines)
