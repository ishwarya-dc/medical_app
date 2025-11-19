import os
import psycopg2
from flask import Flask, request, jsonify
from flask_cors import CORS
from utils.validator import require_jwt
from utils.summarizer import generate_summary
import boto3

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
# DB HELPER
# =====================================================
def get_db():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )


# =====================================================
# ROUTES
# =====================================================

@app.route("/ping", methods=["GET"])
def ping():
    return jsonify({"message": "Summary Service is running"}), 200


# =====================================================
# SUMMARIZE REPORT TEXT
# =====================================================
@app.route("/summarize", methods=["POST"])
@require_jwt()
def summarize():
    """
    Steps:
    1. Validate JWT & identify user
    2. Receive text from UI or report-service
    3. Call Bedrock (Claude 3 Haiku)
    4. Save summary in DB
    5. Return summary to frontend
    """

    data = request.json
    text = data.get("text")
    report_id = data.get("report_id")  # optional, if summary tied to a specific report

    if not text:
        return jsonify({"error": "Text is required"}), 400

    # 1️⃣ Generate summary with Bedrock LLM
    try:
        summary_text = generate_summary(text)
    except Exception as e:
        return jsonify({"error": "Bedrock error", "details": str(e)}), 500

    # 2️⃣ Save summary in DB (only if report_id provided)
    if report_id:
        conn = get_db()
        cur = conn.cursor()

        cur.execute("""
            UPDATE reports
            SET summary_text = %s, status='summarized'
            WHERE report_id = %s
        """, (summary_text, report_id))

        conn.commit()
        cur.close()
        conn.close()

    # 3️⃣ Return summary
    return jsonify({
        "summary": summary_text
    }), 200


# =====================================================
# START SERVICE
# =====================================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6002, debug=True)

