import unittest
import os
import json
import sqlite3
from flask import Flask, session
from werkzeug.security import generate_password_hash

# Import project files
import database
import config
from main import app

class TestAdminDashboardBlueprint(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        database.init_db()
        
    def setUp(self):
        # Configure Flask test client
        self.app = app
        self.app.config['TESTING'] = True
        self.app.config['SECRET_KEY'] = 'test_secret_key'
        self.client = self.app.test_client()
        
        # Ensure test admin user exists in SQLite
        conn = database.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM admin_users WHERE username = ?", ("testadmin",))
        cursor.execute("INSERT INTO admin_users (username, password_hash, role) VALUES (?, ?, ?)",
                       ("testadmin", generate_password_hash("testpass123"), "admin"))
        conn.commit()
        conn.close()
        
    def login_admin(self):
        """Helper to login the admin user on the test client."""
        return self.client.post('/admin/login', data={
            'username': 'testadmin',
            'password': 'testpass123'
        }, follow_redirects=True)
        
    def test_unauthorized_redirect(self):
        """Verifies that unauthorized requests are redirected to login."""
        response = self.client.get('/admin/dashboard', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login', response.location)
        
        # Check API endpoints return 401
        response = self.client.get('/admin/students', headers={'X-Requested-With': 'XMLHttpRequest'})
        self.assertEqual(response.status_code, 401)
        
    def test_successful_login_and_logout(self):
        """Verifies successful login credentials flow."""
        response = self.client.post('/admin/login', data={
            'username': 'testadmin',
            'password': 'testpass123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dashboard Home', response.data)
        
        # Logout
        response = self.client.get('/admin/logout', follow_redirects=True)
        self.assertIn(b'Admin Login', response.data)
        
    def test_students_crud_integration(self):
        """Tests CRUD operations on the student management blueprint views."""
        self.login_admin()
        
        # 1. Add Student
        response = self.client.post('/admin/students/save', data={
            'student_id': 'stud999',
            'name': 'Test Student Name',
            'roll_no': 'ROLL999',
            'branch': 'IT',
            'semester': '4',
            'email': 'teststud@college.edu'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Student Name', response.data)
        
        # Verify in DB
        stud = database.get_student_by_id('stud999')
        self.assertIsNotNone(stud)
        self.assertEqual(stud['name'], 'Test Student Name')
        
        # 2. Delete Student
        response = self.client.post('/admin/students/delete/stud999', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        stud = database.get_student_by_id('stud999')
        self.assertIsNull = stud is None
        self.assertTrue(self.assertIsNull)
        
    def test_attendance_and_csv_export(self):
        """Tests attendance addition, percentage calculations, and CSV reports."""
        self.login_admin()
        
        # Pre-requisite: Add a student
        database.save_student('stud888', 'Temp Student', 'ROLL888', 'CSE', 2, 'temp@college.edu')
        
        # Add attendance
        response = self.client.post('/admin/attendance/save', data={
            'student_id': 'stud888',
            'subject': 'Compiler Design',
            'total_classes': '40',
            'classes_attended': '30'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify calculated percentage (30/40 * 100 = 75.0%)
        records = database.get_all_attendance(student_id='stud888')
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['percentage'], 75.0)
        
        # Export CSV report
        response = self.client.get('/admin/attendance/export')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'text/csv')
        self.assertIn(b'Compiler Design', response.data)
        
        # Cleanup
        database.delete_student('stud888')
        
    def test_unanswered_question_conversion(self):
        """Tests logged unanswered fallbacks and direct convert FAQ options."""
        self.login_admin()
        
        # Seed an unanswered question in DB
        database.log_unanswered_question("How do I request a transcript?", 0.32, "test_session_un")
        
        # Convert unanswered to FAQ
        response = self.client.post('/admin/unanswered/convert', data={
            'question': 'How do I request a transcript?',
            'answer': 'Contact the registrar office in the main block.',
            'category': 'Academics'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify added to FAQs
        faqs = database.get_all_faqs()
        matching = [f for f in faqs if f['question'] == 'How do I request a transcript?']
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]['answer'], 'Contact the registrar office in the main block.')
        
        # Verify deleted from unanswered reviews list
        unanswered = database.get_repeated_unanswered()
        matching_un = [u for u in unanswered if u['question'].lower() == 'how do I request a transcript?'.lower()]
        self.assertEqual(len(matching_un), 0)
        
        # Cleanup FAQ
        database.delete_faq(matching[0]['id'])
        
    def test_global_search_utility(self):
        """Tests keyword search matches across relational tables."""
        self.login_admin()
        
        # Seed student
        database.save_student('stud777', 'Roshan SearchTest', 'ROLL777', 'MCA', 1, 'rosh@college.edu')
        
        # Query global search
        response = self.client.get('/admin/search?q=Roshan')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'MCA Sem 1', response.data)
        
        # Cleanup
        database.delete_student('stud777')
        
    def test_settings_persistence(self):
        """Verifies that API keys, greetings and theme settings are saved correctly."""
        self.login_admin()
        
        # Post updated configurations
        response = self.client.post('/admin/settings', data={
            'bot_name': 'CampusAssist Pro',
            'greeting_message': 'Hello! I am CampusAssist, your AI-powered College Helpdesk Assistant. How can I help you navigate campus life today?',
            'fallback_message': 'Fallback answer details...',
            'theme': 'light'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify values in settings DB
        sets = database.get_all_settings()
        self.assertEqual(sets.get('bot_name'), 'CampusAssist Pro')
        self.assertEqual(sets.get('theme'), 'light')

    def test_csv_management_faq_crud(self):
        """Verifies manual CRUD actions, duplicate checking, search filtering, and CSV syncing."""
        self.login_admin()
        
        # 1. Add manual FAQ via new form route
        response = self.client.post('/admin/csv_management/faq/save', data={
            'faq_id': '',
            'category': 'PlacementTest',
            'question': 'What is the placement test criteria?',
            'answer': 'Must have at least 7.5 CGPA and no backlogs.'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'FAQ Added Successfully.', response.data)
        
        # Verify in SQLite DB
        faqs = database.get_all_faqs()
        matching = [f for f in faqs if f['question'] == 'What is the placement test criteria?']
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]['answer'], 'Must have at least 7.5 CGPA and no backlogs.')
        self.assertEqual(matching[0]['category'], 'PlacementTest')
        faq_id = matching[0]['id']
        
        # 2. Verify duplicate question prevention
        response = self.client.post('/admin/csv_management/faq/save', data={
            'faq_id': '',
            'category': 'PlacementTest',
            'question': 'What is the placement test criteria?',
            'answer': 'Duplicate question answer.'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Question already exists.', response.data)
        
        # 3. Edit manual FAQ
        response = self.client.post('/admin/csv_management/faq/save', data={
            'faq_id': str(faq_id),
            'category': 'PlacementTestUpdated',
            'question': 'What is the placement test criteria updated?',
            'answer': 'Must have at least 8.0 CGPA.'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'FAQ Updated Successfully.', response.data)
        
        # Verify changes in DB
        faqs = database.get_all_faqs()
        matching = [f for f in faqs if f['id'] == faq_id]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]['question'], 'What is the placement test criteria updated?')
        self.assertEqual(matching[0]['answer'], 'Must have at least 8.0 CGPA.')
        self.assertEqual(matching[0]['category'], 'PlacementTestUpdated')
        
        # 4. Search filter test on GET csv_management
        response = self.client.get('/admin/csv_management?search=PlacementTestUpdated')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'PlacementTestUpdated', response.data)
        self.assertIn(b'What is the placement test criteria updated?', response.data)
        
        # 5. Delete manual FAQ
        response = self.client.post(f'/admin/csv_management/faq/delete/{faq_id}', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'FAQ deleted successfully.', response.data)
        
        # Verify removed from DB
        faqs = database.get_all_faqs()
        matching = [f for f in faqs if f['id'] == faq_id]
        self.assertEqual(len(matching), 0)

if __name__ == "__main__":
    unittest.main()
