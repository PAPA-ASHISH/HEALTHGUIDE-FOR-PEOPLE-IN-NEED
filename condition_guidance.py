"""
condition_guidance.py — Deterministic Condition Pattern Matching for HealthGuide
================================================================================
This module matches user symptom patterns to educational condition categories using
transparent, deterministic rules.

SAFETY RULES
------------
1. NEVER claim a confirmed medical diagnosis.
2. NEVER say "You have X" or "Your condition is harmless".
3. Use non-diagnostic, educational language: "Some symptoms overlap with...".
4. Require MULTIPLE symptom matches for high overlap (never 1 symptom alone).
5. Zero AI, zero ML, zero probability scores.
"""

import base64
import io
import qrcode

# ─────────────────────────────────────────────────────────────────────
# CONDITION RULES CATALOG
# ─────────────────────────────────────────────────────────────────────

CONDITION_RULES = {
    "upper_respiratory_pattern": {
        "name": "Common Upper Respiratory Pattern (e.g. Cold / Throat Irritation)",
        "symptoms": ["cough", "sore_throat", "runny_nose", "sneezing", "fever", "hoarseness", "loss_of_smell_taste"],
        "description": "A group of common mild viral or environmental irritations affecting the nose, throat, and upper airways.",
        "why_relevant": "Your selected symptoms (such as throat discomfort, coughing, or nasal congestion) commonly occur together during mild upper airway reactions.",
        "differentiating_factors": "Chest clear of wheezing, absence of severe breathing difficulty, and symptoms usually resolving within 7 to 10 days.",
        "discussion_questions": [
            "Could my throat or nasal symptoms be related to a common seasonal viral infection?",
            "What soothing self-care measures or home hydration remedies do you recommend?",
            "What specific warning signs should I monitor for over the coming week?"
        ]
    },
    "viral_gastrointestinal_pattern": {
        "name": "Gastrointestinal & Digestive Pattern",
        "symptoms": ["nausea", "vomiting", "diarrhea", "abdominal_pain", "loss_of_appetite", "bloating", "fever", "chills"],
        "description": "Temporary irritation of the digestive tract often associated with dietary changes, mild stomach bugs, or hydration imbalances.",
        "why_relevant": "Symptoms like nausea, loose stools, or stomach cramps frequently occur together when the digestive system experiences temporary upset.",
        "differentiating_factors": "Absence of severe sharp localized abdominal pain, no blood in vomit or stool, and ability to keep small sips of fluid down.",
        "discussion_questions": [
            "Are my digestive symptoms consistent with a temporary stomach virus or dietary reaction?",
            "What oral electrolyte solutions or gentle diet guidelines should I follow?",
            "At what point would blood work or stool testing be appropriate?"
        ]
    },
    "tension_migraine_headache_pattern": {
        "name": "Headache & Neurological Strain Pattern",
        "symptoms": ["headache", "dizziness", "fatigue", "sensitivity_to_light", "neck_pain", "nausea", "sleep_issues"],
        "description": "Head discomfort often linked to muscle tension, eye strain, dehydration, stress, lack of sleep, or migraine tendencies.",
        "why_relevant": "Headache combined with fatigue, light sensitivity, or neck tightness commonly points toward tension or sensory strain.",
        "differentiating_factors": "Gradual onset (not a sudden 'thunderclap'), absence of high fever, no confusion or localized body numbness.",
        "discussion_questions": [
            "Could my headache be connected to posture, neck muscle tension, or eye strain?",
            "Are there specific trigger factors (such as sleep, hydration, or screen time) I should track?",
            "When should I consider prescription headache management options?"
        ]
    },
    "ocular_eye_irritation_pattern": {
        "name": "Ocular / Eye Surface Irritation Pattern",
        "symptoms": ["eye_pain", "tearing_eyes", "eye_redness", "blurred_vision", "sensitivity_to_light", "eye_discharge"],
        "description": "Surface inflammation or irritation of the eyes, which can be caused by dry air, allergies, strain, or mild conjunctival irritation.",
        "why_relevant": "Watery eyes, redness, or light sensitivity often point to surface eye tissue sensitivity or fatigue.",
        "differentiating_factors": "Normal pupil reaction, absence of deep throbbing eye pain, and no sudden significant drop in visual clarity.",
        "discussion_questions": [
            "Is my eye discomfort caused by environmental allergies, dry eyes, or a mild infection?",
            "Should I refrain from wearing contact lenses or use lubricating drops?",
            "Would a specialized eye examination be recommended?"
        ]
    },
    "musculoskeletal_strain_pattern": {
        "name": "Musculoskeletal & Joint Strain Pattern",
        "symptoms": ["back_pain", "joint_pain", "muscle_aches", "neck_pain", "muscle_spasm", "fatigue"],
        "description": "Tension, inflammation, or physical fatigue affecting muscles, ligaments, or joint tissue after strain or postural stress.",
        "why_relevant": "Localized aches in the back, neck, or joints frequently stem from physical exertion, posture, or gentle systemic strain.",
        "differentiating_factors": "Pain varies with body movement or rest, with no high persistent fever or joint redness.",
        "discussion_questions": [
            "Could my muscle or joint pain be related to physical posture or strain?",
            "Would gentle physical therapy, stretching, or warm compress therapy be beneficial?",
            "Are there specific movements I should avoid while recovering?"
        ]
    },
    "allergic_rhinitis_pattern": {
        "name": "Allergic / Environmental Hypersensitivity Pattern",
        "symptoms": ["runny_nose", "sneezing", "itching", "tearing_eyes", "sore_throat", "cough"],
        "description": "Hypersensitivity reactions of the nasal passages and eyes triggered by airborne allergens like pollen, dust, or pet dander.",
        "why_relevant": "Frequent sneezing accompanied by clear watery nasal drainage and itchy eyes is a classic indicator of allergic sensitivity.",
        "differentiating_factors": "Absence of high fever, symptoms recurring in specific environments or seasons, and clear nasal discharge.",
        "discussion_questions": [
            "Do my symptoms suggest environmental or seasonal allergies?",
            "Would allergy testing or non-drowsy antihistamines be helpful for me?",
            "What environmental controls can reduce allergen exposure at home?"
        ]
    },
    "lower_respiratory_chest_pattern": {
        "name": "Lower Airway / Bronchial Pattern",
        "symptoms": ["cough", "difficulty_breathing", "wheezing", "chest_discomfort", "coughing_blood", "fever", "fatigue"],
        "description": "Irritation or congestion involving the lower bronchial passages or lungs.",
        "why_relevant": "Persistent coughing with chest tightness or wheezing indicates lower respiratory involvement.",
        "differentiating_factors": "Audible wheezing or deep chest cough, requiring professional auscultation with a stethoscope.",
        "discussion_questions": [
            "Should my chest sounds be checked with a stethoscope?",
            "Would a chest X-ray or breathing test (spirometry) be appropriate?",
            "What breathing exercises or prescribed inhalers would be recommended?"
        ]
    },
    "acid_reflux_gastric_pattern": {
        "name": "Acid Reflux & Gastric Discomfort Pattern",
        "symptoms": ["heartburn", "nausea", "abdominal_pain", "bloating", "loss_of_appetite", "chest_discomfort"],
        "description": "Irritation caused by stomach acid moving upward into the esophagus or stomach lining inflammation.",
        "why_relevant": "Heartburn, upper stomach discomfort, and nausea after meals frequently align with acid reflux.",
        "differentiating_factors": "Burning sensation behind the breastbone often related to meals or lying down, improving with upright posture.",
        "discussion_questions": [
            "Could my chest or stomach discomfort be related to acid reflux or indigestion?",
            "What dietary adjustments or timing changes around meals could help?",
            "Would antacids or acid-suppressing medication be suitable for me?"
        ]
    },
    "systemic_viral_chills_pattern": {
        "name": "Systemic Viral / Fever Response Pattern",
        "symptoms": ["fever", "chills", "fatigue", "muscle_aches", "headache", "weakness", "loss_of_appetite"],
        "description": "The body's natural immune response to a systemic viral challenge, characterized by fever, chills, and body aches.",
        "why_relevant": "Fever accompanied by generalized muscle aches, chills, and fatigue reflects systemic immune activation.",
        "differentiating_factors": "Generalized body aches rather than sharp localized pain, with gradual improvement as rest is maintained.",
        "discussion_questions": [
            "Is my fever pattern consistent with a typical seasonal viral illness?",
            "What hydration schedule and rest protocols do you suggest?",
            "How many days should I expect these systemic aches to persist?"
        ]
    }
}


