"""Sentiment Analysis web app and REST API (Flask + scikit-learn).

Routes
  GET  /             web form
  POST /             form submit, shows the prediction
  POST /api/predict  JSON API: {"text": "..."} -> {"sentiment": ..., "confidence": ...}
  GET  /health       health check
"""
import json
import logging
import os
from pathlib import Path

import joblib
from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = Path(os.environ.get("MODEL_PATH", BASE_DIR / "model" / "sentiment_model.joblib"))
METRICS_PATH = MODEL_PATH.parent / "metrics.json"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("sentiment-app")

app = Flask(__name__)
model = joblib.load(MODEL_PATH)
metrics = json.loads(METRICS_PATH.read_text()) if METRICS_PATH.exists() else {}
log.info("Loaded model from %s", MODEL_PATH)

MAX_CHARS = 2000


def predict(text: str) -> dict:
    proba = model.predict_proba([text])[0]
    classes = list(model.classes_)
    best = int(proba.argmax())
    return {
        "text": text,
        "sentiment": classes[best],
        "confidence": round(float(proba[best]), 3),
        "probabilities": {c: round(float(p), 3) for c, p in zip(classes, proba)},
    }


@app.route("/", methods=["GET", "POST"])
def index():
    result, error, text = None, None, ""
    if request.method == "POST":
        text = request.form.get("text", "").strip()
        if not text:
            error = "Please enter some text."
        elif len(text) > MAX_CHARS:
            error = f"Text is too long (max {MAX_CHARS} characters)."
        else:
            result = predict(text)
            log.info("Web prediction: %s (%.3f)", result["sentiment"], result["confidence"])
    return render_template("index.html", result=result, error=error, text=text, metrics=metrics)


@app.post("/api/predict")
def api_predict():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    if not text:
        return jsonify({"error": "Field 'text' is required."}), 400
    if len(text) > MAX_CHARS:
        return jsonify({"error": f"Text is too long (max {MAX_CHARS} characters)."}), 400
    result = predict(text)
    log.info("API prediction: %s (%.3f)", result["sentiment"], result["confidence"])
    return jsonify(result)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "model": metrics.get("model", "loaded")})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
