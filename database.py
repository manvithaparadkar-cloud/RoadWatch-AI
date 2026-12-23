import sqlite3
import hashlib
import secrets
import re

from pathlib import Path
from datetime import datetime


DB_PATH = Path(__file__).parent / "roadwatch.db"


# ==================================================
# DATABASE CONNECTION
# ==================================================

def connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def normalize_text(value):
    if value is None:
        return ""

    return re.sub(r"\s+", " ", str(value).strip()).casefold()


def current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ==================================================
# PASSWORD SECURITY
# ==================================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        310000
    ).hex()

    return salt + "$" + password_hash


def verify_password(password, stored_hash):

    try:
        salt, original_hash = stored_hash.split("$", 1)

        new_hash = hash_password(password, salt)

        return secrets.compare_digest(
            new_hash,
            stored_hash
        )

    except (ValueError, TypeError):
        return False


# ==================================================
# DATABASE INITIALIZATION AND MIGRATIONS
# ==================================================

def init_db():

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            citizen_name TEXT NOT NULL,
            contact TEXT,
            area TEXT NOT NULL,
            location TEXT NOT NULL,
            description TEXT NOT NULL,
            image_path TEXT,
            severity TEXT DEFAULT 'Pending Analysis',
            priority TEXT DEFAULT 'Medium',
            status TEXT DEFAULT 'Pending',
            report_count INTEGER DEFAULT 1,
            worker_name TEXT,
            repair_image TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id INTEGER,
            recipient TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS citizen_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id INTEGER NOT NULL,
            citizen_name TEXT NOT NULL,
            contact TEXT,
            description TEXT NOT NULL,
            image_path TEXT,
            created_at TEXT,
            FOREIGN KEY (complaint_id) REFERENCES complaints(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS worker_areas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id INTEGER NOT NULL,
            area TEXT NOT NULL,
            FOREIGN KEY (worker_id) REFERENCES users(id),
            UNIQUE(worker_id, area)
        )
    """)

    # Add company information without deleting existing users.

    user_columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(users)"
        ).fetchall()
    ]

    if "company_name" not in user_columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN company_name TEXT"
        )

    if "company_address" not in user_columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN company_address TEXT"
        )

    if "registration_no" not in user_columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN registration_no TEXT"
        )

    # City-based contractor access. Existing accounts are assigned to Mangaluru.
    if "city" not in user_columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN city TEXT DEFAULT 'Mangaluru'"
        )

    cursor.execute("""
        UPDATE users
        SET city = 'Mangaluru'
        WHERE city IS NULL OR TRIM(city) = ''
    """)

    complaint_columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(complaints)"
        ).fetchall()
    ]

    if "city" not in complaint_columns:
        cursor.execute(
            "ALTER TABLE complaints ADD COLUMN city TEXT DEFAULT 'Mangaluru'"
        )

    cursor.execute("""
        UPDATE complaints
        SET city = 'Mangaluru'
        WHERE city IS NULL OR TRIM(city) = ''
    """)

    # Preserve account ownership for citizen reports.

    report_columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(citizen_reports)"
        ).fetchall()
    ]

    if "user_id" not in report_columns:
        cursor.execute("""
            ALTER TABLE citizen_reports
            ADD COLUMN user_id INTEGER
        """)

    # Preserve account ownership for notifications.

    notification_columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(notifications)"
        ).fetchall()
    ]

    if "user_id" not in notification_columns:
        cursor.execute("""
            ALTER TABLE notifications
            ADD COLUMN user_id INTEGER
        """)

    # Track which contractor company claims each repair job.
    # complaint_id is UNIQUE, preventing duplicate claims.

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS job_claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id INTEGER NOT NULL UNIQUE,
            contractor_id INTEGER NOT NULL,
            company_name TEXT NOT NULL,
            status TEXT DEFAULT 'Claimed',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (complaint_id) REFERENCES complaints(id),
            FOREIGN KEY (contractor_id) REFERENCES users(id)
        )
    """)

    # Preserve old complaints that do not yet have report records.

    cursor.execute("""
        INSERT INTO citizen_reports (
            complaint_id,
            citizen_name,
            contact,
            description,
            image_path,
            created_at
        )
        SELECT
            c.id,
            c.citizen_name,
            c.contact,
            c.description,
            c.image_path,
            c.created_at
        FROM complaints c
        WHERE NOT EXISTS (
            SELECT 1
            FROM citizen_reports r
            WHERE r.complaint_id = c.id
        )
    """)

    conn.commit()
    conn.close()


