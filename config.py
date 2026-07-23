import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Web Server Configurations
FLASK_ENV = os.getenv("FLASK_ENV", "development")
PORT = int(os.getenv("PORT", 5000))

# OpenAI Credentials
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Dialogflow Credentials
DIALOGFLOW_PROJECT_ID = os.getenv("DIALOGFLOW_PROJECT_ID", "")
GOOGLE_APPLICATION_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")

# Twilio Credentials for WhatsApp
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")

# Admin Credentials
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# Check if environment is configured properly
IS_OPENAI_CONFIGURED = bool(OPENAI_API_KEY and "your_openai_api_key" not in OPENAI_API_KEY)
IS_DIALOGFLOW_CONFIGURED = bool(
    DIALOGFLOW_PROJECT_ID 
    and GOOGLE_APPLICATION_CREDENTIALS 
    and os.path.exists(GOOGLE_APPLICATION_CREDENTIALS)
)
IS_TWILIO_CONFIGURED = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN)
