import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "college_helpdesk.db")

def get_db_connection():
    """Returns a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Access columns by name
    return conn

def init_db():
    """Creates the tables if they do not exist, and builds optimized indexes."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create students table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        roll_no TEXT UNIQUE NOT NULL,
        branch TEXT NOT NULL,
        semester INTEGER NOT NULL,
        email TEXT UNIQUE
    )
    """)
    
    # Create attendance table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        subject TEXT NOT NULL,
        total_classes INTEGER NOT NULL,
        classes_attended INTEGER NOT NULL,
        percentage REAL NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students (student_id)
    )
    """)
    
    # Create timetable table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        branch TEXT NOT NULL,
        semester INTEGER NOT NULL,
        day_of_week TEXT NOT NULL,
        subject TEXT NOT NULL,
        time_slot TEXT NOT NULL,
        room_no TEXT NOT NULL
    )
    """)
    
    # Create college general info table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS college_info (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)
    
    # Create feedback table (general college feedback)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        feedback_type TEXT NOT NULL,
        message TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Create FAQs table for semantic search and admin management
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS faqs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT NOT NULL UNIQUE,
        answer TEXT NOT NULL,
        category TEXT DEFAULT 'General'
    )
    """)

    # Create chat logs table to store full conversations, response times, and thumbs feedback
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        sender TEXT NOT NULL,
        message TEXT NOT NULL,
        intent TEXT,
        confidence REAL,
        response_time REAL,
        feedback_rating INTEGER DEFAULT 0, -- 1 for 👍, -1 for 👎
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Create session context table for persistent memory
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS session_contexts (
        session_id TEXT PRIMARY KEY,
        context_data TEXT NOT NULL
    )
    """)

    # Create admin users table for dashboard login
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin_users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'admin'
    )
    """)

    # Create settings table for bot credentials & config
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)

    # Create unanswered questions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS unanswered_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT NOT NULL,
        confidence REAL,
        session_id TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Create optimized indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_student ON attendance (student_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_timetable_branch_sem ON timetable (branch, semester)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_logs_session ON chat_logs (session_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_faqs_question ON faqs (question)")
    
    # Seed default admin user
    cursor.execute("SELECT COUNT(*) FROM admin_users")
    if cursor.fetchone()[0] == 0:
        from werkzeug.security import generate_password_hash
        cursor.execute("INSERT INTO admin_users (username, password_hash, role) VALUES (?, ?, ?)",
                       ("admin", generate_password_hash("admin123"), "admin"))
                       
    # Seed default settings if empty
    cursor.execute("SELECT COUNT(*) FROM settings")
    if cursor.fetchone()[0] == 0:
        default_settings = [
            ("bot_name", "CampusAssist"),
            ("greeting_message", "Hello! I am <strong>CampusAssist</strong>, your AI-powered College Helpdesk Assistant.<br><br>I am here to help you navigate campus life. You can ask me about:<br>• <strong>Admissions & Fees</strong> (e.g. KCET / Management quotas)<br>• <strong>Academic Attendance</strong> (e.g. attendance of student 101)<br>• <strong>Class Timetables</strong> (e.g. Monday IT Semester 6 schedule)<br>• <strong>Placements</strong> (average salaries and recruiters)<br>• <strong>Campus Facilities</strong> (hostel accommodations, library guidelines)<br><br>How can I assist you today?"),
            ("fallback_message", "I'm sorry, I couldn't find a direct answer in my local database. Let me query my advanced models..."),
            ("theme", "dark"),
            ("openai_key", ""),
            ("dialogflow_project_id", ""),
            ("twilio_sid", ""),
            ("twilio_token", ""),
            ("twilio_number", "whatsapp:+14155238886")
        ]
        cursor.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", default_settings)

    conn.commit()
    conn.close()

def get_student_attendance(student_id):
    """Fetches attendance records for a student."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT s.name, s.roll_no, s.branch, s.semester, a.subject, a.total_classes, a.classes_attended, a.percentage
    FROM students s
    JOIN attendance a ON s.student_id = a.student_id
    WHERE s.student_id = ? OR s.roll_no = ?
    """, (student_id, student_id))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_timetable(branch, semester, day):
    """Fetches the timetable for a specific branch, semester, and day."""
    conn = get_db_connection()
    cursor = conn.cursor()
    day = day.strip().capitalize()
    
    cursor.execute("""
    SELECT subject, time_slot, room_no
    FROM timetable
    WHERE LOWER(branch) = LOWER(?) AND semester = ? AND LOWER(day_of_week) = LOWER(?)
    ORDER BY time_slot
    """, (branch, semester, day))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_college_info(key):
    """Fetches general college info for a specific key."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM college_info WHERE LOWER(key) = LOWER(?)", (key,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def save_feedback(session_id, feedback_type, message):
    """Saves student feedback into the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO feedback (session_id, feedback_type, message)
    VALUES (?, ?, ?)
    """, (session_id, feedback_type, message))
    conn.commit()
    conn.close()

def get_all_feedback():
    """Fetches all feedback records (primarily for testing and admin audit)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, session_id, feedback_type, message, timestamp FROM feedback ORDER BY timestamp DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# =========================================================================
# NEW FAQ AND CHAT LOGGING OPERATIONS (MCA-level AI College Helpdesk Assistant)
# =========================================================================

def sync_db_to_csv():
    """Writes all FAQ entries from SQLite back to the college_data.csv file."""
    import csv
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dataset', 'college_data.csv')
    try:
        faqs = get_all_faqs()
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["question", "answer", "category"])
            for faq in faqs:
                writer.writerow([faq["question"], faq["answer"], faq["category"]])
        print(f"Successfully synced {len(faqs)} FAQs to CSV dataset file.")
    except Exception as e:
        print(f"Error syncing DB to CSV dataset: {e}")

