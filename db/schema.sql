-- ===========================
-- USERS TABLE
-- ===========================
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(255) PRIMARY KEY,          -- Cognito Sub
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) NOT NULL,                 -- 'patient' or 'doctor'
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ===========================
-- REPORTS TABLE
-- ===========================
CREATE TABLE IF NOT EXISTS reports (
    report_id SERIAL PRIMARY KEY,
    patient_id VARCHAR(255) NOT NULL,          -- FK to users.user_id
    s3_url TEXT NOT NULL,
    extracted_text TEXT,
    summary_text TEXT,
    status VARCHAR(50) DEFAULT 'pending',      -- pending, reviewed, approved
    uploaded_at TIMESTAMP DEFAULT NOW(),

    FOREIGN KEY (patient_id)
       REFERENCES users(user_id)
       ON DELETE CASCADE
);

-- ===========================
-- DOCTOR NOTES TABLE
-- ===========================
CREATE TABLE IF NOT EXISTS doctor_notes (
    note_id SERIAL PRIMARY KEY,
    report_id INTEGER NOT NULL,
    doctor_id VARCHAR(255) NOT NULL,            -- FK to users.user_id
    notes TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),

    FOREIGN KEY (report_id)
       REFERENCES reports(report_id)
       ON DELETE CASCADE,

    FOREIGN KEY (doctor_id)
       REFERENCES users(user_id)
       ON DELETE CASCADE
);

