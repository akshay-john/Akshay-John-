import unittest
import os
import json
import time
import sqlite3
import database
import chatbot
import local_nlp

class TestNewChatbotFeatures(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Ensure database is initialized
        database.init_db()
        
    def test_faq_crud_operations(self):
        # 1. Add FAQ
        question = "What is the secret code of XYZ?"
        answer = "The secret code is 42."
        category = "General"
        
        success = database.save_faq(question, answer, category)
        self.assertTrue(success)
        
        # Verify in DB
        faqs = database.get_all_faqs()
        matching = [f for f in faqs if f["question"] == question]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]["answer"], answer)
        faq_id = matching[0]["id"]
        
        # 2. Update FAQ
        new_answer = "The secret code is updated to 99."
        success = database.save_faq(question, new_answer, category)
        self.assertTrue(success)
        
        faqs = database.get_all_faqs()
        matching = [f for f in faqs if f["question"] == question]
        self.assertEqual(matching[0]["answer"], new_answer)
        
        # 3. Delete FAQ
        success = database.delete_faq(faq_id)
        self.assertTrue(success)
        
        faqs = database.get_all_faqs()
        matching = [f for f in faqs if f["question"] == question]
        self.assertEqual(len(matching), 0)
        
    def test_conversation_logging_and_rating(self):
        import uuid
        session_id = f"test_user_session_{uuid.uuid4()}"
        sender = "bot"
        message = "Test message content"
        intent = "test_intent"
        confidence = 0.99
        response_time = 0.123
        
        # Log message
        msg_id = database.log_chat_message(session_id, sender, message, intent, confidence, response_time)
        self.assertIsNotNone(msg_id)
        
        # Verify logged message
        history = database.get_session_chat_history(session_id)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["message"], message)
        self.assertEqual(history[0]["feedback_rating"], 0)
        
        # Rate message (👍)
        success = database.rate_chat_message(msg_id, 1)
        self.assertTrue(success)
        
        # Verify rating
        history = database.get_session_chat_history(session_id)
        self.assertEqual(history[0]["feedback_rating"], 1)
        
    def test_persistent_session_context(self):
        session_id = "context_test_session"
        context_data = {
            "user_name": "Roshan",
            "last_topic": "fees",
            "last_intent": "fees_scholarships"
        }
        
        # Save context
        success = database.save_session_context(session_id, context_data)
        self.assertTrue(success)
        
        # Read context
        loaded_context = database.get_session_context(session_id)
        self.assertEqual(loaded_context.get("user_name"), "Roshan")
        self.assertEqual(loaded_context.get("last_topic"), "fees")
        
    def test_analytics_generation(self):
        # Generate some mock chat logs
        database.log_chat_message("analyt_sess_1", "user", "Hello", "greetings", 1.0, 0.0)
        database.log_chat_message("analyt_sess_1", "bot", "Hi there", "greetings", 1.0, 0.05)
        database.log_chat_message("analyt_sess_2", "user", "What is the fee?", "fees_scholarships", 0.8, 0.0)
        
        # Get analytics
        data = database.get_analytics_data()
        self.assertIn("total_users", data)
        self.assertIn("total_conversations", data)
        self.assertIn("avg_response_time", data)
        self.assertIn("top_intents", data)
        self.assertGreater(data["total_users"], 0)

    def test_nlp_synonym_resolution(self):
        # Test synonyms MCA fee -> fees_scholarships
        nlp = local_nlp.LocalNLP()
        
        mca_fee_res = nlp.match("What is MCA fee?")
        self.assertEqual(mca_fee_res["tag"], "fees_scholarships")
        
        how_much_res = nlp.match("How much is MCA fee?")
        self.assertEqual(how_much_res["tag"], "fees_scholarships")
        
        course_fee_res = nlp.match("Tell me course fee")
        self.assertEqual(course_fee_res["tag"], "fees_scholarships")
        
        sem_fee_res = nlp.match("Semester fee")
        self.assertEqual(sem_fee_res["tag"], "fees_scholarships")

if __name__ == "__main__":
    unittest.main()
