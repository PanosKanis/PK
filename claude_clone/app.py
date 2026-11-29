from flask import Flask, request, jsonify, render_template, Response
from functools import wraps
from groq import Groq
import google.generativeai as genai
import requests
import os
import memory

# --- Load keys: real environment variables first (used on Render),
# then fall back to a local .env file (used on your own laptop) ---
def load_env():
    keys = {}
    try:
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    name, value = line.split("=", 1)
                    keys[name.strip()] = value.strip()
    except FileNotFoundError:
        pass
    # Real environment variables (e.g. set in Render's dashboard) win over the .env file
    for key in ["GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "APP_PASSWORD"]:
        if os.environ.get(key):
            keys[key] = os.environ[key]
    return keys

env = load_env()

GROQ_KEY = env.get("GROQ_API_KEY")
GEMINI_KEY = env.get("GEMINI_API_KEY")
OPENROUTER_KEY = env.get("OPENROUTER_API_KEY")
APP_PASSWORD = env.get("APP_PASSWORD")  # if not set, the app stays open to anyone with the link

groq_client = Groq(api_key=GROQ_KEY) if GROQ_KEY and GROQ_KEY != "YOUR_KEY_HERE" else None

if GEMINI_KEY and GEMINI_KEY != "YOUR_GEMINI_KEY_HERE":
    genai.configure(api_key=GEMINI_KEY)
    gemini_model = genai.GenerativeModel("gemini-2.5-flash")
else:
    gemini_model = None

openrouter_ready = bool(OPENROUTER_KEY and OPENROUTER_KEY != "YOUR_OPENROUTER_KEY_HERE")

GROQ_MODEL = "openai/gpt-oss-20b"
# If this model ever stops working, go to https://openrouter.ai/models,
# filter by "Free", copy a model's id (ends in ":free") and paste it here.
OPENROUTER_MODEL = "google/gemma-4-26b-a4b-it:free"

app = Flask(__name__)

memory.init_db()

SYSTEM_PROMPT = "You are a helpful, friendly assistant. Reply in the same language the user writes in."


# --- Simple shared password protection for the whole app ---
def check_auth(password):
    return password == APP_PASSWORD


def authenticate():
    return Response(
        "Login required.", 401,
        {"WWW-Authenticate": 'Basic realm="My AI"'}
    )


def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not APP_PASSWORD:
            # No password configured (e.g. first run) -> don't lock anyone out
            return f(*args, **kwargs)
        auth = request.authorization
        if not auth or not check_auth(auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated


@app.route("/")
@requires_auth
def home():
    return render_template("index.html")


@app.route("/api/conversations", methods=["GET"])
@requires_auth
def conversations_list():
    user = request.args.get("user", "default")
    return jsonify({"conversations": memory.list_conversations(user)})


@app.route("/api/conversations", methods=["POST"])
@requires_auth
def conversations_create():
    user = request.get_json().get("user", "default")
    new_id = memory.create_conversation(user)
    return jsonify({"id": new_id})


@app.route("/api/conversations/<int:conversation_id>", methods=["DELETE"])
@requires_auth
def conversations_delete(conversation_id):
    memory.delete_conversation(conversation_id)
    return jsonify({"ok": True})


@app.route("/api/history", methods=["GET"])
@requires_auth
def history():
    conversation_id = request.args.get("conversation_id", type=int)
    if not conversation_id:
        return jsonify({"messages": []})
    return jsonify({"messages": memory.get_messages(conversation_id)})


@app.route("/admin")
@requires_auth
def admin_page():
    return render_template("admin.html")


@app.route("/api/admin/conversations", methods=["GET"])
@requires_auth
def admin_conversations():
    return jsonify({"conversations": memory.list_all_conversations()})


@app.route("/api/admin/history", methods=["GET"])
@requires_auth
def admin_history():
    conversation_id = request.args.get("conversation_id", type=int)
    if not conversation_id:
        return jsonify({"error": "Missing conversation_id"}), 400
    return jsonify({"messages": memory.get_full_history(conversation_id)})


@app.route("/api/chat", methods=["POST"])
@requires_auth
def chat():
    data = request.get_json()
    history_msgs = data.get("messages", [])
    provider = data.get("provider", "groq")
    conversation_id = data.get("conversation_id")

    if not conversation_id:
        return jsonify({"error": "Missing conversation_id"}), 400

    user_message = history_msgs[-1]["content"]
    memory.save_message(conversation_id, "user", user_message)

    try:
        if provider == "gemini":
            if gemini_model is None:
                return jsonify({"error": "No Gemini API key configured."}), 400

            gemini_history = []
            for m in history_msgs[:-1]:
                role = "model" if m["role"] == "assistant" else "user"
                gemini_history.append({"role": role, "parts": [m["content"]]})

            chat_session = gemini_model.start_chat(history=gemini_history)
            response = chat_session.send_message(user_message)
            reply = response.text

        elif provider == "openrouter":
            if not openrouter_ready:
                return jsonify({"error": "No OpenRouter API key configured."}), 400

            messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history_msgs

            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_KEY}",
                    "Content-Type": "application/json"
                },
                json={"model": OPENROUTER_MODEL, "messages": messages},
                timeout=30
            )
            resp.raise_for_status()
            reply = resp.json()["choices"][0]["message"]["content"]

        else:
            if groq_client is None:
                return jsonify({"error": "No Groq API key configured."}), 400

            messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history_msgs

            response = groq_client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages
            )
            reply = response.choices[0].message.content

        memory.save_message(conversation_id, "assistant", reply)
        return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\nOpen this in your browser: http://127.0.0.1:{port}\n")
    app.run(debug=False, host="0.0.0.0", port=port)
