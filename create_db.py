import sqlite3

conn = sqlite3.connect("reflections.db")
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS reflections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_text TEXT,
    sentiment TEXT,
    polarity REAL,
    persona TEXT,
    bot_reply TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
''')

conn.commit()
conn.close()

print("Database created successfully!")
