from cerebras.cloud.sdk import Cerebras
import re
import json
import os
from dotenv import load_dotenv

load_dotenv()
CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY", "")
MODEL_NAME = "llama3.1-8b"

try:
    client = Cerebras(api_key=CEREBRAS_API_KEY)
except Exception as e:
    client = None
    print(f"Warning: Cerebras client init failed in url_analyzer: {e}")

def extract_json(text):
    try:
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match: return json.loads(match.group(0))
        cleaned = text.strip()
        if cleaned.startswith("```json"): cleaned = cleaned[7:]
        if cleaned.startswith("```"): cleaned = cleaned[3:]
        if cleaned.endswith("```"): cleaned = cleaned[:-3]
        return json.loads(cleaned.strip())
    except:
         return None

def analyze_url_logic(url, url_features, page_features):
    if not client:
        return {"classification": "SUSPICIOUS", "risk_score": 50, "explanation": "Agent System Offline"}

    prompt = f"""You are an expert cybersecurity URL analysis agent.
Analyze the given URL and context features and classify it as SAFE, SUSPICIOUS, or DANGEROUS.

Respond with a JSON object ONLY:
{{
  "classification": "SAFE|SUSPICIOUS|DANGEROUS",
  "risk_score": <int 0-100>,
  "explanation": "<one short sentence reasoning>"
}}

---
## CORE PRINCIPLES
1. DOMAIN TRUST: ANY unknown/uncommon domain -> DO NOT mark SAFE.
2. TYPO SQUATTING: Subtle brand name variations -> DANGEROUS.
3. SUBDOMAINS: Excessive or mismatched -> DANGEROUS.
4. DEFAULT: When in doubt, SUSPICIOUS or DANGEROUS.

Context:
URL: {url}
URL Features: {json.dumps(url_features) if url_features else 'None'}
Page Forms: {page_features.get('form_count', 0) if page_features else 0}
Password Fields: {page_features.get('has_password_fields', False) if page_features else False}
External Scripts: {page_features.get('external_script_count', 0) if page_features else 0}

Do not include markdown formatting, just pure JSON.
"""
    try:
        chat = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_NAME,
            max_tokens=150
        )
        text = chat.choices[0].message.content.strip()
        res = extract_json(text)
        if res and "classification" in res:
             return res
             
        # Fallback manual parsing if JSON fails but response looks ok
        cls_match = re.search(r'(SAFE|SUSPICIOUS|DANGEROUS)', text, re.IGNORECASE)
        classification = cls_match.group(1).upper() if cls_match else "SUSPICIOUS"
        
        return {"classification": classification, "risk_score": 60, "explanation": text[:100]}
    except Exception as e:
        print(f"URL Agent Exception: {e}")
        return {"classification": "SUSPICIOUS", "risk_score": 60, "explanation": f"Failed: {str(e)[:50]}"}
