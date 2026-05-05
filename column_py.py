import sqlite3

# Connect to your existing database
conn = sqlite3.connect('reflections.db')
c = conn.cursor()

# Add the missing column 'bot_reply' (if it doesn't exist yet)
try:
    c.execute("ALTER TABLE reflections ADD COLUMN bot_reply TEXT;")
    print("Column 'bot_reply' added successfully!")
except sqlite3.OperationalError as e:
    print("Error:", e)

# Commit changes and close connection
conn.commit()
conn.close()