def save_faq(question, answer, category="General"):
    """Saves or updates a FAQ entry."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO faqs (question, answer, category)
        VALUES (?, ?, ?)
        ON CONFLICT(question) DO UPDATE SET answer = excluded.answer, category = excluded.category
        """, (question.strip(), answer.strip(), category.strip()))
        conn.commit()
        # Call sync
        sync_db_to_csv()
        return True
    except Exception as e:
        print(f"Error saving FAQ: {e}")
        return False
    finally:
        conn.close()

def delete_faq(faq_id):
    """Deletes a FAQ entry by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM faqs WHERE id = ?", (faq_id,))
        conn.commit()
        # Call sync
        sync_db_to_csv()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error deleting FAQ: {e}")
        return False
    finally:
        conn.close()

def get_all_faqs():
    """Fetches all FAQ records."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, question, answer, category FROM faqs ORDER BY category, id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def log_chat_message(session_id, sender, message, intent=None, confidence=None, response_time=None):
    """Logs a single conversation message in the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO chat_logs (session_id, sender, message, intent, confidence, response_time)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, sender, message, intent, confidence, response_time))
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        print(f"Error logging chat: {e}")
        return None
    finally:
        conn.close()

def rate_chat_message(message_id, rating):
    """Updates the 👍 (+1) or 👎 (-1) feedback rating for a bot message."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE chat_logs SET feedback_rating = ? WHERE id = ?", (rating, message_id))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error rating message {message_id}: {e}")
        return False
    finally:
        conn.close()

