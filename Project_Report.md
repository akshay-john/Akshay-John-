# PROJECT REPORT: AI Chatbot for College Helpdesk

**Group Number:** Group 1  
**Project Title:** XYZ CampusAssist - Intelligent College Helpdesk Chatbot  
**Target Users:** Students, Faculty, and Admin Staff  
**Core Technologies:** Python, OpenAI API, Dialogflow, SQLite, Flask, Twilio WhatsApp API  

---

## 1. Executive Summary
The **XYZ CampusAssist College Helpdesk Chatbot** is a hybrid conversational intelligence platform designed to automate and streamline student communication. Academic institutions process hundreds of repetitive queries daily regarding schedules, syllabus guidelines, marks, and attendance status. 

This project implements a multi-channel chatbot (accessible via a responsive Web portal and WhatsApp) that automates FAQs, provides instantaneous text and voice responses, enables voice-to-text dictation, and directly queries a backend database for personalized student attendance percentages and class timetables. By merging structured Intent recognition (via Google Dialogflow) and Generative LLMs (via OpenAI GPT), it delivers highly accurate responses for administrative records and conversational flexibility for general queries.

---

## 2. Problem Statement & Objectives
### The Problem
Traditional college helpdesks rely on manual support systems (email, phone, or in-person visits). This leads to:
* Long response wait times for students.
* Overhead load on administrative staff for routine questions (e.g., "What is the Monday schedule?", "What is my attendance?").
* Lack of 24/7 support.
* Inaccessible information on mobile channels like WhatsApp.

### Project Objectives
1. **Automate Frequently Asked Questions (FAQs):** Instantly resolve general admission, course, and campus queries.
2. **Structured Query Integration:** Enable real-time fetching of student-specific data (attendance, timetables) securely from a relational database.
3. **Multi-Modal Support:** Provide dual text and voice capabilities (speech recognition input and audio synthesization output).
4. **WhatsApp Accessibility:** Integrate Twilio WhatsApp API to provide on-the-go query resolution.
5. **Hybrid AI Engine:** Combine Dialogflow's predictable NLU intents with OpenAI's semantic parsing for robust fallbacks.

---

## 3. System Architecture & Data Flow

The architecture operates on a **client-middleware-service** model, illustrated below:

```
                  +-----------------------------------+
                  |            Student                |
                  |     (Web App / WhatsApp)          |
                  +-----------------+-----------------+
                                    |
                            (JSON / Webhook)
                                    v
                  +-----------------+-----------------+
                  |      Flask Server Backend         |
                  |           (Python)                |
                  +--------+----------------+---------+
                           |                |
             +-------------+                +---------------+
             | Intent Route Check                           | (Fallback)
             v                                              v
+------------+------------+                   +-------------+-------------+
|    Dialogflow Engine    |                   |      OpenAI API (GPT)     |
| (Structured Intent / NLU)|                  |  (Generative FAQ Fallback)|
+------------+------------+                   +---------------------------+
             |
   (If DB Intent Triggered)
             v
+------------+------------+
|      SQLite Database     |
| (Attendance & Timetable) |
+-------------------------+
```

### Detailed Query Life Cycle:
1. **Query Input:** A student submits a query (e.g., "Show attendance for 101" or "Where is the college located?") via the web interface (text/voice) or WhatsApp.
2. **Intent Detection:** The Flask backend routes the query to the **Dialogflow Engine**:
   * **Database Intent Matched:** If the intent is classified as `get_attendance` or `get_timetable`, parameters (`student_id`, `branch`, `day`) are extracted.
   * **Static FAQ Matched:** If Dialogflow matches a predefined static FAQ (e.g., course details), it returns the response immediately.
   * **No Match (Fallback):** If the query doesn't match predefined rules, Dialogflow triggers a `Fallback Intent`.
3. **Database Processing:** For DB intents, the system queries the SQLite database, formats the retrieved rows, and generates a response.
4. **OpenAI Fallback Processing:** For fallbacks, the system calls the **OpenAI GPT API** with a custom system prompt injected with the college’s context (`intents.json`). GPT formulates an intelligent, human-like response.
5. **Output Generation:** The response is returned to the client. The Web UI renders the text (parsing Markdown) and synthesizes audio voice output if enabled. The WhatsApp endpoint outputs standard text via Twilio.

---

## 4. Database Design (SQLite)
To support timetables and attendance, we designed three relational tables in SQLite (`college_helpdesk.db`):

### Entity Relationship & Tables Schema:

#### 1. `students` Table
Stores basic student records.
* `student_id` (TEXT, Primary Key): Unique student identification.
* `name` (TEXT): Full name of the student.
* `roll_no` (TEXT, Unique): Academic roll identifier.
* `branch` (TEXT): Engineering stream (e.g., Computer Science).
* `semester` (INTEGER): Current semester.
* `email` (TEXT): College email.

