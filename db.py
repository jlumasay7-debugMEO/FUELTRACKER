# db.py
import sqlite3

DB_NAME = "fuel.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Projects table
    c.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            liters REAL DEFAULT 0,
            active INTEGER DEFAULT 1
        )
    """)

    # Withdrawals table
    c.execute("""
        CREATE TABLE IF NOT EXISTS withdrawals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            office TEXT,
            issuer TEXT,
            plate_number TEXT,
            vehicle_type TEXT,
            liters REAL,
            purpose TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES projects(id)
        )
    """)

    # Admin table
    c.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # Insert default admin credentials if none exist
    c.execute("SELECT COUNT(*) FROM admin")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO admin (id, username, password) VALUES (1, 'admin', 'admin')")

    conn.commit()
    conn.close()

# -----------------------------
# Admin functions
# -----------------------------
def get_admin_credentials():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT username, password FROM admin WHERE id = 1")
    row = c.fetchone()
    conn.close()
    return row if row else ("admin", "admin")

def update_admin_credentials(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE admin SET username = ?, password = ? WHERE id = 1", (username, password))
    conn.commit()
    conn.close()
def update_admin_password(new_password):
    conn = sqlite3.connect("fuel_tracker.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE admin SET password=? WHERE username=?", (new_password, "admin"))
    conn.commit()
    conn.close()
def update_admin_password(new_password):
    conn = sqlite3.connect("fuel_tracker.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE admin SET password=? WHERE username=?", (new_password, "admin"))
    conn.commit()
    conn.close()

# -----------------------------
# Project functions
# -----------------------------
def add_project(name, liters):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO projects (name, liters, starting_liters, active)
        VALUES (?, ?, ?, 1)
    """, (name, liters, liters))  # ✅ starting_liters = initial liters
    conn.commit()
    conn.close()

def get_withdrawals_by_project(project_id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        SELECT w.id, p.name, w.office, w.issuer, w.plate_number, w.vehicle_type, 
               w.liters, w.purpose, w.timestamp
        FROM withdrawals w
        LEFT JOIN projects p ON w.project_id = p.id
        WHERE w.project_id = ?
        ORDER BY w.timestamp DESC
    """, (project_id,))
    rows = c.fetchall()
    conn.close()
    return rows
# --- Get all withdrawals (optionally filtered) ---
def get_withdrawals():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        SELECT w.id, p.name, w.office, w.issuer, w.plate_number, w.vehicle_type,
               w.liters, w.purpose, w.timestamp
        FROM withdrawals w
        LEFT JOIN projects p ON w.project_id = p.id
        ORDER BY w.timestamp DESC
    """)
    rows = c.fetchall()
    conn.close()
    return rows


# --- Get all withdrawals for a specific project ---
def get_withdrawals_by_project(project_id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        SELECT w.id, p.name, w.office, w.issuer, w.plate_number, w.vehicle_type,
               w.liters, w.purpose, w.timestamp
        FROM withdrawals w
        LEFT JOIN projects p ON w.project_id = p.id
        WHERE w.project_id = ?
        ORDER BY w.timestamp DESC
    """, (project_id,))
    rows = c.fetchall()
    conn.close()
    return rows


# --- Get live remaining liters for a project ---
def get_project_remaining_liters(project_id: int) -> float:
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Get starting liters
    c.execute("SELECT starting_liters FROM projects WHERE id = ?", (project_id,))
    row = c.fetchone()
    starting_liters = row[0] if row and row[0] is not None else 0.0

    # Get total withdrawn liters
    c.execute("SELECT COALESCE(SUM(liters), 0) FROM withdrawals WHERE project_id = ?", (project_id,))
    total_used = c.fetchone()[0]

    conn.close()
    return starting_liters - total_used


def get_projects(only_active=False, only_inactive=False):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    query = "SELECT id, name, liters, starting_liters, active FROM projects"
    if only_active:
        query += " WHERE active=1"
    elif only_inactive:
        query += " WHERE active=0"
    c.execute(query)
    rows = c.fetchall()
    conn.close()
    return rows


def get_project_liters(project_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT liters FROM projects WHERE id = ?", (project_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0

def activate_project(project_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE projects SET active = 1 WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

def archive_project(project_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE projects SET active = 0 WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

def delete_project_permanently(project_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # delete linked withdrawals first to avoid orphan data
    c.execute("DELETE FROM withdrawals WHERE project_id = ?", (project_id,))
    c.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

def delete_all_data():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Delete all rows
    c.execute("DELETE FROM withdrawals")
    c.execute("DELETE FROM projects")

    # Reset AUTOINCREMENT counters
    c.execute("DELETE FROM sqlite_sequence WHERE name='withdrawals'")
    c.execute("DELETE FROM sqlite_sequence WHERE name='projects'")

    conn.commit()
    conn.close()


# -----------------------------
# Withdrawal functions
# -----------------------------
def add_withdrawal(project_id, office, issuer, plate_number, vehicle_type, liters, purpose):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO withdrawals (project_id, office, issuer, plate_number, vehicle_type, liters, purpose) 
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (project_id, office, issuer, plate_number, vehicle_type, liters, purpose))
    # Reduce liters from project
    c.execute("UPDATE projects SET liters = liters - ? WHERE id = ?", (liters, project_id))
    # Auto deactivate project if liters <= 0
    c.execute("UPDATE projects SET active = 0 WHERE id = ? AND liters <= 0", (project_id,))
    conn.commit()
    conn.close()

def get_withdrawals_filtered(keyword=None, start=None, end=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    query = """
        SELECT w.id, p.name, w.office, w.issuer, w.plate_number, w.vehicle_type, 
               w.liters, w.purpose, w.timestamp
        FROM withdrawals w
        LEFT JOIN projects p ON w.project_id = p.id
        WHERE 1=1
    """
    params = []

    # ✅ Multi-keyword search
    if keyword:
        keywords = keyword.split()
        for kw in keywords:
            query += """ AND (
                p.name LIKE ? OR w.office LIKE ? OR w.issuer LIKE ? 
                OR w.plate_number LIKE ? OR w.vehicle_type LIKE ? OR w.purpose LIKE ?
            )"""
            like_kw = f"%{kw}%"
            params.extend([like_kw]*6)

    # ✅ Date range filter
    if start:
        query += " AND w.timestamp >= ?"
        params.append(start)
    if end:
        query += " AND w.timestamp <= ?"
        params.append(end)

    query += " ORDER BY w.timestamp DESC"

    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows



