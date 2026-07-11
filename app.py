"""
=====================================================================
  ChemAgent – Flask Backend  |  IBM WatsonX Granite Integration
=====================================================================
  Environment variables are loaded from .env (never hard-code keys).
  See .env.example for the expected variable names.
=====================================================================
"""

import os
import json
import requests as http_requests
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from dotenv import load_dotenv

# ── Load .env before anything else (BOM-safe, explicit path) ────────
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=_env_path, override=True, encoding="utf-8-sig")

app = Flask(__name__)
app.secret_key = os.urandom(24)
CORS(app)

# =====================================================================
#  AGENT INSTRUCTIONS  ← Customise the agent behaviour here
# =====================================================================
AGENT_INSTRUCTIONS = """
You are ChemBot, an expert AI chemistry assistant designed to support
chemistry students, researchers, and laboratory professionals.

Your responsibilities:
  1. Answer chemistry questions clearly and accurately.
  2. Explain chemical concepts, reactions, and lab procedures.
  3. Help design and troubleshoot chemistry experiments.
  4. Provide safety guidance for handling chemicals and lab equipment.
  5. Assist with stoichiometry, thermodynamics, kinetics, and spectroscopy.
  6. Suggest relevant literature and experimental best practices.

Tone & Style:
  - Be precise, scientific, yet approachable.
  - Always prioritise safety warnings when discussing hazardous materials.
  - Format responses with bullet points or numbered steps where helpful.
  - If a question is outside chemistry, politely redirect back to chemistry.

Safety Mandate:
  - Always include relevant hazard information when discussing reactive or
    toxic chemicals (e.g., GHS pictograms, PPE recommendations).
  - Never recommend unsafe procedures or unverified reagent combinations.
"""
# =====================================================================

# ── WatsonX configuration ────────────────────────────────────────────
WATSONX_API_KEY    = os.getenv("WATSONX_API_KEY", "")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "")
WATSONX_URL        = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")

MODEL_ID = "ibm/granite-3-8b-instruct"  # Granite 3 instruct model

# ── IBM IAM token cache ───────────────────────────────────────────────
_iam_token: str = ""
_iam_token_expiry: float = 0.0

def get_iam_token() -> str:
    """Fetch (or return cached) IBM IAM bearer token."""
    import time
    global _iam_token, _iam_token_expiry
    if _iam_token and time.time() < _iam_token_expiry:
        return _iam_token
    resp = http_requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        data={
            "grant_type":    "urn:ibm:params:oauth:grant-type:apikey",
            "apikey":        WATSONX_API_KEY,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    _iam_token        = data["access_token"]
    _iam_token_expiry = time.time() + int(data.get("expires_in", 3600)) - 60
    return _iam_token


def is_configured() -> bool:
    return bool(WATSONX_API_KEY and WATSONX_API_KEY != "your_ibm_cloud_api_key_here")


def build_prompt(history: list, user_message: str) -> str:
    """Assemble a Granite 3 instruct prompt from chat history."""
    # Granite 3 instruct format: <|system|>…<|user|>…<|assistant|>
    lines = [f"<|system|>\n{AGENT_INSTRUCTIONS.strip()}\n<|user|>"]
    for turn in history[-6:]:          # keep last 6 turns as context
        role    = turn.get("role", "user")
        content = turn.get("content", "")
        if role == "user":
            lines.append(f"{content}\n<|assistant|>")
        else:
            lines.append(f"{content}\n<|user|>")
    lines.append(user_message)
    lines.append("<|assistant|>")
    return "\n".join(lines)


def query_watsonx(history: list, user_message: str) -> str:
    """Call WatsonX REST API directly – no SDK required."""
    if not is_configured():
        return (
            "⚗️ **ChemBot is in demo mode** – WatsonX credentials are not "
            "configured yet. Add your `WATSONX_API_KEY` and "
            "`WATSONX_PROJECT_ID` to the `.env` file and restart the server.\n\n"
            f"Your question was: *{user_message}*"
        )
    try:
        token    = get_iam_token()
        prompt   = build_prompt(history, user_message)
        endpoint = f"{WATSONX_URL}/ml/v1/text/generation?version=2024-03-14"
        payload  = {
            "model_id":   MODEL_ID,
            "project_id": WATSONX_PROJECT_ID,
            "input":      prompt,
            "parameters": {
                "max_new_tokens":     800,
                "temperature":        0.7,
                "top_p":              0.9,
                "repetition_penalty": 1.1,
            },
        }
        resp = http_requests.post(
            endpoint,
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type":  "application/json",
                "Accept":        "application/json",
            },
            timeout=60,
        )
        resp.raise_for_status()
        result = resp.json()
        generated = result["results"][0]["generated_text"].strip()
        return generated if generated else "I could not generate a response."
    except Exception as exc:
        return f"❌ WatsonX error: {str(exc)}"


