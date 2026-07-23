import os
import random
import json
import pickle
import numpy as np
import csv
import time
import re

# Import project modules
import config
import database

# Initialize lightweight local NLP matcher
from local_nlp import LocalNLP
local_nlp_classifier = LocalNLP()

# Global state managers for conversational tracking
session_feedback_states = {}
session_contexts = {}

def resolve_context(session_id, query_text):
    """
    Refines ambiguous queries based on the session's conversational history.
    """
    if session_id not in session_contexts:
        session_contexts[session_id] = {}
        
    context = session_contexts[session_id]
    query_lower = query_text.lower().strip()
    
    # 1. HOD Query Refinement
    if "hod" in query_lower and not any(d in query_lower for d in ["mca", "computer science", "cs", "cse", "information technology", "it", "electronics"]):
        last_dept = context.get("last_department")
        if last_dept:
            query_text = f"{query_text} of {last_dept}"
            
    # 2. Placement Query Refinement
    placement_indicators = ["highest package", "average package", "placement statistics", "top recruiters", "average salary", "highest salary"]
    if any(pw in query_lower for pw in placement_indicators) and not any(p in query_lower for p in ["placement", "job", "career"]):
        if context.get("last_topic") == "placements":
            query_text = f"{query_text} placement"
            
    # 3. Hostel Fee Refinement (Context Memory)
    if any(hw in query_lower for hw in ["hostel", "pg"]) and not any(fw in query_lower for fw in ["fee", "charge", "cost", "price", "rent"]):
        if context.get("last_topic") == "fees" or context.get("last_intent") == "fees_scholarships":
            query_text = f"{query_text} fee"
            
    return query_text

def update_context(session_id, intent, tag_or_question, query_text):
    """
    Updates session conversational context with current query topics and departments.
    """
    if session_id not in session_contexts:
        session_contexts[session_id] = {}
        
    context = session_contexts[session_id]
    query_lower = query_text.lower().strip()
    
    # Track department
    if any(d in query_lower for d in ["computer science", "cs", "cse"]):
        context["last_department"] = "Computer Science"
    elif "mca" in query_lower:
        context["last_department"] = "MCA"
    elif any(d in query_lower for d in ["information technology", "it"]):
        context["last_department"] = "Information Technology"
    elif "electronics" in query_lower:
        context["last_department"] = "Electronics Department"
        
    # Track topic
    if intent == "placements_training" or tag_or_question == "placements_training":
        context["last_topic"] = "placements"
    elif intent == "attendance_rules" or tag_or_question == "attendance_rules" or intent == "get_attendance":
        context["last_topic"] = "attendance"
    elif intent == "college_timings" or tag_or_question == "college_timings" or intent == "get_timetable":
        context["last_topic"] = "timetable"
    elif intent == "hostel_facilities" or tag_or_question == "hostel_facilities":
        context["last_topic"] = "hostel"
    elif intent == "canteens_food" or tag_or_question == "canteens_food":
        context["last_topic"] = "canteen"
    elif intent == "fees_scholarships" or tag_or_question == "fees_scholarships":
        context["last_topic"] = "fees"
    elif intent == "csv_match" and tag_or_question:
        q_lower = tag_or_question.lower()
        if any(pw in q_lower for pw in ["placement", "package", "salary", "recruit"]):
            context["last_topic"] = "placements"
        elif "attendance" in q_lower:
            context["last_topic"] = "attendance"
        elif "timetable" in q_lower or "schedule" in q_lower:
            context["last_topic"] = "timetable"
        elif any(hw in q_lower for hw in ["hostel", "pg", "accommodation"]):
            context["last_topic"] = "hostel"
        elif any(cw in q_lower for cw in ["canteen", "food", "eat"]):
            context["last_topic"] = "canteen"
        elif any(fw in q_lower for fw in ["fee", "cost", "scholarship"]):
            context["last_topic"] = "fees"

# Load original TF model and pickle data for local FAQ fallback (maintained for backwards compatibility)
LOCAL_MODEL_AVAILABLE = False

