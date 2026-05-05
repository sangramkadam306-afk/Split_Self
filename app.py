from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from datetime import datetime, timedelta
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'selfsplit-secret-key-2024'
app.config['DATABASE'] = 'selfsplit.db'

# Database initialization - MULTI-USER READY
def init_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    c = conn.cursor()
    
    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tasks table
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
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
            completed_date TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # User states table
    c.execute('''
        CREATE TABLE IF NOT EXISTS user_states (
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
        CREATE TABLE IF NOT EXISTS active_timers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            task_id INTEGER NOT NULL,
            start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (task_id) REFERENCES tasks (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized for MULTI-USER support")

def get_db_connection():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

# Helper functions
def get_user_id():
    return session.get('user_id')

def get_username():
    return session.get('username')

# ✅ FIXED: Time formatting function
def format_display_time(date_string):
    """Convert database timestamp to proper display format"""
    if not date_string:
        return 'Recently'
    
    try:
        # Parse the datetime from database
        if 'T' in date_string:
            # ISO format with T
            dt = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
        else:
            # SQLite format (2024-01-13 08:24:00)
            dt = datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')
        
        # Format to display (Jan 13, 1:54 PM)
        return dt.strftime('%b %d, %I:%M %p')
        
    except Exception as e:
        print(f"Time formatting error: {e}")
        return date_string[:16] if date_string else 'Recently'

# Template helper functions for dashboard
@app.context_processor
def utility_processor():
    def is_deadline_soon(deadline_str):
        if not deadline_str:
            return False
        try:
            deadline = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
            now = datetime.now()
            time_diff = deadline - now
            return time_diff.total_seconds() <= 24 * 3600
        except:
            return False
    
    def is_deadline_passed(deadline_str):
        if not deadline_str:
            return False
        try:
            deadline = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
            now = datetime.now()
            return deadline < now
        except:
            return False
    
    return dict(is_deadline_soon=is_deadline_soon, is_deadline_passed=is_deadline_passed)

def parse_deadline(task_text):
    if not task_text:
        return None
    task_lower = task_text.lower()
    now = datetime.now()
    
    if 'today' in task_lower:
        return now.replace(hour=23, minute=59, second=59)
    elif 'tomorrow' in task_lower:
        return (now + timedelta(days=1)).replace(hour=23, minute=59, second=59)
    elif 'eod' in task_lower:
        return now.replace(hour=17, minute=0, second=0)
    elif 'next week' in task_lower:
        return now + timedelta(days=7)
    elif 'friday' in task_lower:
        days_ahead = 4 - now.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return (now + timedelta(days=days_ahead)).replace(hour=17, minute=0, second=0)
    return None

def categorize_task(task_text):
    if not task_text:
        return 'General', '📌'
    task_lower = task_text.lower()
    
    if any(word in task_lower for word in ['email', 'call', 'message', 'meeting']):
        return 'Communication', '📞'
    elif any(word in task_lower for word in ['report', 'document', 'write', 'draft']):
        return 'Writing', '📝'
    elif any(word in task_lower for word in ['code', 'program', 'develop', 'debug']):
        return 'Development', '💻'
    elif any(word in task_lower for word in ['study', 'learn', 'read', 'research']):
        return 'Learning', '📚'
    elif any(word in task_lower for word in ['exercise', 'walk', 'run', 'workout']):
        return 'Fitness', '💪'
    elif any(word in task_lower for word in ['clean', 'organize', 'tidy']):
        return 'Organization', '🧹'
    elif any(word in task_lower for word in ['buy', 'purchase', 'shop', 'order']):
        return 'Shopping', '🛒'
    else:
        return 'General', '📌'

def estimate_energy_level(task_text):
    if not task_text:
        return 'medium'
    task_lower = task_text.lower()
    
    high_energy_words = ['complex', 'difficult', 'challenging', 'important', 'critical']
    low_energy_words = ['quick', 'simple', 'easy', 'small', 'minor']
    
    if any(word in task_lower for word in high_energy_words):
        return 'high'
    elif any(word in task_lower for word in low_energy_words):
        return 'low'
    else:
        return 'medium'

def estimate_time(task_text):
    if not task_text:
        return 30
    task_lower = task_text.lower()
    
    if any(word in task_lower for word in ['quick', 'simple', 'small']):
        return 15
    elif any(word in task_lower for word in ['email', 'call', 'message']):
        return 30
    elif any(word in task_lower for word in ['review', 'check', 'read']):
        return 45
    else:
        return 60

def generate_task_suggestions(energy_level):
    suggestions = {
        'high': ["Work on complex project tasks", "Tackle challenging problems", "Do creative brainstorming"],
        'medium': ["Respond to emails and messages", "Review and organize documents", "Plan upcoming schedule"],
        'low': ["Quick administrative tasks", "File organization", "Light reading"]
    }
    return suggestions.get(energy_level, [])

def get_recommendations(user_id, energy_level):
    conn = get_db_connection()
    
    if energy_level >= 7:
        energy_filter = 'high'
    elif energy_level >= 4:
        energy_filter = 'medium'
    else:
        energy_filter = 'low'
    
    try:
        recommended_tasks = conn.execute('''
            SELECT * FROM tasks 
            WHERE user_id = ? AND completed = FALSE AND energy_level = ?
            ORDER BY priority DESC, created_date ASC
            LIMIT 3
        ''', (user_id, energy_filter)).fetchall()
        
        processed_recommendations = []
        for task in recommended_tasks:
            category, emoji = categorize_task(task['task_text'])
            processed_recommendations.append({
                'id': task['id'],
                'task_text': task['task_text'],
                'category': category,
                'emoji': emoji,
                'energy_level': task['energy_level'],
                'estimated_mins': task['estimated_mins'],
                'deadline': task['deadline']
            })
        
        conn.close()
        return processed_recommendations
    except Exception as e:
        conn.close()
        return []

# ==================== ROUTES ====================

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    current_time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return render_template('index.html', current_time=current_time_str)

@app.route('/register', methods=['GET', 'POST'])
def register():
    """MULTI-USER REGISTRATION - COMPLETELY FIXED"""
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        
        print(f"🚀 NEW USER REGISTRATION: {username} | {email}")
        
        # Validation
        if len(username) < 3:
            flash('Username must be at least 3 characters long!', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'error')
            return render_template('register.html')
        
        conn = get_db_connection()
        
        try:
            # Check if user exists
            existing_user = conn.execute(
                'SELECT id FROM users WHERE username = ? OR email = ?', 
                (username, email)
            ).fetchone()
            
            if existing_user:
                flash('Username or email already exists!', 'error')
                conn.close()
                return render_template('register.html')
            
            # ✅ FIXED: Generate password hash
            password_hash = generate_password_hash(password)
            print(f"🔐 Password hash generated for {username}")
            
            # ✅ TEST: Verify the hash works immediately
            if not check_password_hash(password_hash, password):
                raise Exception("Password hash verification failed!")
            
            # Insert new user
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                (username, email, password_hash)
            )
            user_id = cursor.lastrowid
            
            # Create default user state for new user
            conn.execute(
                'INSERT INTO user_states (user_id, energy_level, available_time, notes) VALUES (?, ?, ?, ?)',
                (user_id, 5, 60, 'Welcome to SelfSplit! Start by adding your first task!')
            )
            conn.commit()
            
            print(f"✅ NEW USER CREATED: ID={user_id}, Username={username}")
            print(f"🎉 REGISTRATION SUCCESSFUL")
            
            # Auto-login after registration
            session['user_id'] = user_id
            session['username'] = username
            
            flash('Registration successful! Welcome to SelfSplit! 🎉', 'success')
            conn.close()
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            print(f"❌ Registration error: {str(e)}")
            flash(f'Registration failed: {str(e)}', 'error')
            return render_template('register.html')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """MULTI-USER LOGIN - COMPLETELY FIXED"""
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        
        print(f"🔐 LOGIN ATTEMPT: {username}")
        
        conn = get_db_connection()
        try:
            # Find user by username
            user = conn.execute(
                'SELECT * FROM users WHERE username = ?', (username,)
            ).fetchone()
            
            if user:
                print(f"✅ User found: {user['username']} (ID: {user['id']})")
                
                # ✅ FIXED: Password verification
                is_valid = check_password_hash(user['password_hash'], password)
                print(f"🎯 Password validation result: {is_valid}")
                
                if is_valid:
                    # Update last login
                    conn.execute(
                        'UPDATE users SET last_login = ? WHERE id = ?',
                        (datetime.now(), user['id'])
                    )
                    conn.commit()
                    
                    # Set session for this user
                    session['user_id'] = user['id']
                    session['username'] = user['username']
                    
                    flash(f'Welcome back, {user["username"]}!', 'success')
                    print(f"🎉 LOGIN SUCCESSFUL for: {username}")
                    conn.close()
                    return redirect(url_for('dashboard'))
                else:
                    print(f"❌ Password mismatch for user: {username}")
                    flash('Invalid username or password!', 'error')
            else:
                print(f"❌ User not found: {username}")
                flash('Invalid username or password!', 'error')
                
        except Exception as e:
            print(f"❌ Login error: {str(e)}")
            flash('Login failed. Please try again.', 'error')
        finally:
            conn.close()
    
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    """USER-SPECIFIC DASHBOARD - Shows only current user's data"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = get_user_id()
    conn = get_db_connection()
    
    try:
        # Get pending tasks for THIS USER ONLY
        pending_tasks = conn.execute('''
            SELECT * FROM tasks 
            WHERE user_id = ? AND completed = FALSE 
            ORDER BY priority DESC, created_date DESC
        ''', (user_id,)).fetchall()
        
        # Get user state for THIS USER ONLY
        user_state = conn.execute('''
            SELECT * FROM user_states 
            WHERE user_id = ? 
            ORDER BY timestamp DESC LIMIT 1
        ''', (user_id,)).fetchone()
        
        # Calculate statistics for THIS USER ONLY
        stats = {
            'total_tasks': conn.execute(
                'SELECT COUNT(*) FROM tasks WHERE user_id = ?', (user_id,)
            ).fetchone()[0] or 0,
            'completed_tasks': conn.execute(
                'SELECT COUNT(*) FROM tasks WHERE user_id = ? AND completed = TRUE', (user_id,)
            ).fetchone()[0] or 0,
            'completed_today': conn.execute('''
                SELECT COUNT(*) FROM tasks 
                WHERE user_id = ? AND completed = TRUE 
                AND DATE(created_date) = DATE('now')
            ''', (user_id,)).fetchone()[0] or 0,
            'due_today': conn.execute('''
                SELECT COUNT(*) FROM tasks 
                WHERE user_id = ? AND completed = FALSE 
                AND DATE(deadline) = DATE('now')
            ''', (user_id,)).fetchone()[0] or 0,
            'overdue_tasks': conn.execute('''
                SELECT COUNT(*) FROM tasks 
                WHERE user_id = ? AND completed = FALSE 
                AND deadline < datetime('now')
            ''', (user_id,)).fetchone()[0] or 0,
            'total_time_spent': conn.execute('''
                SELECT COALESCE(SUM(time_spent), 0) FROM tasks 
                WHERE user_id = ? AND completed = TRUE
            ''', (user_id,)).fetchone()[0] or 0
        }
        
        # Process tasks for display with CORRECT TIME FORMATTING
        processed_tasks = []
        for task in pending_tasks:
            try:
                category, emoji = categorize_task(task['task_text'])
                energy_level = task['energy_level'] or estimate_energy_level(task['task_text'])
                
                # ✅ FIXED: Use proper time formatting
                created_display = format_display_time(task['created_date'])
                deadline_display = format_display_time(task['deadline']) if task['deadline'] else None
                
                processed_tasks.append({
                    'id': task['id'],
                    'task_text': task['task_text'],
                    'category': category,
                    'emoji': emoji,
                    'energy_level': energy_level,
                    'priority': task['priority'],
                    'estimated_mins': task['estimated_mins'],
                    'deadline': deadline_display,
                    'raw_deadline': task['deadline'],
                    'time_spent': task['time_spent'],
                    'created_date': created_display,  # ✅ Fixed time display
                    'raw_created_date': task['created_date']
                })
            except Exception as e:
                print(f"Error processing task: {e}")
                continue
        
        # Task suggestions based on energy level
        energy_level = user_state['energy_level'] if user_state else 5
        task_suggestions = {
            'high': generate_task_suggestions('high'),
            'medium': generate_task_suggestions('medium'), 
            'low': generate_task_suggestions('low')
        }
        
        # Get recommendations for THIS USER ONLY
        recommendations = get_recommendations(user_id, energy_level)
        
        current_time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        conn.close()
        
        return render_template('dashboard.html',
                             username=session['username'],
                             pending_tasks=processed_tasks,
                             user_state=user_state,
                             stats=stats,
                             task_suggestions=task_suggestions,
                             recommendations=recommendations,
                             current_time=current_time_str)
                             
    except Exception as e:
        conn.close()
        flash(f'Error loading dashboard: {str(e)}', 'error')
        return render_template('dashboard.html',
                             username=session['username'],
                             pending_tasks=[],
                             user_state=None,
                             stats={'total_tasks': 0, 'completed_tasks': 0, 'completed_today': 0, 'due_today': 0, 'overdue_tasks': 0, 'total_time_spent': 0},
                             task_suggestions={'high': [], 'medium': [], 'low': []},
                             recommendations=[],
                             current_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

@app.route('/add_task', methods=['POST'])
def add_task():
    """Add new task for current user only"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = get_user_id()
    task_text = request.form.get('task_text', '').strip()
    
    if not task_text:
        flash('Task text cannot be empty!', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        category, emoji = categorize_task(task_text)
        energy_level = estimate_energy_level(task_text)
        estimated_mins = estimate_time(task_text)
        deadline = parse_deadline(task_text)
        priority = 2 if 'important' in task_text.lower() else 1
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO tasks (user_id, task_text, category, emoji, energy_level, 
                             estimated_mins, deadline, priority)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, task_text, category, emoji, energy_level, 
              estimated_mins, deadline, priority))
        conn.commit()
        conn.close()
        
        flash('Task added successfully!', 'success')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        flash(f'Error adding task: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/complete/<int:task_id>', methods=['POST'])
def complete_task(task_id):
    """Mark task as completed for current user"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = get_user_id()
    conn = get_db_connection()
    
    try:
        # Verify task belongs to user
        task = conn.execute(
            'SELECT * FROM tasks WHERE id = ? AND user_id = ?', (task_id, user_id)
        ).fetchone()
        
        if not task:
            flash('Task not found!', 'error')
            conn.close()
            return redirect(url_for('dashboard'))
        
        conn.execute('''
            UPDATE tasks 
            SET completed = TRUE, completed_date = ?
            WHERE id = ? AND user_id = ?
        ''', (datetime.now(), task_id, user_id))
        conn.commit()
        conn.close()
        
        flash('Task completed! Great job! 🎉', 'success')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        conn.close()
        flash(f'Error completing task: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/delete/<int:task_id>', methods=['POST'])
def delete_task(task_id):
    """Delete a task for current user"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = get_user_id()
    conn = get_db_connection()
    
    try:
        # Verify task belongs to user
        task = conn.execute(
            'SELECT * FROM tasks WHERE id = ? AND user_id = ?', (task_id, user_id)
        ).fetchone()
        
        if not task:
            flash('Task not found!', 'error')
            conn.close()
            return redirect(url_for('dashboard'))
        
        conn.execute('DELETE FROM tasks WHERE id = ? AND user_id = ?', (task_id, user_id))
        conn.commit()
        conn.close()
        
        flash('Task deleted successfully!', 'success')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        conn.close()
        flash(f'Error deleting task: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/update_state', methods=['POST'])
def update_state():
    """Update user state for current user"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = get_user_id()
    energy_level = request.form.get('energy_level', 5, type=int)
    available_time = request.form.get('available_time', 60, type=int)
    notes = request.form.get('notes', '')
    
    conn = get_db_connection()
    try:
        conn.execute('''
            INSERT INTO user_states (user_id, energy_level, available_time, notes)
            VALUES (?, ?, ?, ?)
        ''', (user_id, energy_level, available_time, notes))
        conn.commit()
        conn.close()
        
        flash('State updated successfully!', 'success')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        conn.close()
        flash(f'Error updating state: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/check_deadlines')
def check_deadlines():
    """Check for upcoming deadlines for current user"""
    if 'user_id' not in session:
        return jsonify({'reminders': []})
    
    user_id = get_user_id()
    conn = get_db_connection()
    
    try:
        reminders = conn.execute('''
            SELECT id, task_text, deadline,
                   CASE 
                       WHEN deadline <= datetime('now', '+1 hour') THEN 'HIGH'
                       WHEN deadline <= datetime('now', '+24 hours') THEN 'MEDIUM'
                       ELSE 'LOW'
                   END as urgency
            FROM tasks 
            WHERE user_id = ? AND completed = FALSE 
            AND deadline IS NOT NULL 
            AND deadline <= datetime('now', '+24 hours')
            ORDER BY deadline ASC
        ''', (user_id,)).fetchall()
        
        # Format times for display
        formatted_reminders = []
        for reminder in reminders:
            formatted_reminder = dict(reminder)
            formatted_reminder['deadline_display'] = format_display_time(reminder['deadline'])
            formatted_reminders.append(formatted_reminder)
        
        conn.close()
        return jsonify({
            'reminders': formatted_reminders
        })
        
    except Exception as e:
        conn.close()
        return jsonify({'reminders': []})

@app.route('/start_timer/<int:task_id>', methods=['POST'])
def start_timer(task_id):
    """Start time tracking for a task for current user"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'})
    
    user_id = get_user_id()
    conn = get_db_connection()
    
    try:
        # Verify task belongs to user
        task = conn.execute(
            'SELECT * FROM tasks WHERE id = ? AND user_id = ?', (task_id, user_id)
        ).fetchone()
        
        if not task:
            conn.close()
            return jsonify({'error': 'Task not found'})
        
        # Stop any existing timer for this user
        conn.execute('DELETE FROM active_timers WHERE user_id = ?', (user_id,))
        
        # Start new timer
        conn.execute(
            'INSERT INTO active_timers (user_id, task_id) VALUES (?, ?)',
            (user_id, task_id)
        )
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'success'})
        
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)})

@app.route('/stop_timer/<int:task_id>', methods=['POST'])
def stop_timer(task_id):
    """Stop time tracking and update time spent for current user"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'})
    
    user_id = get_user_id()
    conn = get_db_connection()
    
    try:
        # Get timer start time
        timer = conn.execute(
            'SELECT * FROM active_timers WHERE user_id = ? AND task_id = ?',
            (user_id, task_id)
        ).fetchone()
        
        if not timer:
            conn.close()
            return jsonify({'error': 'No active timer found'})
        
        # Calculate time spent
        start_time = datetime.fromisoformat(timer['start_time'])
        end_time = datetime.now()
        time_spent_minutes = int((end_time - start_time).total_seconds() / 60)
        
        # Update task time spent
        current_time_spent = conn.execute(
            'SELECT time_spent FROM tasks WHERE id = ? AND user_id = ?',
            (task_id, user_id)
        ).fetchone()[0] or 0
        
        new_time_spent = current_time_spent + time_spent_minutes
        
        conn.execute('''
            UPDATE tasks SET time_spent = ? 
            WHERE id = ? AND user_id = ?
        ''', (new_time_spent, task_id, user_id))
        
        # Remove timer
        conn.execute('DELETE FROM active_timers WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'success',
            'time_spent': new_time_spent
        })
        
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)})

@app.route('/api/advice', methods=['POST'])
def get_advice():
    """Get AI productivity advice for current user"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'})
    
    user_message = request.json.get('message', '')
    
    responses = {
        'procrastination': "Try breaking your task into smaller, 5-minute chunks. Just start with one tiny piece! 🎯",
        'overwhelmed': "Focus on just ONE task right now. Close other tabs and set a 25-minute timer. You've got this! 💪",
        'tired': "Listen to your body! Take a 10-minute break, stretch, or try a low-energy task. Self-care is productive too! 😴",
        'focus': "Try the Pomodoro technique: 25 minutes focused work, 5-minute break. Use the timer in your dashboard! 🍅",
        'priority': "Ask yourself: What's the most important thing I can do RIGHT NOW? Do that first. 🎯",
        'motivation': "Action comes before motivation! Just start for 5 minutes - momentum will follow. 🚀"
    }
    
    user_message_lower = user_message.lower()
    advice = "I'm here to help! Try breaking tasks into smaller steps, use the Pomodoro timer, and focus on one thing at a time. You're doing great! 🌟"
    
    for keyword, response in responses.items():
        if keyword in user_message_lower:
            advice = response
            break
    
    return jsonify({'advice': advice})

@app.route('/reset_database')
def reset_database():
    """COMPLETE DATABASE RESET - Creates fresh multi-user database"""
    try:
        # Delete existing database
        if os.path.exists(app.config['DATABASE']):
            os.remove(app.config['DATABASE'])
            print("🗑️ Old database deleted")
        
        # Initialize fresh database
        init_db()
        
        print("✅ Fresh MULTI-USER database created!")
        print("👤 You can now register ANY username/password")
        flash('Database reset successfully! You can register any username/password.', 'success')
        return redirect(url_for('index'))
        
    except Exception as e:
        print(f"❌ Database reset error: {e}")
        flash(f'Database reset failed: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/debug_users')
def debug_users():
    """Debug endpoint to see all users in database"""
    conn = get_db_connection()
    users = conn.execute('SELECT id, username, email FROM users').fetchall()
    conn.close()
    
    user_list = [dict(user) for user in users]
    return jsonify({'users': user_list})

if __name__ == '__main__':
    # Initialize database
    if not os.path.exists(app.config['DATABASE']):
        init_db()
        print("✅ Database initialized for MULTI-USER support")
    else:
        print("✅ Using existing database")
    
    print("🚀 SelfSplit Server - MULTI-USER READY")
    print("📍 Access at: http://127.0.0.1:5000")
    print("👤 Multiple users can register and login")
    print("🔄 Use /reset_database to create fresh database")
    print("🐛 Use /debug_users to see all registered users")
    app.run(debug=True, host='0.0.0.0', port=5000)