# ==================================================
# CITIZEN REGISTRATION
# ==================================================

def register_citizen(name, phone, password):

    name = (name or "").strip()
    phone = (phone or "").strip()
    password = password or ""

    if not name or not phone or not password:
        return False, "Please complete all fields."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if not re.fullmatch(r"[0-9+\-\s]{7,20}", phone):
        return False, "Please enter a valid phone number."

    conn = connect()

    try:

        conn.execute("""
            INSERT INTO users (
                name,
                phone,
                password_hash,
                role,
                created_at
            )
            VALUES (?, ?, ?, 'Citizen', ?)
        """, (
            name,
            phone,
            hash_password(password),
            current_time()
        ))

        conn.commit()
        return True, "Citizen account created successfully."

    except sqlite3.IntegrityError:
        return False, "This phone number is already registered."

    finally:
        conn.close()


# ==================================================
# CONSTRUCTION CONTRACTOR REGISTRATION
# ==================================================

def register_contractor(
    company_name,
    representative_name,
    phone,
    password,
    areas=None,
    company_address="",
    registration_no="",
    city="Mangaluru"
):

    company_name = (company_name or "").strip()
    representative_name = (representative_name or "").strip()
    phone = (phone or "").strip()
    password = password or ""
    company_address = (company_address or "").strip()
    registration_no = (registration_no or "").strip()

    areas = list(dict.fromkeys(areas or []))
    city = (city or "Mangaluru").strip()

    if (
        not company_name
        or not representative_name
        or not phone
        or not password
    ):
        return False, "Please complete all required fields."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if not re.fullmatch(r"[0-9+\-\s]{7,20}", phone):
        return False, "Please enter a valid phone number."

    conn = connect()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO users (
                name,
                phone,
                password_hash,
                role,
                created_at,
                company_name,
                company_address,
                registration_no,
                city
            )
            VALUES (?, ?, ?, 'Worker', ?, ?, ?, ?, ?)
        """, (
            representative_name,
            phone,
            hash_password(password),
            current_time(),
            company_name,
            company_address,
            registration_no,
            city
        ))

        contractor_id = cursor.lastrowid

        # Retain any legacy service-area selections for compatibility.
        for area in areas:

            cursor.execute("""
                INSERT INTO worker_areas (
                    worker_id,
                    area
                )
                VALUES (?, ?)
            """, (contractor_id, area))

        conn.commit()

        return True, "Construction Contractor account created successfully."

    except sqlite3.IntegrityError:
        conn.rollback()
        return False, "This phone number is already registered."

    finally:
        conn.close()


# ==================================================
# LEGACY STAFF CREATION
# Kept for compatibility with existing records.
# New public registration uses register_contractor().
# ==================================================

def create_staff_user(name, phone, password, role):

    if role not in ("Admin", "Worker"):
        return False, "Invalid staff role."

    if not name or not phone or not password:
        return False, "Please complete all fields."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    conn = connect()

    try:

        conn.execute("""
            INSERT INTO users (
                name,
                phone,
                password_hash,
                role,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            name.strip(),
            phone.strip(),
            hash_password(password),
            role,
            current_time()
        ))

        conn.commit()
        return True, "Staff account created."

    except sqlite3.IntegrityError:
        return False, "This phone number is already registered."

    finally:
        conn.close()


# ==================================================
# LOGIN AUTHENTICATION
# ==================================================

