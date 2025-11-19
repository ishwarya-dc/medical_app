import os
import psycopg2
from flask import Flask, request, jsonify
from flask_cors import CORS
from utils.validator import require_jwt
from utils.chatbot import ask_bedrock

# =====================================================
# CONFIG
# =====================================================

DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "medical_app")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

AWS_REGION = os.getenv("AWS_REGION", "ca-central-1")

app = Flask(__name__)
CORS(app)


# =====================================================
# ROUTES
# =====================================================

@app.route("/ping", methods=["GET"])
def ping():
    return jsonify({"message": "Chat Service is running"}), 200


# =====================================================
# AI CHAT ENDPOINT
# =====================================================
@app.route("/chat", methods=["POST"])
@require_jwt()
def chat():
    """
    Patients or doctors can ask questions.
    Bedrock responds using Claude 3 Haiku.
    """

    data = request.json
    question = data.get("question")

    if not question:
        return jsonify({"error": "Question is required"}), 400

    try:
        answer = ask_bedrock(question)
    except Exception as e:
        return jsonify({"error": "Bedrock error", "details": str(e)}), 500

    return jsonify({
        "answer": answer
    }), 200


# =====================================================
# START SERVICE
# =====================================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6003, debug=True)

