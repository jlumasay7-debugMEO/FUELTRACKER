import sqlite3

DB_NAME = "fuel.db"   # 👈 change if your database file has a different name

conn = sqlite3.connect(DB_NAME)
c = conn.cursor()

# 1. Add the new column if it doesn't exist
try:
    c.execute("ALTER TABLE projects ADD COLUMN starting_liters REAL;")
    print("✅ Column 'starting_liters' added.")
except sqlite3.OperationalError:
    print("⚠️ Column 'starting_liters' already exists, skipping.")

# 2. Initialize starting_liters = liters for existing projects
c.execute("UPDATE projects SET starting_liters = liters WHERE starting_liters IS NULL;")
print("✅ Starting liters initialized.")

conn.commit()
conn.close()
print("🚀 Migration complete.")