def predict_local_intent(query):
    return "invalid", 0.0

# Dialogflow Intent Detector
def detect_dialogflow_intent(session_id, text, language_code="en"):
    """Returns detected intent, confidence, parameters, and fulfillment text."""
    if not config.IS_DIALOGFLOW_CONFIGURED:
        return None
        
    try:
        from google.cloud import dialogflow_v2 as dialogflow
        session_client = dialogflow.SessionsClient()
        session = session_client.session_path(config.DIALOGFLOW_PROJECT_ID, session_id)
        
        text_input = dialogflow.TextInput(text=text, language_code=language_code)
        query_input = dialogflow.QueryInput(text=text_input)
        
        response = session_client.detect_intent(
            request={"session": session, "query_input": query_input}
        )
        
        query_result = response.query_result
        parameters = {}
        if query_result.parameters:
            parameters = dict(query_result.parameters)
            
        return {
            "intent": query_result.intent.display_name,
            "confidence": query_result.intent_detection_confidence,
            "parameters": parameters,
            "fulfillment_text": query_result.fulfillment_text,
            "is_fallback": query_result.intent.is_fallback,
            "match_source": "Dialogflow API"
        }
    except Exception as e:
        print(f"Dialogflow API Error: {e}")
        return None

def mock_dialogflow_intent(text):
    """Fallback router (maintained for backward-compatibility structure)."""
    # This mock method is kept but process_query will run direct pipeline check
    match = local_nlp_classifier.match(text)
    match_type = match["type"]
    
    if match_type == "intent":
        return {
            "intent": match["tag"],
            "confidence": match["score"],
            "parameters": {},
            "fulfillment_text": match["response"],
            "is_fallback": False,
            "match_source": "NLP Intent Classification"
        }
    elif match_type == "csv":
        return {
            "intent": "csv_match",
            "confidence": match["score"],
            "parameters": {"csv_question": match["tag"]},
            "fulfillment_text": match["response"],
            "is_fallback": False,
            "match_source": "Semantic CSV Match"
        }
    else:
        return {
            "intent": "Default Fallback Intent",
            "confidence": match["score"],
            "parameters": {},
            "fulfillment_text": "",
            "is_fallback": True,
            "match_source": "Fallback Response"
        }

# OpenAI GPT Fallback Handler
def query_openai_fallback(user_query):
    if not config.IS_OPENAI_CONFIGURED:
        return (
            "I'm currently running in offline mode and couldn't match your question with our database. "
            "You can ask me about admissions, fees, placements, scholarships, fests, timetables, attendance, or departments! "
            "For other inquiries, please contact the admin office at +91-80-28521234."
        )
        
    try:
        from openai import OpenAI
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        
        # Load local intents.json to provide context about the college to the GPT model
        college_context = ""
        intents_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'intents.json')
        if os.path.exists(intents_path):
            with open(intents_path, 'r') as file:
                intents_data = json.load(file)
                faqs = []
                for intent in intents_data.get("intents", []):
                    if intent["tag"] not in ["greetings", "goodbye", "invalid", "thanks"]:
                        q_sample = intent["patterns"][0] if intent["patterns"] else ""
                        a_sample = intent["responses"][0] if intent["responses"] else ""
                        faqs.append(f"Q: {q_sample}\nA: {a_sample}")
                college_context = "\n\n".join(faqs)
                
        system_prompt = (
            "You are 'CampusAssist', an intelligent, helpful virtual assistant for XYZ College Bengaluru, Karnataka. "
            "Your job is to answer students' queries friendly and professional. "
            "Here is some official information about the college:\n"
            f"{college_context}\n\n"
            "If a student asks about attendance or timetables, tell them they can ask directly like "
            "'What is the attendance of student 101?' or 'What is the Monday timetable for IT Semester 6?' "
            "For general queries not in the context, answer them politely using your general knowledge, representing XYZ College professionally. "
            "Keep your responses concise, friendly, and structured (use bullet points or line breaks where appropriate)."
        )
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_query}
            ],
            max_tokens=200,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        print(f"OpenAI API Error: {e}")
        return "I'm having trouble connecting to my brain (OpenAI API). Please try asking a different question or contact the admin."

