import sqlite3
import os
import csv
from database import init_db, get_db_connection

def seed_db():
    print("Initializing database...")
    init_db()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Clear existing tables to ensure a clean seed
    print("Clearing existing data...")
    cursor.execute("DELETE FROM students")
    cursor.execute("DELETE FROM attendance")
    cursor.execute("DELETE FROM timetable")
    cursor.execute("DELETE FROM college_info")
    cursor.execute("DELETE FROM feedback")
    cursor.execute("DELETE FROM faqs")
    cursor.execute("DELETE FROM chat_logs")
    cursor.execute("DELETE FROM session_contexts")
    
    # 2. Seed students data
    print("Seeding students data...")
    students = [
        ("101", "Aarav Sharma", "IT-2023-01", "Information Technology", 6, "aarav.sharma@xyzcollege.edu.in"),
        ("102", "Ananya Patel", "IT-2023-02", "Information Technology", 6, "ananya.patel@xyzcollege.edu.in"),
        ("103", "Kabir Mehta", "CS-2023-01", "Computer Science", 6, "kabir.mehta@xyzcollege.edu.in"),
        ("104", "Rohan Das", "CS-2023-02", "Computer Science", 6, "rohan.das@xyzcollege.edu.in")
    ]
    cursor.executemany("INSERT INTO students VALUES (?, ?, ?, ?, ?, ?)", students)
        
    # 3. Seed attendance data
    print("Seeding attendance data...")
    attendance_records = [
        # Student 101
        ("101", "Software Engineering", 40, 35, 87.5),
        ("101", "Web Development", 30, 22, 73.33),
        ("101", "Machine Learning", 45, 40, 88.89),
        
        # Student 102
        ("102", "Software Engineering", 40, 38, 95.0),
        ("102", "Web Development", 30, 28, 93.33),
        ("102", "Machine Learning", 45, 43, 95.56),
        
        # Student 103
        ("103", "Compiler Design", 40, 30, 75.0),
        ("103", "Computer Networks", 35, 29, 82.86),
        ("103", "Machine Learning", 45, 36, 80.0)
    ]
    cursor.executemany("INSERT INTO attendance (student_id, subject, total_classes, classes_attended, percentage) VALUES (?, ?, ?, ?, ?)", attendance_records)
        
    # 4. Seed timetable data
    print("Seeding timetable data...")
    timetable_slots = [
        # IT Semester 6 - Monday
        ("Information Technology", 6, "Monday", "Software Engineering", "09:00 AM - 10:00 AM", "Room 301"),
        ("Information Technology", 6, "Monday", "Web Development", "10:15 AM - 11:15 AM", "Room 302"),
        ("Information Technology", 6, "Monday", "Web Development Lab", "11:30 AM - 01:30 PM", "Lab 2"),
        ("Information Technology", 6, "Monday", "Machine Learning", "02:30 PM - 03:30 PM", "Room 301"),
        
        # IT Semester 6 - Tuesday
        ("Information Technology", 6, "Tuesday", "Mobile App Development", "09:00 AM - 10:00 AM", "Room 303"),
        ("Information Technology", 6, "Tuesday", "Machine Learning", "10:15 AM - 11:15 AM", "Room 301"),
        ("Information Technology", 6, "Tuesday", "Library Session", "11:30 AM - 12:30 PM", "Library"),
        ("Information Technology", 6, "Tuesday", "Seminar", "01:30 PM - 03:30 PM", "Seminar Hall"),
        
        # IT Semester 6 - Wednesday
        ("Information Technology", 6, "Wednesday", "Software Engineering", "09:00 AM - 10:00 AM", "Room 301"),
        ("Information Technology", 6, "Wednesday", "Compiler Design", "10:15 AM - 11:15 AM", "Room 304"),
        ("Information Technology", 6, "Wednesday", "Project Phase 1", "11:30 AM - 01:30 PM", "Lab 3"),
        
        # CS Semester 6 - Monday
        ("Computer Science", 6, "Monday", "Compiler Design", "09:00 AM - 10:00 AM", "Room 304"),
        ("Computer Science", 6, "Monday", "Computer Networks", "10:15 AM - 11:15 AM", "Room 205"),
        ("Computer Science", 6, "Monday", "Machine Learning", "11:30 AM - 12:30 PM", "Room 301")
    ]
    cursor.executemany("INSERT INTO timetable (branch, semester, day_of_week, subject, time_slot, room_no) VALUES (?, ?, ?, ?, ?, ?)", timetable_slots)
        
    # 5. Seed college general info
    print("Seeding college general info...")
    college_info_data = [
        ("about", "XYZ College Bengaluru, Karnataka is a premier academic institution established in 2005, affiliated with Visvesvaraya Technological University (VTU), Belagavi, and approved by AICTE. It offers 4-year undergraduate B.Tech programs in Computer Science, Information Technology, Electronics & Communication, Mechanical, and Civil Engineering, as well as PG courses (MCA and MBA)."),
        ("fees_open", "The annual B.Tech fee for General Merit / Open Category students at XYZ College is approximately Rs. 1,50,000 per year, as approved by the Fee Regulatory Committee, Karnataka."),
        ("fees_obc", "For OBC category students, a 50% tuition fee waiver applies under Karnataka state guidelines, making the annual B.Tech fee approximately Rs. 75,000 per year."),
        ("fees_sc_st", "For SC / ST category students, tuition fees are fully waived. Annual charges are approximately Rs. 8,000 for exam and university registration fees."),
        ("fees_tfws", "For merit-based fee-waiver scheme students (allocated during COMEDK/KCET counseling), tuition fees are waived. The annual fee is approximately Rs. 20,000 per year."),
        ("placement_stats", "XYZ College has an outstanding placement rate of 92%. The highest package stands at Rs. 24 LPA (offered by Adobe), and the average package is Rs. 6.5 LPA. Top recruiters include Infosys, Wipro, TCS, Accenture, Oracle, and Cisco."),
        ("admission_eligibility", "First-year B.Tech eligibility requires passing 12th/HSC with Physics and Mathematics as compulsory subjects (minimum 45% for general category, 40% for reserved category) and a valid KCET or COMEDK score. Admission is through the KEA / COMEDK counseling process."),
        ("attendance_policy", "Students must maintain a minimum of 75% attendance in both theory classes and practical laboratories as per Visvesvaraya Technological University (VTU) guidelines to be eligible to sit for semester-end exams."),
        ("contact", "Administrative office phone: +91-80-28521234. Email: info@xyzcollege.edu.in. Exam Cell: examcell@xyzcollege.edu.in. Official website: http://xyzcollege.edu.in. Location: Plot No. 12, Tech Park Boulevard, Phase 1, Electronic City, Bengaluru, Karnataka 560100.")
    ]
    cursor.executemany("INSERT OR REPLACE INTO college_info VALUES (?, ?)", college_info_data)
    
    # 6. Seed FAQs table from college_data.csv
    print("Seeding FAQs from CSV...")
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dataset', 'college_data.csv')
    faq_count = 0
    if os.path.exists(csv_path):
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            faqs = []
            for row in reader:
                q = row.get("question", "").strip()
                a = row.get("answer", "").strip()
                if q and a:
                    faqs.append((q, a, "General"))
            if faqs:
                cursor.executemany("INSERT OR IGNORE INTO faqs (question, answer, category) VALUES (?, ?, ?)", faqs)
                faq_count = len(faqs)
        print(f"Seeded {faq_count} FAQs from CSV.")
    else:
        print(f"Warning: CSV file not found at {csv_path}. Skipping FAQ seeding.")

    conn.commit()
    conn.close()
    print("Database seeded successfully!")

if __name__ == "__main__":
    seed_db()


if __name__ == "__main__":
    seed_db()
