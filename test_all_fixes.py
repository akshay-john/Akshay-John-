import sys
import os
import chatbot
import database

def run_tests():
    print("=" * 60)
    print("RUNNING AUTOMATED VERIFICATION OF ALL BUGFIXES")
    print("=" * 60)
    
    # 1. Clean up any previous test FAQ
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM faqs WHERE question = ?", ("What is the AI Lab timing?",))
    conn.commit()
    conn.close()
    
    # Force reload database dataset
    chatbot.local_nlp_classifier.clear_cache()
    
    print("\n--- Test 1: Adding a new FAQ and testing immediate query matching ---")
    question = "What is the AI Lab timing?"
    answer = "The AI Lab is open from 9 AM to 5 PM."
    category = "Lab Timings"
    
    print(f"Adding FAQ: '{question}' -> '{answer}'")
    success = database.save_faq(question, answer, category)
    if not success:
        print("FAIL: Could not save FAQ to SQLite database.")
        sys.exit(1)
        
    print("Verifying college_data.csv updated...")
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dataset', 'college_data.csv')
    if not os.path.exists(csv_path):
        print("FAIL: college_data.csv does not exist on disk!")
        sys.exit(1)
        
    found_in_csv = False
    import csv
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("question") == question:
                found_in_csv = True
                break
                
    if found_in_csv:
        print("PASS: FAQ successfully written to college_data.csv.")
    else:
        print("FAIL: FAQ not found in college_data.csv.")
        sys.exit(1)
        
    print("Querying chatbot immediately without server restart...")
    res = chatbot.process_query("test_session_dynamic", question)
    print(f"Chatbot response: {res}")
    
    if "9 AM to 5 PM" in res:
        print("PASS: Chatbot successfully and immediately answered the new FAQ!")
    else:
        print("FAIL: Chatbot did not return the correct response for the new FAQ.")
        sys.exit(1)
        
    print("\n--- Test 2: Testing single-word query 'gym' ---")
    res_gym = chatbot.process_query("test_session_dynamic", "gym")
    print(f"Chatbot response for 'gym': {res_gym}")
    if "gym" in res_gym.lower() and ("hour" in res_gym.lower() or "time" in res_gym.lower() or "timing" in res_gym.lower() or "6:00 am" in res_gym.lower()):
        print("PASS: Single-word query 'gym' matched the Gym Timing FAQ.")
    else:
        print("FAIL: Single-word query 'gym' failed to match correctly.")
        sys.exit(1)
        
    print("\n--- Test 3: Testing single-word query 'library' ---")
    res_lib = chatbot.process_query("test_session_dynamic", "library")
    print(f"Chatbot response for 'library': {res_lib}")
    if "library" in res_lib.lower() and ("hour" in res_lib.lower() or "time" in res_lib.lower() or "timing" in res_lib.lower() or "open" in res_lib.lower() or "9 am" in res_lib.lower()):
        print("PASS: Single-word query 'library' matched the Library Timing FAQ.")
    else:
        print("FAIL: Single-word query 'library' failed to match correctly.")
        sys.exit(1)

    # Clean up test FAQ
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM faqs WHERE question = ?", (question,))
    conn.commit()
    conn.close()
    
    # Reload again to restore database state
    chatbot.local_nlp_classifier.clear_cache()
    
    print("\n" + "=" * 60)
    print("ALL AUTOMATED TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)
    sys.exit(0)

if __name__ == "__main__":
    run_tests()
