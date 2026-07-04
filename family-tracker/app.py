import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

DATA_FILE = Path(__file__).parent / "locations.json"
MEMBERS_FILE = Path(__file__).parent / "members.json"
_lock = threading.Lock()

HISTORY_MAX_AGE = timedelta(hours=24)
HISTORY_MAX_POINTS = 2000


def _load(path):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def _save(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _prune(history):
    cutoff = datetime.now(timezone.utc) - HISTORY_MAX_AGE
    kept = [p for p in history if datetime.fromisoformat(p["timestamp"]) >= cutoff]
    if not kept and history:
        kept = [history[-1]]
    return kept[-HISTORY_MAX_POINTS:]


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/share/<name>")
def share(name):
    return render_template("share.html", name=name)


@app.route("/api/update", methods=["POST"])
def update_location():
    payload = request.get_json(force=True, silent=True) or {}
    name = str(payload.get("name", "")).strip()
    lat = payload.get("lat")
    lon = payload.get("lon")
    if not name or lat is None or lon is None:
        return jsonify({"error": "name, lat, lon required"}), 400

    with _lock:
        data = _load(DATA_FILE)
        person = data.setdefault(name, {"history": []})
        person["history"].append(
            {
                "lat": lat,
                "lon": lon,
                "accuracy": payload.get("accuracy"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        person["history"] = _prune(person["history"])
        _save(DATA_FILE, data)

    return jsonify({"status": "ok"})


@app.route("/api/locations")
def get_locations():
    with _lock:
        return jsonify(_load(DATA_FILE))


@app.route("/api/members", methods=["GET"])
def get_members():
    with _lock:
        return jsonify(_load(MEMBERS_FILE))


@app.route("/api/members", methods=["POST"])
def set_member():
    payload = request.get_json(force=True, silent=True) or {}
    name = str(payload.get("name", "")).strip()
    phone = str(payload.get("phone", "")).strip()
    if not name or not phone:
        return jsonify({"error": "name and phone required"}), 400

    with _lock:
        members = _load(MEMBERS_FILE)
        members[name] = phone
        _save(MEMBERS_FILE, members)

    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, ssl_context="adhoc", debug=False)
