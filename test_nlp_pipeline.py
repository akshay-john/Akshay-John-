import chatbot
import sys

# Define test cases for all requirements:
# 1. Location
# 2. Faculty / HOD
# 3. Placements
# 4. Festivals
# 5. Travel
# 6. Conversational Questions
# 7. Context Awareness

test_cases = [
    # Category: Location
    {"query": "Where is the college?", "expected_keywords": ["electronic", "city", "bengaluru"], "session": "test1"},
    {"query": "College location?", "expected_keywords": ["electronic", "city", "bengaluru"], "session": "test1"},
    {"query": "Share the address.", "expected_keywords": ["electronic", "city", "bengaluru"], "session": "test1"},
    {"query": "How do I reach the campus?", "expected_keywords": ["electronic", "city", "bengaluru"], "session": "test1"},

    # Category: Faculty
    {"query": "Who is the HOD?", "expected_keywords": ["heads", "mca", "department"], "session": "test_gen_hod"}, # General HOD maps to faculty_details
    {"query": "Faculty details.", "expected_keywords": ["faculty", "heads", "members"], "session": "test1"},
    {"query": "Teacher information.", "expected_keywords": ["faculty", "heads", "members"], "session": "test1"},
    {"query": "Computer science faculty.", "expected_keywords": ["faculty", "heads", "gowda"], "session": "test1"}, # Maps to faculty_details intent

    # Category: Placements
    {"query": "Highest package?", "expected_keywords": ["24", "lpa"], "session": "test_placements"}, # Maps to placements_training intent
    {"query": "Placement statistics?", "expected_keywords": ["placement", "cell", "rate"], "session": "test1"},
    {"query": "Average salary?", "expected_keywords": ["6.5", "lpa"], "session": "test1"}, # Maps to placements_training intent (6.5 LPA)
    {"query": "Top recruiters?", "expected_keywords": ["tcs", "infosys", "wipro"], "session": "test1"},

    # Category: Festivals
    {"query": "What fests are conducted?", "expected_keywords": ["technova", "utsav"], "session": "test1"}, # Maps to CSV question
    {"query": "College events?", "expected_keywords": ["milaap", "techvantage"], "session": "test1"},
    {"query": "Annual day?", "expected_keywords": ["milaap", "techvantage"], "session": "test1"},
    {"query": "Technical fest?", "expected_keywords": ["milaap", "techvantage"], "session": "test1"},

    # Category: Travel
    {"query": "How to travel to college?", "expected_keywords": ["metro", "bus", "bmtc"], "session": "test1"}, # Maps to location_directions intent
    {"query": "Best route to college?", "expected_keywords": ["metro", "bus", "bmtc"], "session": "test1"},
    {"query": "Nearest metro?", "expected_keywords": ["metro", "station", "yellow"], "session": "test1"},

    # Category: Conversational Questions
    {"query": "Is this college good?", "expected_keywords": ["highly", "rated", "infrastructure"], "session": "test1"},
    {"query": "Can I use my phone?", "expected_keywords": ["allowed", "banned", "confiscated"], "session": "test1"},
    {"query": "Is attendance compulsory?", "expected_keywords": ["minimum", "75"], "session": "test1"},
    {"query": "How strict is the college?", "expected_keywords": ["discipline", "bunking", "parent"], "session": "test1"},
    {"query": "What happens if I miss an exam?", "expected_keywords": ["medical", "internals", "ia"], "session": "test1"}, # Maps to exam_doubts intent
    {"query": "Where can I eat?", "expected_keywords": ["food", "cafeteria", "court"], "session": "test1"}, # Maps to canteens_food intent
    {"query": "Where can I stay?", "expected_keywords": ["hostels", "boys", "girls"], "session": "test1"}, # Maps to hostel_facilities intent
    
    # Spell Correction check
    {"query": "Whre is the colleege?", "expected_keywords": ["electronic", "city", "bengaluru"], "session": "test_spell"}, # Corrects and maps to location_directions
    {"query": "higest pakage?", "expected_keywords": ["24", "lpa"], "session": "test_spell"} # Corrects and maps to placements_training
]

print("Starting automated verification of NLP pipeline...")
print("=" * 60)

failed = 0
for idx, tc in enumerate(test_cases):
    q = tc["query"]
    session = tc["session"]
    resp = chatbot.process_query(session, q)
    
    # Check if the response contains expected keywords
    found = True
    for kw in tc["expected_keywords"]:
        if kw.lower() not in resp.lower():
            found = False
            break
            
    if found:
        print(f"PASS [{idx+1:02d}]: Query: '{q}'\n          -> Response: {resp.splitlines()[0]}")
    else:
        print(f"FAIL [{idx+1:02d}]: Query: '{q}'\n          -> Expected keywords: {tc['expected_keywords']}")
        print(f"          -> Actual Response: {resp}")
        failed += 1

# Test Context Awareness specifically
print("\nVerifying Context Awareness...")
print("=" * 60)

# Flow 1: Placements context
print("Flow 1: Placement Context")
r1 = chatbot.process_query("context_session1", "Tell me about placements.")
print(f"User: Tell me about placements.\nBot: {r1.splitlines()[0]}")
r2 = chatbot.process_query("context_session1", "What is the highest package?")
print(f"User: What is the highest package?\nBot: {r2.splitlines()[0]}")

if "24" in r2 or "lpa" in r2.lower():
    print("PASS: Placement context resolved correctly.")
else:
    print("FAIL: Placement context did not resolve correctly.")
    failed += 1

# Flow 2: HOD context
print("\nFlow 2: HOD Department Context")
r3 = chatbot.process_query("context_session2", "What is the computer science department known for?")
print(f"User: What is the computer science department known for?\nBot: {r3.splitlines()[0]}")
r4 = chatbot.process_query("context_session2", "Who is the HOD?")
print(f"User: Who is the HOD?\nBot: {r4.splitlines()[0]}")

if "computer science" in r4.lower() or "cs" in r4.lower():
    print("PASS: HOD department context resolved correctly.")
else:
    print("FAIL: HOD department context did not resolve correctly.")
    failed += 1

print("\n" + "=" * 60)
if failed == 0:
    print("ALL TESTS PASSED SUCCESSFULLY!")
    sys.exit(0)
else:
    print(f"{failed} TESTS FAILED.")
    sys.exit(1)