def authenticate_user(phone, password):

    conn = connect()

    user = conn.execute("""
        SELECT *
        FROM users
        WHERE phone = ?
        AND is_active = 1
    """, ((phone or "").strip(),)).fetchone()

    conn.close()

    if user is None:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    return {
        "id": user["id"],
        "name": user["name"],
        "phone": user["phone"],
        "role": user["role"],
        "company_name": user["company_name"],
        "company_address": user["company_address"],
        "registration_no": user["registration_no"],
        "city": user["city"] or "Mangaluru"
    }


# ==================================================
# CONTRACTOR SERVICE AREAS
# ==================================================

def assign_worker_area(worker_id, area):

    conn = connect()

    try:

        conn.execute("""
            INSERT OR IGNORE INTO worker_areas (
                worker_id,
                area
            )
            VALUES (?, ?)
        """, (worker_id, area))

        conn.commit()

    finally:
        conn.close()


def get_worker_areas(worker_id):

    conn = connect()

    rows = conn.execute("""
        SELECT area
        FROM worker_areas
        WHERE worker_id = ?
        ORDER BY area
    """, (worker_id,)).fetchall()

    conn.close()

    return [row["area"] for row in rows]


# ==================================================
# ADD CITIZEN COMPLAINT
# ==================================================

def add_complaint(
    name,
    contact,
    area,
    location,
    description,
    image_path,
    user_id=None,
    city="Mangaluru"
):

    conn = connect()
    cursor = conn.cursor()

    now = current_time()

    submitted_area = normalize_text(area)
    submitted_location = normalize_text(location)
    submitted_city = (city or "Mangaluru").strip()

    cursor.execute("""
        SELECT id, area, location, city
        FROM complaints
        WHERE status != 'Completed'
        ORDER BY id DESC
    """)

    existing_complaint = None

    for row in cursor.fetchall():

        if (
            normalize_text(row["area"]) == submitted_area
            and normalize_text(row["location"]) == submitted_location
            and normalize_text(row["city"]) == normalize_text(submitted_city)
        ):
            existing_complaint = row["id"]
            break

    if existing_complaint is not None:

        complaint_id = existing_complaint

        cursor.execute("""
            UPDATE complaints
            SET report_count = COALESCE(report_count, 1) + 1,
                updated_at = ?
            WHERE id = ?
        """, (now, complaint_id))

    else:

        cursor.execute("""
            INSERT INTO complaints (
                citizen_name,
                contact,
                area,
                location,
                description,
                image_path,
                created_at,
                updated_at,
                city
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            contact,
            area,
            location,
            description,
            image_path,
            now,
            now,
            submitted_city
        ))

        complaint_id = cursor.lastrowid

    cursor.execute("""
        INSERT INTO citizen_reports (
            complaint_id,
            citizen_name,
            contact,
            description,
            image_path,
            created_at,
            user_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        complaint_id,
        name,
        contact,
        description,
        image_path,
        now,
        user_id
    ))

    conn.commit()
    conn.close()

    return complaint_id


# ==================================================
# GET COMPLAINTS
# ==================================================

def get_complaints(area=None, status=None, city=None):

    conn = connect()

    query = "SELECT * FROM complaints WHERE 1=1"
    values = []

    if area and area != "All Areas":
        query += " AND area = ?"
        values.append(area)

    if city:
        query += " AND city = ?"
        values.append(city)

    if status and status != "All Statuses":
        query += " AND status = ?"
        values.append(status)

    query += " ORDER BY created_at DESC"

    rows = conn.execute(query, values).fetchall()

    conn.close()

    return [dict(row) for row in rows]


# ==================================================
# GET CITIZEN REPORTS
# ==================================================