def get_session_chat_history(session_id):
    """Retrieves full chat history for a session."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, sender, message, intent, confidence, response_time, feedback_rating, timestamp 
    FROM chat_logs 
    WHERE session_id = ? 
    ORDER BY timestamp ASC
    """, (session_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_unique_sessions():
    """Retrieves all unique chat sessions with their latest message details."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT session_id, MAX(timestamp) as last_activity, COUNT(*) as message_count
    FROM chat_logs
    GROUP BY session_id
    ORDER BY last_activity DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_unanswered_questions():
    """Fetches list of questions that fell back to OpenAI or Default Fallback."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, session_id, message, confidence, timestamp 
    FROM chat_logs
    WHERE sender = 'user' AND (intent = 'fallback' OR intent = 'low_confidence' OR intent = 'Default Fallback Intent')
    ORDER BY timestamp DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def save_session_context(session_id, context_dict):
    """Persists session conversation context into database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        context_json = json.dumps(context_dict)
        cursor.execute("""
        INSERT INTO session_contexts (session_id, context_data)
        VALUES (?, ?)
        ON CONFLICT(session_id) DO UPDATE SET context_data = excluded.context_data
        """, (session_id, context_json))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving context: {e}")
        return False
    finally:
        conn.close()

def get_session_context(session_id):
    """Retrieves persisted session context."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT context_data FROM session_contexts WHERE session_id = ?", (session_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        try:
            return json.loads(row["context_data"])
        except Exception:
            return {}
    return {}

def get_analytics_data():
    """Fetches analytics data for the admin panel dashboard."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    analytics = {}
    
    # 1. Total users (distinct session IDs)
    cursor.execute("SELECT COUNT(DISTINCT session_id) FROM chat_logs")
    analytics["total_users"] = cursor.fetchone()[0] or 0
    
    # 2. Total conversations (sessions)
    cursor.execute("SELECT COUNT(DISTINCT session_id) FROM chat_logs")
    analytics["total_conversations"] = cursor.fetchone()[0] or 0
    
    # 3. Average response time
    cursor.execute("SELECT AVG(response_time) FROM chat_logs WHERE response_time IS NOT NULL AND sender = 'bot'")
    analytics["avg_response_time"] = round(cursor.fetchone()[0] or 0, 3)
    
    # 4. Feedback ratings
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE feedback_rating = 1")
    analytics["thumbs_up"] = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE feedback_rating = -1")
    analytics["thumbs_down"] = cursor.fetchone()[0] or 0
    
    # 5. Most asked questions (top intents)
    cursor.execute("""
    SELECT intent, COUNT(*) as count 
    FROM chat_logs 
    WHERE sender = 'bot' AND intent IS NOT NULL AND intent != 'Default Fallback Intent' AND intent != 'fallback' AND intent != 'low_confidence'
    GROUP BY intent 
    ORDER BY count DESC 
    LIMIT 5
    """)
    analytics["top_intents"] = [dict(r) for r in cursor.fetchall()]
    
    # 6. Daily conversation counts (last 7 days)
    cursor.execute("""
    SELECT DATE(timestamp) as date_label, COUNT(DISTINCT session_id) as count
    FROM chat_logs
    GROUP BY date_label
    ORDER BY date_label DESC
    LIMIT 7
    """)
    analytics["daily_conversations"] = [dict(r) for r in cursor.fetchall()][::-1]
    
    # 7. Unanswered questions count
    cursor.execute("""
    SELECT COUNT(*) 
    FROM chat_logs 
    WHERE sender = 'user' AND (intent = 'fallback' OR intent = 'low_confidence' OR intent = 'Default Fallback Intent')
    """)
    analytics["unanswered_count"] = cursor.fetchone()[0] or 0
    
    conn.close()
    return analytics

# =========================================================================
# MCA FULL-DASHBOARD MANAGEMENT EXTENSION METHODS
# =========================================================================

def get_admin_by_username(username):
    """Retrieves an admin user record by username."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, password_hash, role FROM admin_users WHERE username = ?", (username.strip(),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_admin_password(username, new_password_hash):
    """Updates the password hash for an admin."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE admin_users SET password_hash = ? WHERE username = ?", (new_password_hash, username.strip()))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error updating admin password: {e}")
        return False
    finally:
        conn.close()

def get_all_students(search_query=None, branch=None, semester=None):
    """Retrieves all students, supporting search and filtering."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT student_id, name, roll_no, branch, semester, email FROM students WHERE 1=1"
    params = []
    
    if search_query:
        query += " AND (name LIKE ? OR roll_no LIKE ? OR email LIKE ?)"
        s = f"%{search_query}%"
        params.extend([s, s, s])
        
    if branch:
        query += " AND LOWER(branch) = LOWER(?)"
        params.append(branch)
        
    if semester:
        query += " AND semester = ?"
        params.append(int(semester))
        
    query += " ORDER BY name ASC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_student_by_id(student_id):
    """Retrieves a single student by student_id or roll_no."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT student_id, name, roll_no, branch, semester, email FROM students WHERE student_id = ? OR roll_no = ?", (student_id, student_id))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def save_student(student_id, name, roll_no, branch, semester, email):
    """Inserts or updates a student record."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO students (student_id, name, roll_no, branch, semester, email)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET 
            name = excluded.name, 
            roll_no = excluded.roll_no, 
            branch = excluded.branch, 
            semester = excluded.semester, 
            email = excluded.email
        """, (student_id.strip(), name.strip(), roll_no.strip(), branch.strip(), int(semester), email.strip() if email else None))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving student: {e}")
        return False
    finally:
        conn.close()

def delete_student(student_id):
    """Deletes a student and their corresponding attendance records."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Delete attendance first (foreign key constraint safety)
        cursor.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))
        cursor.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error deleting student: {e}")
        return False
    finally:
        conn.close()

def get_all_attendance(search_query=None, student_id=None, subject=None):
    """Retrieves attendance records with optional search, student, or subject filters."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = """
    SELECT a.id, a.student_id, s.name as student_name, s.roll_no, s.branch, s.semester, 
           a.subject, a.total_classes, a.classes_attended, a.percentage
    FROM attendance a
    JOIN students s ON a.student_id = s.student_id
    WHERE 1=1
    """
    params = []
    
    if search_query:
        query += " AND (s.name LIKE ? OR s.roll_no LIKE ? OR a.subject LIKE ?)"
        s = f"%{search_query}%"
        params.extend([s, s, s])
        
    if student_id:
        query += " AND a.student_id = ?"
        params.append(student_id)
        
    if subject:
        query += " AND LOWER(a.subject) = LOWER(?)"
        params.append(subject)
        
    query += " ORDER BY s.name ASC, a.subject ASC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def save_attendance(attendance_id, student_id, subject, total_classes, classes_attended):
    """Inserts or updates an attendance record, automatically calculating percentage."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        total = int(total_classes)
        attended = int(classes_attended)
        pct = round((attended / total * 100), 2) if total > 0 else 0.0
        
        if attendance_id:
            cursor.execute("""
            UPDATE attendance 
            SET student_id = ?, subject = ?, total_classes = ?, classes_attended = ?, percentage = ?
            WHERE id = ?
            """, (student_id, subject.strip(), total, attended, pct, int(attendance_id)))
        else:
            cursor.execute("""
            INSERT INTO attendance (student_id, subject, total_classes, classes_attended, percentage)
            VALUES (?, ?, ?, ?, ?)
            """, (student_id, subject.strip(), total, attended, pct))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving attendance: {e}")
        return False
    finally:
        conn.close()

def delete_attendance(attendance_id):
    """Deletes an attendance record by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM attendance WHERE id = ?", (int(attendance_id),))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error deleting attendance: {e}")
        return False
    finally:
        conn.close()

def get_all_timetable(search_query=None, branch=None, semester=None):
    """Retrieves all timetable records, supporting search and filtering."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT id, branch, semester, day_of_week, subject, time_slot, room_no FROM timetable WHERE 1=1"
    params = []
    
    if search_query:
        query += " AND (subject LIKE ? OR room_no LIKE ? OR day_of_week LIKE ?)"
        s = f"%{search_query}%"
        params.extend([s, s, s])
        
    if branch:
        query += " AND LOWER(branch) = LOWER(?)"
        params.append(branch)
        
    if semester:
        query += " AND semester = ?"
        params.append(int(semester))
        
    query += """ ORDER BY branch ASC, semester ASC, CASE LOWER(day_of_week) 
        WHEN 'monday' THEN 1 
        WHEN 'tuesday' THEN 2 
        WHEN 'wednesday' THEN 3 
        WHEN 'thursday' THEN 4 
        WHEN 'friday' THEN 5 
        WHEN 'saturday' THEN 6 
        ELSE 7 END, time_slot ASC"""
        
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def save_timetable(timetable_id, branch, semester, day_of_week, subject, time_slot, room_no):
    """Inserts or updates a timetable record."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if timetable_id:
            cursor.execute("""
            UPDATE timetable 
            SET branch = ?, semester = ?, day_of_week = ?, subject = ?, time_slot = ?, room_no = ?
            WHERE id = ?
            """, (branch.strip(), int(semester), day_of_week.strip(), subject.strip(), time_slot.strip(), room_no.strip(), int(timetable_id)))
        else:
            cursor.execute("""
            INSERT INTO timetable (branch, semester, day_of_week, subject, time_slot, room_no)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (branch.strip(), int(semester), day_of_week.strip(), subject.strip(), time_slot.strip(), room_no.strip()))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving timetable: {e}")
        return False
    finally:
        conn.close()

