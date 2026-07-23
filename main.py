import time
import uuid
import io
import csv
import re
from flask import Flask, render_template, request, session, jsonify, abort, redirect, url_for
from flask_cors import CORS
from functools import wraps

# Import project files
import config
import chatbot
import database
from admin import admin_bp

app = Flask(__name__)
app.secret_key = "xyz_college_secret_session_key_for_flask_sessions"
CORS(app)  # Enable CORS for potential external integrations
app.register_blueprint(admin_bp, url_prefix="/admin")

# Helper function to sanitize text input to prevent XSS
def clean_input(text):
    if not text:
        return ""
    # Remove basic script tags and HTML elements to avoid XSS injection
    clean = re.sub(r'<script.*?>.*?</script>', '', text, flags=re.IGNORECASE)
    clean = re.sub(r'<[^>]*>', '', clean)
    return clean.strip()

@app.route("/")
def home():
    # Store a unique session ID for the user's web session
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    bot_settings = database.get_all_settings()
    return render_template("index.html", settings=bot_settings)

@app.route("/get")
def get_bot_response():
    user_text = request.args.get('msg', '').strip()
    session_id = session.get("session_id", "web_session")
    
    # XSS Sanitization
    user_text = clean_input(user_text)
    if not user_text:
        return "Please type a valid message!"
        
    # Process the query using chatbot orchestrator
    response = chatbot.process_query(session_id, user_text)
    
    # Introduce a slight realistic typing delay
    time.sleep(0.3)
    return str(response)

@app.route("/whatsapp", methods=['POST'])
def whatsapp_webhook():
    """Twilio WhatsApp webhook endpoint with media attachment support."""
    try:
        from twilio.twiml.messaging_response import MessagingResponse
    except ImportError:
        return "Twilio package not installed", 500
        
    incoming_msg = request.values.get('Body', '').strip()
    sender = request.values.get('From', 'whatsapp_user')
    
    # Sanitize
    incoming_msg = clean_input(incoming_msg)
    print(f"Received WhatsApp message from {sender}: {incoming_msg}")
    
    # Generate bot response
    bot_response = chatbot.process_query(session_id=sender, user_text=incoming_msg)
    
    # Create Twilio TwiML Response
    resp = MessagingResponse()
    msg = resp.message()
    
    # Clean debug prefix from WhatsApp output for cleaner user experience
    clean_response = re.sub(r'^\[Confidence:.*?\].*?\n\n', '', bot_response, flags=re.DOTALL)
    msg.body(clean_response)
    
    # Extract file attachment if response links to one of our static documents
    # Example link format: http://127.0.0.1:5000/static/documents/admission_form.pdf
    doc_match = re.search(r'/static/documents/[\w\-.]+\.pdf', bot_response)
    if doc_match:
        relative_url = doc_match.group(0)
        # Construct absolute URL using request url root
        absolute_media_url = request.url_root.rstrip('/') + relative_url
        msg.media(absolute_media_url)
        print(f"Attached WhatsApp media: {absolute_media_url}")
        
    return str(resp)


@app.route("/api/rate_message", methods=["POST"])
def api_rate_message():
    """Records 👍 / 👎 answer helpfulness feedback. (Public endpoint)"""
    data = request.json or {}
    msg_id = data.get("message_id")
    rating = data.get("rating") # 1 (up) or -1 (down)
    
    if not msg_id or rating is None:
        return jsonify({"success": False, "message": "message_id and rating are required."}), 400
        
    try:
        rating_int = int(rating)
        if rating_int not in [1, -1, 0]:
            return jsonify({"success": False, "message": "Invalid rating value."}), 400
            
        success = database.rate_chat_message(msg_id, rating_int)
        if success:
            return jsonify({"success": True, "message": "Helpfulness rating recorded."})
        return jsonify({"success": False, "message": "Message ID not found or rating unchanged."}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


if __name__ == "__main__":
    print(f"Starting College Helpdesk Chatbot Server on port {config.PORT}...")
    app.run(host="0.0.0.0", port=config.PORT, debug=(config.FLASK_ENV == "development"))
