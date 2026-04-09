from cerebras.cloud.sdk import Cerebras

# Initialize client
client = Cerebras(
    api_key="csk-9e9mj42yttnn6hptj9hd8yec4cn8rnrd3dffkkw8vecxck9p"
)

# Read URL from file
try:
    with open("url.txt", "r") as file:
        url = file.read().strip()
except FileNotFoundError:
    print("❌ url.txt file not found")
    exit()

# Check if URL is empty
if not url:
    print("❌ No URL found in url.txt")
    exit()

# Create request
chat_completion = client.chat.completions.create(
    messages=[
        {
            "role": "user",
            "content": f"""You are an expert cybersecurity URL analysis agent.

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
        }
    ],
    model="llama3.1-8b",
    max_tokens=120
)

# Print result
print(chat_completion.choices[0].message.content)