# ─────────────────────────────────────────────────────────────────────
# RULE-BASED MATCHING ENGINE
# ─────────────────────────────────────────────────────────────────────

def match_conditions(user_data: dict) -> list[dict]:
    """Deterministically analyze user symptoms against condition patterns.

    Returns a list of matched condition objects sorted by overlap level.
    """
    user_symptoms = set(user_data.get("symptoms", []))
    severity = int(user_data.get("severity", 5))
    duration = user_data.get("duration", "1-2 days")
    answers = user_data.get("answers", {})

    matches = []

    for key, rule in CONDITION_RULES.items():
        rule_symptoms = set(rule["symptoms"])
        matching = user_symptoms & rule_symptoms
        match_count = len(matching)

        # Safety: Never match on 0 symptoms. Require at least 2 matching symptoms,
        # or 1 symptom if severity/duration provides strong supporting overlap.
        if match_count < 1:
            continue

        if match_count >= 3:
            match_level = "More symptom overlap"
        elif match_count == 2:
            match_level = "Some symptom overlap"
        elif match_count == 1 and (severity >= 7 or duration in ("3-7 days", ">7 days")):
            match_level = "Limited overlap"
        else:
            continue

        # Get friendly labels for matching symptoms
        from triage_rules import ALL_SYMPTOMS
        matching_labels = [ALL_SYMPTOMS.get(sid, sid) for sid in matching]

        matches.append({
            "id": key,
            "name": rule["name"],
            "match_level": match_level,
            "match_count": match_count,
            "matching_symptoms": matching_labels,
            "description": rule["description"],
            "why_relevant": rule["why_relevant"],
            "differentiating_factors": rule["differentiating_factors"],
            "discussion_questions": rule["discussion_questions"],
            "disclaimer": "This is an educational symptom pattern comparison, not a medical diagnosis. Only a qualified healthcare professional can diagnose conditions."
        })

    # Sort matches by match_count descending (most overlapping first)
    matches.sort(key=lambda x: x["match_count"], reverse=True)

    # Return top 3 most relevant matches to avoid clutter
    return matches[:3]


# ─────────────────────────────────────────────────────────────────────
# SUMMARY QR CODE GENERATOR
# ─────────────────────────────────────────────────────────────────────

def generate_summary_qr_base64(summary_text: str) -> str:
    """Generate a compact QR code encoding the plain text summary.

    Returns a base64-encoded PNG string for <img src="data:image/png;base64,...">
    """
    try:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=6,
            border=2,
        )
        qr.add_data(summary_text)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return base64.b64encode(buf.read()).decode("ascii")
    except Exception as e:
        print(f"Error generating summary QR code: {e}")
        return ""
