"""
app.py — Flask backend for HealthGuide
========================================
Serves the multi-step symptom checker UI, runs the deterministic triage engine,
computes non-diagnostic condition pattern overlap, and generates doctor summary QR codes.
No AI, no ML, no external APIs.

Routes:
  GET  /                → Welcome page
  GET  /check           → Symptom checker page
  POST /api/followups   → Get follow-up questions for selected symptoms
  POST /api/triage      → Run triage rules & condition pattern matching
  POST /api/summary     → Generate doctor visit summary text & base64 QR code
"""

from flask import Flask, jsonify, render_template, request

from triage_rules import (
    SYMPTOM_CATEGORIES,
    ALL_SYMPTOMS,
    get_followup_questions,
    run_triage,
    generate_summary,
)
from condition_guidance import match_conditions, generate_summary_qr_base64

app = Flask(__name__)
app.secret_key = "healthguide-hackathon-demo"


# ─── Page routes ─────────────────────────────────────────────────────

@app.route("/")
def index():
    """Welcome / landing page."""
    return render_template("index.html")


@app.route("/check")
def check():
    """Main symptom checker — single-page multi-step flow."""
    return render_template(
        "check.html",
        symptom_categories=SYMPTOM_CATEGORIES,
    )


# ─── API routes ──────────────────────────────────────────────────────

@app.route("/api/followups", methods=["POST"])
def api_followups():
    """Return follow-up questions for the selected symptoms."""
    data = request.get_json(force=True)
    symptom_ids = data.get("symptoms", [])
    questions = get_followup_questions(symptom_ids)
    return jsonify(questions)


@app.route("/api/triage", methods=["POST"])
def api_triage():
    """Run rule-based triage and condition pattern matching.

    Expects JSON:
        {
            "symptoms": [...],
            "age_group": "adult",
            "duration": "1-2 days",
            "severity": 6,
            "trend": "worsening",
            "answers": {"chest_severe": true, ...}
        }

    Returns JSON with urgency assessment AND possible condition categories.
    """
    data = request.get_json(force=True)

    if not data.get("symptoms") and not data.get("custom_symptoms"):
        return jsonify({"error": "No symptoms selected"}), 400

    # 1. Run rule-based triage assessment
    triage_result = run_triage(data)

    # 2. Run deterministic condition pattern matching
    conditions = match_conditions(data)

    triage_result["possible_conditions"] = conditions
    return jsonify(triage_result)


@app.route("/api/summary", methods=["POST"])
def api_summary():
    """Generate doctor visit summary text and shareable QR code."""
    data = request.get_json(force=True)
    triage_input = data.get("triage_input", {})
    triage_result = data.get("triage_result", {})

    summary_text = generate_summary(triage_input, triage_result)
    qr_base64 = generate_summary_qr_base64(summary_text)

    return jsonify({
        "summary": summary_text,
        "qr_base64": qr_base64,
    })


# ─── Run ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5001)
