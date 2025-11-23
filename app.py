

import streamlit as st
import sqlite3
import pandas as pd
from security import hash_data, mask_contact, encrypt_data, decrypt_data
from datetime import datetime, timedelta
import time

DB_PATH = "hospital.db"

# ---------- DATABASE CONNECTION ----------
def get_db():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

# ---------- LOGIN FUNCTION ----------
def login(username, password):
    db = get_db()
    c = db.cursor()
    c.execute("SELECT user_id, username, password, role FROM users WHERE username=? AND password=?", (username, password))
    result = c.fetchone()
    return result

# ---------- LOGGING ----------
def log_action(user_id, role, action, details):
    db = get_db()
    c = db.cursor()
    c.execute("INSERT INTO logs(user_id, role, action, timestamp, details) VALUES (?,?,?,?,?)",
              (user_id, role, action, datetime.now(), details))
    db.commit()

# ---------- LOAD PATIENT DATA ----------
def load_patients(raw=False):
    db = get_db()
    c = db.cursor()
    if raw:
        c.execute("SELECT * FROM patients")
    else:
        c.execute("SELECT patient_id, anonymized_name, anonymized_contact, diagnosis, date_added FROM patients")
    return c.fetchall()

# ---------- ANONYMIZE DATA (FIXED TO UPDATE ORIGINAL TABLE) ----------
def anonymize_data():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT patient_id, name, contact FROM patients WHERE anonymized_name IS NULL OR anonymized_contact IS NULL")
    rows = c.fetchall()

    for row in rows:
        pid, name, contact = row
        anon_name = hash_data(name)
        anon_contact = mask_contact(contact)
        c.execute("UPDATE patients SET anonymized_name=?, anonymized_contact=? WHERE patient_id=?",
                  (anon_name, anon_contact, pid))

    db.commit()

# ---------- GDPR DATA RETENTION ----------
def apply_data_retention():
    """Remove records older than retention period (30 days for demo)"""
    db = get_db()
    c = db.cursor()
    retention_days = 30
    cutoff_date = (datetime.now() - timedelta(days=retention_days)).strftime('%Y-%m-%d %H:%M:%S')
    
    c.execute("DELETE FROM patients WHERE date_added < ?", (cutoff_date,))
    deleted_count = c.rowcount
    db.commit()
    return deleted_count

# ---------- GET ACTIVITY STATS FOR GRAPHS ----------
def get_activity_stats(days=7):
    db = get_db()
    c = db.cursor()
    cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
    
    # Actions per day
    c.execute("""
        SELECT DATE(timestamp) as date, action, COUNT(*) as count 
        FROM logs 
        WHERE timestamp > ? 
        GROUP BY DATE(timestamp), action
        ORDER BY date
    """, (cutoff_date,))
    
    daily_actions = c.fetchall()
    
    # Role-based actions
    c.execute("""
        SELECT role, action, COUNT(*) as count 
        FROM logs 
        WHERE timestamp > ? 
        GROUP BY role, action
    """, (cutoff_date,))
    
    role_actions = c.fetchall()
    
    return daily_actions, role_actions

# ---------- SYSTEM UPTIME ----------
def get_system_uptime():
    if 'start_time' not in st.session_state:
        st.session_state.start_time = datetime.now()
    uptime = datetime.now() - st.session_state.start_time
    return str(uptime).split('.')[0]  # Remove microseconds

# ---------- MAIN APP ----------
st.set_page_config(page_title="SS Hospital", layout="wide", page_icon="🏥")

# GDPR Consent Banner
if 'consent_given' not in st.session_state:
    st.session_state.consent_given = False

