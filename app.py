import streamlit as st
import sqlite3
from security import hash_data, mask_contact, encrypt_data, decrypt_data
from datetime import datetime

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

# ---------- ANONYMIZE DATA ----------
def anonymize_data():
  db = get_db()
  c = db.cursor()
  c.execute("SELECT patient_id, name, contact FROM patients")
  rows = c.fetchall()

  for row in rows:
    pid, name, contact = row
    anon_name = hash_data(name)
    anon_contact = mask_contact(contact)
    c.execute("UPDATE patients SET anonymized_name=?, anonymized_contact=? WHERE patient_id=?",
    (anon_name, anon_contact, pid))

  db.commit()


  # ---------- MAIN APP ----------
st.set_page_config(page_title="SS Hospital ", layout="wide")
st.title("🏥 GDPR-CIA Hospital Management System")

menu = ["Login", "Dashboard", "Export Logs"]
choice = st.sidebar.selectbox("Menu", menu)

if choice == "Login":
  st.subheader("User Login")
  username = st.text_input("Username")
  password = st.text_input("Password", type="password")

  if st.button("Login"):
    user = login(username, password)
    if user:
      st.session_state["user"] = user
      st.success("Login successful")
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
    st.subheader("View All Patients (Raw + Anonymized)")
    data = load_patients(raw=True)
    st.table(data)

    if st.button("Anonymize Data"):
      try:
        anonymize_data()
        log_action(user_id, role, "ANONYMIZED", "Admin anonymized patient data")
        st.success("Data anonymized successfully")
      except Exception as e:
        st.error(f"An error occurred: {e}")

    st.subheader("Audit Logs")
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 200")
    logs = c.fetchall()
    st.table(logs)

  # ---------- DOCTOR ROLE ----------
  elif role == "doctor":
    st.subheader("Anonymized Patient Data")
    db = get_db()
    c = db.cursor()
    c.execute("SELECT patient_id, anonymized_name, anonymized_contact, diagnosis, date_added FROM patients")
    st.table(c.fetchall())
    log_action(user_id, role, "VIEW", "Doctor viewed anonymized data")

  # ---------- RECEPTIONIST ROLE ----------
  elif role == "receptionist":
    st.subheader("Add New Patient Record")
    name = st.text_input("Name")
    contact = st.text_input("Contact")
    diagnosis = st.text_area("Diagnosis")  

    if st.button("Add Record"):
      try:
        db = get_db()
        c = db.cursor()
        c.execute("INSERT INTO patients(name, contact, diagnosis, date_added) VALUES (?,?,?,?)",
        (name, contact, diagnosis, datetime.now()))
        db.commit()
        log_action(user_id, role, "ADD", f"Added new patient {name}")
        st.success("Record added successfully")
      except Exception as e:
        st.error(f"Failed to add record: {e}")

elif choice == "Export Logs":
  if "user" not in st.session_state:
    st.warning("Please login first.")
    st.stop()
  user_id, username, password, role = st.session_state["user"]
  if role != "admin":
    st.error("Only admin can export logs")
    st.stop()
    
  db = get_db()
  c = db.cursor()
  c.execute("SELECT * FROM logs")
  logs = c.fetchall()
  import pandas as pd
  df = pd.DataFrame(logs, columns=["log_id","user_id","role","action","timestamp","details"])
  csv = df.to_csv(index=False).encode('utf-8')
  st.download_button("Download Logs (CSV)", csv, "logs.csv", "text/csv")