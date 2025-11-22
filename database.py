import sqlite3

DB_PATH = "hospital.db"

def setup_db():
  db = sqlite3.connect(DB_PATH)
  c = db.cursor()
  # USERS
  c.execute("""
  CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    role TEXT
  )
  """)

  # Insert default users (only if not exists)
  try:
    c.execute("INSERT INTO users(username, password, role) VALUES ('admin','admin123','admin')")
    c.execute("INSERT INTO users(username, password, role) VALUES ('Shaheer','doc123','doctor')")
    c.execute("INSERT INTO users(username, password, role) VALUES ('Sameer','rec123','receptionist')")
  except Exception:
    pass
  
  # PATIENTS
  c.execute("""
  CREATE TABLE IF NOT EXISTS patients(
    patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    contact TEXT,
    diagnosis TEXT,
    anonymized_name TEXT,
    anonymized_contact TEXT,
    date_added TEXT
  )
  """)
  
  # LOGS
  c.execute("""
  CREATE TABLE IF NOT EXISTS logs(
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    role TEXT,
    action TEXT,
    timestamp TEXT,
    details TEXT
  )
  """)
  db.commit()
  db.close()

if __name__ == '__main__':
  setup_db()
  print("Database setup complete")