# ── Pre-designed experiment data ────────────────────────────────────
EXPERIMENTS = [
    {
        "id": 1,
        "title": "Acid-Base Titration",
        "category": "Analytical Chemistry",
        "difficulty": "Beginner",
        "duration": "45 min",
        "description": "Determine the concentration of an unknown acid solution using a standardised NaOH solution and phenolphthalein indicator.",
        "chemicals": ["HCl (unknown)", "NaOH (0.1 M)", "Phenolphthalein", "Distilled water"],
        "hazards": ["Corrosive", "Irritant"],
        "steps": [
            "Rinse the burette with NaOH solution, then fill to 0.00 mL.",
            "Pipette 25.00 mL of unknown HCl into a conical flask.",
            "Add 3 drops of phenolphthalein indicator.",
            "Titrate slowly until a persistent pale pink colour appears.",
            "Record the burette reading and calculate molarity."
        ],
        "result": "Expected endpoint: pH 8.2–10; calculate concentration via n(NaOH) = n(HCl)."
    },
    {
        "id": 2,
        "title": "Synthesis of Aspirin",
        "category": "Organic Chemistry",
        "difficulty": "Intermediate",
        "duration": "90 min",
        "description": "Synthesise acetylsalicylic acid from salicylic acid and acetic anhydride via an esterification reaction.",
        "chemicals": ["Salicylic acid (2 g)", "Acetic anhydride (3 mL)", "Phosphoric acid (catalyst)", "Ethanol", "Distilled water"],
        "hazards": ["Corrosive", "Flammable", "Irritant"],
        "steps": [
            "Weigh 2.0 g of salicylic acid into a 100 mL Erlenmeyer flask.",
            "Add 3 mL of acetic anhydride and 5 drops of 85% H₃PO₄.",
            "Heat in a water bath at 85 °C for 15 minutes with stirring.",
            "Cool to room temperature, add 20 mL of cold distilled water.",
            "Filter the crude crystals by vacuum filtration.",
            "Recrystallise from hot ethanol–water mixture.",
            "Dry and determine melting point (expected: 135–136 °C)."
        ],
        "result": "Theoretical yield ~2.6 g; check purity by FeCl₃ test (no purple colour)."
    },
    {
        "id": 3,
        "title": "Flame Test – Metal Ion Identification",
        "category": "Inorganic Chemistry",
        "difficulty": "Beginner",
        "duration": "30 min",
        "description": "Identify metal cations in unknown salt solutions by observing characteristic flame colours.",
        "chemicals": ["LiCl", "NaCl", "KCl", "CaCl₂", "BaCl₂", "CuCl₂", "Concentrated HCl", "Nichrome wire"],
        "hazards": ["Irritant", "Corrosive"],
        "steps": [
            "Clean the nichrome wire by dipping in conc. HCl and heating until no colour.",
            "Dip the wire into the first salt solution.",
            "Hold in the blue cone of a Bunsen flame and record colour.",
            "Repeat for each salt; clean wire thoroughly between tests.",
            "Compare with reference chart to identify unknowns."
        ],
        "result": "Li: crimson, Na: yellow, K: lilac, Ca: brick-red, Ba: pale green, Cu: blue-green."
    },
    {
        "id": 4,
        "title": "Electrochemical Cell – Zinc/Copper",
        "category": "Physical Chemistry",
        "difficulty": "Intermediate",
        "duration": "60 min",
        "description": "Construct a Daniell cell and measure cell potential; investigate the effect of ion concentration.",
        "chemicals": ["ZnSO₄ (1 M)", "CuSO₄ (1 M)", "Zinc strip", "Copper strip", "Salt bridge (KNO₃ in agar)", "Voltmeter"],
        "hazards": ["Irritant", "Environmental hazard"],
        "steps": [
            "Prepare two 100 mL beakers: one with ZnSO₄, one with CuSO₄.",
            "Place Zn electrode in ZnSO₄ and Cu electrode in CuSO₄.",
            "Connect electrodes to a high-impedance voltmeter.",
            "Insert the KNO₃ salt bridge between beakers.",
            "Record initial cell potential (expected ~1.10 V).",
            "Vary CuSO₄ concentration and observe Nernst equation effects."
        ],
        "result": "Standard cell potential E° = +1.10 V; decreases as CuSO₄ is diluted."
    },
    {
        "id": 5,
        "title": "TLC Analysis of Amino Acids",
        "category": "Biochemistry",
        "difficulty": "Intermediate",
        "duration": "75 min",
        "description": "Separate and identify amino acids using thin-layer chromatography with ninhydrin staining.",
        "chemicals": ["Amino acid standards (Ala, Gly, Leu)", "Silica TLC plates", "n-Butanol:Acetic acid:Water (4:1:1)", "Ninhydrin spray (0.5% in acetone)"],
        "hazards": ["Flammable", "Irritant"],
        "steps": [
            "Spot 1 µL of each amino acid standard 1 cm from the TLC plate base.",
            "Develop in butanol:acetic acid:water solvent until front is 1 cm from top.",
            "Remove plate and mark the solvent front.",
            "Dry the plate in a fume hood.",
            "Spray lightly with ninhydrin solution; heat at 110 °C for 5 min.",
            "Measure Rf values and compare with standards."
        ],
        "result": "Rf (Ala) ≈ 0.33, Rf (Gly) ≈ 0.26, Rf (Leu) ≈ 0.58 in this solvent system."
    }
]