#### 2. `attendance` Table
Tracks student subject attendance percentage.
* `id` (INTEGER, Primary Key Auto-increment)
* `student_id` (TEXT, Foreign Key -> `students.student_id`)
* `subject` (TEXT): Course name.
* `total_classes` (INTEGER): Total lectures conducted.
* `classes_attended` (INTEGER): Attendance count.
* `percentage` (REAL): Calculated attendance percentage.

#### 3. `timetable` Table
Schedules for branches across semesters.
* `id` (INTEGER, Primary Key Auto-increment)
* `branch` (TEXT): Engineering stream.
* `semester` (INTEGER): Semester index.
* `day_of_week` (TEXT): Day (e.g., Monday, Tuesday).
* `subject` (TEXT): Class subject.
* `time_slot` (TEXT): Session duration (e.g., 09:00 AM - 10:00 AM).
* `room_no` (TEXT): Location indicator (e.g., Room 301, Lab 2).

---

## 5. Technology Stack Comparison

| Technology | Role in Chatbot | Key Benefit | Fallback Strategy |
| :--- | :--- | :--- | :--- |
| **Python / Flask** | Backend Web Framework | Lightweight, modular routing, handles API payloads and SQLite operations. | Revert to local WSGI wrapper. |
| **Dialogflow ES** | NLU / Intent Processing | Robust entity extraction (extracts parameters like dates and numbers). | Local Keras model / Keyword matcher. |
| **OpenAI GPT API** | Generative FAQ Fallback | Responds intelligently to unscripted questions using contextual prompts. | Static "out of office" responses. |
| **Twilio API** | WhatsApp Gateway | Handles SMS/WhatsApp protocol mappings automatically. | Web client fallback. |
| **HTML5 Web Speech** | Speech-to-Text & Text-to-Speech | Offline client-side audio rendering without paying for expensive audio APIs. | Standalone text input/output. |

---

## 6. Implementation & Code Structure
The implementation is divided into clean, decoupled files:

* [requirements.txt](file:///D:/Download_D/College_Helpdesk_Chatbot_Updated/College_Helpdesk_Chatbot_Updated/requirements.txt): Declares python packages (`openai`, `google-cloud-dialogflow`, `twilio`, `python-dotenv`).
* [config.py](file:///D:/Download_D/College_Helpdesk_Chatbot_Updated/College_Helpdesk_Chatbot_Updated/config.py): Manages API keys, file states, and offline toggles dynamically.
* [database.py](file:///D:/Download_D/College_Helpdesk_Chatbot_Updated/College_Helpdesk_Chatbot_Updated/database.py): Houses the schema definition and database connections.
* [db_seed.py](file:///D:/Download_D/College_Helpdesk_Chatbot_Updated/College_Helpdesk_Chatbot_Updated/db_seed.py): Seeds sample data for immediate test functionality.
* [chatbot.py](file:///D:/Download_D/College_Helpdesk_Chatbot_Updated/College_Helpdesk_Chatbot_Updated/chatbot.py): Contains the core NLP decision tree, integrating Dialogflow, local Keras fallback, and OpenAI fallbacks.
* [main.py](file:///D:/Download_D/College_Helpdesk_Chatbot_Updated/College_Helpdesk_Chatbot_Updated/main.py): Exposes endpoints for the Web UI (`/get`) and WhatsApp webhook (`/whatsapp`).
* [templates/index.html](file:///D:/Download_D/College_Helpdesk_Chatbot_Updated/College_Helpdesk_Chatbot_Updated/templates/index.html): Houses the high-fidelity web dashboard featuring suggestions and Web Speech APIs.

---

## 7. Step-by-Step Setup & Configuration Guide

### 1. Environment Preparation
Clone the codebase and install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Configuration Setup
Create a `.env` file in the root folder (or duplicate and modify `.env.example`):
```env
FLASK_ENV=development
PORT=5000
OPENAI_API_KEY=sk-your-openai-api-key-here
DIALOGFLOW_PROJECT_ID=your-dialogflow-project-id
GOOGLE_APPLICATION_CREDENTIALS=your-google-creds.json
```

### 3. Database Initialization
Seed the SQLite database with sample records:
```bash
python db_seed.py
```

### 4. Running the Chatbot
Start the Flask local development server:
```bash
python main.py
```
Open a browser and navigate to `http://127.0.0.1:5000`.

### 5. Setting up WhatsApp Integration (Twilio)
To link the chatbot to WhatsApp:
1. Sign up for a free Twilio account.
2. In the Twilio Console, go to **Messaging > Try it Out > Send a WhatsApp Message** to enable the WhatsApp Sandbox.
3. Start a secure tunnel to expose your local server to the internet using **ngrok**:
   ```bash
   ngrok http 5000
   ```
4. Copy the public HTTPS URL generated by ngrok (e.g., `https://xxxx-xx.ngrok-free.app`).
5. In your Twilio Sandbox Settings, paste this URL into the field **"WHEN A MESSAGE COMES IN"** and append `/whatsapp` (e.g., `https://xxxx-xx.ngrok-free.app/whatsapp`). Select HTTP POST.
6. Save settings. Send messages to the Twilio sandbox phone number to chat directly from WhatsApp!