if not st.session_state.consent_given:
    st.markdown("""
    <div style="background-color: #f0f2f6; padding: 20px; border-radius: 10px; border-left: 5px solid #ff4b4b;">
        <h3>🏥 GDPR Compliance Notice</h3>
        <p>This system processes personal data in compliance with GDPR regulations. By using this system, you acknowledge that:</p>
        <ul>
            <li>Personal data is processed lawfully and transparently</li>
            <li>Data minimization principles are applied</li>
            <li>Appropriate security measures are in place</li>
            <li>Your activities are logged for audit purposes</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ I Understand and Consent", use_container_width=True):
            st.session_state.consent_given = True
            st.rerun()
    with col2:
        if st.button("❌ Decline", use_container_width=True):
            st.error("You must consent to GDPR terms to use this system.")
            st.stop()

st.title("🏥 GDPR-CIA Hospital Management System")
st.markdown("---")

menu = ["Login", "Dashboard", "Export Logs", "System Analytics"]
choice = st.sidebar.selectbox("Menu", menu)

# Display system info in footer
st.sidebar.markdown("---")
st.sidebar.markdown(f"**System Uptime:** {get_system_uptime()}")
st.sidebar.markdown(f"**Last Sync:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if choice == "Login":
    st.subheader("User Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login", use_container_width=True):
        user = login(username, password)
        if user:
            st.session_state["user"] = user
            log_action(user[0], user[3], "LOGIN", f"User {username} logged in")
            st.success("Login successful")
            time.sleep(1)
            st.rerun()
        else:
            st.error("Invalid credentials")

elif choice == "Dashboard":
    if "user" not in st.session_state:
        st.warning("Please login first.")
        st.stop()

    user_id, username, password, role = st.session_state["user"]
    st.sidebar.write(f"Logged in as: **{role.upper()}**")

    st.header("Dashboard")

    # ---------- ADMIN ROLE ----------
    if role == "admin":
        col1, col2 = st.columns([3, 1])
        
        with col2:
            st.subheader("Admin Actions")
            if st.button("🔄 Anonymize Data", use_container_width=True):
                try:
                    anonymize_data()
                    log_action(user_id, role, "ANONYMIZED", "Admin anonymized patient data")
                    st.success("Data anonymized successfully")
                    time.sleep(1)
                    st.rerun()
                except Exception as e:
                    st.error(f"An error occurred: {e}")

            if st.button("🗑️ Apply Data Retention", use_container_width=True):
                try:
                    deleted_count = apply_data_retention()
                    log_action(user_id, role, "RETENTION", f"Applied data retention - deleted {deleted_count} records")
                    st.success(f"Data retention applied. Deleted {deleted_count} old records.")
                    time.sleep(1)
                    st.rerun()
                except Exception as e:
                    st.error(f"An error occurred: {e}")

        with col1:
            st.subheader("Patient Records (Raw + Anonymized)")
            data = load_patients(raw=True)
            if data:
                df = pd.DataFrame(data, columns=["ID", "Name", "Contact", "Diagnosis", "Anon Name", "Anon Contact", "Date Added"])
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No patient records found.")

        st.subheader("Audit Logs")
        db = get_db()
        c = db.cursor()
        c.execute("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 100")
        logs = c.fetchall()
        if logs:
            log_df = pd.DataFrame(logs, columns=["Log ID", "User ID", "Role", "Action", "Timestamp", "Details"])
            st.dataframe(log_df, use_container_width=True)
        else:
            st.info("No logs available.")

    # ---------- DOCTOR ROLE ----------
    elif role == "doctor":
        st.subheader("Anonymized Patient Data")
        db = get_db()
        c = db.cursor()
        c.execute("SELECT patient_id, anonymized_name, anonymized_contact, diagnosis, date_added FROM patients")
        data = c.fetchall()
        if data:
            df = pd.DataFrame(data, columns=["ID", "Anonymized Name", "Anonymized Contact", "Diagnosis", "Date Added"])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No patient records available.")
        log_action(user_id, role, "VIEW", "Doctor viewed anonymized data")

    # ---------- RECEPTIONIST ROLE ----------
    elif role == "receptionist":
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("Add New Patient Record")
            with st.form("patient_form"):
                name = st.text_input("Name")
                contact = st.text_input("Contact")
                diagnosis = st.text_area("Diagnosis")
                
                if st.form_submit_button("Add Record", use_container_width=True):
                    if name and contact and diagnosis:
                        try:
                            db = get_db()
                            c = db.cursor()
                            # Auto-anonymize for receptionist
                            anon_name = hash_data(name)
                            anon_contact = mask_contact(contact)
                            
                            c.execute("INSERT INTO patients(name, contact, diagnosis, anonymized_name, anonymized_contact, date_added) VALUES (?,?,?,?,?,?)",
                                    (name, contact, diagnosis, anon_name, anon_contact, datetime.now()))
                            db.commit()
                            log_action(user_id, role, "ADD", f"Added new patient {name}")
                            st.success("Record added and anonymized successfully")
                            time.sleep(1)
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to add record: {e}")
                    else:
                        st.error("Please fill all fields")

        with col2:
            st.subheader("Recent Patient Records (Anonymized)")
            db = get_db()
            c = db.cursor()
            c.execute("SELECT patient_id, anonymized_name, anonymized_contact, diagnosis, date_added FROM patients ORDER BY date_added DESC LIMIT 10")
            data = c.fetchall()
            if data:
                df = pd.DataFrame(data, columns=["ID", "Anonymized Name", "Anonymized Contact", "Diagnosis", "Date Added"])
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No patient records available.")

elif choice == "Export Logs":
    if "user" not in st.session_state:
        st.warning("Please login first.")
        st.stop()
        
    user_id, username, password, role = st.session_state["user"]
    if role != "admin":
        st.error("Only admin can export logs")
        st.stop()
    
    st.subheader("Export Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Export Logs")
        db = get_db()
        c = db.cursor()
        c.execute("SELECT * FROM logs")
        logs = c.fetchall()
        df_logs = pd.DataFrame(logs, columns=["log_id","user_id","role","action","timestamp","details"])
        csv_logs = df_logs.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download Logs (CSV)", csv_logs, "audit_logs.csv", "text/csv", use_container_width=True)

    with col2:
        st.markdown("### Export Patient Data")
        data = load_patients(raw=True)
        df_patients = pd.DataFrame(data, columns=["ID", "Name", "Contact", "Diagnosis", "Anon Name", "Anon Contact", "Date Added"])
        csv_patients = df_patients.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download Patient Data (CSV)", csv_patients, "patient_data.csv", "text/csv", use_container_width=True)

elif choice == "System Analytics":
    if "user" not in st.session_state:
        st.warning("Please login first.")
        st.stop()
        
    user_id, username, password, role = st.session_state["user"]
    if role != "admin":
        st.error("Only admin can access analytics")
        st.stop()
    
    st.header("📊 System Analytics")
    
    # Get activity data
    daily_actions, role_actions = get_activity_stats(7)
    
    if daily_actions:
        # Convert to DataFrames for visualization
        daily_df = pd.DataFrame(daily_actions, columns=['Date', 'Action', 'Count'])
        role_df = pd.DataFrame(role_actions, columns=['Role', 'Action', 'Count'])
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Activity Timeline (Last 7 Days)")
            pivot_df = daily_df.pivot_table(index='Date', columns='Action', values='Count', fill_value=0)
            st.line_chart(pivot_df)
        
        with col2:
            st.subheader("Actions by Role")
            role_pivot = role_df.pivot_table(index='Role', columns='Action', values='Count', fill_value=0)
            st.bar_chart(role_pivot)
        
        st.subheader("Detailed Activity Data")
        st.dataframe(daily_df, use_container_width=True)
    else:
        st.info("No activity data available for the selected period.")

# Footer with system info
st.markdown("---")
footer_col1, footer_col2, footer_col3 = st.columns(3)
with footer_col1:
    st.markdown(f"**System Uptime:** {get_system_uptime()}")
with footer_col2:
    st.markdown(f"**Last Sync:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
with footer_col3:
    st.markdown("**Status:** ✅ Operational")