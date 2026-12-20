import streamlit as st
import database
import os
import cv2
import numpy as np

from pathlib import Path
from datetime import datetime


# =====================================================
# 1. CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="RoadWatch AI",
    page_icon="🛣️",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

database.init_db()

AREAS = [
    "Bijai",
    "Bejai Kapikad",
    "Kadri",
    "Kankanady",
    "Hampankatta",
    "Lalbagh",
    "Other"
]

STATUSES = ["Pending", "In Progress", "Completed"]


# =====================================================
# 2. PREMIUM DESIGN
# =====================================================

st.markdown("""
<style>

.stApp {
    background: #f4f7fc;
    color: #24364b;
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #17365d !important;
    font-weight: 800 !important;
}

p, label {
    color: #52657d;
}

/* SIDEBAR */

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #102746, #194b80);
}

section[data-testid="stSidebar"] * {
    color: white;
}

section[data-testid="stSidebar"] button {
    background: white !important;
    color: #17365d !important;
    border-radius: 10px;
    font-weight: 700;
}

/* HERO */

.hero {
    background: linear-gradient(120deg, #102746, #1769b0);
    padding: 42px;
    border-radius: 22px;
    color: white;
    margin-bottom: 25px;
    box-shadow: 0 12px 35px rgba(16, 39, 70, 0.15);
}

.hero h1 {
    color: white !important;
    font-size: 43px;
    margin-bottom: 10px;
}

.hero p {
    color: #dceaff !important;
    font-size: 17px;
    max-width: 750px;
}

.hero-tag {
    color: #b8dcff;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2px;
    text-transform: uppercase;
}

/* FEATURE CARDS */

.feature-card {
    background: white;
    border: 1px solid #e3eaf4;
    padding: 22px;
    border-radius: 16px;
    min-height: 155px;
    box-shadow: 0 5px 18px rgba(20, 55, 95, 0.05);
}

.feature-icon {
    font-size: 29px;
    margin-bottom: 10px;
}

.feature-title {
    color: #17365d;
    font-size: 17px;
    font-weight: 800;
    margin-bottom: 7px;
}

.feature-description {
    color: #687b91;
    font-size: 13px;
    line-height: 1.6;
}

/* BUTTONS */

div.stButton > button,
div.stFormSubmitButton > button {
    background: linear-gradient(135deg, #1769d2, #2589ed);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
    transition: 0.2s;
}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover {
    background: #1055b1;
    color: white;
    border: none;
    transform: translateY(-2px);
}

/* TABS */

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: #e8eef8;
    padding: 8px;
    border-radius: 13px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 9px;
    font-weight: 650;
}

.stTabs [aria-selected="true"] {
    background: white !important;
    color: #1769d2 !important;
}

/* FORMS */

[data-testid="stForm"] {
    background: white;
    padding: 24px;
    border-radius: 16px;
    border: 1px solid #e3eaf4;
    box-shadow: 0 5px 20px rgba(24, 54, 91, 0.05);
}

/* INPUTS */

.stTextInput input,
.stTextArea textarea {
    border-radius: 10px !important;
    border-color: #d8e1ef !important;
    background: white !important;
}

/* EXPANDERS */

[data-testid="stExpander"] {
    background: white;
    border: 1px solid #e0e8f3;
    border-radius: 13px;
    margin-bottom: 12px;
}

/* METRICS */

div[data-testid="stMetric"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #e1e9f4;
    box-shadow: 0 4px 14px rgba(24, 54, 91, 0.05);
}

div[data-testid="stMetricValue"] {
    color: #1769d2;
    font-weight: 800;
}

/* ALERTS */

[data-testid="stAlert"] {
    border-radius: 12px;
}

/* IMAGES */

[data-testid="stImage"] img {
    border-radius: 12px;
}

/* UPLOAD */

[data-testid="stFileUploader"] {
    background: white;
    border: 1px dashed #a8bedb;
    border-radius: 12px;
    padding: 12px;
}

/* DIVIDERS */

hr {
    border-color: #dce5f1;
}

/* FOOTER */

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. REUSABLE DESIGN COMPONENTS
# =====================================================

def show_hero(title, description, tag="ROADWATCH AI"):

    st.markdown(f"""
    <div class="hero">
        <div class="hero-tag">{tag}</div>
        <h1>{title}</h1>
        <p>{description}</p>
    </div>
    """, unsafe_allow_html=True)


def show_feature(icon, title, description):

    st.markdown(f"""
    <div class="feature-card">
        <div class="feature-icon">{icon}</div>
        <div class="feature-title">{title}</div>
        <div class="feature-description">{description}</div>
    </div>
    """, unsafe_allow_html=True)


def show_status(status):

    if status == "Completed":
        st.success("● Completed")

    elif status == "In Progress":
        st.info("● In Progress")

    else:
        st.warning("● Pending")


def show_priority(complaint):

    label = maintenance_label(complaint)

    if label in ("Critical Attention", "Urgent"):
        st.error(f"⚠ {label}")

    elif label == "High Attention":
        st.warning(f"● {label}")

    else:
        st.info(f"● {label}")


# =====================================================
# 4. IMAGE ANALYSIS
# =====================================================

def analyze_pothole_image(uploaded_file):

    image_bytes = np.asarray(
        bytearray(uploaded_file.getvalue()),
        dtype=np.uint8
    )

    image = cv2.imdecode(image_bytes, cv2.IMREAD_COLOR)

    if image is None:
        return "Manual Review Required", "Medium"

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)

    edge_density = np.count_nonzero(edges) / edges.size
    dark_ratio = np.count_nonzero(gray < 70) / gray.size

    score = edge_density * 100 + dark_ratio * 50

    if score > 25:
        return "High", "High"

    elif score > 15:
        return "Medium", "Medium"

    return "Low", "Low"


# =====================================================
# 5. IMAGE STORAGE
# =====================================================

def save_image(uploaded_file, prefix):

    extension = Path(uploaded_file.name).suffix.lower()

    filename = (
        f"{prefix}_"
        f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        f"{extension}"
    )

    path = UPLOAD_DIR / filename

    with open(path, "wb") as file:
        file.write(uploaded_file.getbuffer())

    return str(path)


# =====================================================
# 6. PRIORITY SYSTEM
# =====================================================

def severity_value(severity):

    values = {
        "High": 3,
        "Medium": 2,
        "Manual Review Required": 2,
        "Pending Analysis": 2,
        "Low": 1
    }

    return values.get(severity, 2)


def sort_by_maintenance_priority(complaints):

    return sorted(
        complaints,
        key=lambda complaint: (
            -severity_value(complaint.get("severity")),
            -int(complaint.get("report_count") or 1),
            complaint.get("created_at") or ""
        )
    )


def maintenance_label(complaint):

    severity = complaint.get("severity", "Medium")
    reports = int(complaint.get("report_count") or 1)

    if severity == "High" and reports >= 3:
        return "Critical Attention"

    elif severity == "High":
        return "Urgent"

    elif severity in (
        "Medium",
        "Manual Review Required",
        "Pending Analysis"
    ) and reports >= 3:
        return "High Attention"

    elif severity in (
        "Medium",
        "Manual Review Required",
        "Pending Analysis"
    ):
        return "Normal"

    return "Routine"


def get_priority_position(complaint, all_complaints):

    unresolved = [
        item for item in all_complaints
        if item.get("status") != "Completed"
    ]

    ordered = sort_by_maintenance_priority(unresolved)

    for position, item in enumerate(ordered, start=1):

        if item["id"] == complaint["id"]:
            return position

    return None


# =====================================================
# 7. COMPLAINT DISPLAY
# =====================================================

def show_complaint(complaint):

    st.markdown(f"### Road Issue #{complaint['id']}")

    col1, col2 = st.columns(2)

    with col1:

        st.write(f"**Area:** {complaint['area']}")
        st.write(f"**Exact location:** {complaint['location']}")
        st.write(f"**Description:** {complaint['description']}")

    with col2:

        st.write(f"**Severity:** {complaint['severity']}")

        show_priority(complaint)

        st.write(
            f"**Citizen reports:** {complaint['report_count']}"
        )

        show_status(complaint["status"])

    original = complaint.get("image_path")
    repaired = complaint.get("repair_image")

    image_col1, image_col2 = st.columns(2)

    with image_col1:

        if original and os.path.exists(original):

            st.write("**Original photograph**")
            st.image(original, use_container_width=True)

    with image_col2:

        if repaired and os.path.exists(repaired):

            st.write("**After-repair photograph**")
            st.image(repaired, use_container_width=True)

    st.divider()


# =====================================================
# 8. SESSION MANAGEMENT
# =====================================================

if "user" not in st.session_state:
    st.session_state.user = None


def logout():

    st.session_state.user = None
    st.rerun()


def authenticate(phone, password, allowed_roles):

    account = database.authenticate_user(phone, password)

    if account is None:
        st.error("Incorrect phone number or password.")
        return

    if account["role"] not in allowed_roles:
        st.error("This account cannot use this login.")
        return

    st.session_state.user = account
    st.rerun()


user = st.session_state.user


# =====================================================
# 9. SIDEBAR
# =====================================================

st.sidebar.markdown(
    "<h2 style='color:white;'>🛣️ RoadWatch AI</h2>",
    unsafe_allow_html=True
)

st.sidebar.caption("SMART ROAD MAINTENANCE PLATFORM")

st.sidebar.divider()

if user is not None:

    st.sidebar.write(f"**Welcome, {user['name']}**")

    if user["role"] == "Worker":

        st.sidebar.write("Construction Contractor")

        st.sidebar.write(
            user.get("company_name") or user["name"]
        )

    else:

        st.sidebar.write("Citizen Account")

    st.sidebar.divider()

    if st.sidebar.button("Logout", use_container_width=True):
        logout()

else:

    st.sidebar.info(
        "Report road problems. "
        "Track repairs. Build safer roads."
    )


# =====================================================
# 10. PUBLIC HOMEPAGE
# =====================================================

if user is None:

    show_hero(
        "Smarter Roads. Safer Journeys.",
        "A digital road maintenance platform connecting citizens "
        "and construction companies to identify, prioritise and "
        "resolve pothole problems.",
        "AI-ASSISTED CIVIC TECHNOLOGY"
    )

    st.markdown("### One platform. Two communities. Better roads.")

    feature1, feature2, feature3 = st.columns(3)

    with feature1:
        show_feature(
            "📸",
            "Report Road Problems",
            "Citizens can submit pothole photographs, locations "
            "and descriptions in just a few steps."
        )

    with feature2:
        show_feature(
            "📊",
            "Smart Prioritisation",
            "Complaints are arranged using severity, citizen "
            "report count and submission time."
        )

    with feature3:
        show_feature(
            "🛠️",
            "Track Repair Progress",
            "Construction companies can claim available jobs "
            "and update their repair progress."
        )

    st.write("")
    st.divider()

    st.markdown("### Get started")

    citizen_login, citizen_register, contractor_login, contractor_register = st.tabs([
        "👤 Citizen Login",
        "📝 Citizen Registration",
        "👷 Contractor Login",
        "🏢 Company Registration"
    ])

    # -------------------------------------------------
    # CITIZEN LOGIN
    # -------------------------------------------------

    with citizen_login:

        st.subheader("Welcome back, Citizen")

        with st.form("citizen_login_form"):

            phone = st.text_input("Phone number")

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Login to Citizen Account",
                use_container_width=True
            )

            if submitted:
                authenticate(phone, password, ["Citizen"])

    # -------------------------------------------------
    # CITIZEN REGISTRATION
    # -------------------------------------------------

    with citizen_register:

        st.subheader("Create your citizen account")

        with st.form("citizen_registration_form"):

            name = st.text_input("Full name")
            phone = st.text_input("Phone number")

            password = st.text_input(
                "Create password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

            if submitted:

                if password != confirm_password:

                    st.error("Passwords do not match.")

                else:

                    success, message = database.register_citizen(
                        name,
                        phone,
                        password
                    )

                    if success:
                        st.success(message)
                        st.info("You can now log in.")

                    else:
                        st.error(message)

    # -------------------------------------------------
    # CONTRACTOR LOGIN
    # -------------------------------------------------

    with contractor_login:

        st.subheader("Construction Contractor Login")

        with st.form("contractor_login_form"):

            phone = st.text_input(
                "Registered company phone number",
                key="contractor_login_phone"
            )

            password = st.text_input(
                "Password",
                type="password",
                key="contractor_login_password"
            )

            submitted = st.form_submit_button(
                "Login to Contractor Portal",
                use_container_width=True
            )

            if submitted:
                authenticate(phone, password, ["Worker"])

    # -------------------------------------------------
    # COMPANY REGISTRATION
    # -------------------------------------------------

    with contractor_register:

        st.subheader("Register your construction company")

        st.write(
            "Create a company account to access and manage "
            "road repair jobs in your registered service areas."
        )

        with st.form("contractor_registration_form"):

            company_name = st.text_input("Company name *")

            representative_name = st.text_input(
                "Representative / Contractor name *"
            )

            phone = st.text_input(
                "Company contact phone number *"
            )

            company_address = st.text_area(
                "Company address"
            )

            registration_no = st.text_input(
                "Company registration number (optional)"
            )

            password = st.text_input(
                "Create password *",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm password *",
                type="password"
            )

            selected_areas = st.multiselect(
                "Select your service areas *",
                AREAS
            )

            submitted = st.form_submit_button(
                "Register Company",
                use_container_width=True
            )

            if submitted:

                if password != confirm_password:

                    st.error("Passwords do not match.")

                else:

                    success, message = database.register_contractor(
                        company_name,
                        representative_name,
                        phone,
                        password,
                        selected_areas,
                        company_address,
                        registration_no
                    )

                    if success:

                        st.success(message)

                        st.info(
                            "Your company account is ready. "
                            "You can now log in."
                        )

                    else:

                        st.error(message)

    st.divider()

    st.markdown(
        "<div style='text-align:center;color:#8293a8;'>"
        "ROADWATCH AI · Smarter roads, safer journeys"
        "</div>",
        unsafe_allow_html=True
    )


# =====================================================
# 11. CITIZEN DASHBOARD
# =====================================================

if user is not None and user["role"] == "Citizen":

    show_hero(
        "Citizen Dashboard",
        f"Welcome back, {user['name']}. "
        "Help make your neighbourhood roads safer.",
        "CITIZEN PORTAL"
    )

    tab1, tab2, tab3 = st.tabs([
        "➕ Report a Problem",
        "📋 My Complaints",
        "🔔 Notifications"
    ])

    # -------------------------------------------------
    # REPORT A PROBLEM
    # -------------------------------------------------

    with tab1:

        st.subheader("Report a Road Problem")

        st.write(
            "Submit the details and a photograph of the pothole."
        )

        with st.form("complaint_form"):

            st.text_input(
                "Your name",
                value=user["name"],
                disabled=True
            )

            st.text_input(
                "Registered phone number",
                value=user["phone"],
                disabled=True
            )

            area = st.selectbox("Select area", AREAS)

            location = st.text_input(
                "Exact location",
                placeholder="Example: Near Bijai Church"
            )

            description = st.text_area(
                "Describe the road problem",
                placeholder="Describe the pothole and its condition..."
            )

            uploaded_image = st.file_uploader(
                "Upload pothole photograph",
                type=["jpg", "jpeg", "png"]
            )

            submitted = st.form_submit_button(
                "Submit Road Complaint",
                use_container_width=True
            )

            if submitted:

                if not location.strip() or not description.strip():

                    st.error("Please complete the required fields.")

                elif uploaded_image is None:

                    st.error("Please upload a pothole photograph.")

                else:

                    severity, priority = analyze_pothole_image(
                        uploaded_image
                    )

                    image_path = save_image(
                        uploaded_image,
                        "report"
                    )

                    complaint_id = database.add_complaint(
                        user["name"],
                        user["phone"],
                        area,
                        location.strip(),
                        description.strip(),
                        image_path,
                        user_id=user["id"]
                    )

                    conn = database.connect()

                    existing = conn.execute(
                        """
                        SELECT severity
                        FROM complaints
                        WHERE id = ?
                        """,
                        (complaint_id,)
                    ).fetchone()

                    if (
                        existing is None
                        or severity_value(severity)
                        > severity_value(existing["severity"])
                    ):

                        conn.execute(
                            """
                            UPDATE complaints
                            SET severity = ?, priority = ?
                            WHERE id = ?
                            """,
                            (severity, priority, complaint_id)
                        )

                    conn.commit()
                    conn.close()

                    st.success(
                        f"Your complaint has been submitted! "
                        f"Complaint ID: #{complaint_id}"
                    )

                    st.info(
                        f"Experimental image screening: {severity}"
                    )

                    st.warning(
                        "This is experimental image screening, "
                        "not a trained or validated AI model. "
                        "A human maintenance professional must "
                        "verify the severity."
                    )

    # -------------------------------------------------
    # MY COMPLAINTS
    # -------------------------------------------------

    with tab2:

        st.subheader("My Submitted Complaints")

        my_complaints = database.get_citizen_reports(
            user_id=user["id"]
        )

        all_complaints = database.get_complaints()

        if not my_complaints:

            st.info("You have not submitted any complaints yet.")

        else:

            total_reports = len(my_complaints)

            completed_reports = sum(
                1 for item in my_complaints
                if item["status"] == "Completed"
            )

            metric1, metric2 = st.columns(2)

            metric1.metric("My Reports", total_reports)
            metric2.metric("Completed Issues", completed_reports)

            for complaint in my_complaints:

                position = get_priority_position(
                    complaint,
                    all_complaints
                )

                with st.expander(
                    f"Complaint #{complaint['id']} | "
                    f"{complaint['area']} | "
                    f"{complaint['status']}"
                ):

                    st.write(f"**Area:** {complaint['area']}")
                    st.write(f"**Location:** {complaint['location']}")

                    st.write(
                        f"**Your description:** "
                        f"{complaint['citizen_description']}"
                    )

                    show_status(complaint["status"])

                    st.write(f"**Severity:** {complaint['severity']}")

                    show_priority(complaint)

                    if position is not None:

                        st.write(
                            f"**Unresolved complaint ranking:** "
                            f"#{position}"
                        )

                    st.write(
                        f"**Total citizen reports:** "
                        f"{complaint['report_count']}"
                    )

                    if (
                        complaint["citizen_image"]
                        and os.path.exists(complaint["citizen_image"])
                    ):

                        st.image(
                            complaint["citizen_image"],
                            caption="Your uploaded photograph",
                            use_container_width=True
                        )

                    if (
                        complaint["repair_image"]
                        and os.path.exists(complaint["repair_image"])
                    ):

                        st.image(
                            complaint["repair_image"],
                            caption="After-repair photograph",
                            use_container_width=True
                        )

                    if complaint.get("worker_name"):

                        st.write(
                            f"**Responsible company:** "
                            f"{complaint['worker_name']}"
                        )

    # -------------------------------------------------
    # NOTIFICATIONS
    # -------------------------------------------------

    with tab3:

        st.subheader("Notifications")

        notifications = database.get_notifications(
            user_id=user["id"]
        )

        if not notifications:

            st.info("You have no notifications yet.")

        else:

            for notification in notifications:

                st.info(
                    f"🔔 {notification['message']}"
                )


# =====================================================
# 12. CONSTRUCTION CONTRACTOR DASHBOARD
# =====================================================

if user is not None and user["role"] == "Worker":

    company = (
        user.get("company_name")
        or user["name"]
    )

    show_hero(
        "Contractor Workspace",
        f"Welcome, {user['name']}. "
        "Manage your company's road repair assignments.",
        "CONSTRUCTION COMPANY PORTAL"
    )

    st.markdown(f"### 🏢 {company}")

    st.caption(f"Registered contact: {user['phone']}")

    assigned_areas = database.get_worker_areas(user["id"])

    if not assigned_areas:

        st.warning(
            "Your account has no service areas."
        )

    else:

        st.markdown("### Your Registered Service Areas")

        for area in assigned_areas:
            st.markdown(f"`📍 {area}`", unsafe_allow_html=True)

        st.divider()

        available_tab, my_jobs_tab, history_tab = st.tabs([
            "🔍 Available Repair Jobs",
            "🛠️ My Active Jobs",
            "📁 Completed Jobs"
        ])

        all_complaints = database.get_complaints()

        claimed_ids = database.get_claimed_complaint_ids()

        my_jobs = database.get_worker_jobs(user["id"])

        active_jobs = [
            job for job in my_jobs
            if job["status"] != "Completed"
        ]

        completed_jobs = [
            job for job in my_jobs
            if job["status"] == "Completed"
        ]

        available = [
            complaint
            for complaint in all_complaints
            if (
                complaint["area"] in assigned_areas
                and complaint["status"] != "Completed"
                and complaint["id"] not in claimed_ids
            )
        ]

        available = sort_by_maintenance_priority(available)

        # -------------------------------------------------
        # CONTRACTOR METRICS
        # -------------------------------------------------

        metric1, metric2, metric3 = st.columns(3)

        metric1.metric("Available Jobs", len(available))
        metric2.metric("Active Jobs", len(active_jobs))
        metric3.metric("Completed Jobs", len(completed_jobs))

        # -------------------------------------------------
        # AVAILABLE REPAIR JOBS
        # -------------------------------------------------

        with available_tab:

            st.subheader("Available Road Repair Jobs")

            st.caption(
                "Jobs are prioritised by severity, number of "
                "citizen reports and submission time."
            )

            if not available:

                st.info(
                    "There are currently no unclaimed complaints "
                    "in your registered service areas."
                )

            else:

                for position, complaint in enumerate(
                    available,
                    start=1
                ):

                    with st.expander(
                        f"#{position} | Complaint #{complaint['id']} | "
                        f"{complaint['area']} | "
                        f"{maintenance_label(complaint)}"
                    ):

                        show_complaint(complaint)

                        st.success(
                            "This repair job is available to claim."
                        )

                        if st.button(
                            "Claim Repair Job",
                            key=f"claim_{complaint['id']}",
                            use_container_width=True
                        ):

                            success, message = database.claim_job(
                                complaint["id"],
                                user["id"]
                            )

                            if success:

                                st.success(message)
                                st.rerun()

                            else:

                                st.error(message)

        # -------------------------------------------------
        # MY ACTIVE JOBS
        # -------------------------------------------------

        with my_jobs_tab:

            st.subheader("My Active Repair Jobs")

            active_jobs = sort_by_maintenance_priority(active_jobs)

            if not active_jobs:

                st.info(
                    "You have not claimed any active repair jobs."
                )

            else:

                for job in active_jobs:

                    with st.expander(
                        f"Complaint #{job['id']} | "
                        f"{job['area']} | {job['status']}"
                    ):

                        show_complaint(job)

                        st.write(
                            f"**Responsible company:** "
                            f"{job['claiming_company']}"
                        )

                        current_status = job["status"]

                        if current_status not in STATUSES:
                            current_status = "Pending"

                        new_status = st.selectbox(
                            "Repair progress",
                            STATUSES,
                            index=STATUSES.index(current_status),
                            key=f"status_{job['id']}"
                        )

                        repair_photo = None

                        if new_status == "Completed":

                            repair_photo = st.file_uploader(
                                "Upload after-repair photograph",
                                type=["jpg", "jpeg", "png"],
                                key=f"repair_{job['id']}"
                            )

                            st.caption(
                                "An after-repair photograph is required "
                                "before completion."
                            )

                        if st.button(
                            "Save Repair Progress",
                            key=f"save_{job['id']}",
                            use_container_width=True
                        ):

                            repair_path = None

                            if repair_photo is not None:

                                repair_path = save_image(
                                    repair_photo,
                                    "repair"
                                )

                            success, message = database.update_status(
                                job["id"],
                                new_status,
                                company,
                                repair_path,
                                contractor_id=user["id"]
                            )

                            if success:

                                st.success(message)
                                st.rerun()

                            else:

                                st.error(message)

        # -------------------------------------------------
        # COMPLETED JOB HISTORY
        # -------------------------------------------------

        with history_tab:

            st.subheader("Completed Repair History")

            if not completed_jobs:

                st.info(
                    "You have not completed any repair jobs yet."
                )

            else:

                for job in completed_jobs:

                    with st.expander(
                        f"Complaint #{job['id']} | "
                        f"{job['area']} | Completed"
                    ):

                        show_complaint(job)

                        st.write(
                            f"**Company:** {job['claiming_company']}"
                        )

                        st.success("Repair marked as completed.")


# =====================================================
# 13. LEGACY ADMIN ACCOUNT BLOCK
# =====================================================

if user is not None and user["role"] == "Admin":

    st.error(
        "Administrator accounts are no longer supported. "
        "Please log out and use a Citizen or Construction "
        "Contractor account."
    )

    if st.button("Logout"):
        logout()