from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

IMAGE_ANALYSIS_URL = os.getenv("IMAGE_ANALYSIS_URL", "http://image-analysis/frame")
FACE_RECOGNITION_URL = os.getenv("FACE_RECOGNITION_URL", "http://face-recognition/frame")
SECTION_URL = os.getenv("SECTION_URL", "http://section/persons")
ALERT_URL = os.getenv("ALERT_URL", "http://alert/alerts")

@app.route("/frame", methods=["POST"])
def handle_frame():
    data = request.get_json(force=True)
    if not data:
        return jsonify({"error": "no json body"}), 400

    # 1) ImageAnalysis
    persons = []
    try:
        r = requests.post(IMAGE_ANALYSIS_URL, json=data, timeout=10)
        if r.status_code == 200:
            j = r.json()
            persons = j.get("persons", [])
    except Exception as e:
        app.logger.warning(f"ImageAnalysis error: {e}")

    # 2) FaceRecognition
    known = []
    try:
        r2 = requests.post(FACE_RECOGNITION_URL, json=data, timeout=15)
        if r2.status_code == 200:
            j2 = r2.json()
            known = j2.get("known-persons", [])
        elif r2.status_code == 204:
            known = []
    except Exception as e:
        app.logger.warning(f"FaceRecognition error: {e}")

    # 3) Section (if persons)
    if persons:
        try:
            payload = {
                "timestamp": data.get("timestamp"),
                "section": data.get("section"),
                "event": data.get("event"),
                "persons": persons,
                "frame_uuid": data.get("frame_uuid"),
                "extra-info": data.get("extra-info", "")
            }
            requests.post(SECTION_URL, json=payload, timeout=10)
        except Exception as e:
            app.logger.warning(f"Section error: {e}")

    # 4) Alert (if known persons)
    if known:
        try:
            payload = {
                "timestamp": data.get("timestamp"),
                "section": data.get("section"),
                "event": data.get("event"),
                "known-persons": known,
                "frame_uuid": data.get("frame_uuid"),
                "extra-info": data.get("extra-info", "")
            }
            requests.post(ALERT_URL, json=payload, timeout=10)
        except Exception as e:
            app.logger.warning(f"Alert error: {e}")

    return jsonify({"status": "processed", "persons": len(persons), "known": len(known)}), 200

@app.route("/healthz")
def health():
    return "ok", 200

@app.route("/readyz")
def ready():
    return "ready", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
