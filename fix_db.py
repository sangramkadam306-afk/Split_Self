# create_database.py
import sqlite3
import os
from werkzeug.security import generate_password_hash

print("🔧 Creating SelfSplit database...")

# Remove existing database if it exists
if os.path.exists('selfsplit.db'):
    os.remove('selfsplit.db')
    print("🗑️ Removed old database")

# Create new database
conn = sqlite3.connect('selfsplit.db')
c = conn.cursor()

print("📊 Creating tables...")

# Users table
c.execute('''
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')

# Tasks table
c.execute('''
    CREATE TABLE tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task_text TEXT NOT NULL,
        category TEXT,
        emoji TEXT,
        energy_level TEXT,
        priority INTEGER DEFAULT 1,
        estimated_mins INTEGER DEFAULT 30,
        deadline TIMESTAMP,
        completed BOOLEAN DEFAULT FALSE,
        time_spent INTEGER DEFAULT 0,
        created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
''')

# User states table
c.execute('''
    CREATE TABLE user_states (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        energy_level INTEGER DEFAULT 5,
        available_time INTEGER DEFAULT 60,
        notes TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
''')

# Active timers table
c.execute('''
    CREATE TABLE active_timers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task_id INTEGER NOT NULL,
        start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (task_id) REFERENCES tasks (id)
    )
''')

print("✅ Tables created successfully!")

# Create demo user
print("👤 Creating demo user...")
password_hash = generate_password_hash('demo123')
c.execute(
    'INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
    ('demo', 'demo@selfsplit.com', password_hash)
)

# Create user state for demo user
c.execute(
    'INSERT INTO user_states (user_id, energy_level, available_time, notes) VALUES (?, ?, ?, ?)',
    (1, 5, 60, 'Welcome to SelfSplit!')
)

conn.commit()
conn.close()

print("🎉 Database created successfully!")
print("📁 Database file: selfsplit.db")
print("👤 Demo login: username='demo', password='demo123'")
print("🚀 You can now run: python app.py")