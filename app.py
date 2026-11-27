from flask import Flask, render_template, request, jsonify, session
from google import genai
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-2.0-flash"
MAX_HISTORY = 20

SYSTEM_PROMPT = """You are Aria, a sharp and concise AI assistant. 
You remember everything said in this conversation. 
Never break character. Keep responses focused and direct."""


def trim_history(history, max_messages=MAX_HISTORY):
    if len(history) <= max_messages:
        return history
    return history[-max_messages:]


@app.route("/")
def index():
    session["history"] = []
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    history = session.get("history", [])
    history.append({"role": "user", "parts": [{"text": user_message}]})
    history = trim_history(history)

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=history,
            config={"system_instruction": SYSTEM_PROMPT}
        )
        reply = response.text
    except Exception as e:
        return jsonify({"error": f"API error: {str(e)}"}), 500

    history.append({"role": "model", "parts": [{"text": reply}]})
    session["history"] = history
    session.modified = True

    return jsonify({"reply": reply, "turns": len(history) // 2})


@app.route("/reset", methods=["POST"])
def reset():
    session["history"] = []
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True)
