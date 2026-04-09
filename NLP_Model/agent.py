from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import json
import re
from cerebras.cloud.sdk import Cerebras

# -----------------------------
# Configuration
# -----------------------------
from dotenv import load_dotenv
import os
load_dotenv()
CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY", "")
# The default model is Llama-3.1-8b as per working url_agent.py
MODEL_NAME = "llama3.1-8b" 

# -----------------------------
# FastAPI App & Cerebras Client
# -----------------------------
app = FastAPI(title="PhishGuard Agent API")
try:
    client = Cerebras(api_key=CEREBRAS_API_KEY)
except Exception as e:
    client = None
    print(f"Warning: Cerebras client init failed: {e}")

# -----------------------------
# Models & Prompts
# -----------------------------

SYSTEM_PROMPT = """You are an expert cybersecurity text analysis agent.
Analyze the given content (Subject, Body, Links) from the specified platform and classify it as SAFE, SUSPICIOUS, or DANGEROUS.

Respond with a JSON object ONLY, with these exact keys:
- "agent_risk_label": "safe", "suspicious", or "dangerous"
- "agent_score": integer between 0 and 100
- "explanation": a concise rationale (1-2 sentences)
- "detected_patterns": list of string strings identifying risky patterns

SCORING RULES:
- If SAFE: Score MUST be between 0 and 15.
- If SUSPICIOUS: Score MUST be between 40 and 75.
- If DANGEROUS: Score MUST be between 80 and 100.

Do not include markdown code block formatting (like ```json), just output the raw JSON.
"""

class ReviewRequest(BaseModel):
    query: str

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

# -----------------------------
# Endpoints
# -----------------------------

@app.post("/review")
async def review_content(request: ReviewRequest):
    if not client:
         return {"agent_risk_label": "suspicious", "agent_score": 50, "explanation": "Agent System Offline", "detected_patterns": []}
         
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": request.query}
            ],
            model=MODEL_NAME,
            max_tokens=250
        )
        
        if not chat_completion.choices:
            raise Exception("No choices in response")
            
        text_response = chat_completion.choices[0].message.content.strip()
        print(f"DEBUG: Agent raw response: {text_response[:200]}...")

        response_json = extract_json(text_response)

        if response_json:
            return response_json
        else:
            return {
                "agent_risk_label": "suspicious",
                "agent_score": 50,
                "explanation": "Agent format error.",
                "detected_patterns": ["Format Parse Error"]
            }

    except Exception as e:
        print(f"Agent Error: {e}")
        return {
            "error": str(e),
            "agent_risk_label": "suspicious", 
            "agent_score": 60,
            "explanation": f"Agent Exception: {str(e)[:50]}",
            "detected_patterns": ["Exception"]
        }

if __name__ == "__main__":
    print(f"Cerebras Agent ({MODEL_NAME}) running on port 8000...")
    uvicorn.run(app, host="127.0.0.1", port=8000)