# Orchestrated Query Handler
def process_query(session_id, user_text):
    """Processes user input, detects intent, and generates a formatted response."""
    start_time = time.time()
    
    if not user_text or not user_text.strip():
        return "Please say or type something!"
        
    user_text_clean = user_text.strip()
    
    # 0. Check if user is in feedback submission flow
    if session_id in session_feedback_states:
        state_info = session_feedback_states[session_id]
        
        if user_text_clean.lower() in ["exit", "cancel", "stop", "abort"]:
            session_feedback_states.pop(session_id, None)
            return "Feedback submission has been cancelled."
            
        if state_info["state"] == "AWAITING_TYPE":
            choice = user_text_clean.lower()
            valid_types = {
                "1": "Suggestion", "suggestion": "Suggestion",
                "2": "Complaint", "complaint": "Complaint",
                "3": "Compliment", "compliment": "Compliment",
                "4": "Other", "other": "Other"
            }
            selected_type = None
            for key, val in valid_types.items():
                if key in choice:
                    selected_type = val
                    break
            
            if selected_type:
                session_feedback_states[session_id] = {
                    "state": "AWAITING_MESSAGE",
                    "type": selected_type
                }
                return f"You selected **{selected_type}**. Please type your feedback message now."
            else:
                return (
                    "I didn't quite get that. Please select the type of feedback by replying with the number or name:\n"
                    "1. Suggestion\n"
                    "2. Complaint\n"
                    "3. Compliment\n"
                    "4. Other\n\n"
                    "(Or type 'cancel' to exit)"
                )
                
        elif state_info["state"] == "AWAITING_MESSAGE":
            feedback_type = state_info["type"]
            feedback_msg = user_text_clean
            
            try:
                database.save_feedback(session_id, feedback_type, feedback_msg)
                session_feedback_states.pop(session_id, None)
                res_msg = (
                    f"**Thank you for your feedback!**\n\n"
                    f"Your **{feedback_type}** has been successfully recorded in our database:\n"
                    f"*\"{feedback_msg}\"*\n\n"
                    f"Your suggestions help improve XYZ College Bengaluru, Karnataka."
                )
                # Log feedback submission
                response_time = time.time() - start_time
                database.log_chat_message(session_id, "user", user_text_clean, "submit_feedback", 1.0, 0.0)
                database.log_chat_message(session_id, "bot", res_msg, "submit_feedback", 1.0, response_time)
                return res_msg
            except Exception as e:
                print(f"Error saving feedback: {e}")
                session_feedback_states.pop(session_id, None)
                return "Sorry, I encountered a technical issue while saving your feedback. Please try again later."

    # Load session context from database
    context = database.get_session_context(session_id)
    if not context:
        context = {}
    session_contexts[session_id] = context

    # 1. Check for Name Introduction (My name is Roshan)
    query_lower = user_text_clean.lower()
    name_patterns = [
        r"my name is ([a-zA-Z\s]+)",
        r"call me ([a-zA-Z\s]+)",
        r"i am ([a-zA-Z\s]+)"
    ]
    
    extracted_name = None
    for pattern in name_patterns:
        match = re.search(pattern, query_lower)
        if match:
            candidate = match.group(1).strip()
            # Grab first word to prevent sentence grabbing
            candidate = candidate.split()[0].capitalize()
            if candidate.lower() not in ["student", "here", "new", "seeking", "going", "ready", "a", "an", "the", "about", "to"]:
                extracted_name = candidate
                break
                
    if extracted_name:
        context["user_name"] = extracted_name
        database.save_session_context(session_id, context)
        response_text = f"Nice to meet you {extracted_name}. How can I assist you today?"
        response_time = time.time() - start_time
        database.log_chat_message(session_id, "user", user_text_clean, "name_introduction", 1.0, 0.0)
        bot_msg_id = database.log_chat_message(session_id, "bot", response_text, "name_introduction", 1.0, response_time)
        return f"[Confidence: 1.00 | Source: Session Context | MsgId: {bot_msg_id or ''}]\n\n{response_text}"
        
    # 2. Check for Name Query (What's my name?)
    if any(q in query_lower for q in ["what is my name", "whats my name", "what's my name", "who am i"]):
        if "user_name" in context:
            response_text = f"Your name is {context['user_name']}."
        else:
            response_text = "I don't know your name yet! What should I call you?"
        response_time = time.time() - start_time
        database.log_chat_message(session_id, "user", user_text_clean, "name_query", 1.0, 0.0)
        bot_msg_id = database.log_chat_message(session_id, "bot", response_text, "name_query", 1.0, response_time)
        return f"[Confidence: 1.00 | Source: Session Context | MsgId: {bot_msg_id or ''}]\n\n{response_text}"

    # Resolve context & refine follow-up questions
    user_text_resolved = resolve_context(session_id, user_text_clean)

    # 3. Priority routing: Database attendance / timetable queries
    intent = None
    confidence = 1.0
    parameters = {}
    match_source = "Database Query"
    is_fallback = False
    response_text = ""
    
    text_lower = user_text_resolved.lower().strip()
    if ("attendance" in text_lower or "present" in text_lower) and not any(k in text_lower for k in ["policy", "rule", "compulsory", "percent", "criteria", "minimum", "requirements"]):
        student_id = None
        words = text_lower.split()
        for w in words:
            clean_w = ''.join(filter(str.isdigit, w))
            if clean_w in ["101", "102", "103", "104"]:
                student_id = clean_w
                break
        intent = "get_attendance"
        parameters = {"student_id": student_id or ""}
        
    elif ("timetable" in text_lower or "schedule" in text_lower or "class today" in text_lower or "classes today" in text_lower or "schedule today" in text_lower) and not any(k in text_lower for k in ["bunk", "skip", "leave", "miss"]):
        day = "Monday"
        for d in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]:
            if d in text_lower:
                day = d.capitalize()
                break
                
        branch = "Information Technology"
        if "computer" in text_lower or "cs" in text_lower or "cse" in text_lower:
            branch = "Computer Science"
            
        semester = 6
        for s in ["1", "2", "3", "4", "5", "6", "7", "8"]:
            if f"sem {s}" in text_lower or f"semester {s}" in text_lower:
                semester = int(s)
                break
        intent = "get_timetable"
        parameters = {"day": day, "branch": branch, "semester": semester}

    # 4. Standard local NLP search if not a database query
    if not intent:
        match = local_nlp_classifier.match(user_text_resolved)
        match_type = match["type"]
        confidence = match["score"]
        intent = match["tag"]
        response_text = match["response"]
        match_source = "Exact Intent Match" if confidence == 1.0 else "Local Semantic Search"
        is_fallback = (match_type == "fallback" or match_type == "low_confidence")
        
        # 5. Dialogflow API Check
        if is_fallback:
            df_res = detect_dialogflow_intent(session_id, user_text_resolved)
            if df_res and not df_res.get("is_fallback", True):
                intent = df_res["intent"]
                confidence = df_res.get("confidence", 0.0)
                parameters = df_res.get("parameters", {})
                response_text = df_res["fulfillment_text"]
                match_source = df_res.get("match_source", "Dialogflow API")
                is_fallback = False
                
        # 6. OpenAI API Check
        if is_fallback:
            openai_res = query_openai_fallback(user_text_resolved)
            # Make sure it isn't the fallback error string
            if openai_res and not openai_res.startswith("I'm currently running in offline mode") and not openai_res.startswith("I'm having trouble connecting"):
                intent = "openai_fallback"
                confidence = 0.85
                response_text = openai_res
                match_source = "OpenAI API"
                is_fallback = False
            else:
                # 7. Fallback Response
                intent = "fallback"
                confidence = match["score"]
                bot_sets = database.get_all_settings()
                response_text = bot_sets.get("fallback_message", "I'm currently running in offline mode and couldn't match your question with our database. You can ask me about admissions, fees, placements, scholarships, fests, timetables, attendance, or departments! For other inquiries, please contact the admin office at +91-80-28521234.")
                match_source = "System Fallback"
                is_fallback = True
                # Log unanswered query in review table
                database.log_unanswered_question(user_text_clean, confidence, session_id)

    # Update context parameters
    update_context(session_id, intent, match["tag"] if (not is_fallback and 'match_type' in locals() and match_type == "csv") else None, user_text_resolved)
    context["last_intent"] = intent
    database.save_session_context(session_id, context)
    
    # Intercept feedback start
    if intent == "college_feedback":
        session_feedback_states[session_id] = {
            "state": "AWAITING_TYPE"
        }
        res_text = (
            "I would love to collect your feedback! Please select the type of feedback you want to submit:\n"
            "1. Suggestion\n"
            "2. Complaint\n"
            "3. Compliment\n"
            "4. Other\n\n"
            "Please reply with the number or the option name (or type 'cancel' to exit)."
        )
        response_time = time.time() - start_time
        database.log_chat_message(session_id, "user", user_text_clean, intent, confidence, 0.0)
        bot_msg_id = database.log_chat_message(session_id, "bot", res_text, intent, confidence, response_time)
        return f"[Confidence: {confidence:.2f} | Source: {match_source} | MsgId: {bot_msg_id or ''}]\n\n{res_text}"
    
    # Handle DB Queries
    if intent == "get_attendance":
        student_id = parameters.get("student_id")
        if not student_id:
            words = user_text_resolved.split()
            for w in words:
                clean_w = ''.join(filter(str.isdigit, w))
                if clean_w in ["101", "102", "103", "104"]:
                    student_id = clean_w
                    break
                    
        if not student_id:
            response_text = "Please provide a valid Student ID (e.g., 101, 102) to fetch attendance details."
        else:
            records = database.get_student_attendance(student_id)
            if not records:
                response_text = f"No student or attendance records found for ID '{student_id}'. Please check the student ID."
            else:
                student_name = records[0]["name"]
                roll_no = records[0]["roll_no"]
                response_lines = [f"**Attendance Report for {student_name} ({roll_no})**:\n"]
                for rec in records:
                    status_symbol = "✅" if rec["percentage"] >= 75.0 else "⚠️ (Low Attendance)"
                    response_lines.append(
                        f"- **{rec['subject']}**: {rec['classes_attended']}/{rec['total_classes']} classes "
                        f"({rec['percentage']:.1f}%) {status_symbol}"
                    )
                response_text = "\n".join(response_lines)
        
    elif intent == "get_timetable":
        day = parameters.get("day", "Monday") or "Monday"
        branch = parameters.get("branch", "Information Technology") or "Information Technology"
        semester = parameters.get("semester", 6)
        
        if isinstance(day, list):
            day = day[0] if day else "Monday"
        if isinstance(branch, list):
            branch = branch[0] if branch else "Information Technology"
        if isinstance(semester, list):
            semester = int(semester[0]) if semester else 6
        else:
            try:
                semester = int(semester)
            except:
                semester = 6
                
        slots = database.get_timetable(branch, semester, day)
        if not slots:
            response_text = f"No timetable found for {branch} (Semester {semester}) on {day}. Note: We only have classes Mon-Wed in our database."
        else:
            response_lines = [f"**Timetable for {branch} (Sem {semester}) on {day}**:\n"]
            for slot in slots:
                response_lines.append(f"⏱️ **{slot['time_slot']}**: {slot['subject']} in **{slot['room_no']}**")
            response_text = "\n".join(response_lines)

    # Log query and response in SQLite
    response_time = time.time() - start_time
    database.log_chat_message(session_id, "user", user_text_clean, intent, confidence, 0.0)
    bot_msg_id = database.log_chat_message(session_id, "bot", response_text, intent, confidence, response_time)
    
    # Prepend debugging header
    debug_header = f"[Confidence: {confidence:.2f} | Source: {match_source} | MsgId: {bot_msg_id or ''}]"
    return f"{debug_header}\n\n{response_text}"
