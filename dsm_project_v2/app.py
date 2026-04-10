from flask import Flask, render_template, request, redirect, url_for, session, send_file
import sqlite3, io
import matplotlib.pyplot as plt
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "SECRET_KEY_123"  # change sa pou production

DB = "v25.db"

# ================= DB =================
def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init():
    conn = db()

    # USERS
    conn.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    """)

    # PATIENTS
    conn.execute("""
    CREATE TABLE IF NOT EXISTS patients(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        dob TEXT,
        phone TEXT
    )
    """)

    # EVAL
    conn.execute("""
    CREATE TABLE IF NOT EXISTS evaluations(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        disorder TEXT,
        score INTEGER
    )
    """)

    # DEFAULT ADMIN
    user = conn.execute("SELECT * FROM users WHERE username='admin'").fetchone()
    if not user:
        conn.execute("INSERT INTO users(username,password,role) VALUES (?,?,?)",
                     ("admin", generate_password_hash("admin123"), "admin"))

    conn.commit()
    conn.close()

init()

# ================= SECURITY =================
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

# ================= LOGIN =================
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        conn = db()
        user = conn.execute("SELECT * FROM users WHERE username=?",
                            (request.form["username"],)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], request.form["password"]):
            session["user"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ================= DSM =================
DISORDERS = {
    "Borderline": ["Emosyon chanje","Pè abandon","Impulsif","Relasyon instab","Vid emosyonèl","Kòlè","Idantite konfizyon","Self image"],
    "Narcissistic": ["Ego","Empati","Admirasyon","Kontwòl","Superiorite","Itilizasyon","Kritik","Grandiosity"]
}

# ================= ANALYZE =================
def analyze(pid):
    conn = db()
    rows = conn.execute("SELECT * FROM evaluations WHERE patient_id=?", (pid,)).fetchall()
    conn.close()

    data = {}
    for r in rows:
        data[r["disorder"]] = data.get(r["disorder"], 0) + r["score"]

    result = {}
    for k,v in data.items():
        avg = v/8
        result[k] = {"score": round(avg,2)}
    return result

# ================= ROUTES =================
@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    conn = db()
    patients = conn.execute("SELECT * FROM patients").fetchall()
    conn.close()
    return render_template("dashboard.html", patients=patients)

@app.route("/add", methods=["POST"])
@login_required
def add():
    conn = db()
    conn.execute("INSERT INTO patients(name,dob,phone) VALUES (?,?,?)",
                 (request.form["name"], request.form["dob"], request.form["phone"]))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))

@app.route("/patient/<int:pid>")
@login_required
def patient(pid):
    conn = db()
    patient = conn.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()
    conn.close()

    ai = analyze(pid)

    return render_template("patient.html", patient=patient, disorders=DISORDERS, ai=ai)

# ================= RUN =================
if __name__ == "__main__":
   import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)