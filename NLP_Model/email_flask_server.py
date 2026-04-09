import json
import re
from flask import Flask, request, jsonify
from cerebras.cloud.sdk import Cerebras
from flask_cors import CORS

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize Cerebras client
CEREBRAS_API_KEY = "csk-9e9mj42yttnn6hptj9hd8yec4cn8rnrd3dffkkw8vecxck9p"
try:
    client = Cerebras(api_key=CEREBRAS_API_KEY)
except Exception as e:
    client = None
    print(f"Warning: Cerebras client init failed: {e}")

def extract_json(text):
    try:
        # Try to find JSON block
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match: 
            return json.loads(match.group(0))
        # Fallback raw parsing
        cleaned = text.strip()
        if cleaned.startswith("```json"): cleaned = cleaned[7:]
        if cleaned.startswith("```"): cleaned = cleaned[3:]
        if cleaned.endswith("```"): cleaned = cleaned[:-3]
        return json.loads(cleaned.strip())
    except:
        return None

@app.route("/review-email", methods=["POST"])
def review_email():
    """
    Analyzes email/message text based on email_agent.py logic.
    Accepts: { "text": "email content here" }
    """
    if not client:
        return jsonify({"error": "Agent System Offline"}), 503

    data = request.json or {}
    email_text = data.get("text", "")
    
    if not email_text:
        return jsonify({"error": "No text provided"}), 400

    prompt = """You are an assistant that reads an email message and returns JSON describing whether it is a scam or risky.
Respond with a JSON object only, with keys: `risk_label`, `risk_score`, and `explanation`.
- `risk_label` should be either "safe", "suspicious", or "dangerous".
- `risk_score` should be a number between 0 and 1.
- `explanation` should be a brief rationale.

Do not include any extra text outside the JSON object.
"""

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "user", "content": prompt},
                {"role": "user", "content": email_text}
            ],
            model="llama3.1-8b",
            max_tokens=250
        )
        
        response_text = chat_completion.choices[0].message.content.strip()
        print(f"DEBUG Response: {response_text}")
        
        parsed_json = extract_json(response_text)
        
        if parsed_json:
            return jsonify(parsed_json)
        else:
            return jsonify({
                "risk_label": "suspicious",
                "risk_score": 0.5,
                "explanation": "Failed to parse agent response.",
                "raw_response": response_text
            })

    except Exception as e:
        print(f"Error during Cerebras request: {e}")
        return jsonify({"error": str(e), "risk_label": "suspicious", "risk_score": 0.5}), 500

if __name__ == "__main__":
    print("Starting Email Analysis Agent on port 8000...")
    app.run(host="127.0.0.1", port=8000, debug=True)