def get_citizen_reports(name=None, user_id=None):

    conn = connect()

    if user_id is not None:

        rows = conn.execute("""
            SELECT
                r.id AS report_id,
                r.citizen_name,
                r.contact,
                r.description AS citizen_description,
                r.image_path AS citizen_image,
                r.created_at AS report_date,
                c.*
            FROM citizen_reports r
            JOIN complaints c ON c.id = r.complaint_id
            WHERE r.user_id = ?
            ORDER BY r.created_at DESC
        """, (user_id,)).fetchall()

    else:

        rows = conn.execute("""
            SELECT
                r.id AS report_id,
                r.citizen_name,
                r.contact,
                r.description AS citizen_description,
                r.image_path AS citizen_image,
                r.created_at AS report_date,
                c.*
            FROM citizen_reports r
            JOIN complaints c ON c.id = r.complaint_id
            WHERE LOWER(TRIM(r.citizen_name)) = LOWER(TRIM(?))
            ORDER BY r.created_at DESC
        """, (name or "",)).fetchall()

    conn.close()

    return [dict(row) for row in rows]


# ==================================================
# CONTRACTOR JOB CLAIMING
# ==================================================

def claim_job(complaint_id, contractor_id):

    conn = connect()

    try:

        # Lock the database while checking and claiming.
        conn.execute("BEGIN IMMEDIATE")

        contractor = conn.execute("""
            SELECT id, name, company_name, role, is_active, city
            FROM users
            WHERE id = ?
        """, (contractor_id,)).fetchone()

        if (
            contractor is None
            or contractor["role"] != "Worker"
            or not contractor["is_active"]
        ):
            conn.rollback()
            return False, "Contractor account is not valid."

        complaint = conn.execute("""
            SELECT id, area, city, status
            FROM complaints
            WHERE id = ?
        """, (complaint_id,)).fetchone()

        if complaint is None:
            conn.rollback()
            return False, "Complaint not found."

        if complaint["status"] == "Completed":
            conn.rollback()
            return False, "This complaint is already completed."

        contractor_city = contractor["city"] or "Mangaluru"
        complaint_city = complaint["city"] or "Mangaluru"

        if normalize_text(contractor_city) != normalize_text(complaint_city):
            conn.rollback()
            return False, "This complaint is outside your registered city."

        existing_claim = conn.execute("""
            SELECT contractor_id
            FROM job_claims
            WHERE complaint_id = ?
        """, (complaint_id,)).fetchone()

        if existing_claim is not None:
            conn.rollback()
            return False, "This repair job has already been claimed."

        company = (
            contractor["company_name"]
            or contractor["name"]
        )

        now = current_time()

        conn.execute("""
            INSERT INTO job_claims (
                complaint_id,
                contractor_id,
                company_name,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, 'Claimed', ?, ?)
        """, (
            complaint_id,
            contractor_id,
            company,
            now,
            now
        ))

        conn.execute("""
            UPDATE complaints
            SET worker_name = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            company,
            now,
            complaint_id
        ))

        conn.commit()

        return True, "Repair job claimed successfully."

    except sqlite3.IntegrityError:
        conn.rollback()
        return False, "Another contractor has already claimed this job."

    finally:
        conn.close()


def get_job_claim(complaint_id):

    conn = connect()

    row = conn.execute("""
        SELECT *
        FROM job_claims
        WHERE complaint_id = ?
    """, (complaint_id,)).fetchone()

    conn.close()

    return dict(row) if row else None


def get_worker_jobs(contractor_id):

    conn = connect()

    rows = conn.execute("""
        SELECT
            c.*,
            j.company_name AS claiming_company,
            j.contractor_id,
            j.created_at AS claimed_at
        FROM job_claims j
        JOIN complaints c ON c.id = j.complaint_id
        WHERE j.contractor_id = ?
        ORDER BY
            CASE c.status
                WHEN 'In Progress' THEN 1
                WHEN 'Pending' THEN 2
                WHEN 'Completed' THEN 3
                ELSE 4
            END,
            c.created_at ASC
    """, (contractor_id,)).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_claimed_complaint_ids():

    conn = connect()

    rows = conn.execute("""
        SELECT complaint_id
        FROM job_claims
    """).fetchall()

    conn.close()

    return {row["complaint_id"] for row in rows}


# ==================================================
# UPDATE REPAIR PROGRESS
# ==================================================

def update_status(
    complaint_id,
    new_status,
    worker=None,
    repair_image=None,
    contractor_id=None
):

    if new_status not in ("Pending", "In Progress", "Completed"):
        return False, "Invalid repair status."

    conn = connect()

    try:

        conn.execute("BEGIN IMMEDIATE")

        previous = conn.execute("""
            SELECT status
            FROM complaints
            WHERE id = ?
        """, (complaint_id,)).fetchone()

        if previous is None:
            conn.rollback()
            return False, "Complaint not found."

        claim = conn.execute("""
            SELECT contractor_id
            FROM job_claims
            WHERE complaint_id = ?
        """, (complaint_id,)).fetchone()

        if contractor_id is not None:

            if (
                claim is None
                or claim["contractor_id"] != contractor_id
            ):
                conn.rollback()
                return False, "You have not claimed this repair job."

        if (
            new_status == "Completed"
            and not repair_image
        ):

            existing_photo = conn.execute("""
                SELECT repair_image
                FROM complaints
                WHERE id = ?
            """, (complaint_id,)).fetchone()

            if not existing_photo["repair_image"]:
                conn.rollback()
                return False, "An after-repair photograph is required."

        now = current_time()

        conn.execute("""
            UPDATE complaints
            SET status = ?,
                worker_name = COALESCE(?, worker_name),
                repair_image = COALESCE(?, repair_image),
                updated_at = ?
            WHERE id = ?
        """, (
            new_status,
            worker,
            repair_image,
            now,
            complaint_id
        ))

        conn.execute("""
            UPDATE job_claims
            SET status = ?,
                updated_at = ?
            WHERE complaint_id = ?
        """, (
            new_status,
            now,
            complaint_id
        ))

        # Notify every distinct citizen account when completed.

        if (
            new_status == "Completed"
            and previous["status"] != "Completed"
        ):

            recipients = conn.execute("""
                SELECT DISTINCT user_id
                FROM citizen_reports
                WHERE complaint_id = ?
                AND user_id IS NOT NULL
            """, (complaint_id,)).fetchall()

            for recipient in recipients:

                conn.execute("""
                    INSERT INTO notifications (
                        complaint_id,
                        recipient,
                        message,
                        created_at,
                        user_id
                    )
                    VALUES (?, 'Citizen', ?, ?, ?)
                """, (
                    complaint_id,
                    f"Your reported road issue #{complaint_id} has been marked completed.",
                    now,
                    recipient["user_id"]
                ))

            if not recipients:

                conn.execute("""
                    INSERT INTO notifications (
                        complaint_id,
                        recipient,
                        message,
                        created_at
                    )
                    VALUES (?, 'Citizen', ?, ?)
                """, (
                    complaint_id,
                    f"Road issue #{complaint_id} has been marked completed.",
                    now
                ))

        conn.commit()

        return True, "Repair progress updated successfully."

    except sqlite3.IntegrityError:
        conn.rollback()
        return False, "Unable to update this repair job."

    finally:
        conn.close()


# ==================================================
# NOTIFICATIONS
# ==================================================

def get_notifications(user_id=None):

    conn = connect()

    if user_id is not None:

        rows = conn.execute("""
            SELECT *
            FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

    else:

        rows = conn.execute("""
            SELECT *
            FROM notifications
            ORDER BY created_at DESC
        """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


# ==================================================
# STATISTICS
# ==================================================

def get_statistics():

    conn = connect()

    total = conn.execute(
        "SELECT COUNT(*) FROM complaints"
    ).fetchone()[0]

    pending = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE status='Pending'"
    ).fetchone()[0]

    progress = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE status='In Progress'"
    ).fetchone()[0]

    completed = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE status='Completed'"
    ).fetchone()[0]

    conn.close()

    return {
        "total": total,
        "pending": pending,
        "progress": progress,
        "completed": completed
    }
