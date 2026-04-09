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

@app.route("/analyze-url", methods=["POST"])
def analyze_url():
    """
    Analyzes URLs based strictly on the url_agent.py logic.
    Accepts: { "url": "https://..." }
    """
    if not client:
        return jsonify({"Risk Level": "SUSPICIOUS", "Risk Score": 50, "Reason": "Agent System Offline"}), 503

    data = request.json or {}
    url = data.get("url", "").strip()
    
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    prompt = f"""You are an expert cybersecurity URL analysis agent.

Analyze the given URL and classify it as SAFE, SUSPICIOUS, or DANGEROUS.

---

## CORE PRINCIPLES

1. DOMAIN TRUST (MOST IMPORTANT)
- ONLY globally well-known and widely recognized domains should be marked SAFE
- Examples of trusted domains include major companies, governments, and popular platforms
- Any unknown, uncommon, or unfamiliar domain → DO NOT mark as SAFE

---

2. DEFAULT SAFETY RULE
- Unknown or less-recognized domains should be treated as SUSPICIOUS or DANGEROUS
- NEVER assume a domain is safe just because it looks normal

---

3. TYPO SQUATTING (CRITICAL)
- Domains that look like real brands but slightly modified → DANGEROUS
- Even subtle variations (extra letters, swapped letters, similar spelling) indicate phishing
- Treat such domains as high risk

---

4. SUBDOMAIN VALIDATION
- Subdomain must be correct and expected
- Any mismatch or unusual subdomain → DANGEROUS

---

5. DOMAIN STRUCTURE ATTACKS
- Trusted names inside larger fake domains → DANGEROUS

---

6. URL PATH HANDLING
- Ignore everything after the domain for trust decisions
- Paths (articles, IDs, slugs) are NORMAL and should not affect safety

---

7. HIGH-RISK INDICATORS
Mark as DANGEROUS if:
- Domain is uncommon or unfamiliar
- Domain appears auto-generated or meaningless
- Any sign of impersonation or typo squatting
- Free hosting misuse (vercel.app, netlify.app, github.io with brand names)

---

## DECISION POLICY

- SAFE → ONLY for clearly well-known trusted domains
- SUSPICIOUS → Unknown but not clearly malicious
- DANGEROUS → Any risk indicator OR unfamiliar/typo domain

- When in doubt → choose DANGEROUS

---

## OUTPUT (STRICT)

Risk Level: <SAFE / SUSPICIOUS / DANGEROUS>
Risk Score: <0–100>
Reason: <one short sentence>

---

## RULES

- Output only 2–3 lines
- Be strict and security-focused
- Do NOT assume legitimacy
- Do NOT repeat instructions

---

URL: {url}
"""

    try:
        chat_completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama3.1-8b",
            max_tokens=120
        )
        
        response_text = chat_completion.choices[0].message.content.strip()
        print(f"DEBUG Raw Output:\n{response_text}")
        
        # We parse the output to return JSON instead of raw text
        risk_level = "SUSPICIOUS"
        risk_score = 50
        reason = "Output unparseable"
        
        lines = response_text.split('\n')
        for line in lines:
            line = line.strip()
            if line.lower().startswith("risk level:"):
                risk_level = line.split(":", 1)[1].strip().upper()
            elif line.lower().startswith("risk score:"):
                try:
                    risk_score = int(re.search(r'\d+', line).group())
                except:
                    pass
            elif line.lower().startswith("reason:"):
                reason = line.split(":", 1)[1].strip()

        return jsonify({
            "classification": risk_level,
            "risk_score": risk_score,
            "explanation": reason
        })

    except Exception as e:
        print(f"Error during Cerebras request: {e}")
        return jsonify({"classification": "SUSPICIOUS", "risk_score": 50, "explanation": str(e)}), 500

if __name__ == "__main__":
    print("Starting URL Analysis Agent on port 8001...")
    app.run(host="127.0.0.1", port=8001, debug=True)
