import json
from datetime import datetime
import os
import re
import numpy as np
import gc
from PIL import Image

try:
    from ai_edge_litert.interpreter import Interpreter
except ImportError:
    Interpreter = None
from flask import Flask, jsonify, redirect, render_template, request, session, url_for, flash

app = Flask(__name__)
app.secret_key = "agriai-secret-key-change-in-prod"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "agriai_best.tflite")
CLASSES_PATH = os.path.join(BASE_DIR, "class_names.json")

interpreter = None
with open(CLASSES_PATH, "r", encoding="utf-8") as f:
    class_names = json.load(f)

DISEASE_GUIDES = {
    "healthy": {
        "severity": "None",
        "treatment": "No chemical treatment needed; continue routine monitoring.",
        "npk": "Balanced NPK (10-10-10 or 19-19-19) based on crop stage and soil test.",
        "fertilizer": "Apply light organic compost or balanced NPK at normal intervals; avoid over-fertilizing.",
        "prevention": [
            "Keep using certified disease-free seeds and clean tools.",
            "Maintain balanced irrigation without waterlogging.",
            "Scout fields weekly for early spots or pests.",
        ],
    },
    "angular_leaf_spot": {
        "severity": "Moderate to High",
        "treatment": "Copper-based spray; avoid overhead watering; remove heavily infected leaves.",
        "npk": "Balanced NPK (10-10-10) after canopy dries; avoid excess nitrogen.",
        "fertilizer": "Use potassium-supported balanced feed once leaves dry; hold back excess urea/nitrogen.",
        "prevention": [
            "Use certified disease-free seeds and resistant varieties.",
            "Rotate crops with non-host families for 2–3 seasons.",
            "Irrigate at the base in the morning; remove infected crop debris.",
        ],
    },
    "bacterial_blight": {
        "severity": "High",
        "treatment": "Copper hydroxide/oxychloride spray (if label-approved); prune and destroy infected shoots.",
        "npk": "Moderate K-rich NPK (e.g., 12-6-24 or balanced NPK); limit excess nitrogen.",
        "fertilizer": "Avoid heavy nitrogen top-dressing; apply potash/micronutrients after soil test.",
        "prevention": [
            "Disinfect pruning tools between plants.",
            "Avoid working in wet fields or using overhead sprinklers.",
            "Use tolerant varieties and burn/bury severe residue.",
        ],
    },
    "early_blight": {
        "severity": "Moderate to High",
        "treatment": "Protectant fungicide (mancozeb/chlorothalonil or approved bio-fungicide) on schedule.",
        "npk": "Balanced NPK with adequate Potassium (K) to strengthen cell walls.",
        "fertilizer": "Side-dress with compost or balanced NPK; avoid prolonged nitrogen deficiency.",
        "prevention": [
            "Mulch soil to stop splash-borne spores from hitting lower leaves.",
            "Space plants for airflow and prune lowest touching leaves.",
            "Rotate away from solanaceous crops for 2–3 years.",
        ],
    },
    "late_blight": {
        "severity": "Critical",
        "treatment": "Immediate systemic/protectant fungicide rotation as per local agri advisory; rogue severe plants.",
        "npk": "Low-excess-N, balanced P & K support; avoid lush soft regrowth.",
        "fertilizer": "Pause high-nitrogen feeds during cool/wet outbreaks; supplement K if deficient.",
        "prevention": [
            "Eliminate volunteer plants and cull piles near the field.",
            "Monitor humidity/rain alerts and improve drainage.",
            "Plant certified blight-free seed tubers/transplants.",
        ],
    },
    "leaf_rust": {
        "severity": "Moderate to High",
        "treatment": "Apply approved rust fungicide early when pustules appear; monitor lower canopy.",
        "npk": "Balanced NPK with sufficient Potassium (K).",
        "fertilizer": "Split nitrogen doses; avoid late-stage excess N that fuels rust.",
        "prevention": [
            "Choose rust-resistant cultivars where available.",
            "Manage volunteer hosts and weeds along field borders.",
            "Ensure proper row spacing for faster drying.",
        ],
    },
    "powdery_mildew": {
        "severity": "Moderate",
        "treatment": "Sulfur-based spray or potassium bicarbonate/approved fungicide (avoid sulfur in extreme heat).",
        "npk": "Balanced NPK; avoid excessive nitrogen.",
        "fertilizer": "Apply compost/humic support and balanced K; check calcium/boron if needed.",
        "prevention": [
            "Increase sunlight penetration and airflow via pruning/spacing.",
            "Avoid shaded, overcrowded corners.",
            "Clear fallen leaves after harvest.",
        ],
    },
    "leaf_spot": {
        "severity": "Moderate",
        "treatment": "Remove spotted leaves; apply broad-spectrum copper or approved fungicide if spreading.",
        "npk": "Balanced NPK (10-10-10 or crop-specific ratio).",
        "fertilizer": "Use slow-release organic matter or balanced NPK after soil testing.",
        "prevention": [
            "Avoid overhead irrigation late in the evening.",
            "Rotate crops and sanitize field equipment.",
            "Maintain weed-free field margins.",
        ],
    },
    "mosaic_virus": {
        "severity": "High (No Cure)",
        "treatment": "No chemical cure for viruses; immediately uproot and destroy infected plants to stop spread.",
        "npk": "Light balanced NPK only for healthy surrounding plants.",
        "fertilizer": "Do not over-fertilize infected patches; support healthy crop with soil-test NPK.",
        "prevention": [
            "Control vectors (aphids, whiteflies) with sticky traps/approved IPM.",
            "Use virus-indexed seeds/seedlings and wash hands/tools.",
            "Remove border weeds that harbor insects.",
        ],
    },
}