def delete_timetable(timetable_id):
    """Deletes a timetable record by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM timetable WHERE id = ?", (int(timetable_id),))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error deleting timetable: {e}")
        return False
    finally:
        conn.close()

def get_all_settings():
    """Retrieves all configuration settings as a key-value dictionary."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    rows = cursor.fetchall()
    conn.close()
    return {row["key"]: row["value"] for row in rows}

def save_setting(key, value):
    """Saves a setting key-value pair."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO settings (key, value)
        VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (key.strip(), value.strip()))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving setting: {e}")
        return False
    finally:
        conn.close()

def log_unanswered_question(question, confidence, session_id):
    """Logs an unanswered question for admin review."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO unanswered_questions (question, confidence, session_id)
        VALUES (?, ?, ?)
        """, (question.strip(), confidence, session_id))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error logging unanswered question: {e}")
        return False
    finally:
        conn.close()

def get_repeated_unanswered():
    """Retrieves unanswered questions grouped by frequency."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT question, COUNT(*) as frequency, MAX(timestamp) as last_seen, AVG(confidence) as avg_confidence
    FROM unanswered_questions
    GROUP BY LOWER(question)
    ORDER BY frequency DESC, last_seen DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_unanswered_question_by_text(question_text):
    """Deletes all records of an unanswered question by its text value."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM unanswered_questions WHERE LOWER(question) = LOWER(?)", (question_text.strip(),))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error deleting unanswered question: {e}")
        return False
    finally:
        conn.close()

def get_extended_analytics():
    """Compiles comprehensive stats and aggregates for advanced charts."""
    conn = get_db_connection()
    cursor = conn.cursor()
    stats = {}
    
    # Simple totals
    cursor.execute("SELECT COUNT(*) FROM students")
    stats["total_students"] = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM faqs")
    stats["total_faqs"] = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM feedback")
    stats["total_feedback"] = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM attendance")
    stats["total_attendance"] = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM timetable")
    stats["total_timetable"] = cursor.fetchone()[0] or 0
    
    # Positive / Negative Feedbacks
    cursor.execute("SELECT COUNT(*) FROM feedback WHERE feedback_type = 'Compliment'")
    general_pos = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE feedback_rating = 1")
    thumbs_pos = cursor.fetchone()[0] or 0
    stats["positive_feedback"] = general_pos + thumbs_pos
    
    cursor.execute("SELECT COUNT(*) FROM feedback WHERE feedback_type = 'Complaint'")
    general_neg = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE feedback_rating = -1")
    thumbs_neg = cursor.fetchone()[0] or 0
    stats["negative_feedback"] = general_neg + thumbs_neg
    
    # Active sessions
    cursor.execute("SELECT COUNT(DISTINCT session_id) FROM chat_logs WHERE timestamp >= datetime('now', '-1 day')")
    stats["active_sessions_today"] = cursor.fetchone()[0] or 0
    
    # Bot Pipeline Source Usage (CSV vs Dialogflow vs OpenAI vs local intents)
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE sender = 'bot' AND intent IS NOT NULL AND intent != 'Default Fallback Intent' AND intent != 'fallback' AND intent != 'low_confidence'")
    local_intents_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE sender = 'bot' AND message LIKE '%[Source: Local Semantic Search]%'")
    csv_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE sender = 'bot' AND message LIKE '%[Source: Dialogflow API]%'")
    df_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM chat_logs WHERE sender = 'bot' AND message LIKE '%[Source: OpenAI API]%'")
    openai_count = cursor.fetchone()[0] or 0
    
    stats["source_stats"] = {
        "local_intents": local_intents_count,
        "csv_faqs": csv_count,
        "dialogflow": df_count,
        "openai": openai_count
    }
    
    # Weekly conversations counts
    cursor.execute("""
    SELECT STRFTIME('%W', timestamp) as week_label, COUNT(DISTINCT session_id) as count
    FROM chat_logs
    GROUP BY week_label
    ORDER BY week_label ASC
    LIMIT 4
    """)
    stats["weekly_conversations"] = [dict(r) for r in cursor.fetchall()]
    
    # Monthly conversations counts
    cursor.execute("""
    SELECT STRFTIME('%m', timestamp) as month_label, COUNT(DISTINCT session_id) as count
    FROM chat_logs
    GROUP BY month_label
    ORDER BY month_label ASC
    LIMIT 12
    """)
    stats["monthly_conversations"] = [dict(r) for r in cursor.fetchall()]
    
    # Hourly Active Usage
    cursor.execute("""
    SELECT STRFTIME('%H', timestamp) as hour_label, COUNT(*) as count
    FROM chat_logs
    WHERE sender = 'user'
    GROUP BY hour_label
    ORDER BY hour_label ASC
    """)
    stats["hourly_activity"] = [dict(r) for r in cursor.fetchall()]
    
    conn.close()
    return stats

def global_search(search_query):
    """Executes a unified keyword search across students, attendance, timetable, FAQs, chat transcripts, and feedbacks."""
    conn = get_db_connection()
    cursor = conn.cursor()
    results = {
        "students": [],
        "attendance": [],
        "timetable": [],
        "faqs": [],
        "chats": [],
        "feedback": []
    }
    
    if not search_query:
        conn.close()
        return results
        
    s = f"%{search_query}%"
    
    # 1. Search Students
    cursor.execute("""
    SELECT student_id, name, roll_no, branch, semester, email 
    FROM students 
    WHERE name LIKE ? OR roll_no LIKE ? OR email LIKE ?
    LIMIT 10
    """, (s, s, s))
    results["students"] = [dict(r) for r in cursor.fetchall()]
    
    # 2. Search Attendance
    cursor.execute("""
    SELECT a.id, a.student_id, s.name as student_name, s.roll_no, a.subject, a.percentage
    FROM attendance a
    JOIN students s ON a.student_id = s.student_id
    WHERE s.name LIKE ? OR s.roll_no LIKE ? OR a.subject LIKE ?
    LIMIT 10
    """, (s, s, s))
    results["attendance"] = [dict(r) for r in cursor.fetchall()]
    
    # 3. Search Timetable
    cursor.execute("""
    SELECT id, branch, semester, day_of_week, subject, time_slot, room_no
    FROM timetable
    WHERE subject LIKE ? OR room_no LIKE ? OR branch LIKE ?
    LIMIT 10
    """, (s, s, s))
    results["timetable"] = [dict(r) for r in cursor.fetchall()]
    
    # 4. Search FAQs
    cursor.execute("""
    SELECT id, question, answer, category
    FROM faqs
    WHERE question LIKE ? OR answer LIKE ? OR category LIKE ?
    LIMIT 10
    """, (s, s, s))
    results["faqs"] = [dict(r) for r in cursor.fetchall()]
    
    # 5. Search Chat Logs
    cursor.execute("""
    SELECT id, session_id, sender, message, intent, timestamp
    FROM chat_logs
    WHERE message LIKE ? OR intent LIKE ? OR session_id LIKE ?
    LIMIT 10
    """, (s, s, s))
    results["chats"] = [dict(r) for r in cursor.fetchall()]
    
    # 6. Search Feedbacks
    cursor.execute("""
    SELECT id, session_id, feedback_type, message, timestamp
    FROM feedback
    WHERE message LIKE ? OR feedback_type LIKE ? OR session_id LIKE ?
    LIMIT 10
    """, (s, s, s))
    results["feedback"] = [dict(r) for r in cursor.fetchall()]
    
    conn.close()
    return results

def get_all_college_info():
    """Retrieves all general college facts as a key-value dictionary."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM college_info")
    rows = cursor.fetchall()
    conn.close()
    return {row["key"]: row["value"] for row in rows}

def save_college_info(key, value):
    """Saves or updates a college information record."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO college_info (key, value)
        VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (key.strip(), value.strip()))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving college info: {e}")
        return False
    finally:
        conn.close()

def delete_chat_log(log_id):
    """Deletes a specific chat message record by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM chat_logs WHERE id = ?", (int(log_id),))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error deleting chat log: {e}")
        return False
    finally:
        conn.close()

def delete_feedback_record(feedback_id):
    """Deletes a suggestion feedback record by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM feedback WHERE id = ?", (int(feedback_id),))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error deleting feedback: {e}")
        return False
    finally:
        conn.close()

