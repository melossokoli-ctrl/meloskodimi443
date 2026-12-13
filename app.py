"""
Debate Arena — dy agjentë debatojnë, i treti gjykon
Projekti i Melos Sokoli (niveli A)
"""

from flask import Flask, render_template, request, redirect, url_for, jsonify, session
import json
import os
import uuid
from datetime import datetime
from agents import agent_pro, agent_kunder, agent_gjykates, JudgeResult

app = Flask(__name__)
app.secret_key = os.urandom(24)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)


def save_debate(debate: dict):
    path = os.path.join(DATA_DIR, f"{debate['id']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(debate, f, ensure_ascii=False, indent=2)


def load_debate(debate_id: str) -> dict | None:
    path = os.path.join(DATA_DIR, f"{debate_id}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def list_debates() -> list:
    debates = []
    for name in os.listdir(DATA_DIR):
        if name.endswith(".json"):
            d = load_debate(name[:-5])
            if d:
                debates.append({
                    "id": d["id"],
                    "topic": d["topic"],
                    "created": d["created"],
                    "status": d["status"],
                    "user_role": d.get("user_role"),
                })
    debates.sort(key=lambda x: x["created"], reverse=True)
    return debates


@app.route("/")
def index():
    return render_template("index.html", debates=list_debates())


@app.route("/new", methods=["GET", "POST"])
def new_debate():
    if request.method == "POST":
        topic = request.form.get("topic", "").strip()
        rounds = int(request.form.get("rounds", 3))
        user_role = request.form.get("user_role", "none")  # none | pro | kunder

        if not topic:
            return render_template("new.html", error="Shkruaj një temë.")

        debate_id = str(uuid.uuid4())[:8]
        debate = {
            "id": debate_id,
            "topic": topic,
            "rounds": rounds,
            "current_round": 0,
            "user_role": user_role,
            "history": [],
            "status": "running",  # running | waiting_user | finished
            "waiting_for": None,  # "pro" | "kunder" | None
            "judge": None,
            "created": datetime.now().isoformat(timespec="seconds"),
        }
        save_debate(debate)
        return redirect(url_for("debate_page", debate_id=debate_id))

    return render_template("new.html")


@app.route("/debate/<debate_id>")
def debate_page(debate_id):
    debate = load_debate(debate_id)
    if not debate:
        return "Debati nuk u gjet.", 404
    return render_template("debate.html", debate=debate)


@app.route("/api/next/<debate_id>", methods=["POST"])
def api_next(debate_id):
    """Kontrollon raundin e radhës. Nëse duhet input nga përdoruesi, kthen waiting."""
    debate = load_debate(debate_id)
    if not debate or debate["status"] == "finished":
        return jsonify({"error": "Debati ka mbaruar ose nuk ekziston"}), 400

    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip() or None

    # Nëse po pret përdoruesin dhe nuk erdhi mesazh
    if debate["status"] == "waiting_user" and not user_message:
        return jsonify({"status": "waiting_user", "waiting_for": debate["waiting_for"]})

    topic = debate["topic"]
    history = debate["history"]
    user_role = debate["user_role"]
    max_rounds = debate["rounds"]

    # ----- Raundi aktual -----
    # Struktura e një raundi: PRO flet → KUNDËR përgjigjet
    # current_round rritet pas çiftit PRO+KUNDËR

    # Vendos se kush flet tani
    last_role = history[-1]["role"] if history else None

    if last_role is None or last_role == "kunder":
        # Radha e PRO
        if user_role == "pro":
            if not user_message:
                debate["status"] = "waiting_user"
                debate["waiting_for"] = "pro"
                save_debate(debate)
                return jsonify({"status": "waiting_user", "waiting_for": "pro"})
            text = agent_pro(topic, history, user_message)
        else:
            text = agent_pro(topic, history)

        history.append({"role": "pro", "content": text, "round": debate["current_round"] + 1})
        debate["status"] = "running"
        debate["waiting_for"] = None

    elif last_role == "pro":
        # Radha e KUNDËR
        if user_role == "kunder":
            if not user_message:
                debate["status"] = "waiting_user"
                debate["waiting_for"] = "kunder"
                save_debate(debate)
                return jsonify({"status": "waiting_user", "waiting_for": "kunder"})
            text = agent_kunder(topic, history, user_message)
        else:
            text = agent_kunder(topic, history)

        history.append({"role": "kunder", "content": text, "round": debate["current_round"] + 1})
        debate["current_round"] += 1
        debate["status"] = "running"
        debate["waiting_for"] = None

    # A mbaruan raundet?
    if debate["current_round"] >= max_rounds:
        # Thirr gjykatësin
        result: JudgeResult = agent_gjykates(topic, history)
        debate["judge"] = result.model_dump()
        debate["status"] = "finished"
        debate["waiting_for"] = None

    save_debate(debate)
    return jsonify({
        "status": debate["status"],
        "history": debate["history"],
        "current_round": debate["current_round"],
        "judge": debate.get("judge"),
        "waiting_for": debate.get("waiting_for"),
    })


@app.route("/api/debate/<debate_id>")
def api_get(debate_id):
    debate = load_debate(debate_id)
    if not debate:
        return jsonify({"error": "Nuk u gjet"}), 404
    return jsonify(debate)


if __name__ == "__main__":
    print("Debate Arena po niset në http://127.0.0.1:5000")
    app.run(debug=True, port=5000)