DEFAULT_GUIDE = {
    "severity": "Moderate",
    "treatment": "Isolate heavily affected leaves and verify with a local agronomist before spraying.",
    "npk": "Balanced NPK as per soil test report.",
    "fertilizer": "Apply compost or balanced NPK in split doses; avoid excess nitrogen.",
    "prevention": [
        "Use certified disease-free planting material.",
        "Practice drip/base irrigation and crop rotation.",
        "Sanitize tools and remove infected plant debris.",
    ],
}


def normalize_label(label: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", (label or "").strip().lower()).strip("_")
    return cleaned


def get_disease_guide(disease_label: str) -> dict:
    key = normalize_label(disease_label)
    if key in DISEASE_GUIDES:
        return DISEASE_GUIDES[key]
    for k, guide in DISEASE_GUIDES.items():
        if k in key or key in k:
            return guide
    return DEFAULT_GUIDE

_model = None
_model_loaded = False

def get_interpreter():
    global interpreter
    if interpreter is not None or Interpreter is None:
        return interpreter
    if not os.path.exists(MODEL_PATH):
        return None
    try:
        interpreter = Interpreter(model_path=MODEL_PATH)
        interpreter.allocate_tensors()
    except Exception as exc:
        print("TFLITE LOAD ERROR:", exc)
        interpreter = None
    return interpreter

def run_prediction(image_path):
    interp = get_interpreter()
    if interp is None:
        return {
            "disease": class_names[0] if isinstance(class_names, list) and class_names else "Unknown",
            "confidence": 0.0,
            "severity": "Moderate",
            "treatment": "TFLite interpreter unavailable on server.",
            "npk": "",
            "fertilizer": "",
            "prevention": "",
        }

    input_details = interp.get_input_details()
    output_details = interp.get_output_details()

    img = Image.open(image_path).convert("RGB").resize((224, 224))
    arr = np.asarray(img, dtype=np.float32)
    if input_details[0]["dtype"] == np.uint8:
        arr = arr.astype(np.uint8)
    arr = np.expand_dims(arr, axis=0)

    interp.set_tensor(input_details[0]["index"], arr)
    interp.invoke()
    probs = interp.get_tensor(output_details[0]["index"])[0]
    gc.collect()

    idx = int(np.argmax(probs))
    label = class_names[idx] if isinstance(class_names, list) else class_names[str(idx)]
    rec = get_disease_guide(label) if "get_disease_guide" in globals() else {}
    return {
        "disease": label,
        "confidence": round(float(probs[idx]) * 100, 2),
        "severity": rec.get("severity", "Moderate"),
        "treatment": rec.get("treatment", ""),
        "npk": rec.get("npk", ""),
        "fertilizer": rec.get("fertilizer", ""),
        "prevention": rec.get("prevention", ""),
    }
    
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = (request.form.get("username") or request.form.get("email") or "").strip()
        if username:
            session["user"] = username
            return redirect(url_for("upload"))
    return render_template("login.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        support_email = os.getenv("FARMER_SUPPORT_EMAIL", "agriaifarmer@gmail.com")
        entry = {
            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "message": request.form.get("message", "").strip(),
            "support_email": support_email,
            "mail_status": "stored_only",
            "time": datetime.now().isoformat(),
        }
        db_dir = os.path.join(app.root_path, "database")
        os.makedirs(db_dir, exist_ok=True)
        db_path = os.path.join(db_dir, "contact_messages.json")

        data = []
        if os.path.exists(db_path):
            with open(db_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        data.append(entry)
        with open(db_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        return redirect(url_for("contact", sent="1"))
    sent = request.args.get("sent") =="1"
    return render_template("contact.html", sent=sent)

@app.route("/admin/messages")
def view_messages():
    if request.args.get("key") != os.getenv("ADMIN_KEY", "agriai-demo"):
        return "Unauthorized", 401
    db_path = os.path.join(app.root_path, "database", "contact_messages.json")
    if not os.path.exists(db_path):
        return {"messages": []}
    with open(db_path, "r", encoding="utf-8") as f:
        return {"messages": json.load(f)}

@app.route("/how_it_works")
def how_it_works():
    return render_template("how_it_works.html")

@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        file = request.files.get("leaf_image") or request.files.get("image")
        if not file or file.filename == "":
            return jsonify({"error": "No image uploaded"}), 400
            
        save_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.seek(0)
        file.save(save_path)
        result = run_prediction(save_path)

        guide = get_disease_guide(result.get("disease", ""))
        result["severity"] = result.get("severity") or guide["severity"]
        result["treatment"] = result.get("treatment") or guide["treatment"]
        result["npk"] = result.get("npk") or guide["npk"]
        result["fertilizer"] = result.get("fertilizer") or guide["fertilizer"]
        result["prevention"] = result.get("prevention") or guide["prevention"]

        session["last_prediction"] = result
        session["last_image"] = file.filename
        return render_template("predict.html", result=result, **result, image_name=file.filename)
        session["last_prediction"] = result
        session["last_image"] = file.filename
        return render_template("predict.html", result = result, **result, image_name=file.filename)

    return render_template("upload.html")


@app.route("/predict", methods=["POST"])
def predict():
    file = request.files.get("leaf_image")
    if not file or file.filename == "":
        return jsonify({"error": "No image uploaded"}), 400

    save_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(save_path)
    result = run_prediction(save_path)
    return jsonify(result)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    msg = (data.get("message") or "").strip().lower()
    disease = (data.get("disease") or "").strip()

    if not msg:
        return jsonify({"reply": "Please type a question about your crop or disease."}), 400

    guide = get_disease_guide(disease) if disease and "get_disease_guide" in globals() else {}

    if any(k in msg for k in ["fertilizer", "npk", "soil"]):
        reply = guide.get("fertilizer") or "Use balanced NPK in split doses and avoid excess nitrogen."
    elif any(k in msg for k in ["prevent", "avoid", "stop"]):
        reply = guide.get("prevention") or "Use disease-free seeds, drip irrigation, crop rotation, and remove infected debris."
    elif any(k in msg for k in ["treat", "spray", "cure", "medicine"]):
        reply = guide.get("treatment") or "Isolate heavily affected leaves and verify fungicide choice with a local agronomist."
    else:
        prefix = f"For {disease}: " if disease else ""
        reply = prefix + (guide.get("treatment") or "Check leaf underside spots, avoid overhead watering, and verify with a local agronomist.")

    return jsonify({"reply": reply})

if __name__ == "__main__":
    app.run(debug=True)
