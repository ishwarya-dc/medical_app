import os
import uuid
import psycopg2
from flask import Flask, request, jsonify
from flask_cors import CORS
from utils.extractor import extract_text
from utils.validator import require_jwt
import boto3

# =====================================================
# CONFIG
# =====================================================

DB_HOST = os.getenv("DB_HOST", "db")            # placeholder for Docker
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "medical_app")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

S3_BUCKET = os.getenv("S3_BUCKET", "your-bucket-name-here")
AWS_REGION = os.getenv("AWS_REGION", "ca-central-1")

app = Flask(__name__)
CORS(app)

s3 = boto3.client("s3", region_name=AWS_REGION)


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
    return jsonify({"message": "Report Service is alive"}), 200


# =====================================================
# PATIENT UPLOAD REPORT
# =====================================================
@app.route("/upload", methods=["POST"])
@require_jwt()
def upload_report():
    """
    Steps:
    1. Validate user role from DB
    2. Upload PDF to S3
    3. Extract text
    4. Store record in DB
    5. Return report_id + S3 URL
    """

    user = request.user_info
    user_id = user["user_id"]

    # 1️⃣ Fetch user role from DB
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT role FROM users WHERE user_id = %s", (user_id,))
    row = cur.fetchone()

    if not row:
        return jsonify({"error": "User not registered in DB"}), 403

    role = row[0]

    if role != "patient":
        return jsonify({"error": "Only patients can upload reports"}), 403

    # 2️⃣ File validation
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF allowed"}), 400

    # 3️⃣ Generate S3 key
    unique_id = str(uuid.uuid4())
    s3_key = f"reports/{unique_id}.pdf"

    # 4️⃣ Upload to S3
    s3.upload_fileobj(
        file,
        S3_BUCKET,
        s3_key,
        ExtraArgs={"ContentType": "application/pdf"}
    )

    s3_url = f"https://{S3_BUCKET}.s3.amazonaws.com/{s3_key}"

    # 5️⃣ Extract text
    extracted_text = extract_text(file)

    # 6️⃣ Insert into DB
    cur.execute("""
        INSERT INTO reports (patient_id, s3_url, extracted_text)
        VALUES (%s, %s, %s)
        RETURNING report_id
    """, (user_id, s3_url, extracted_text))

    report_id = cur.fetchone()[0]

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({
        "message": "Report uploaded successfully",
        "report_id": report_id,
        "s3_url": s3_url,
        "extracted_text": extracted_text
    }), 200


# =====================================================
# PATIENT: VIEW OWN REPORTS
# =====================================================
@app.route("/patient/reports", methods=["GET"])
@require_jwt()
def get_patient_reports():
    user = request.user_info
    user_id = user["user_id"]

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT report_id, s3_url, extracted_text, summary_text, status, uploaded_at
        FROM reports
        WHERE patient_id = %s
        ORDER BY uploaded_at DESC
    """, (user_id,))

    reports = cur.fetchall()
    cur.close()
    conn.close()

    result = [
        {
            "report_id": r[0],
            "s3_url": r[1],
            "extracted_text": r[2],
            "summary_text": r[3],
            "status": r[4],
            "uploaded_at": str(r[5])
        }
        for r in reports
    ]

    return jsonify(result), 200


# =====================================================
# DOCTOR: VIEW ALL REPORTS
# =====================================================
@app.route("/doctor/reports", methods=["GET"])
@require_jwt()
def doctor_get_reports():
    user = request.user_info
    user_id = user["user_id"]

    conn = get_db()
    cur = conn.cursor()

    # Verify doctor role
    cur.execute("SELECT role FROM users WHERE user_id = %s", (user_id,))
    row = cur.fetchone()

    if not row or row[0] != "doctor":
        return jsonify({"error": "Only doctors can view reports"}), 403

    cur.execute("""
        SELECT report_id, patient_id, s3_url, extracted_text, summary_text, status, uploaded_at
        FROM reports
        ORDER BY uploaded_at DESC
    """)

    reports = cur.fetchall()

    cur.close()
    conn.close()

    result = [
        {
            "report_id": r[0],
            "patient_id": r[1],
            "s3_url": r[2],
            "extracted_text": r[3],
            "summary_text": r[4],
            "status": r[5],
            "uploaded_at": str(r[6])
        }
        for r in reports
    ]

    return jsonify(result), 200


# =====================================================
# DOCTOR: ADD NOTES TO REPORT
# =====================================================
@app.route("/doctor/report/<int:report_id>/notes", methods=["POST"])
@require_jwt()
def doctor_add_notes(report_id):
    user = request.user_info
    doctor_id = user["user_id"]

    data = request.json
    notes = data.get("notes")

    conn = get_db()
    cur = conn.cursor()

    # Verify doctor role
    cur.execute("SELECT role FROM users WHERE user_id = %s", (doctor_id,))
    row = cur.fetchone()

    if not row or row[0] != "doctor":
        return jsonify({"error": "Only doctors can add notes"}), 403

    # Insert doctor notes
    cur.execute("""
        INSERT INTO doctor_notes (report_id, doctor_id, notes)
        VALUES (%s, %s, %s)
    """, (report_id, doctor_id, notes))

    # Update report status to reviewed
    cur.execute("""
        UPDATE reports SET status='reviewed'
        WHERE report_id = %s
    """, (report_id,))

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"message": "Notes added successfully"}), 200


# =====================================================
# START SERVICE
# =====================================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6001, debug=True)

