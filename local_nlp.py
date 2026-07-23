import re
import math
import json
import os
import csv
import difflib
import random
import time

# Import database module for dynamic FAQ fetching
import database

class LocalNLP:
    def __init__(self, intents_path=None, csv_path=None):
        if intents_path is None:
            intents_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'intents.json')
        if csv_path is None:
            csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dataset', 'college_data.csv')
            
        self.intents_path = intents_path
        self.csv_path = csv_path
        
        self.vocabulary = set()
        self.idf = {}
        
        # Documents lists:
        # Each document is: (tokens, tag_or_question, responses, is_csv, original_string)
        self.documents = []
        self.doc_vectors = []
        
        # Query Cache for Performance
        self.cache = {}
        
        # Initialize rules
        self.init_nlp_rules()
        self.load_datasets()

    def clear_cache(self):
        """Clears search cache and reloads datasets from DB/JSON."""
        self.cache.clear()
        self.documents.clear()
        self.doc_vectors.clear()
        self.load_datasets()
        print("Reload complete")
        print("NLP rebuilt")

    def init_nlp_rules(self):
        # Phrase replacements
        self.phrase_replacements = {
            "computer science": "computer_science",
            "information technology": "information_technology",
            "electronics & communication": "electronics",
            "electronics and communication": "electronics",
            "electronics department": "electronics",
            "cs": "computer_science",
            "cse": "computer_science",
            "it": "information_technology",
            "ece": "electronics",
            
            "where is the college": "location",
            "where is college": "location",
            "college location": "location",
            "share the address": "location",
            "how do i reach": "location travel",
            "how to travel": "travel",
            "best route": "travel",
            "nearest metro": "travel",
            "which bus goes to": "travel",
            "highest package": "placement highest",
            "placement statistics": "placement",
            "average salary": "placement average",
            "top recruiters": "placement recruiters",
            "what fests": "fest",
            "college events": "fest",
            "annual day": "fest",
            "technical fest": "fest",
            "is this college good": "college quality",
            "can i use my phone": "phone policy",
            "can i use mobile phone": "phone policy",
            "is attendance compulsory": "attendance rules",
            "how strict is the college": "strictness_college",
            "is the college very strict": "strictness_college",
            "strictness of xyz college": "strictness_college",
            "what happens if i miss an exam": "exam fail",
            "where can i eat": "canteen",
            "where can i stay": "hostel",
            "head of department": "hod",
            "head of the department": "hod",
            "department head": "hod",
            "faculty details": "faculty",
            "teacher information": "faculty",
            
            # Additional FAQ Synonym Phrase Replacements
            "wi-fi": "wifi",
            "wi fi": "wifi",
            "wireless internet": "wifi",
            "internet access": "wifi",
            "duplicate id": "duplicate_id",
            "id card": "id_card",
            "duplicate card": "duplicate_id",
            "identity card": "id_card",
            "mca course": "mca",
            "mca program": "mca",
            "bca course": "bca",
            "bca program": "bca",
        }
        
        # Expanded synonyms to map different natural language tokens to unified search keywords
        self.word_synonyms = {
            # Fees & Cost
            "fees": "fee",
            "fee": "fee",
            "cost": "fee",
            "costs": "fee",
            "price": "fee",
            "prices": "fee",
            "charge": "fee",
            "charges": "fee",
            "payment": "fee",
            "payments": "fee",
            "tuition": "fee",
            "expense": "fee",
            "expenses": "fee",
            # Courses & Branches
            "course": "course",
            "courses": "course",
            "program": "course",
            "programs": "course",
            "branch": "course",
            "branches": "course",
            "stream": "course",
            "streams": "course",
            "subject": "subject",
            "subjects": "subject",
            # Semesters
            "semester": "semester",
            "semesters": "semester",
            "sem": "semester",
            "sems": "semester",
            "year": "year",
            "years": "year",
            # Faculty
            "teacher": "faculty",
            "teachers": "faculty",
            "professor": "faculty",
            "professors": "faculty",
            "lecturer": "faculty",
            "lecturers": "faculty",
            "staff": "faculty",
            # HOD
            "head": "hod",
            # Placements
            "placements": "placement",
            "job": "placement",
            "jobs": "placement",
            "salary": "placement",
            "salaries": "placement",
            "package": "placement",
            "packages": "placement",
            "recruiter": "placement",
            "recruiters": "placement",
            # Festivals
            "festival": "fest",
            "festivals": "fest",
            "fests": "fest",
            "event": "fest",
            "events": "fest",
            "utsav": "fest",
            "technova": "fest",
            # Travel
            "commute": "travel",
            "metro": "travel",
            "bus": "travel",
            "buses": "travel",
            "train": "travel",
            "transport": "travel",
            "transportation": "travel",
            "route": "travel",
            "routes": "travel",
            # Location
            "address": "location",
            "located": "location",
            "situated": "location",
            "map": "location",
            # Timetable
            "schedule": "timetable",
            "routine": "timetable",
            # Phone
            "mobile": "phone",
            "cellphone": "phone",
            "mobiles": "phone",
            "phones": "phone",
            # Strict
            "strictness": "strict",
            "discipline": "strict",
            "rule": "rules",
            "rules": "rules",
            "punishment": "strict",
            "scold": "strict",
            # Exam
            "exams": "exam",
            "examination": "exam",
            "examinations": "exam",
            "fail": "exam",
            "failed": "exam",
            "miss": "exam",
            "missed": "exam",
            # Canteen
            "canteens": "canteen",
            "food": "canteen",
            "eat": "canteen",
            "mess": "canteen",
            "cafeteria": "canteen",
            # Hostel
            "hostels": "hostel",
            "pg": "hostel",
            "pgs": "hostel",
            "accommodation": "hostel",
            "stay": "hostel",
            "residency": "hostel"
        }
        
        # Stop words filter (including domain-specific noise words)
        self.stopwords = {
            'is', 'the', 'are', 'am', 'a', 'an', 'in', 'on', 'at', 'of', 'for', 'to', 'do', 'does', 
            'did', 'what', 'where', 'how', 'who', 'tell', 'show', 'please', 'give', 'any', 'some', 
            'me', 'you', 'your', 'about', 'with', 'there', 'here', 'can', 'should', 'will', 
            'would', 'could', 'be', 'by', 'it', 'its', 'i', 'my', 'we', 'our', 'us', 'this', 
            'that', 'these', 'those', 'was', 'were', 'been', 'have', 'has', 'had', 'and', 'or',
            'department', 'departments', 'college', 'university', 'institution', 'campus',
            'details', 'list', 'information', 'info', 'brief', 'about'
        }

    def tokenize_raw(self, text):
        """Simple tokenizer to build raw vocabulary list."""
        text = text.lower().strip()
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        return text.split()

    def preprocess(self, text, use_spell_correct=True):
        """Preprocesses queries using spelling correction first, then phrase mapping, tokenization, stop-words, and stem/synonyms."""
        text = text.lower().strip()
        
        # Tokenize raw to perform spelling correction first
        raw_tokens = re.sub(r'[^a-z0-9\s]', ' ', text).split()
        
        corrected_tokens = []
        for w in raw_tokens:
            if use_spell_correct and self.vocabulary and (w not in self.vocabulary) and len(w) > 2:
                # Find close matches in vocabulary
                matches = difflib.get_close_matches(w, self.vocabulary, n=1, cutoff=0.75)
                if matches:
                    w = matches[0]
            corrected_tokens.append(w)
            
        corrected_text = " ".join(corrected_tokens)
        
        # Apply phrase replacements (longest keys first to avoid substring replacement bugs)
        for phrase, rep in sorted(self.phrase_replacements.items(), key=lambda x: len(x[0]), reverse=True):
            corrected_text = corrected_text.replace(phrase, rep)
            
        words = corrected_text.split()
            
        # Stop-word removal
        filtered_words = [w for w in words if w not in self.stopwords]
        
        # Suffix stemming & synonym expansion
        final_tokens = []
        for w in filtered_words:
            # Map direct synonym
            w = self.word_synonyms.get(w, w)
            
            # Simple stemmer
            if w.endswith('ies'):
                w = w[:-3] + 'y'
            elif w.endswith('s') and not w.endswith('ss'):
                w = w[:-1]
            elif w.endswith('ing'):
                w = w[:-3]
            elif w.endswith('ed'):
                w = w[:-2]
                
            # Re-map synonym in case stem matched synonym key
            w = self.word_synonyms.get(w, w)
            final_tokens.append(w)
            
        return final_tokens

    def load_datasets(self):
        # 1. Load intents.json
        if not os.path.exists(self.intents_path):
            print(f"Error: Intents file not found at {self.intents_path}")
            return
            
        with open(self.intents_path, 'r', encoding='utf-8') as f:
            intents_data = json.load(f)
            
        # Collect raw words for vocabulary (for spelling corrector reference)
        raw_vocab_words = set()
        for intent in intents_data.get("intents", []):
            tag = intent["tag"]
            if tag == "invalid":
                continue
            for pattern in intent.get("patterns", []):
                for w in self.tokenize_raw(pattern):
                    raw_vocab_words.add(w)
                    
        # 2. Fetch FAQs from SQLite database (falls back to local CSV file if empty)
        db_faqs = []
        try:
            db_faqs = database.get_all_faqs()
        except Exception as e:
            print(f"Database error loading FAQs: {e}. Falling back to CSV file.")
            
        csv_rows = []
        if db_faqs:
            print(f"NLP: Loading {len(db_faqs)} FAQs from database.")
            for row in db_faqs:
                q = row.get("question", "").strip()
                a = row.get("answer", "").strip()
                if q and a:
                    csv_rows.append((q, a))
                    for w in self.tokenize_raw(q):
                        raw_vocab_words.add(w)
        elif os.path.exists(self.csv_path):
            print("NLP: Loading FAQs from CSV file fallback.")
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    q = row.get("question", "").strip()
                    a = row.get("answer", "").strip()
                    if q and a:
                        csv_rows.append((q, a))
                        for w in self.tokenize_raw(q):
                            raw_vocab_words.add(w)
        else:
            print(f"Warning: No database FAQs or CSV file found at {self.csv_path}")

        # Set vocabulary reference list
        self.vocabulary = raw_vocab_words
        
        doc_count = 0
        df = {}
        
        # 3. Add intents patterns to documents
        for intent in intents_data.get("intents", []):
            tag = intent["tag"]
            if tag == "invalid":
                continue
            responses = intent.get("responses", [])
            for pattern in intent.get("patterns", []):
                tokens = self.preprocess(pattern, use_spell_correct=False)
                if not tokens:
                    continue
                self.documents.append((tokens, tag, responses, False, pattern))
                doc_count += 1
                for t in set(tokens):
                    df[t] = df.get(t, 0) + 1
                    
        # 4. Add FAQ rows to documents
        for q, a in csv_rows:
            tokens = self.preprocess(q, use_spell_correct=False)
            if not tokens:
                continue
            self.documents.append((tokens, q, [a], True, q))
            doc_count += 1
            for t in set(tokens):
                df[t] = df.get(t, 0) + 1
                
        # 5. Calculate IDF
        for token, freq in df.items():
            self.idf[token] = math.log((1 + doc_count) / (1 + freq)) + 1
            
        # 6. Compute TF-IDF vectors for documents
        for tokens, tag_or_question, responses, is_csv, original in self.documents:
            vector = self.compute_tfidf(tokens)
            self.doc_vectors.append((vector, tag_or_question, tokens, is_csv, original, responses))

        try:
            if os.path.exists(self.csv_path):
                self.last_loaded_time = os.path.getmtime(self.csv_path)
            else:
                self.last_loaded_time = time.time()
        except Exception as e:
            self.last_loaded_time = time.time()

    def compute_tfidf(self, tokens):
        tf = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        vector = {}
        for token, count in tf.items():
            if token in self.idf:
                vector[token] = count * self.idf[token]
        return vector

    def cosine_similarity(self, vec1, vec2):
        dot_product = 0.0
        smaller, larger = (vec1, vec2) if len(vec1) < len(vec2) else (vec2, vec1)
        for token, val in smaller.items():
            if token in larger:
                dot_product += val * larger[token]
                
        mag1 = math.sqrt(sum(val ** 2 for val in vec1.values()))
        mag2 = math.sqrt(sum(val ** 2 for val in vec2.values()))
        
        if mag1 == 0.0 or mag2 == 0.0:
            return 0.0
            
        return dot_product / (mag1 * mag2)

    def match(self, query):
        """
        Matches a user query against the indexed documents.
        Uses cached responses for identical queries.
        """
        try:
            if os.path.exists(self.csv_path):
                mtime = os.path.getmtime(self.csv_path)
                if mtime > getattr(self, 'last_loaded_time', 0):
                    print(f"NLP: Detected CSV update (mtime: {mtime} > last_loaded: {getattr(self, 'last_loaded_time', 0)}). Reloading...")
                    self.clear_cache()
        except Exception as e:
            print(f"Error checking dynamic reload: {e}")

        query_clean = query.lower().strip()
        if query_clean in self.cache:
            return self.cache[query_clean]
            
        # Preprocess user query with spelling correction
        query_tokens = self.preprocess(query, use_spell_correct=True)
        if not query_tokens:
            res = {
                "type": "fallback",
                "tag": "fallback",
                "score": 0.0,
                "response": ""
            }
            self.cache[query_clean] = res
            return res
            
        query_vector = self.compute_tfidf(query_tokens)
        
        best_intent_tag = None
        best_intent_score = 0.0
        best_intent_responses = []
        
        best_csv_question = None
        best_csv_score = 0.0
        best_csv_answer = ""
        
        query_clean_raw = re.sub(r'[^a-z0-9\s]', '', query.lower()).strip()
        
        # 1. Exact Intent Match Check
        for doc_vector, tag_or_question, doc_tokens, is_csv, original, responses in self.doc_vectors:
            if not is_csv:
                orig_clean_raw = re.sub(r'[^a-z0-9\s]', '', original.lower()).strip()
                if query_clean_raw == orig_clean_raw or query_tokens == doc_tokens:
                    res = {
                        "type": "intent",
                        "tag": tag_or_question,
                        "score": 1.0,
                        "response": random.choice(responses) if responses else ""
                    }
                    self.cache[query_clean] = res
                    return res
                    
        # 2. Exact FAQ/CSV Match Check
        for doc_vector, tag_or_question, doc_tokens, is_csv, original, responses in self.doc_vectors:
            if is_csv:
                orig_clean_raw = re.sub(r'[^a-z0-9\s]', '', original.lower()).strip()
                if query_clean_raw == orig_clean_raw or query_tokens == doc_tokens:
                    res = {
                        "type": "csv",
                        "tag": original,
                        "score": 1.0,
                        "response": responses[0] if responses else ""
                    }
                    self.cache[query_clean] = res
                    return res
                    
        # 3. Semantic Similarity Match Check
        for doc_vector, tag_or_question, doc_tokens, is_csv, original, responses in self.doc_vectors:
            cos_score = self.cosine_similarity(query_vector, doc_vector)
            
            # Fuzzy sequence similarity
            fuzzy_ratio = difflib.SequenceMatcher(None, query.lower(), original.lower()).ratio()
            
            # Combined score
            combined_score = cos_score * 0.6 + fuzzy_ratio * 0.4
            
            # Smart Keyword Overlap Boost (with synonym awareness)
            intersection = set(query_tokens) & set(doc_tokens)
            if intersection:
                overlap_ratio = len(intersection) / max(len(query_tokens), len(doc_tokens))
                combined_score = combined_score * 0.7 + overlap_ratio * 0.3
                
                # Check for critical keywords: if both MCA and FEE synonyms are matching, boost fee responses!
                if "fee" in intersection and "mca" in query_tokens and "mca" in doc_tokens:
                    combined_score = min(1.0, combined_score + 0.35)
                elif "fee" in intersection and "semester" in query_tokens and "semester" in doc_tokens:
                    combined_score = min(1.0, combined_score + 0.30)
                elif "fee" in intersection and "course" in query_tokens:
                    combined_score = min(1.0, combined_score + 0.20)
                
                # NEW ENHANCEMENTS FOR SINGLE-WORD AND SHORT KEYWORD QUERIES
                total_query_count = len(query_tokens)
                sum_intersection_idf = sum(self.idf.get(w, 1.0) for w in intersection)
                sum_query_idf = sum(self.idf.get(w, 1.0) for w in query_tokens)
                
                weighted_query_ratio = sum_intersection_idf / sum_query_idf if sum_query_idf > 0 else 0.0
                
                # If it's a short query (<= 3 tokens) and matches keywords with high informative value (high IDF)
                if total_query_count <= 3 and weighted_query_ratio >= 0.75:
                    combined_score = combined_score + (1.0 - combined_score) * 0.65 * weighted_query_ratio
                    
                # Exact partial substring matching check
                query_words = [re.sub(r'[^\w\s]', '', w) for w in query.lower().split()]
                doc_words = [re.sub(r'[^\w\s]', '', w) for w in original.lower().split()]
                for qw in query_words:
                    if len(qw) >= 3:
                        for dw in doc_words:
                            # If word matches exactly or is a direct prefix
                            if qw == dw or (dw.startswith(qw) and len(dw) - len(qw) <= 2):
                                qw_stem = self.preprocess(qw, use_spell_correct=False)
                                stem_word = qw_stem[0] if qw_stem else qw
                                if self.idf.get(stem_word, 0) > 1.5:
                                    combined_score = combined_score + (1.0 - combined_score) * 0.60
                
            if is_csv:
                if combined_score > best_csv_score:
                    best_csv_score = combined_score
                    best_csv_question = original
                    best_csv_answer = responses[0] if responses else ""
            else:
                if combined_score > best_intent_score:
                    best_intent_score = combined_score
                    best_intent_tag = tag_or_question
                    best_intent_responses = responses
                    
        INTENT_THRESHOLD = 0.45
        CSV_THRESHOLD = 0.45
        
        # Select the best overall match above threshold
        best_score = -1.0
        best_res = None
        
        if best_intent_score >= INTENT_THRESHOLD and best_intent_score > best_score:
            best_score = best_intent_score
            best_res = {
                "type": "intent",
                "tag": best_intent_tag,
                "score": best_intent_score,
                "response": random.choice(best_intent_responses) if best_intent_responses else ""
            }
            
        if best_csv_score >= CSV_THRESHOLD and best_csv_score > best_score:
            best_score = best_csv_score
            best_res = {
                "type": "csv",
                "tag": best_csv_question,
                "score": best_csv_score,
                "response": best_csv_answer
            }
            
        if best_res:
            if best_res["type"] == "intent":
                print("Question found:", best_intent_tag)
            else:
                print("Question found:", best_csv_question)
            self.cache[query_clean] = best_res
            return best_res
            
        # Low confidence fallback routing (score between 0.15 and 0.45)
        highest_score = max(best_intent_score, best_csv_score)
        if highest_score >= 0.15:
            matched_tag = best_csv_question if best_csv_score > best_intent_score else best_intent_tag
            res = {
                "type": "low_confidence",
                "tag": matched_tag,
                "score": highest_score,
                "response": "I couldn't confidently understand your query. Could you please rephrase it?"
            }
            self.cache[query_clean] = res
            return res
            
        # Fallback response for extremely low/no similarity
        res = {
            "type": "fallback",
            "tag": "fallback",
            "score": highest_score,
            "response": ""
        }
        self.cache[query_clean] = res
        return res