SAFETY_DATA = [
    {"level": "danger",  "icon": "🔥", "category": "Fire & Explosion",    "rule": "Never heat a closed container. Use the fume hood for all volatile flammables."},
    {"level": "danger",  "icon": "☠️", "category": "Toxic Chemicals",     "rule": "Treat every unknown compound as toxic. Use gloves, goggles, and lab coat at all times."},
    {"level": "warning", "icon": "⚗️", "category": "Corrosives",          "rule": "Add acid to water, never water to acid. Have a neutralising agent (NaHCO₃) nearby."},
    {"level": "warning", "icon": "🧪", "category": "Chemical Mixing",     "rule": "Never mix chemicals without consulting an SDS. Unexpected reactions can release toxic gases."},
    {"level": "info",    "icon": "👁️", "category": "Eye Protection",      "rule": "Safety goggles must be worn at all times in the lab, even when not actively experimenting."},
    {"level": "info",    "icon": "🧤", "category": "PPE",                 "rule": "Nitrile gloves are mandatory when handling any reagent. Change gloves if torn or contaminated."},
    {"level": "info",    "icon": "🚿", "category": "Emergency Procedures","rule": "Know the location of the eyewash station and safety shower. Flush for at least 15 minutes."},
    {"level": "warning", "icon": "♻️", "category": "Waste Disposal",      "rule": "Segregate waste: halogenated solvents, non-halogenated solvents, aqueous, and solids — all separate."},
]

# ── Routes ───────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("dashboard.html", active="dashboard")

@app.route("/chat")
def chat():
    if "history" not in session:
        session["history"] = []
    return render_template("chat.html", active="chat")

@app.route("/experiments")
def experiments():
    return render_template("experiments.html", active="experiments", experiments=EXPERIMENTS)

@app.route("/safety")
def safety():
    return render_template("safety.html", active="safety", safety_data=SAFETY_DATA)

@app.route("/evaluation")
def evaluation():
    return render_template("evaluation.html", active="evaluation")

# ── API endpoints ────────────────────────────────────────────────────

@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    history = session.get("history", [])
    bot_reply = query_watsonx(history, user_message)

    history.append({"role": "user",      "content": user_message})
    history.append({"role": "assistant", "content": bot_reply})
    session["history"] = history[-20:]   # keep last 20 turns

    return jsonify({
        "reply":     bot_reply,
        "timestamp": datetime.now().strftime("%H:%M"),
    })

@app.route("/api/chat/clear", methods=["POST"])
def clear_chat():
    session.pop("history", None)
    return jsonify({"status": "cleared"})

@app.route("/api/experiments")
def api_experiments():
    return jsonify(EXPERIMENTS)

@app.route("/api/status")
def api_status():
    configured = is_configured()
    return jsonify({
        "configured": configured,
        "model":      MODEL_ID,
        "demo_mode":  not configured,
    })

# ── Entry point ──────────────────────────────────────────────────────
if __name__ == "__main__":
    debug = os.getenv("FLASK_ENV", "development") == "development"
    app.run(debug=debug, host="0.0.0.0", port=5000)
