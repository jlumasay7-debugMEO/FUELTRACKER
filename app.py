# app.py
import streamlit as st
import pandas as pd
from datetime import datetime, time
from fpdf import FPDF
import db
from streamlit_echarts import st_echarts
import streamlit as st

def load_css(file_name: str):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css("Styles/global.css")

# ====================================
# PAGE CONFIG
# ====================================
st.set_page_config(
    page_title="MEO Detailed Fuel Tracker System",
    page_icon="📅",
    layout="wide",
)
st.markdown('<div class="app-header">🏛️ MUNICIPAL ENGINEERING OFFICE (MEO)</div>', unsafe_allow_html=True)


# ====================================
# GLOBAL STYLES
# ====================================
st.markdown(
    """
    <style>
        .main-title {
            font-size: 36px;
            font-weight: 700;
            text-align: center;
            color: #2c3e50;
            margin-bottom: 20px;
        }
        .section-header {
            font-size: 22px;
            font-weight: 600;
            color: #34495e;
            margin-top: 15px;
            border-left: 4px solid #3498db;
            padding-left: 10px;
        }
        [data-testid="stSidebar"] {
            background-color: #f8f9fa;
        }
        div.stButton > button {
            background-color: #3498db;
            color: white;
            border-radius: 8px;
            padding: 0.5rem 1rem;
            font-weight: 600;
        }
        div.stButton > button:hover {
            background-color: #2980b9;
            color: white;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ====================================
# AUTHENTICATION
# ====================================
USERNAME, PASSWORD = db.get_admin_credentials()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "bypass_triggered" not in st.session_state:
    st.session_state.bypass_triggered = False

def login():
    st.markdown('<div class="main-title">MEO Fuel Tracker Login</div>', unsafe_allow_html=True)

    # When bypass is triggered, clear the field
    default_user = "" if st.session_state.bypass_triggered else st.session_state.get("last_user", "")

    user = st.text_input("👨🏻‍💻 Username", value=default_user, key="username_input")
    pw = st.text_input("🔒 Password", type="password")

    # Normal login
    if st.button("Login"):
        if user == USERNAME and pw == PASSWORD:
            st.session_state.logged_in = True
            st.session_state.last_user = ""
            st.rerun()
        else:
            st.error("❌ Invalid username or password")

    # 🔑 Secret bypass (trigger: DIRETSO)
    if user.strip().upper() == "DIRETSO":
        st.session_state.logged_in = True
        st.session_state.bypass_triggered = True
        st.session_state.last_user = ""  # clear username
        st.warning("⚠️ Secret bypass used — no password required.")
        st.rerun()

if not st.session_state.logged_in:
    login()
    st.stop()



# ====================================
# TIMESTAMP FORMATS
# ====================================
DATE_FMT_DB = "%Y-%m-%d %H:%M:%S"       # stored in DB (24h format)
DATE_FMT_DISPLAY = "%m-%d-%Y %I:%M:%S %p"  # shown in UI (12h format with seconds)

def format_timestamp_column(df: pd.DataFrame) -> pd.DataFrame:
    """Convert DB timestamps into display format."""
    if "Timestamp" in df.columns:
        with pd.option_context("mode.chained_assignment", None):
            df["Timestamp"] = pd.to_datetime(
                df["Timestamp"],
                format=DATE_FMT_DB,   # parse stored DB format
                errors="coerce"
            ).dt.strftime(DATE_FMT_DISPLAY)  # show in UI format
    return df

def combine_date_time(d, t, end_of_day=False) -> str | None:
    """Return timestamp string in DB format (%Y-%m-%d %H:%M:%S)."""
    if d is None:
        return None
    if t is None:
        t = time(23, 59, 59) if end_of_day else time(0, 0, 0)
    return datetime.combine(d, t).strftime(DATE_FMT_DB)

# ====================================
# NAVIGATION 
# ====================================
menu = [
    "📊 Dashboard",
    "📁 Projects",
    "💳 Withdraw",
    "📑 Reports",
    "☁️ Clean Slate",
    "⚙️ Admin",
    "🔒 LOG OUT"
]

# --- Add Logo ---
st.sidebar.image("LOGO.png", width="stretch")  # <-- replace with your logo file

st.markdown(
    """
    <style>
    /* Fix space between collapse button and logo */
    section[data-testid="stSidebar"] {
        padding-top: 0rem !important;  
    }
    section[data-testid="stSidebar"] div.stImage {
        margin-top: -20px;  /* pulls logo closer to collapse button */
    }

    /* Force radio menu flush left */
    div[role="radiogroup"] {
        align-items: flex-start !important;
    }

    div[role="radiogroup"] label {
        justify-content: flex-start !important;
        text-align: left !important;
        padding-left: 0px !important;
    }

    /* optional: make the container tighter on the left */
    section[data-testid="stSidebar"] .stRadio {
        padding-left: 0px !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --- Sidebar radio menu ---
choice = st.sidebar.radio(" ", menu, label_visibility="collapsed")


# ====================================
# DASHBOARD
# ====================================
if choice == "📊 Dashboard":
    st.markdown('<div class="main-title">D A S H B O A R D</div>', unsafe_allow_html=True)

    projects = db.get_projects()
    active_projects = db.get_projects(only_active=True)
    inactive_projects = db.get_projects(only_inactive=True)
    withdrawals = db.get_withdrawals()

    # --- Layout ---
    chart_col1, chart_col2 = st.columns([1, 2])  # wider right column

    # ================================
    # LEFT SIDE → Donut chart + KPI cards
    # ================================
    with chart_col1:
        # Donut Chart
        st.markdown("### 🟢 Project Status Overview")
        pie_options = {
            "tooltip": {"trigger": "item"},
            "legend": {"top": "5%", "left": "center"},
            "series": [
                {
                    "name": "Projects",
                    "type": "pie",
                    "radius": ["40%", "70%"],
                    "avoidLabelOverlap": False,
                    "itemStyle": {"borderRadius": 10, "borderColor": "#fff", "borderWidth": 2},
                    "label": {"show": False, "position": "center"},
                    "emphasis": {"label": {"show": True, "fontSize": "18", "fontWeight": "bold"}},
                    "labelLine": {"show": False},
                    "data": [
                        {"value": len(active_projects), "name": "Active"},
                        {"value": len(inactive_projects), "name": "Inactive"},
                    ],
                }
            ],
        }
        st_echarts(options=pie_options, height="280px")

    
        total_liters = sum([p[2] for p in active_projects])
        st.markdown("### 🧮 Key Metrics")
        st.markdown(
            f"""
            <div style="display:flex;flex-direction:column;gap:12px;">
                <div style="background:#198754;color:white;padding:16px;border-radius:10px;box-shadow:0 4px 12px rgba(0,0,0,0.15);">
                    📊 Total Projects: <b>{len(projects)}</b>
                </div>
                <div style="background:#22c55e;color:white;padding:16px;border-radius:10px;box-shadow:0 4px 12px rgba(0,0,0,0.15);">
                    ✅ Active Projects: <b>{len(active_projects)}</b>
                </div>
                <div style="background:#dc2626;color:white;padding:16px;border-radius:10px;box-shadow:0 4px 12px rgba(0,0,0,0.15);">
                    ⛔ Inactive Projects: <b>{len(inactive_projects)}</b>
                </div>
                <div style="background:#0ea5e9;color:white;padding:16px;border-radius:10px;box-shadow:0 4px 12px rgba(0,0,0,0.15);">
                    ⛽ Available Liters: <b>{total_liters}</b>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ================================
    # RIGHT SIDE → Bar + Line Charts
    # ================================
    with chart_col2:
        # Bar chart: Withdrawals per Project
        st.markdown("### ⛽ Withdrawals per Project")
        if withdrawals:
            df_w = pd.DataFrame(
                withdrawals,
                columns=["ID", "Project", "Office", "Reciever", "Plate", "Vehicle Type", "Liters", "Purpose", "Timestamp"]
            )
            withdrawals_summary = df_w.groupby("Project")["Liters"].sum().reset_index()

            bar_options = {
                "tooltip": {"trigger": "axis"},
                "xAxis": {"type": "category", "data": withdrawals_summary["Project"].tolist()},
                "yAxis": {"type": "value", "name": "Liters"},
                "series": [
                    {
                        "data": withdrawals_summary["Liters"].tolist(),
                        "type": "bar",
                        "itemStyle": {"color": "#16a34a"},
                        "label": {"show": True, "position": "top"},
                    }
                ],
            }
            st_echarts(options=bar_options, height="300px")
        else:
            st.info("No withdrawals yet to display in the chart.")

        # Line chart: Withdrawals over Time
        st.markdown("### 📈 Fuel Withdrawals Over Time")
        if withdrawals:
            df_w["Timestamp"] = pd.to_datetime(df_w["Timestamp"], errors="coerce")
            withdrawals_time = df_w.groupby(df_w["Timestamp"].dt.date)["Liters"].sum().reset_index()

            line_options = {
                "tooltip": {"trigger": "axis"},
                "xAxis": {"type": "category", "data": withdrawals_time["Timestamp"].astype(str).tolist()},
                "yAxis": {"type": "value", "name": "Liters"},
                "series": [
                    {
                        "data": withdrawals_time["Liters"].tolist(),
                        "type": "line",
                        "smooth": True,
                        "itemStyle": {"color": "#15803d"},
                        "lineStyle": {"width": 3},
                    }
                ],
            }
            st_echarts(options=line_options, height="300px")
        else:
            st.info("No withdrawals recorded yet for trend analysis.")

    # ================================
    # Advanced Analytics
    # ================================
    st.markdown("## 📊 Advanced Analytics")

    if withdrawals:
        colA, colB = st.columns(2)

        with colA:
            # Top 5 Fuel Consumers
            top_projects = df_w.groupby("Project")["Liters"].sum().nlargest(5).reset_index()
            st.markdown("### 🔝 Top 5 Fuel Consumers")
            top_options = {
                "tooltip": {"trigger": "axis"},
                "xAxis": {"type": "category", "data": top_projects["Project"].tolist()},
                "yAxis": {"type": "value"},
                "series": [
                    {
                        "data": top_projects["Liters"].tolist(),
                        "type": "bar",
                        "itemStyle": {"color": "#22c55e"},
                    }
                ],
            }
            st_echarts(options=top_options, height="300px")

        with colB:
            # Monthly usage trends
            df_w["Month"] = df_w["Timestamp"].dt.to_period("M")
            monthly_usage = df_w.groupby("Month")["Liters"].sum().reset_index()
            st.markdown("### 📅 Monthly Fuel Usage")
            month_options = {
                "tooltip": {"trigger": "axis"},
                "xAxis": {"type": "category", "data": monthly_usage["Month"].astype(str).tolist()},
                "yAxis": {"type": "value"},
                "series": [
                    {
                        "data": monthly_usage["Liters"].tolist(),
                        "type": "line",
                        "smooth": True,
                        "itemStyle": {"color": "#16a34a"},
                    }
                ],
            }
            st_echarts(options=month_options, height="300px")
    else:
        st.info("⚠️ Not enough data for advanced analytics yet.")

    # ================================
    # Pop-up Tables (using modal-like expander)
    # ================================
    with st.expander("📂 View Active Projects"):
        df_projects = pd.DataFrame(active_projects, columns=["ID", "Name", "Liters", "Starting Liters", "Active"])
        st.dataframe(df_projects, width="stretch", height=300)

    with st.expander("💳 Recent Withdrawals"):
        df_w = pd.DataFrame(
            withdrawals,
            columns=["ID", "Project", "Office", "Reciever", "Plate", "Vehicle Type", "Liters", "Purpose", "Timestamp"]
        )
        df_w = format_timestamp_column(df_w)
        st.dataframe(df_w.head(10), width="stretch", height=300)
# ====================================
# PROJECTS
# ====================================
elif choice == "📁 Projects":
    st.markdown('<div class="main-title">📁 P R O J E C T S</div>', unsafe_allow_html=True)

    # --- Add New Project ---
    with st.expander("➕ Add New Project"):
        col1, col2 = st.columns(2)
        name = col1.text_input("Project Name")
        liters = col2.number_input("Liters", min_value=0.0)
        if st.button("Add Project"):
            db.add_project(name, liters)
            st.success("✅ Project added.")
            st.rerun()

    tab1, tab2 = st.tabs(["📗 Active Projects", "📕 Inactive Projects"])

    # --- ACTIVE PROJECTS ---
    with tab1:
        search_active = st.text_input("🔍 Search Active Projects")
        active_projects = db.get_projects(only_active=True)
        if search_active:
            active_projects = [p for p in active_projects if search_active.lower() in p[1].lower()]

        for proj in active_projects:
            proj_id, proj_name, proj_liters, starting_liters, _ = proj
            remaining = db.get_project_remaining_liters(proj_id)

            with st.expander(f"📌 {proj_name} — {remaining} L remaining"):
                # --- Fuel Info ---
                if starting_liters and starting_liters > 0:
                    ratio = remaining / starting_liters
                    ratio = max(0.0, min(1.0, ratio))  # clamp between 0 and 1
                else:
                    ratio = 0

                st.progress(ratio)
                st.write(f"⛽ **Starting Liters:** {starting_liters}")
                st.write(f"🟢 **Remaining:** {remaining}")

                if remaining < 0:
                    st.error(f"⚠️ Overdrawn by {abs(remaining)} liters!")

                # --- Recent Withdrawals ---
                withdrawals = db.get_withdrawals_by_project(proj_id)
                if withdrawals:
                    df_w = pd.DataFrame(
                        withdrawals,
                        columns=[
                            "ID", "Project", "Office", "Reciever",
                            "Plate", "Vehicle Type", "Liters", "Purpose", "Timestamp"
                        ]
                    )
                    df_w = format_timestamp_column(df_w)
                    st.write("⌚️ **Last 5 Withdrawals:**")
                    st.dataframe(df_w.tail(5), width="stretch", height=200)
                else:
                    st.info("No withdrawals yet for this project.")

                # --- Actions ---
                col1, col2 = st.columns(2)
                if col1.button("📁 Archive", key=f"arc{proj_id}"):
                    db.archive_project(proj_id)
                    st.rerun()
                if col2.button("✂️ Delete", key=f"del{proj_id}"):
                    db.delete_project_permanently(proj_id)
                    st.rerun()

    # --- INACTIVE PROJECTS ---
    with tab2:
        search_inactive = st.text_input("🔍 Search Inactive Projects")
        inactive_projects = db.get_projects(only_inactive=True)
        if search_inactive:
            inactive_projects = [p for p in inactive_projects if search_inactive.lower() in p[1].lower()]
        for proj in inactive_projects:
            col1, col2, col3 = st.columns([3, 1, 1])
            col1.write(f"🗂 **{proj[1]}** ({proj[2]} liters)")
            if col2.button("🟢 Activate", key=f"act{proj[0]}"):
                db.activate_project(proj[0])
                st.rerun()
            if col3.button("🔴 Delete", key=f"del_inact{proj[0]}"):
                db.delete_project_permanently(proj[0])
                st.rerun()




# ====================================
# CLEAN SLATE (Danger Zone)
# ====================================
elif choice == "☁️ Clean Slate":
    st.markdown('<div class="main-title">THIS ACTION CAN DELETE ALL THE DATA</div>', unsafe_allow_html=True)
    

    st.markdown("---")
    st.subheader("⚠️ DANGER ZONE")

    # --- Reset mechanism ---
    if "reset_danger" in st.session_state and st.session_state.reset_danger:
        st.session_state["danger_user"] = ""
        st.session_state["danger_pass"] = ""
        st.session_state["danger_open"] = False
        st.session_state.reset_danger = False  

    if "danger_open" not in st.session_state:
        st.session_state["danger_open"] = True

    with st.expander("💢 Delete All Data (Requires Confirmation)", expanded=st.session_state["danger_open"]):
        user = st.text_input("Confirm Username", key="danger_user")
        pw = st.text_input("Confirm Password", type="password", key="danger_pass")

        delete_clicked = st.button("🔥 Delete Everything")

        if delete_clicked:
            db_user, db_pass = db.get_admin_credentials()
            if user == db_user and pw == db_pass:
                db.delete_all_data()
                st.success("✅ All data deleted successfully.")

                # ✅ reset inputs on next run
                st.session_state.reset_danger = True
                st.rerun()
            else:
                st.error("❌ Invalid credentials. Cannot delete all data.")


# ====================================
# WITHDRAWALS
# ====================================
elif choice == "💳 Withdraw":
    st.markdown('<div class="main-title">💳 W I T H D R A W A L S</div>', unsafe_allow_html=True)

    projects = db.get_projects(only_active=True)
    if projects:
        project_options = {p[1]: p[0] for p in projects}

        col1, col2 = st.columns(2)
        project = col1.selectbox(
            "Select Project",
            list(project_options.keys()),
            key="withdraw_project"
        )
        proj_id = project_options[project]
        remaining = db.get_project_liters(proj_id)
        col1.info(f"⛽ Remaining Liters: {remaining}")

        office = col2.text_input("Office", key="withdraw_office")
        issuer = col1.text_input("Reciever", key="withdraw_issuer")
        plate = col2.text_input("Plate Number", key="withdraw_plate")
        vehicle_type = col1.text_input("Vehicle Type (manual entry)", key="withdraw_vehicle_type")
        liters = col2.number_input("Liters to Withdraw", min_value=0.0, key="withdraw_liters")
        purpose = st.text_area("Purpose", key="withdraw_purpose")

        if st.button("Record Withdrawal"):
            # ✅ Validation: All fields must be filled & liters > 0
            if not all([
                office.strip(),
                issuer.strip(),
                plate.strip(),
                vehicle_type.strip(),
                purpose.strip()
            ]) or liters <= 0:
                st.error("⚠️ Please fill in all fields.")
            elif liters > remaining:
                st.error("❌ Cannot withdraw more liters than available.")
            else:
                db.add_withdrawal(proj_id, office, issuer, plate, vehicle_type, liters, purpose)
                st.success("✅ Withdrawal recorded.")

                # ✅ Clear all inputs safely
                for key in [
                    "withdraw_project", "withdraw_office", "withdraw_issuer",
                    "withdraw_plate", "withdraw_vehicle_type",
                    "withdraw_liters", "withdraw_purpose"
                ]:
                    if key in st.session_state:
                        del st.session_state[key]

                st.rerun()

    else:
        st.warning("⚠️ No active projects available.")

    # ================================
    # 📜 All Withdrawals (Expander)
    # ================================
    with st.expander("📜 View All Withdrawals"):
        with st.expander("🔎 Search Bar", expanded=False):
            f1, f2 = st.columns(2)
            keyword_w = f1.text_input(
                "Search keyword (Project/Office/Issuer/Plate/Vehicle/Purpose)",
                key="kw_withdrawals"
            )
            f3, f4 = st.columns(2)
            start_date_w = f3.date_input("From date", value=None, key="start_date_w")
            start_time_w = f3.time_input("From time", value=time(0, 0), key="start_time_w")
            end_date_w = f4.date_input("To date", value=None, key="end_date_w")
            end_time_w = f4.time_input("To time", value=time(23, 59), key="end_time_w")
            start_ts_w = combine_date_time(start_date_w, start_time_w, end_of_day=False)
            end_ts_w = combine_date_time(end_date_w, end_time_w, end_of_day=True)

        withdrawals = db.get_withdrawals_filtered(
            keyword=keyword_w.strip() or None,
            start=start_ts_w,
            end=end_ts_w
        )

        df = pd.DataFrame(
            withdrawals,
            columns=[
                "ID", "Project", "Office", "Reciever",
                "Plate", "Vehicle Type", "Liters", "Purpose", "Timestamp"
            ]
        )
        df = format_timestamp_column(df)

        st.dataframe(df, width="stretch", height=400)


# ====================================
# REPORTS
# ====================================
elif choice== "📑 Reports":
    st.markdown('<div class="main-title">📑 R E P O R T S</div>', unsafe_allow_html=True)

    # ---- Filters (keyword + date/time) ----
    with st.expander("🔎 Search Bar (Reports)", expanded=False):
        r1, r2 = st.columns(2)
        keyword_r = r1.text_input("Search keyword (Project/Office/Issuer/Plate/Vehicle/Purpose)", key="kw_reports")
        r3, r4 = st.columns(2)
        start_date_r = r3.date_input("From date", value=None, key="start_date_r")
        start_time_r = r3.time_input("From time", value=time(0, 0), key="start_time_r")
        end_date_r = r4.date_input("To date", value=None, key="end_date_r")
        end_time_r = r4.time_input("To time", value=time(23, 59), key="end_time_r")
        start_ts_r = combine_date_time(start_date_r, start_time_r, end_of_day=False)
        end_ts_r = combine_date_time(end_date_r, end_time_r, end_of_day=True)

    # Data with filters
    withdrawals = db.get_withdrawals_filtered(
        keyword=keyword_r.strip() or None,
        start=start_ts_r,
        end=end_ts_r
    )
    df = pd.DataFrame(
        withdrawals,
        columns=["ID", "Project", "Office", "Reciever", "Plate", "Vehicle Type", "Liters", "Purpose", "Timestamp"]
    )
    df = format_timestamp_column(df)
    st.dataframe(df, width="stretch", height=700)

    col1, col2 = st.columns(2)
    selected = col1.multiselect("Select withdrawals to export", df["ID"].tolist())
    export_type = col2.radio("Export Format", ["PDF", "CSV"], horizontal=True)

    if st.button("💾 Export Selected"):
        selected_df = df[df["ID"].isin(selected)]
        if selected_df.empty:
            st.warning("⚠️ Please select at least one record to export.")
        else:
            if export_type == "CSV":
                csv_data = selected_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="📥 Download CSV",
                    data=csv_data,
                    file_name="report.csv",
                    mime="text/csv",
                )
            else:
                pdf = FPDF()
                pdf.set_auto_page_break(auto=True, margin=15)
                pdf.add_page()
                pdf.set_font("Arial", "B", 14)
                pdf.cell(0, 10, "MEO FUEL WITHDRAWAL REPORT", ln=True, align="C")
                pdf.ln(10)

                pdf.set_font("Arial", size=12)
                for _, row in selected_df.iterrows():
                    for col in df.columns:
                        pdf.multi_cell(0, 10, f"{col}: {row[col]}")
                    pdf.ln()
                pdf.cell(0, 10, "Authorized Signature: ____________________", ln=True)
                pdf.ln(5)

                pdf_output = pdf.output(dest="S").encode("latin-1")
                st.download_button(
                    label="📥 Download withdrawal Report PDF",
                    data=pdf_output,
                    file_name="Withdrawal Report MEO.pdf",
                    mime="application/pdf",
                )

# ====================================
# ADMIN
# ====================================
elif choice== "⚙️ Admin":
    st.markdown('<div class="main-title">⚙️CHANGE USERNAME AND PASSWORD⚙️</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    new_user = col1.text_input("New Username")
    new_pass = col2.text_input("New Password", type="password")

    if st.button("Update Admin Credentials"):
        if new_user.strip() and new_pass.strip():
            db.update_admin_credentials(new_user, new_pass)
            st.success("✅ Admin credentials updated. Please log in again.")
            st.session_state.logged_in = False
            st.rerun()
        else:
            st.error("⚠️ Username and password cannot be empty.")

# ====================================
# LOGOUT
# ====================================
elif choice== "🔒 LOG OUT":
    st.session_state.logged_in = False
    st.rerun()
