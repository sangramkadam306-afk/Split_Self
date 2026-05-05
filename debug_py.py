import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

def check_all_users():
    print("🔍 Checking ALL users in database...")
    print("=" * 60)
    
    conn = sqlite3.connect('selfsplit.db')
    conn.row_factory = sqlite3.Row
    
    # Check all users
    users = conn.execute('SELECT * FROM users').fetchall()
    
    print(f"📊 Found {len(users)} users:")
    print("-" * 40)
    
    for user in users:
        print(f"ID: {user['id']}")
        print(f"Username: '{user['username']}'")
        print(f"Email: '{user['email']}'")
        print(f"Password Hash: {user['password_hash'][:50]}...")
        
        # Test multiple passwords
        test_passwords = ['demo123', '123456', 'password', 'test', 'admin']
        
        for pwd in test_passwords:
            is_valid = check_password_hash(user['password_hash'], pwd)
            if is_valid:
                print(f"🎯 WORKING PASSWORD FOUND: '{pwd}'")
                break
        else:
            print(f"❌ NO WORKING PASSWORD FOUND for user '{user['username']}'")
        
        print("-" * 30)
    
    conn.close()

def test_login_process():
    print("\n🔐 Testing Login Process...")
    print("=" * 50)
    
    conn = sqlite3.connect('selfsplit.db')
    conn.row_factory = sqlite3.Row
    
    # Test demo user login
    username = 'demo'
    password = 'demo123'
    
    print(f"Testing login for: '{username}' with password: '{password}'")
    
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    
    if user:
        print(f"✅ User found: {user['username']}")
        print(f"🔐 Hash type: {user['password_hash'].split('$')[0] if '$' in user['password_hash'] else 'Unknown'}")
        
        is_valid = check_password_hash(user['password_hash'], password)
        print(f"🎯 Password verification: {is_valid}")
        
        if is_valid:
            print("🎉 LOGIN SHOULD WORK!")
        else:
            print("❌ LOGIN SHOULD FAIL!")
            
            # Debug hash generation
            test_hash = generate_password_hash(password)
            print(f"🔧 Test hash generation: {check_password_hash(test_hash, password)}")
            print(f"🔧 New hash: {test_hash}")
    else:
        print(f"❌ User '{username}' not found!")
    
    conn.close()

def check_database_tables():
    print("\n📊 Checking Database Tables...")
    print("=" * 50)
    
    conn = sqlite3.connect('selfsplit.db')
    conn.row_factory = sqlite3.Row
    
    # Get all tables
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    
    print("📋 Database Tables:")
    for table in tables:
        table_name = table['name']
        print(f"\n{table_name}:")
        
        # Get table info
        table_info = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
        for info in table_info:
            print(f"  - {info['name']} ({info['type']})")
        
        # Get row count
        count = conn.execute(f"SELECT COUNT(*) as count FROM {table_name}").fetchone()['count']
        print(f"  Rows: {count}")
    
    conn.close()

def reset_demo_user():
    print("\n🔄 Resetting Demo User...")
    print("=" * 50)
    
    conn = sqlite3.connect('selfsplit.db')
    
    try:
        # Delete existing demo user
        conn.execute("DELETE FROM users WHERE username = 'demo'")
        
        # Create new demo user
        password_hash = generate_password_hash('demo123')
        conn.execute(
            'INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
            ('demo', 'demo@selfsplit.com', password_hash)
        )
        
        # Get the new user ID
        user = conn.execute("SELECT id FROM users WHERE username = 'demo'").fetchone()
        
        if user:
            # Reset user states
            conn.execute("DELETE FROM user_states WHERE user_id = ?", (user[0],))
            conn.execute(
                'INSERT INTO user_states (user_id, energy_level, available_time, notes) VALUES (?, ?, ?, ?)',
                (user[0], 5, 60, 'Welcome to SelfSplit!')
            )
            
            # Reset tasks
            conn.execute("DELETE FROM tasks WHERE user_id = ?", (user[0],))
            
        conn.commit()
        print("✅ Demo user reset successfully!")
        print("👤 Username: demo")
        print("🔑 Password: demo123")
        
    except Exception as e:
        print(f"❌ Error resetting demo user: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    print("🚀 SelfSplit Debug Tool")
    print("=" * 60)
    
    check_all_users()
    test_login_process()
    check_database_tables()
    
    print("\n🛠️ Available Commands:")
    print("1. check_all_users() - Check all users and passwords")
    print("2. test_login_process() - Test login with demo user")
    print("3. check_database_tables() - Check database structure")
    print("4. reset_demo_user() - Reset demo user to default")
    
    # Uncomment to reset demo user
    # reset_demo_user()